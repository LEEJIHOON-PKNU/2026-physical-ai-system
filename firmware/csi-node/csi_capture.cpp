#include "csi_capture.h"
#include "config.h"
#include "link_engine.h"
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_timer.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include "sdkconfig.h"

namespace {

struct Slot {
  gp_header_t h;
  int8_t      buf[CSI_MAX_BYTES];
};

Slot          slots[CSI_QUEUE_SLOTS];
QueueHandle_t q_free  = nullptr;
QueueHandle_t q_ready = nullptr;

uint8_t   g_node_id = 0;
IPAddress g_hub_ip;
uint16_t  g_hub_port = 0;
bool      g_hub_set  = false;

volatile uint32_t g_rx_total = 0, g_dropped = 0, g_udp_sent = 0;
volatile uint16_t g_last_len = 0;
volatile uint8_t  g_last_fmt = 0;
uint16_t g_seq_csi = 0, g_seq_radar = 0, g_seq_stats = 0, g_seq_vital = 0, g_seq_snap = 0;

struct Allowed { uint8_t mac[6]; uint8_t node_id; bool is_ap; bool used; };
Allowed g_allow[12];
volatile bool g_accept_all = false;
bool g_promisc = false;
csi::relay_t g_relay = nullptr;

// one lab datagram: header + payload, either UDP (have IP) or via the hub (relay)
bool ship(WiFiUDP& udp, const gp_header_t& h, const void* payload, uint16_t len) {
  if (g_relay) {
    static uint8_t buf[sizeof(gp_header_t) + CSI_MAX_BYTES];
    if (len > CSI_MAX_BYTES) len = CSI_MAX_BYTES;
    memcpy(buf, &h, sizeof(h)); memcpy(buf + sizeof(h), payload, len);
    return g_relay(buf, sizeof(h) + len);
  }
  if (!g_hub_set || !udp.beginPacket(g_hub_ip, g_hub_port)) return false;
  udp.write((const uint8_t*)&h, sizeof(gp_header_t));
  udp.write((const uint8_t*)payload, len);
  return udp.endPacket() != 0;
}

inline bool mac_eq(const uint8_t* a, const uint8_t* b) {
  return memcmp(a, b, 6) == 0;
}

// Returns flags for an accepted source, or 0xFF to reject.
inline uint8_t classify(const uint8_t* mac, uint8_t& src_node) {
  for (auto& e : g_allow) {
    if (e.used && mac_eq(e.mac, mac)) {
      src_node = e.node_id;
      return e.is_ap ? GP_FLAG_SRC_IS_AP : GP_FLAG_SRC_IS_NODE;
    }
  }
  src_node = 0;
  return g_accept_all ? 0 : 0xFF;
}

// Runs in the Wi-Fi task.  Copy out and leave; the buffer dies on return.
void on_csi(void* /*ctx*/, wifi_csi_info_t* info) {
  if (!info || !info->buf || info->len == 0) return;
  // v0.7: only broadcast frames count -- our sounding probes, HELLOs and the router's beacons.
  // A sensor's unicast relay / feature frames come from the same MAC but are different PPDUs
  // (other length, other scaling); mixing their CSI into the link looked like motion.
  static const uint8_t BC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
  if (memcmp(info->dmac, BC, 6) != 0) return;
  uint8_t src_node = 0;
  uint8_t flags = classify(info->mac, src_node);
  if (flags == 0xFF) return;
  g_rx_total = g_rx_total + 1;

  uint8_t idx;
  if (xQueueReceive(q_free, &idx, 0) != pdTRUE) { g_dropped = g_dropped + 1; return; }
  Slot& s = slots[idx];
  gp_header_t& h = s.h;
  h.magic[0] = GP_MAGIC0; h.magic[1] = GP_MAGIC1;
  h.version = GP_VERSION; h.type = GP_TYPE_CSI; h.node_id = g_node_id;
  h.flags = flags | (info->first_word_invalid ? GP_FLAG_FIRST_WORD_INVALID : 0)
                  | (g_promisc ? GP_FLAG_PROMISC : 0);
  h.seq = g_seq_csi++;
  h.node_us = (uint32_t)esp_timer_get_time();
  memcpy(h.src_mac, info->mac, 6);
  h.rssi        = info->rx_ctrl.rssi;
  h.noise_floor = info->rx_ctrl.noise_floor;
  h.channel     = info->rx_ctrl.channel;
  h.rate        = info->rx_ctrl.rate;
#if CONFIG_SOC_WIFI_HE_SUPPORT
  h.bb_format   = info->rx_ctrl.cur_bb_format;     // 2 = HT, 4 = HE SU
#else
  h.bb_format   = info->rx_ctrl.sig_mode == 1 ? 2 : (info->rx_ctrl.sig_mode == 3 ? 3 : 1);
#endif
  h.src_node_id = src_node;
  h.rx_seq      = info->rx_seq;
  h.rx_timestamp = info->rx_ctrl.timestamp;
  uint16_t n = info->len > CSI_MAX_BYTES ? CSI_MAX_BYTES : info->len;
  memcpy(s.buf, info->buf, n);
  h.payload_len = n;
  g_last_len = n; g_last_fmt = h.bb_format;
  if (xQueueSend(q_ready, &idx, 0) != pdTRUE) {
    xQueueSend(q_free, &idx, 0);
    g_dropped = g_dropped + 1;
  }
}

void fill_header(gp_header_t& h, uint8_t type, uint16_t seq, uint16_t len) {
  memset(&h, 0, sizeof(h));
  h.magic[0] = GP_MAGIC0; h.magic[1] = GP_MAGIC1;
  h.version = GP_VERSION; h.type = type; h.node_id = g_node_id;
  h.seq = seq; h.node_us = (uint32_t)esp_timer_get_time();
  h.payload_len = len;
}

} // namespace

namespace csi {

void begin(uint8_t node_id) {
  g_node_id = node_id;
  q_free  = xQueueCreate(CSI_QUEUE_SLOTS, sizeof(uint8_t));
  q_ready = xQueueCreate(CSI_QUEUE_SLOTS, sizeof(uint8_t));
  for (uint8_t i = 0; i < CSI_QUEUE_SLOTS; i++) xQueueSend(q_free, &i, 0);

  wifi_csi_config_t cfg = {};
#if CONFIG_SOC_WIFI_HE_SUPPORT
  // ESP32-C6 / Wi-Fi 6 MAC: one bitfield per PPDU class.  HE20 SU is what our
  // own ESP-NOW sounding frames use when the peer rate is set to HE20; HT20 is
  // the fallback and also what a Wi-Fi 4 router emits.
  cfg.enable                 = 1;
  cfg.acquire_csi_legacy     = 0;
  cfg.acquire_csi_ht20       = 1;
  cfg.acquire_csi_ht40       = 1;
  cfg.acquire_csi_su         = 1;
  cfg.acquire_csi_mu         = 1;
  cfg.acquire_csi_dcm        = 1;
  cfg.acquire_csi_beamformed = 1;
  cfg.acquire_csi_he_stbc    = 2;      // sample both HE-LTFs
  cfg.val_scale_cfg          = 0;
  cfg.dump_ack_en            = 0;
#else
  cfg.lltf_en = true; cfg.htltf_en = true; cfg.stbc_htltf2_en = true;
  cfg.ltf_merge_en = true; cfg.channel_filter_en = true;
  cfg.manu_scale = false; cfg.shift = 0;
#endif
  ESP_ERROR_CHECK(esp_wifi_set_csi_config(&cfg));
  ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(on_csi, nullptr));
  ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

void setNodeId(uint8_t node_id) { g_node_id = node_id; }

void setHub(IPAddress ip, uint16_t port) { g_hub_ip = ip; g_hub_port = port; g_hub_set = (port != 0 && ip != IPAddress(0,0,0,0)); }
bool hubSet() { return g_hub_set; }
IPAddress hubIp() { return g_hub_ip; }
uint16_t hubPort() { return g_hub_port; }

void allowMac(const uint8_t mac[6], uint8_t node_id, bool is_ap) {
  for (auto& e : g_allow) if (e.used && mac_eq(e.mac, mac)) { e.node_id = node_id; e.is_ap = is_ap; return; }
  for (auto& e : g_allow) if (!e.used) { memcpy(e.mac, mac, 6); e.node_id = node_id; e.is_ap = is_ap; e.used = true; return; }
}
void denyMac(const uint8_t mac[6]) { for (auto& e : g_allow) if (e.used && mac_eq(e.mac, mac)) e.used = false; }
void setAcceptAll(bool on) { g_accept_all = on; }
void setRelay(relay_t r) { g_relay = r; }
bool canStream() { return g_relay != nullptr || g_hub_set; }
bool acceptAll() { return g_accept_all; }
void setPromiscuous(bool on) { g_promisc = on; esp_wifi_set_promiscuous(on); }

void pump(WiFiUDP& udp, bool stream) {
  uint8_t idx; int budget = 64;      // bound the time spent per loop() pass
  while (budget-- > 0 && xQueueReceive(q_ready, &idx, 0) == pdTRUE) {
    Slot& s = slots[idx];
    links::onPacket(s.h, s.buf, s.h.payload_len);          // on-node features, always
    if (stream && ship(udp, s.h, s.buf, s.h.payload_len)) g_udp_sent = g_udp_sent + 1;   // raw CSI to the lab station
    xQueueSend(q_free, &idx, 0);
  }
}

void sendRadar(WiFiUDP& udp, const gp_radar_t& r) {
  if (!canStream()) return;
  gp_header_t h; fill_header(h, GP_TYPE_RADAR, g_seq_radar++, sizeof(r));
  if (ship(udp, h, &r, sizeof(r))) g_udp_sent = g_udp_sent + 1;
}

void sendVital(WiFiUDP& udp, const gp_vital_t& v) {
  if (!canStream()) return;
  gp_header_t h; fill_header(h, GP_TYPE_VITAL, g_seq_vital++, sizeof(v));
  if (ship(udp, h, &v, sizeof(v))) g_udp_sent = g_udp_sent + 1;
}

void sendSnapshot(WiFiUDP& udp, const gp_snapshot_t& snap) {
  if (!canStream()) return;
  gp_header_t h; fill_header(h, GP_TYPE_SNAPSHOT, g_seq_snap++, sizeof(snap));
  if (ship(udp, h, &snap, sizeof(snap))) g_udp_sent = g_udp_sent + 1;
}

void sendStats(WiFiUDP& udp, const gp_stats_t& s) {
  if (!canStream()) return;
  gp_header_t h; fill_header(h, GP_TYPE_STATS, g_seq_stats++, sizeof(s));
  if (ship(udp, h, &s, sizeof(s))) g_udp_sent = g_udp_sent + 1;
}

uint32_t rxTotal() { return g_rx_total; }
uint32_t dropped() { return g_dropped; }
uint32_t udpSent() { return g_udp_sent; }
uint16_t lastLen() { return g_last_len; }
uint8_t  lastFormat() { return g_last_fmt; }

} // namespace csi
