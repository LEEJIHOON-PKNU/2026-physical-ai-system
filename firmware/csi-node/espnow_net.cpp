#include "espnow_net.h"
#include "config.h"
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <esp_timer.h>
#include <string.h>

namespace {

constexpr int MAX_PEERS = 8;
constexpr uint32_t PEER_TIMEOUT_MS = 6000;
constexpr uint32_t BOOT_GRACE_MS = 6000;
const uint8_t BCAST[6] = {0xFF,0xFF,0xFF,0xFF,0xFF,0xFF};

uint8_t  g_node_id = 0, g_priority = 0, g_role = ROLE_SENSOR, g_flags = 0;
uint16_t g_hz = PROBE_HZ_DEFAULT, g_seq = 0;
volatile uint32_t g_tx = 0, g_rx = 0;
uint8_t  g_phy = WIFI_PHY_MODE_11G;
esp_timer_handle_t g_timer = nullptr;
uint8_t  g_my_mac[6];
volatile uint8_t g_rstate = 0, g_rmov = 0, g_rstat = 0; volatile uint16_t g_rcm = 0; uint16_t g_bat = 0;
gp_feat_t g_feat = {}; bool g_feat_ready = false;
gp_vital_t g_vital = {}; bool g_vital_ready = false; uint32_t g_last_vital_ms = 0;
net::Peer g_peers[MAX_PEERS];
uint32_t g_first_hello_ms = 0, g_last_hello_ms = 0, g_last_feat_ms = 0, g_last_elect_ms = 0;
int8_t   g_hub_idx = -1;          // index into g_peers, or -1 (me or unknown)
bool     g_hub_is_me = false;
net::cmd_cb_t g_cmd_cb = nullptr; net::state_cb_t g_state_cb = nullptr; net::peer_cb_t g_peer_cb = nullptr; net::statex_cb_t g_statex_cb = nullptr;
net::hub_cb_t g_hub_cb = nullptr; net::raw_cb_t g_raw_cb = nullptr;
// v0.6 sensor-only (no router): channel hunting + relay
bool     g_sensor_only = false, g_locked = false;
uint8_t  g_hunt_ch = 1; uint32_t g_hunt_ms = 0;
constexpr uint32_t HUNT_DWELL_MS = 1300;          // > HELLO period so one dwell cannot miss the hub
constexpr uint32_t HUB_LOST_MS = 15000;           // no hub HELLO this long -> hunt again
uint32_t g_last_hub_hello_ms = 0;
uint8_t  g_my_bssid[6] = {}; uint32_t g_my_epoch = 0;
volatile uint32_t g_raw_sent = 0, g_raw_dropped = 0;
bool     g_hub_rate_set = false; uint8_t g_hub_rate_mac[6] = {};

inline bool mac_lt(const uint8_t* a, const uint8_t* b) { return memcmp(a, b, 6) < 0; }

void ensure_peer_registered(const uint8_t* mac) {
  if (esp_now_is_peer_exist(mac)) return;
  esp_now_peer_info_t p = {};
  memcpy(p.peer_addr, mac, 6); p.channel = 0; p.ifidx = WIFI_IF_STA; p.encrypt = false;
  esp_now_add_peer(&p);
}

net::Peer* find_peer(const uint8_t* mac, bool create) {
  for (auto& p : g_peers) if (p.used && memcmp(p.mac, mac, 6) == 0) return &p;
  if (!create) return nullptr;
  net::Peer* slot = nullptr;
  for (auto& p : g_peers) if (!p.used) { slot = &p; break; }
  if (!slot) { for (auto& p : g_peers) if (!slot || p.last_ms < slot->last_ms) slot = &p; }
  memset(slot, 0, sizeof(*slot)); slot->used = true; memcpy(slot->mac, mac, 6);
  ensure_peer_registered(mac);
  return slot;
}

void timer_cb(void*) {                               // 50 Hz sounding
  gp_probe_t p;
  p.magic[0] = 'G'; p.magic[1] = EN_PROBE;
  p.node_id = g_node_id; p.version = GP_VERSION; p.seq = g_seq++;
  p.us = (uint32_t)esp_timer_get_time();
  p.radar_state = g_rstate; p.moving_cm = g_rcm; p.static_cm = g_rcm;
  if (esp_now_send(BCAST, (const uint8_t*)&p, sizeof(p)) == ESP_OK) g_tx = g_tx + 1;
}

void recv_cb(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (!info || len < 2 || data[0] != 'G') return;
  const uint8_t* mac = info->src_addr;
  switch (data[1]) {
    case EN_PROBE: {
      if (len < (int)sizeof(gp_probe_t)) return;
      g_rx = g_rx + 1;
      const gp_probe_t* p = (const gp_probe_t*)data;
      net::Peer* pe = find_peer(mac, false);
      bool fresh = (pe == nullptr);
      if (!pe) pe = find_peer(mac, true);
      pe->node_id = p->node_id; pe->last_ms = millis();
      if (fresh && g_peer_cb) g_peer_cb(mac, p->node_id);
      break;
    }
    case EN_HELLO: {
      // v0.5 boards send a 24-byte HELLO (no bssid/epoch); accept it, zero-filled, so a mixed
      // network during an upgrade still shows their id / ip / uptime instead of blanks.
      gp_hello_t hb = {};
      if (len < 24) return;
      memcpy(&hb, data, len < (int)sizeof(gp_hello_t) ? len : (int)sizeof(gp_hello_t));
      const gp_hello_t* h = &hb;
      net::Peer* pe = find_peer(mac, false);
      bool fresh = (pe == nullptr);
      if (!pe) pe = find_peer(mac, true);
      pe->node_id = h->node_id; pe->role = h->role; pe->priority = h->priority; pe->peers = h->peers;
      memcpy(pe->ip, h->ip, 4); pe->channel = h->channel; pe->uptime_s = h->uptime_s;
      pe->radar_state = h->radar_state; pe->radar_cm = h->radar_cm; pe->radar_mov_e = h->radar_mov_e;
      pe->radar_stat_e = h->radar_stat_e; pe->bat_mv = h->bat_mv; pe->flags = h->flags; pe->fw = h->fw;
      pe->last_ms = millis();
      if (fresh && g_peer_cb) g_peer_cb(mac, h->node_id);
      if (h->role == ROLE_HUB) {
        g_last_hub_hello_ms = millis();
        if (g_sensor_only && !g_locked) { g_locked = true; Serial.printf("[net] hub node %u found on ch %u\n", h->node_id, h->channel); }
        if (g_hub_cb) g_hub_cb(mac, h->channel, h->bssid, h->epoch);
      }
      break;
    }
    case EN_FEAT: {
      if (len < (int)sizeof(gp_feat_t) || !g_hub_is_me) return;
      net::Peer* pe = find_peer(mac, true);
      memcpy(&pe->feat, data, sizeof(gp_feat_t));
      pe->feat_valid = true; pe->feat_ms = millis(); pe->last_ms = millis(); pe->node_id = pe->feat.node_id;
      break;
    }
    case EN_VITAL: {
      if (len < (int)sizeof(gp_vital_t) || !g_hub_is_me) return;
      net::Peer* pe = find_peer(mac, true);
      memcpy(&pe->vital, data, sizeof(gp_vital_t));
      pe->vital_valid = true; pe->vital_ms = millis(); pe->last_ms = millis(); pe->node_id = pe->vital.node_id;
      break;
    }
    case EN_STATEX: {
      if (len < (int)sizeof(gp_statex_t)) return;
      if (g_statex_cb) g_statex_cb(*(const gp_statex_t*)data);
      break;
    }
    case EN_CMD: {
      if (len < (int)sizeof(gp_cmd_t)) return;
      const gp_cmd_t* c = (const gp_cmd_t*)data;
      if (c->target != 0 && c->target != g_node_id) return;
      if (g_cmd_cb) g_cmd_cb(*c);
      break;
    }
    case EN_STATE: {
      if (len < (int)sizeof(gp_state_t)) return;
      if (g_state_cb) g_state_cb(*(const gp_state_t*)data);
      break;
    }
    case EN_RAW: {
      if (len < (int)sizeof(gp_raw_t) || !g_hub_is_me) return;
      const gp_raw_t* r = (const gp_raw_t*)data;
      if ((int)(sizeof(gp_raw_t) + r->h.payload_len) > len) return;
      net::Peer* pe = find_peer(mac, true); pe->last_ms = millis(); if (r->h.node_id) pe->node_id = r->h.node_id;
      if (g_raw_cb) g_raw_cb(data + 2, len - 2);            // gp_header_t + payload, lab wire format
      break;
    }
    default: break;
  }
}

bool set_rate(wifi_phy_mode_t mode, wifi_phy_rate_t rate) {
  esp_now_rate_config_t rc = {};
  rc.phymode = mode; rc.rate = rate; rc.ersu = false; rc.dcm = false;
  return esp_now_set_peer_rate_config(BCAST, &rc) == ESP_OK;
}

void restart_timer() {
  if (!g_timer) return;
  esp_timer_stop(g_timer);
  if (g_hz > 0) esp_timer_start_periodic(g_timer, 1000000ULL / g_hz);
}

int alive_peers(uint32_t now) { int n = 0; for (auto& p : g_peers) if (p.used && !p.foreign && gp_age_ms(now, p.last_ms) < PEER_TIMEOUT_MS) n++; return n; }

void send_hello(uint32_t now) {
  gp_hello_t h = {};
  h.magic[0] = 'G'; h.magic[1] = EN_HELLO;
  h.node_id = g_node_id; h.role = g_role; h.priority = g_priority; h.peers = alive_peers(now);
  IPAddress ip = WiFi.localIP(); for (int i = 0; i < 4; i++) h.ip[i] = ip[i];
  h.channel = WiFi.channel(); h.uptime_s = now / 1000;
  h.radar_state = g_rstate; h.radar_cm = g_rcm; h.radar_mov_e = g_rmov; h.radar_stat_e = g_rstat;
  h.bat_mv = g_bat; h.flags = g_flags | (g_sensor_only ? 0x08 : 0); h.fw = 6;
  memcpy(h.bssid, g_my_bssid, 6); h.epoch = g_my_epoch;
  esp_now_send(BCAST, (const uint8_t*)&h, sizeof(h));
  if (!g_first_hello_ms) g_first_hello_ms = now;
}

// "a is a better hub than b"
bool better(uint8_t pa, const uint8_t* ma, uint8_t pb, const uint8_t* mb) {
  if (pa != pb) return pa > pb;
  return mac_lt(ma, mb);
}

// A peer is foreign when it claims an id that is already spoken for: my own id, or the
// hub's id from a different MAC.  Its frames must not feed CSI links, fusion or the UI.
void mark_foreign(uint32_t now) {
  const uint8_t* hub_mac = g_hub_is_me ? g_my_mac : (g_hub_idx >= 0 ? g_peers[g_hub_idx].mac : nullptr);
  uint8_t hub_id = g_hub_is_me ? g_node_id : (g_hub_idx >= 0 ? g_peers[g_hub_idx].node_id : 0);
  for (auto& p : g_peers) {
    if (!p.used || !p.node_id) continue;
    bool f = (p.node_id == g_node_id) || (hub_mac && hub_id && p.node_id == hub_id && memcmp(p.mac, hub_mac, 6) != 0);
    if (f && !p.foreign) Serial.printf("[net] ignoring foreign board %02X:%02X:%02X:%02X:%02X:%02X claiming node %u\n", p.mac[0], p.mac[1], p.mac[2], p.mac[3], p.mac[4], p.mac[5], p.node_id);
    p.foreign = f;
  }
}

void elect(uint32_t now) {
  // 1. an alive, announced hub that I cannot beat keeps the role
  int best_hub = -1;
  for (int i = 0; i < MAX_PEERS; i++) {
    auto& p = g_peers[i];
    if (!p.used || p.foreign || gp_age_ms(now, p.last_ms) >= PEER_TIMEOUT_MS || p.role != ROLE_HUB) continue;
    if (best_hub < 0 || better(p.priority, p.mac, g_peers[best_hub].priority, g_peers[best_hub].mac)) best_hub = i;
  }
  if (g_sensor_only) {                              // v0.6: a sensor-only node follows whatever hub it hears, never claims
    g_hub_idx = best_hub; g_hub_is_me = false; g_role = ROLE_SENSOR;
    return;
  }
  if (best_hub >= 0 && !better(g_priority, g_my_mac, g_peers[best_hub].priority, g_peers[best_hub].mac)) {
    g_hub_idx = best_hub; g_hub_is_me = false;
    if (g_role != ROLE_SENSOR) { g_role = ROLE_SENSOR; Serial.printf("[net] demoted: node %u is hub\n", g_peers[best_hub].node_id); }
    return;
  }
  // 2. nobody (that I cannot beat) is hub: best candidate claims it after the grace period
  if (!g_first_hello_ms || now - g_first_hello_ms < BOOT_GRACE_MS) return;
  int cand = -1; bool me_best = true;
  for (int i = 0; i < MAX_PEERS; i++) {
    auto& p = g_peers[i];
    if (!p.used || p.foreign || gp_age_ms(now, p.last_ms) >= PEER_TIMEOUT_MS) continue;
    if (better(p.priority, p.mac, g_priority, g_my_mac)) { me_best = false; if (cand < 0 || better(p.priority, p.mac, g_peers[cand].priority, g_peers[cand].mac)) cand = i; }
  }
  if (me_best) {
    if (!g_hub_is_me) { g_hub_is_me = true; g_hub_idx = -1; g_role = ROLE_HUB; Serial.println("[net] I am the hub"); }
  } else {
    // the better node has not claimed yet; keep waiting as a sensor (it will announce within ~1 s)
    g_hub_is_me = false; g_hub_idx = cand; if (g_role != ROLE_SENSOR) g_role = ROLE_SENSOR;
  }
}

} // namespace

namespace net {

void begin(uint8_t node_id, uint8_t priority, uint16_t hz, bool try_he20) {
  g_node_id = node_id; g_priority = priority; g_hz = hz;
  WiFi.macAddress(g_my_mac);
  uint8_t proto = WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N;
#ifdef WIFI_PROTOCOL_11AX
  proto |= WIFI_PROTOCOL_11AX;
#endif
  esp_wifi_set_protocol(WIFI_IF_STA, proto);
  ESP_ERROR_CHECK(esp_now_init());
  esp_now_register_recv_cb(recv_cb);
  ensure_peer_registered(BCAST);
  bool ok = false;
  if (try_he20) { ok = set_rate(WIFI_PHY_MODE_HE20, WIFI_PHY_RATE_MCS0_LGI); if (ok) g_phy = WIFI_PHY_MODE_HE20; }
  if (!ok)      { ok = set_rate(WIFI_PHY_MODE_HT20, WIFI_PHY_RATE_MCS0_LGI); if (ok) g_phy = WIFI_PHY_MODE_HT20; }
  esp_timer_create_args_t args = {};
  args.callback = timer_cb; args.name = "probe"; args.dispatch_method = ESP_TIMER_TASK;
  ESP_ERROR_CHECK(esp_timer_create(&args, &g_timer));
  restart_timer();
  memset(g_peers, 0, sizeof(g_peers));
}

void hunt(uint32_t now) {                          // sensor-only: walk channels until a hub HELLO arrives
  if (g_locked && gp_age_ms(now, g_last_hub_hello_ms) > HUB_LOST_MS) { g_locked = false; Serial.println("[net] hub lost, hunting channels"); }
  if (g_locked) return;
  if (now - g_hunt_ms < HUNT_DWELL_MS) return;
  g_hunt_ms = now;
  g_hunt_ch = g_hunt_ch % 13 + 1;
  esp_wifi_set_channel(g_hunt_ch, WIFI_SECOND_CHAN_NONE);
}

void loop(uint32_t now) {
  if (g_sensor_only) {
    hunt(now);
    static uint32_t dbg = 0;                      // 30 s diagnostic: where am I, do I still hear the hub
    if (now - dbg >= 30000) { dbg = now; uint8_t p = 0; wifi_second_chan_t sc; esp_wifi_get_channel(&p, &sc);
      Serial.printf("[net] ch=%u locked=%d hub_age=%lus rx=%lu tx=%lu peers=%d\n", p, g_locked, (unsigned long)(gp_age_ms(now, g_last_hub_hello_ms) / 1000), (unsigned long)g_rx, (unsigned long)g_tx, alive_peers(now)); }
  }
  if (now - g_last_hello_ms >= 1000) { g_last_hello_ms = now; send_hello(now); }
  if (now - g_last_elect_ms >= 1000) { g_last_elect_ms = now; elect(now); mark_foreign(now); }
  if (g_feat_ready && !g_hub_is_me && g_hub_idx >= 0 && now - g_last_feat_ms >= 500) {
    g_last_feat_ms = now;
    auto& h = g_peers[g_hub_idx];
    if (h.used && gp_age_ms(now, h.last_ms) < PEER_TIMEOUT_MS) {
      ensure_peer_registered(h.mac);
      esp_now_send(h.mac, (const uint8_t*)&g_feat, sizeof(g_feat));
    }
  }
  if (g_vital_ready && !g_hub_is_me && g_hub_idx >= 0 && now - g_last_vital_ms >= VITAL_MS) {
    g_last_vital_ms = now;
    auto& h = g_peers[g_hub_idx];
    if (h.used && gp_age_ms(now, h.last_ms) < PEER_TIMEOUT_MS) {
      ensure_peer_registered(h.mac);
      esp_now_send(h.mac, (const uint8_t*)&g_vital, sizeof(g_vital));
    }
  }
}

void setProbeHz(uint16_t hz) { if (hz > 200) hz = 200; g_hz = hz; restart_timer(); }
uint16_t probeHz() { return g_hz; }
uint8_t phyMode() { return g_phy; }
const char* phyModeName() { switch (g_phy) { case WIFI_PHY_MODE_HE20: return "HE20"; case WIFI_PHY_MODE_HT20: return "HT20"; default: return "11g"; } }
uint32_t probeTx() { return g_tx; }
uint32_t probeRx() { return g_rx; }
void setRadar(uint8_t state, uint16_t cm, uint8_t mov_e, uint8_t stat_e) { g_rstate = state; g_rcm = cm; g_rmov = mov_e; g_rstat = stat_e; }
void setFeatPayload(const gp_feat_t& f) { g_feat = f; g_feat_ready = true; }
void setVitalPayload(const gp_vital_t& v) { g_vital = v; g_vital_ready = true; }
void setFlags(uint8_t flags) { g_flags = flags; }
void setBattery(uint16_t mv) { g_bat = mv; }
uint8_t role() { return g_role; }
bool hubKnown() { return g_hub_is_me || (g_hub_idx >= 0 && g_peers[g_hub_idx].used && gp_age_ms(millis(), g_peers[g_hub_idx].last_ms) < PEER_TIMEOUT_MS && g_peers[g_hub_idx].role == ROLE_HUB); }
const uint8_t* hubMac() { return g_hub_is_me ? g_my_mac : (g_hub_idx >= 0 ? g_peers[g_hub_idx].mac : nullptr); }
const uint8_t* hubIp() { static uint8_t ip[4]; if (g_hub_is_me) { IPAddress a = WiFi.localIP(); for (int i = 0; i < 4; i++) ip[i] = a[i]; return ip; } return g_hub_idx >= 0 ? g_peers[g_hub_idx].ip : nullptr; }
uint8_t hubNode() { return g_hub_is_me ? g_node_id : (g_hub_idx >= 0 ? g_peers[g_hub_idx].node_id : 0); }
int peerCount() { return alive_peers(millis()); }
int foreignCount() { int n = 0; for (auto& p : g_peers) if (p.used && p.foreign) n++; return n; }
const Peer* peer(int i) { return (i >= 0 && i < MAX_PEERS) ? &g_peers[i] : nullptr; }
int maxPeers() { return MAX_PEERS; }

bool sendCmd(const gp_cmd_t& c, const uint8_t* mac) {
  if (mac) ensure_peer_registered(mac);
  return esp_now_send(mac ? mac : BCAST, (const uint8_t*)&c, sizeof(c)) == ESP_OK;
}
void broadcastState(const gp_state_t& s) { esp_now_send(BCAST, (const uint8_t*)&s, sizeof(s)); }
void broadcastStateX(const gp_statex_t& s) { esp_now_send(BCAST, (const uint8_t*)&s, sizeof(s)); }
void onCmd(cmd_cb_t cb) { g_cmd_cb = cb; }
void onState(state_cb_t cb) { g_state_cb = cb; }
void onStateX(statex_cb_t cb) { g_statex_cb = cb; }
void onPeer(peer_cb_t cb) { g_peer_cb = cb; }
void onHubHello(hub_cb_t cb) { g_hub_cb = cb; }
void onRaw(raw_cb_t cb) { g_raw_cb = cb; }

void setSensorOnly(bool on) { g_sensor_only = on; g_locked = false; g_hunt_ms = 0; }
bool sensorOnly() { return g_sensor_only; }
bool channelLocked() { return !g_sensor_only || g_locked; }
uint8_t channel() { uint8_t p; wifi_second_chan_t s; return esp_wifi_get_channel(&p, &s) == ESP_OK ? p : 0; }
void setHubInfo(const uint8_t bssid[6], uint32_t epoch) { if (bssid) memcpy(g_my_bssid, bssid, 6); g_my_epoch = epoch; }
uint32_t rawSent() { return g_raw_sent; }
uint32_t rawDropped() { return g_raw_dropped; }

// sensor -> hub: one lab datagram.  Unicast at the sounding PHY rate so ~100 CSI frames/s fit.
bool sendRaw(const uint8_t* datagram, size_t len) {
  if (g_hub_is_me || g_hub_idx < 0) { g_raw_dropped = g_raw_dropped + 1; return false; }
  auto& h = g_peers[g_hub_idx];
  if (!h.used || gp_age_ms(millis(), h.last_ms) >= PEER_TIMEOUT_MS || len + 2 > ESP_NOW_MAX_DATA_LEN_V2) { g_raw_dropped = g_raw_dropped + 1; return false; }
  ensure_peer_registered(h.mac);
  if (!g_hub_rate_set || memcmp(g_hub_rate_mac, h.mac, 6) != 0) {
    esp_now_rate_config_t rc = {}; rc.phymode = (wifi_phy_mode_t)g_phy; rc.rate = WIFI_PHY_RATE_MCS0_LGI;
    esp_now_set_peer_rate_config(h.mac, &rc); memcpy(g_hub_rate_mac, h.mac, 6); g_hub_rate_set = true;
  }
  static uint8_t buf[ESP_NOW_MAX_DATA_LEN_V2];
  buf[0] = 'G'; buf[1] = EN_RAW; memcpy(buf + 2, datagram, len);
  if (esp_now_send(h.mac, buf, len + 2) == ESP_OK) { g_raw_sent = g_raw_sent + 1; return true; }
  g_raw_dropped = g_raw_dropped + 1; return false;
}

} // namespace net
