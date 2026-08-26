// ===========================================================================
//  CSI-NODE v0.7  --  Wi-Fi CSI + 24 GHz radar sensing node.
//  Seeed XIAO ESP32-C6 on the CSI-NODE-PWR carrier, HLK-LD2410C-P radar.
//
//  One source tree, two binaries (config.h GS_ROLE, set by firmware/build.sh):
//    hub.bin    -- exactly one board.  Joins the home router (credentials from a
//                  phone via the setup portal, or secrets.h), is always the hub,
//                  assigns node ids to sensors, fuses everything into one room
//                  state, serves http://groundingsense.local/, finds the server
//                  (laptop / cloud gateway) by its beacon and streams to it.
//    sensor.bin -- every other board, byte-identical, zero configuration.  Hunts
//                  the hub's channel, gets its node id from the hub, sounds at
//                  50 Hz, computes CSI features + respiration on-device, reads
//                  its radar, and hands everything to the hub over ESP-NOW.
//  Designed so that somebody with no technical background can run it: plug in,
//  wait, done.  Calibration is automatic (fusion.cpp: while every radar says
//  "nobody", the CSI seen meanwhile becomes the empty-room baseline).
//
//  Build: firmware/build.sh hub|sensor|all   (partitions.csv in this folder)
// ===========================================================================
#include <WiFi.h>
#include <WiFiUdp.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <ArduinoOTA.h>
#include <Preferences.h>
#include <esp_wifi.h>
#include <time.h>

#include "config.h"
#if GS_HUB
#include "secrets.h"             // hub only: router / broker / push-notification settings
#endif
#include "protocol.h"
#include "csi_capture.h"
#include "link_engine.h"
#include "espnow_net.h"
#include "fusion.h"
#include "hub_web.h"
#include "hub_setup.h"
#include "hub_prov.h"
#include "ld2410c.h"
#include "notify.h"
#include "cloud.h"
#include "edge_model.h"

// v0.7: per-board values are runtime values now -- nothing per board is compiled in.
#undef NODE_ID
#undef DEVICE_NAME
#undef SENSOR_ONLY
#undef HUB_PRIORITY
uint8_t gNodeId = GS_HUB ? HUB_NODE_ID : 0;       // sensor: 0 until the hub assigns one (then saved in NVS)
#if GS_HUB
char    gName[16] = "node-1";
#else
char    gName[16] = "node-?";
#endif
#define NODE_ID     gNodeId
#define DEVICE_NAME gName

#ifndef SECRET_SSID
#define SECRET_SSID ""
#endif
#ifndef SECRET_PASS
#define SECRET_PASS ""
#endif
#ifndef LAB_IP
#define LAB_IP ""
#endif
#ifndef LAB_UDP_PORT
#define LAB_UDP_PORT LAB_UDP_PORT_DEFAULT
#endif
#ifndef MQTT_HOST
#define MQTT_HOST ""
#endif
#ifndef MQTT_PORT
#define MQTT_PORT 1883
#endif
#ifndef OTA_PASSWORD
#define OTA_PASSWORD "grounding"
#endif
#ifndef NTFY_TOPIC
#define NTFY_TOPIC ""
#endif
#ifndef TELEGRAM_TOKEN
#define TELEGRAM_TOKEN ""
#endif
#ifndef TELEGRAM_CHAT_ID
#define TELEGRAM_CHAT_ID ""
#endif
#ifndef WEBHOOK_URL
#define WEBHOOK_URL ""
#endif

// ---------------------------------------------------------------------------
WiFiUDP      udp;
Preferences  prefs;
#if GS_HUB
WiFiClient   tcp;
PubSubClient mqtt(tcp);
WiFiUDP      beaconUdp;
char tStatus[64], tLedSet[64], tLedState[64], tRadar[64], tTelemetry[64], tCmd[64];
const char* T_LAB_ADDR = MQTT_BASE "/lab/addr";
const char* T_LAB_CMD  = MQTT_BASE "/lab/cmd";
const char* T_HUB_STATE = MQTT_BASE "/hub/state";
const char* T_HUB_EVENT = MQTT_BASE "/hub/event";
bool     mqttEnabled = strlen(MQTT_HOST) > 0;
uint32_t lastMqttTry = 0, lastRadarMqtt = 0, lastSnapshot = 0, lastBeaconMs = 0, lastIdTick = 0;
uint16_t lastEventId = 0, lastNotifiedId = 0;
bool     haDiscoverySent = false, armedSaved = false;
char     wifiSsid[33] = SECRET_SSID, wifiPass[65] = SECRET_PASS;
bool     wifiUp = false; uint32_t wifiLastTry = 0, wifiDownSince = 0, wifiAttemptMs = 0; bool wifiAttempting = false;
// The setup page polls prov status every 2 s to learn our IP. If BLE dies the instant
// Wi-Fi comes up, the page never sees state=connected and can only offer a .local link,
// which fails whenever the laptop is on another segment. Keep BLE alive a few seconds.
uint32_t provStopAt = 0;
static const uint32_t PROV_LINGER_MS = 8000;
uint8_t  idMac[MAX_NODE_ID + 1][6]; bool idUsed[MAX_NODE_ID + 1];
#endif

bool     ledOn = false, ledAuto = true;
uint32_t lastRadarUdp = 0, lastTelemetry = 0, lastTick = 0, lastHop = 0, lastSec = 0, lastVital = 0;
uint32_t bootMs = 0;
bool     radarOk = false, recording = false;
gp_radar_t radarNow = {};
gp_vital_t myVital = {};
char     labAddr[32] = "";
uint16_t lastBat = 0;
uint8_t  mirroredState = 0; bool mirroredAlert = false; uint32_t mirroredMs = 0;
gp_statex_t mirroredX = {}; uint32_t mirroredXMs = 0;
volatile uint8_t pendingId = 0;                  // sensor: id just received from the hub (applied in loop)

// ---------------------------------------------------------------------------
void setLed(bool on) { ledOn = on; digitalWrite(PIN_LED, on ? LOW : HIGH); }

// Battery voltage through the 1:2 divider on D0.  Validity: a breadboard / USB build
// has no divider, so D0 floats and the ADC returns noise.  Reject that (0 = unknown):
//   * 8 samples must agree within 150 mV (a real cell through 100k/100k is rock steady)
//   * the result must be a plausible Li-ion voltage (2.8 .. 4.4 V)
uint16_t batteryMv() {
#ifdef PIN_BAT_SENSE
  uint32_t sum = 0, lo = 0xFFFFFFFF, hi = 0;
  for (int i = 0; i < 8; i++) { uint32_t v = analogReadMilliVolts(PIN_BAT_SENSE); sum += v; if (v < lo) lo = v; if (v > hi) hi = v; }
  if (hi - lo > 150) return 0;                       // floating / noisy pin
  uint32_t mv = sum / 8 * 2;
  if (mv < 2800 || mv > 4400) return 0;              // not a Li-ion cell
  return (uint16_t)mv;
#else
  return 0;
#endif
}

void selectExternalAntenna() {
  pinMode(PIN_WIFI_ENABLE, OUTPUT);  digitalWrite(PIN_WIFI_ENABLE, LOW);
  delay(100);
  pinMode(PIN_WIFI_ANT_CFG, OUTPUT); digitalWrite(PIN_WIFI_ANT_CFG, HIGH);
}

// ---------------------------------------------------------------------------
//  Lab station / server streaming (address + flag survive a power cycle)
// ---------------------------------------------------------------------------
void saveLab(const char* addr, bool streaming) {
  prefs.putString("lab", addr ? addr : "");
  prefs.putBool("stream", streaming);
}

bool applyLab(const char* s) {
  if (!s || !*s) return false;
  char buf[40]; strncpy(buf, s, sizeof(buf) - 1); buf[sizeof(buf) - 1] = 0;
  char* colon = strchr(buf, ':'); uint16_t port = LAB_UDP_PORT_DEFAULT;
  if (colon) { *colon = 0; port = atoi(colon + 1); }
  IPAddress ip; if (!ip.fromString(buf)) return false;
  csi::setHub(ip, port);
  char before[32]; strncpy(before, labAddr, sizeof(before));
  snprintf(labAddr, sizeof(labAddr), "%s:%u", ip.toString().c_str(), port);
  if (strcmp(before, labAddr) != 0) Serial.printf("[lab] server address %s\n", labAddr);
  return true;
}

void setRecording(bool on) {
  bool before = recording;
  recording = on && csi::canStream();
#if GS_HUB
  hubweb::setRecording(recording, labAddr);
#endif
  if (recording != before) Serial.printf("[rec] %s%s\n", recording ? "streaming raw data to " : "stopped", recording ? labAddr : "");
  if (recording != before || !prefs.isKey("stream")) { if (prefs.isKey("stream") || recording) saveLab(labAddr, recording); }
}

// ---------------------------------------------------------------------------
//  Commands (MQTT JSON on the hub, ESP-NOW binary everywhere)
// ---------------------------------------------------------------------------
void onEspNowCmd(const gp_cmd_t& c) {
  switch (c.cmd) {
    case CMD_PROBE_HZ:   net::setProbeHz(c.arg0); break;
    case CMD_LAB_ADDR: { IPAddress ip(c.arg0 & 0xFF, (c.arg0 >> 8) & 0xFF, (c.arg0 >> 16) & 0xFF, (c.arg0 >> 24) & 0xFF);
                         char b[32]; snprintf(b, sizeof(b), "%s:%lu", ip.toString().c_str(), (unsigned long)c.arg1); applyLab(b); break; }
    case CMD_RECORD:     setRecording(c.arg0 != 0); break;
    case CMD_LED:        ledAuto = (c.arg0 == 2); if (!ledAuto) setLed(c.arg0 == 1); break;
    case CMD_REBOOT:     delay(100); ESP.restart(); break;
    case CMD_ACCEPT_ALL: csi::setAcceptAll(c.arg0 != 0); break;
#if GS_HUB
    case CMD_ARM:        fusion::setArmed(c.arg0 != 0, millis()); break;
    case CMD_SLEEP_MODE: fusion::setSleepMode((uint8_t)c.arg0); break;
#endif
#if GS_SENSOR
    case CMD_SET_ID:     if (c.arg0 >= 2 && c.arg0 <= MAX_NODE_ID) pendingId = (uint8_t)c.arg0; break;   // applied in loop() (NVS write)
#endif
    default: break;
  }
}

#if GS_SENSOR
void applyPendingId() {
  uint8_t id = pendingId; if (!id) return;
  pendingId = 0;
  if (id == gNodeId) return;
  gNodeId = id; snprintf(gName, sizeof(gName), "node-%u", id);
  prefs.putUChar("nid", id);
  net::setNodeId(id); csi::setNodeId(id);
  Serial.printf("[id] hub assigned node %u (saved) -- sounding at %u Hz\n", id, net::probeHz());
}
#endif

#if GS_HUB
void handleCommandJson(JsonDocument& doc) {
  if (doc["probe_hz"].is<int>())        net::setProbeHz(doc["probe_hz"].as<int>());
  if (doc["lab"].is<const char*>())     applyLab(doc["lab"]);
  if (doc["record"].is<bool>())         setRecording(doc["record"]);
  if (doc["led"].is<const char*>()) {
    const char* v = doc["led"]; ledAuto = false;
    if (!strcmp(v, "on")) setLed(true); else if (!strcmp(v, "off")) setLed(false);
    else if (!strcmp(v, "toggle")) setLed(!ledOn); else if (!strcmp(v, "auto")) ledAuto = true;
    publishLedState();
  }
  if (doc["accept_all"].is<bool>())     csi::setAcceptAll(doc["accept_all"]);
  if (doc["promisc"].is<bool>())        csi::setPromiscuous(doc["promisc"]);
  if (doc["radar"].is<const char*>()) {
    const char* v = doc["radar"];
    if (!strcmp(v, "restart"))          { radar::restart(); delay(1500); radarOk = radar::configure(false); }
    else if (!strcmp(v, "engineering")) radarOk = radar::setEngineering(true);
    else if (!strcmp(v, "basic"))       radar::setEngineering(false);
    else if (!strcmp(v, "factory"))     { radar::factoryReset(); radar::restart(); }
    else if (!strcmp(v, "bt_off"))      radar::setBluetooth(false);
    else if (!strcmp(v, "bt_on"))       radar::setBluetooth(true);
  }
  if (doc["radar_gates"].is<JsonObject>()) { JsonObject g = doc["radar_gates"]; radar::setMaxGates(g["moving"] | 8, g["still"] | 8, g["timeout"] | 5); }
  if (doc["radar_sens"].is<JsonObject>())  { JsonObject g = doc["radar_sens"]; radar::setSensitivity(g["gate"] | 255, g["moving"] | 40, g["still"] | 40); }
  if (doc["radar_res"].is<const char*>())  radar::setResolution(!strcmp(doc["radar_res"], "0.2"));
  if (doc["arm"].is<bool>())            fusion::setArmed(doc["arm"], millis());
  if (doc["sleep_mode"].is<const char*>()) { const char* v = doc["sleep_mode"]; fusion::setSleepMode(!strcmp(v, "on") ? fusion::SLEEP_ON : (!strcmp(v, "off") ? fusion::SLEEP_OFF : fusion::SLEEP_AUTO)); }
  if (doc["zone_name"].is<const char*>()) fusion::setZoneName(NODE_ID, doc["zone_name"]);
  if (doc["wifi"].is<JsonObject>())     { setupap::setPending(doc["wifi"]["ssid"] | "", doc["wifi"]["pass"] | ""); Serial.printf("[wifi] new credentials for '%s' received\n", doc["wifi"]["ssid"] | ""); }
  if (doc["reboot"].is<bool>() && doc["reboot"]) { delay(100); ESP.restart(); }
}

bool hubSend(uint8_t target, uint8_t cmd, uint32_t a0, uint32_t a1) {
  gp_cmd_t c = {}; c.magic[0] = 'G'; c.magic[1] = EN_CMD; c.cmd = cmd; c.target = target; c.arg0 = a0; c.arg1 = a1;
  if (target == 0 || target == NODE_ID) onEspNowCmd(c);                 // apply to myself too
  if (target == NODE_ID) return true;
  return net::sendCmd(c, nullptr);                                      // broadcast; receivers filter on target
}

// hub web -> node command (JSON from the dashboard / app)
bool onHubNodeCmd(uint8_t id, JsonDocument& cmd) {
  bool any = false;
  if (cmd["probe_hz"].is<int>())    { hubSend(id, CMD_PROBE_HZ, cmd["probe_hz"].as<int>(), 0); any = true; }
  if (cmd["led"].is<const char*>()) { const char* v = cmd["led"]; hubSend(id, CMD_LED, !strcmp(v, "on") ? 1 : (!strcmp(v, "auto") ? 2 : 0), 0); any = true; }
  // relayed only -- the node itself has no buzzer; the optional alert unit acts on it
  if (cmd["buzzer"].is<const char*>()) { const char* v = cmd["buzzer"]; hubSend(id, CMD_BUZZER, !strcmp(v, "alarm") ? 1 : (!strcmp(v, "beep") ? 2 : 0), 0); any = true; }
  if (cmd["reboot"].is<bool>() && cmd["reboot"]) { hubSend(id, CMD_REBOOT, 0, 0); any = true; }
  if (cmd["accept_all"].is<bool>()) { hubSend(id, CMD_ACCEPT_ALL, cmd["accept_all"] ? 1 : 0, 0); any = true; }
  if (cmd["record"].is<bool>())     { hubSend(id, CMD_RECORD, cmd["record"] ? 1 : 0, 0); any = true; }
  if (cmd["arm"].is<bool>())        { fusion::setArmed(cmd["arm"], millis()); any = true; }
  if (cmd["sleep_mode"].is<const char*>()) { const char* v = cmd["sleep_mode"]; uint8_t m = !strcmp(v, "on") ? 1 : (!strcmp(v, "off") ? 2 : 0); fusion::setSleepMode(m); hubSend(0, CMD_SLEEP_MODE, m, 0); any = true; }
  if (cmd["lab"].is<const char*>()) { IPAddress ip; char b[40]; strncpy(b, cmd["lab"], 39); b[39] = 0; char* c = strchr(b, ':'); uint16_t port = LAB_UDP_PORT_DEFAULT; if (c) { *c = 0; port = atoi(c + 1); }
                                      if (ip.fromString(b)) { hubSend(id, CMD_LAB_ADDR, (uint32_t)ip[0] | ((uint32_t)ip[1] << 8) | ((uint32_t)ip[2] << 16) | ((uint32_t)ip[3] << 24), port); any = true; } }
  return any;
}

// hub web -> start/stop streaming everywhere
void onHubRecord(bool on, const char* lab) {
  IPAddress ip; char b[40]; strncpy(b, lab ? lab : "", 39); b[39] = 0; char* c = strchr(b, ':'); uint16_t port = LAB_UDP_PORT_DEFAULT; if (c) { *c = 0; port = atoi(c + 1); }
  if (on && ip.fromString(b)) hubSend(0, CMD_LAB_ADDR, (uint32_t)ip[0] | ((uint32_t)ip[1] << 8) | ((uint32_t)ip[2] << 16) | ((uint32_t)ip[3] << 24), port);
  hubSend(0, CMD_RECORD, on ? 1 : 0, 0);
}
void onHubWifi(const char* ssid, const char* pass) { setupap::setPending(ssid, pass); Serial.printf("[wifi] new Wi-Fi '%s' from the web page\n", ssid); }
bool onHubLab(const char* addr) { if (!applyLab(addr)) return false; saveLab(labAddr, recording); hubweb::setRecording(recording, labAddr); return true; }

// ---------------------------------------------------------------------------
//  Node ids: the hub hands every sensor its number (MAC -> 2..8, first come first
//  served, kept in NVS so a sensor keeps its number across reboots of either side)
// ---------------------------------------------------------------------------
void idKey(uint8_t k, char* key) { snprintf(key, 4, "m%u", k); }
void loadIds() {
  memset(idUsed, 0, sizeof(idUsed));
  for (uint8_t k = 2; k <= MAX_NODE_ID; k++) { char key[4]; idKey(k, key); if (prefs.getBytesLength(key) == 6) { prefs.getBytes(key, idMac[k], 6); idUsed[k] = true; } }
}
uint8_t idFor(const uint8_t* mac) {
  for (uint8_t k = 2; k <= MAX_NODE_ID; k++) if (idUsed[k] && !memcmp(idMac[k], mac, 6)) return k;
  for (uint8_t k = 2; k <= MAX_NODE_ID; k++) if (!idUsed[k]) {
    memcpy(idMac[k], mac, 6); idUsed[k] = true; char key[4]; idKey(k, key); prefs.putBytes(key, mac, 6);
    Serial.printf("[id] new sensor %02X:%02X:%02X:%02X:%02X:%02X -> node %u\n", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5], k);
    return k;
  }
  return 0;                                          // table full (8 nodes)
}
void resetIds() { for (uint8_t k = 2; k <= MAX_NODE_ID; k++) if (idUsed[k]) { char key[4]; idKey(k, key); prefs.remove(key); idUsed[k] = false; } Serial.println("[id] table cleared"); }
void fillIds(JsonDocument& d) {
  JsonObject o = d["ids"].to<JsonObject>();
  for (uint8_t k = 2; k <= MAX_NODE_ID; k++) if (idUsed[k]) { char m[20]; snprintf(m, sizeof(m), "%02X:%02X:%02X:%02X:%02X:%02X", idMac[k][0], idMac[k][1], idMac[k][2], idMac[k][3], idMac[k][4], idMac[k][5]); o[String(k)] = m; }
}
// once a second: every live sensor either has its number or is told it (unicast)
void assignIdsTick() {
  uint32_t now = millis();
  for (int i = 0; i < net::maxPeers(); i++) {
    const net::Peer* p = net::peer(i);
    if (!p || !p->used || p->foreign || !p->sensor() || gp_age_ms(now, p->last_ms) >= 6000) continue;
    uint8_t want = idFor(p->mac); if (!want) continue;
    static uint8_t told[8]; static uint32_t toldMs[8];
    if (p->node_id != want) {
      gp_cmd_t c = {}; c.magic[0] = 'G'; c.magic[1] = EN_CMD; c.cmd = CMD_SET_ID; c.target = 0; c.arg0 = want;
      net::sendCmd(c, p->mac);
      if (told[i] != want || now - toldMs[i] > 30000) { told[i] = want; toldMs[i] = now;
        Serial.printf("[id] -> %02X:%02X:%02X:%02X:%02X:%02X: be node %u (announces %u)\n", p->mac[0], p->mac[1], p->mac[2], p->mac[3], p->mac[4], p->mac[5], want, p->node_id); }
    } else { if (told[i] == want) { told[i] = 0; Serial.printf("[id] node %u confirmed\n", want); } csi::allowMac(p->mac, want, false); }   // idempotent; also repairs an entry made while it was node 0
  }
}

// ---------------------------------------------------------------------------
//  Node table for /api/nodes (me + neighbours)
// ---------------------------------------------------------------------------
void fillRadar(JsonObject o, const gp_radar_t& r) {
  o["state"] = r.state; o["eng"] = r.engineering; o["mov_cm"] = r.moving_cm; o["mov_e"] = r.moving_energy;
  o["stat_cm"] = r.static_cm; o["stat_e"] = r.static_energy; o["det_cm"] = r.detect_cm; o["light"] = r.light; o["out"] = r.out_pin; o["n"] = r.frame_count;
  JsonArray gm = o["gates_m"].to<JsonArray>(); JsonArray gs = o["gates_s"].to<JsonArray>();
  for (int i = 0; i < 9; i++) { gm.add(r.moving_gate[i]); gs.add(r.static_gate[i]); }
}

void fillNodes(JsonDocument& d) {
  JsonObject nodes = d["nodes"].to<JsonObject>();
  uint32_t now = millis();
  // neighbours first; my own entry is written last so a stray board announcing MY node id
  // (e.g. an old firmware still set to 1) cannot hide the hub.  Such a clash is listed as "<id>!".
  for (int i = 0; i < net::maxPeers(); i++) {
    const net::Peer* p = net::peer(i);
    if (!p || !p->used) continue;
    bool clash = p->foreign;
    char m[20]; snprintf(m, sizeof(m), "%02X:%02X:%02X:%02X:%02X:%02X", p->mac[0], p->mac[1], p->mac[2], p->mac[3], p->mac[4], p->mac[5]);
    String key = p->node_id ? String(p->node_id) : String("new-") + (m + 12); if (clash) key += "!";
    JsonObject o = nodes[key].to<JsonObject>();
    o["node_id"] = p->node_id; o["name"] = p->node_id ? String("node-") + p->node_id : String("(번호 받는 중)"); o["online"] = gp_age_ms(now, p->last_ms) < 6000; o["age_s"] = gp_age_ms(now, p->last_ms) / 1000.0;
    o["role"] = p->role == ROLE_HUB ? "hub" : "sensor"; o["mac"] = m; o["fw"] = p->fw;
    if (clash) o["id_clash"] = true;
    char ip[20]; if (p->sensor()) strcpy(ip, "espnow"); else snprintf(ip, sizeof(ip), "%u.%u.%u.%u", p->ip[0], p->ip[1], p->ip[2], p->ip[3]); o["ip"] = ip; o["addr"] = ip;
    if (p->feat_valid && gp_age_ms(now, p->feat_ms) < 5000) {
      JsonObject r = o["radar"].to<JsonObject>();
      r["state"] = p->feat.radar_state; r["eng"] = p->feat.radar_eng; r["mov_cm"] = p->feat.radar_mov_cm; r["mov_e"] = p->feat.radar_mov_e;
      r["stat_cm"] = p->feat.radar_stat_cm; r["stat_e"] = p->feat.radar_stat_e; r["det_cm"] = p->feat.radar_det_cm; r["light"] = 0; r["out"] = 0; r["n"] = 0;
      JsonArray gm = r["gates_m"].to<JsonArray>(); JsonArray gs = r["gates_s"].to<JsonArray>();
      for (int k = 0; k < 9; k++) { gm.add(p->feat.radar_gm[k]); gs.add(p->feat.radar_gs[k]); }
      o["radar_age_s"] = gp_age_ms(now, p->feat_ms) / 1000.0;
    } else if (p->flags & 0x02) {
      JsonObject r = o["radar"].to<JsonObject>();
      r["state"] = p->radar_state; r["det_cm"] = p->radar_cm; r["mov_e"] = p->radar_mov_e; r["stat_e"] = p->radar_stat_e; r["mov_cm"] = 0; r["stat_cm"] = 0; r["eng"] = 0;
      r["gates_m"].to<JsonArray>(); r["gates_s"].to<JsonArray>();
    } else o["radar"] = nullptr;
    JsonObject st = o["stats"].to<JsonObject>();
    st["uptime_s"] = p->uptime_s; st["bat_mv"] = p->bat_mv; st["bat_ok"] = p->bat_mv != 0; st["wifi_rssi"] = 0; st["probe_hz"] = 0; st["phy_mode"] = 0; st["csi_rx_total"] = 0; st["csi_dropped"] = 0; st["free_heap_kb"] = 0; st["radar_frames"] = 0; st["udp_sent"] = 0;
    st["peers"] = p->peers;
    if (p->vital_valid && gp_age_ms(now, p->vital_ms) < 3 * VITAL_MS) { o["breath_bpm"] = p->vital.bpm_x2 / 2.0f; o["breath_conf"] = p->vital.conf / 100.0f; }
  }
  { JsonObject me = nodes[String(NODE_ID)].to<JsonObject>();
    me["node_id"] = NODE_ID; me["name"] = DEVICE_NAME; me["online"] = true; me["age_s"] = 0; me["role"] = "hub";
    me["ip"] = WiFi.localIP().toString(); me["addr"] = me["ip"];
    me["mac"] = WiFi.macAddress(); me["fw"] = 7;
    if (radarOk && radarNow.frame_count) fillRadar(me["radar"].to<JsonObject>(), radarNow); else me["radar"] = nullptr;
    if (radarOk) me["radar_age_s"] = (millis() - radar::lastFrameMs()) / 1000.0; else me["radar_age_s"] = nullptr;
    JsonObject st = me["stats"].to<JsonObject>();
    st["uptime_s"] = (millis() - bootMs) / 1000; st["csi_rx_total"] = csi::rxTotal(); st["csi_dropped"] = csi::dropped(); st["udp_sent"] = csi::udpSent();
    st["probe_tx"] = net::probeTx(); st["probe_hz"] = net::probeHz(); st["wifi_rssi"] = WiFi.RSSI(); st["phy_mode"] = net::phyMode();
    st["bat_mv"] = lastBat; st["bat_ok"] = lastBat != 0;
    st["free_heap_kb"] = ESP.getFreeHeap() / 1024; st["radar_frames"] = radar::frames(); st["raw_relayed"] = net::rawSent(); st["raw_dropped"] = net::rawDropped();
    me["breath_bpm"] = myVital.bpm_x2 / 2.0f; me["breath_conf"] = myVital.conf / 100.0f; }
}
#endif // GS_HUB

// sensors mirror the hub's state for the LED
void onHubState(const gp_state_t& s) { mirroredState = s.state; mirroredAlert = s.flags & 0x02; mirroredMs = millis(); }
void onHubStateX(const gp_statex_t& s) { mirroredX = s; mirroredXMs = millis(); }

void onPeerDiscovered(const uint8_t mac[6], uint8_t node_id) {
  if (node_id == 0) { Serial.printf("[peer] new board %02X:%02X:%02X:%02X:%02X:%02X waiting for a number\n", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]); return; }
  if (node_id == NODE_ID) { Serial.printf("[peer] foreign board claims node %u -- ignored\n", node_id); return; }
  csi::allowMac(mac, node_id, false);
  Serial.printf("[peer] node %u %02X:%02X:%02X:%02X:%02X:%02X\n", node_id, mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

// sensor: the hub's HELLO tells us the router BSSID (keep its frames' CSI too) and the time
uint8_t knownBssid[6] = {};
void onHubHello(const uint8_t* /*mac*/, uint8_t /*channel*/, const uint8_t bssid[6], uint32_t epoch) {
#if CSI_FROM_AP
  static const uint8_t zero[6] = {};
  if (memcmp(bssid, zero, 6) != 0 && memcmp(bssid, knownBssid, 6) != 0) {
    memcpy(knownBssid, bssid, 6); csi::allowMac(bssid, 0, true);
    Serial.printf("[net] router %02X:%02X:%02X:%02X:%02X:%02X (AP frames accepted for CSI)\n", bssid[0], bssid[1], bssid[2], bssid[3], bssid[4], bssid[5]);
  }
#endif
  if (epoch > 1700000000) {
    time_t now = time(nullptr);
    if (now < 1700000000 || (now > (time_t)epoch ? now - epoch : epoch - now) > 5) {
      struct timeval tv = { (time_t)epoch, 0 }; settimeofday(&tv, nullptr);
    }
  }
}

#if GS_HUB
// hub: a sensor without an IP hands us its lab datagrams; forward them to the server
void onRelayedRaw(const uint8_t* datagram, size_t len) {
  if (!wifiUp || !csi::hubSet() || !udp.beginPacket(csi::hubIp(), csi::hubPort())) return;
  udp.write(datagram, len); udp.endPacket();
}

// ---------------------------------------------------------------------------
//  Wi-Fi (hub): non-blocking.  The room keeps being sensed while the router is
//  away; the setup portal opens when nothing works, so a phone can fix it.
// ---------------------------------------------------------------------------
// While the router is away the hub must still be a stable anchor for the sensors: an
// unassociated STA that keeps scanning wanders across channels and the sensors lose it.
// So: auto-reconnect off, one short attempt every WIFI_RETRY_MS, and the radio pinned to
// HUB_FALLBACK_CH in between (the setup AP uses the same channel).
constexpr uint8_t HUB_FALLBACK_CH = 1;
void wifiPin() { WiFi.disconnect(false, false); delay(50); esp_wifi_set_channel(HUB_FALLBACK_CH, WIFI_SECOND_CHAN_NONE); }
void wifiAttempt(uint32_t now) {
  if (!wifiSsid[0]) return;
  WiFi.begin(wifiSsid, wifiPass); wifiAttempting = true; wifiAttemptMs = now; wifiLastTry = now;
}

void wifiStart() {
  char s[33], p[65];
  if (setupap::load(s, sizeof(s), p, sizeof(p))) { strcpy(wifiSsid, s); strcpy(wifiPass, p); Serial.printf("[wifi] using the Wi-Fi saved from the setup page: '%s'\n", wifiSsid); }
  WiFi.mode(WIFI_STA); WiFi.setSleep(false); WiFi.setHostname(DEVICE_NAME); WiFi.setAutoReconnect(false);
  wifiDownSince = millis();
  if (!wifiSsid[0]) { Serial.println("[wifi] no credentials -> phone setup (Bluetooth app + Wi-Fi GroundingSense-Setup)"); wifiPin(); setupap::start(); prov::start(); return; }
  wifiAttempt(millis());
  Serial.printf("[wifi] connecting to '%s'", wifiSsid);
  uint32_t t0 = millis();                              // short wait so the boot log shows the IP; never fatal
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) { delay(250); Serial.print('.'); setLed(!ledOn); }
  Serial.println();
  if (WiFi.status() != WL_CONNECTED) { wifiAttempting = false; wifiPin(); Serial.printf("[wifi] not yet -- sensing continues on ch %u, retrying every %u s\n", HUB_FALLBACK_CH, WIFI_RETRY_MS / 1000); }
}

void onWifiUp() {
  wifiUp = true;
  Serial.printf("[wifi] ip=%s ch=%d rssi=%d mac=%s\n", WiFi.localIP().toString().c_str(), WiFi.channel(), WiFi.RSSI(), WiFi.macAddress().c_str());
  configTzTime("KST-9", "pool.ntp.org", "time.google.com");
  setupap::stop();
  if (prov::running()) { provStopAt = millis() + PROV_LINGER_MS; Serial.printf("[prov] staying up %u ms so the setup page can read ip=%s\n", PROV_LINGER_MS, WiFi.localIP().toString().c_str()); }
  hubweb::stop(); hubweb::start(NODE_ID, FW_VERSION);  // fresh mDNS on the (possibly new) IP
  hubweb::setWifiInfo(true, wifiSsid);
  beaconUdp.stop(); beaconUdp.begin(LAB_BEACON_PORT);
  net::setHubInfo(WiFi.BSSID(), fusion::epochNow());
#if CSI_FROM_AP
  csi::allowMac(WiFi.BSSID(), 0, true);
#endif
  if (mqttEnabled) { lastMqttTry = 0; }
  ArduinoOTA.begin();
}

void wifiTick(uint32_t now) {
  bool up = WiFi.status() == WL_CONNECTED;
  static bool probesPaused = false;                                       // quiet radio while the phone app may be scanning through us
  if (prov::running() && !up) { if (!probesPaused) { probesPaused = true; net::setProbeHz(0); Serial.println("[prov] sounding paused so the Wi-Fi scan is clean"); } }
  else if (probesPaused) { probesPaused = false; net::setProbeHz(PROBE_HZ_DEFAULT); Serial.println("[probe] sounding resumed"); }
  if (up && !wifiUp) { wifiAttempting = false; onWifiUp(); }
  if (provStopAt && (int32_t)(now - provStopAt) >= 0) { provStopAt = 0; prov::stop(); Serial.println("[prov] bluetooth setup closed (page had time to read the ip)"); }
  if (!up && wifiUp) { wifiUp = false; wifiDownSince = now; wifiLastTry = now; wifiAttempting = false; hubweb::setWifiInfo(false, wifiSsid); wifiPin(); Serial.println("[wifi] lost -- sensing continues, reconnecting in the background"); }
  char s[33], p[65];
  if (up && setupap::takePending(s, sizeof(s), p, sizeof(p))) {           // asked from the dashboard while still connected
    strcpy(wifiSsid, s); strcpy(wifiPass, p); Serial.printf("[wifi] switching to '%s'\n", wifiSsid);
    WiFi.disconnect(); wifiUp = false; wifiDownSince = now; hubweb::setWifiInfo(false, wifiSsid); wifiAttempt(now); return;
  }
  if (up) return;
  if (prov::takeCredentials(s, sizeof(s), p, sizeof(p))) { setupap::save(s, p); strcpy(wifiSsid, s); strcpy(wifiPass, p); Serial.printf("[wifi] '%s' saved from the phone app\n", wifiSsid); if (!prov::running()) wifiAttempt(now); return; }
  if (setupap::takePending(s, sizeof(s), p, sizeof(p))) {
    strcpy(wifiSsid, s); strcpy(wifiPass, p); wifiAttempt(now);
    Serial.printf("[wifi] trying '%s' from the setup page\n", wifiSsid); return;
  }
  if (wifiAttempting) {
    if (now - wifiAttemptMs > 12000) { wifiAttempting = false; if (!prov::running()) wifiPin(); Serial.printf("[wifi] '%s' not reachable (%d); next try in %u s\n", wifiSsid, (int)WiFi.status(), WIFI_RETRY_MS / 1000); }
  } else if (wifiSsid[0] && now - wifiLastTry >= WIFI_RETRY_MS) wifiAttempt(now);

  if (!setupap::running() && now - wifiDownSince >= 60000) { setupap::setStatus(wifiSsid[0] ? "저장된 Wi-Fi에 연결되지 않아요. 목록에서 다시 골라 주세요." : ""); setupap::start(); }
  static uint32_t lastProvTry = 0;
  if (!prov::running() && !wifiAttempting && now - wifiDownSince >= 60000 && now - lastProvTry >= 20000) {
    lastProvTry = now; WiFi.disconnect(false, false); delay(100);          // the manager needs an idle STA
    prov::start(); wifiLastTry = now;                                        // give the app a quiet 30 s before our next retry
  }
}

// the server (laptop now, cloud gateway later) announces itself: "GSLAB" + port, every 2 s
void beaconTick(uint32_t now) {
  if (!wifiUp) return;
  int n = beaconUdp.parsePacket();
  if (n <= 0) return;
  uint8_t b[32]; int r = beaconUdp.read(b, sizeof(b));
  if (r < 7 || memcmp(b, "GSLAB", 5) != 0) return;
  uint16_t port = b[5] | (b[6] << 8); IPAddress ip = beaconUdp.remoteIP();
  char a[32]; snprintf(a, sizeof(a), "%s:%u", ip.toString().c_str(), port);
  lastBeaconMs = now;
  if (strcmp(a, labAddr) != 0) {
    applyLab(a); saveLab(labAddr, recording); hubweb::setRecording(recording, labAddr);
    Serial.printf("[lab] server found by beacon %s -> 1 Hz summary (raw stream only while the server records)\n", a);
  }
}

// 1 Hz: the whole installation in 142 bytes (type 5)
void sendSnapshot(uint32_t now) {
  if (!wifiUp || !csi::hubSet()) return;
  const fusion::State& s = fusion::state();
  gp_snapshot_t sn = {};
  sn.state = s.state; sn.activity = s.activity; sn.activity_conf = (uint8_t)(s.activity_conf * 100); sn.presence_pct = (uint8_t)(s.presence * 100);
  sn.bpm_x2 = (uint8_t)fminf(255.0f, s.breath_bpm * 2.0f); sn.breath_conf = (uint8_t)(s.breath_conf * 100); sn.zone_node = s.zone_node; sn.people = s.people;
  sn.sleep_state = s.sleep_state; sn.nodes_online = s.nodes_online;
  sn.flags = (s.alert ? 1 : 0) | (s.armed ? 2 : 0) | (s.intrusion ? 4 : 0) | (recording ? 8 : 0) | (s.cal_source ? 16 : 0) | (wifiUp ? 32 : 0);
  sn.motion_e4 = (uint16_t)fminf(65535.0f, s.motion * 10000.0f); sn.jerk_e4 = (uint16_t)fminf(65535.0f, s.jerk * 10000.0f);
  sn.cadence_e2 = (uint16_t)fminf(65535.0f, s.cadence_hz * 100.0f); sn.still_s = (uint16_t)(s.still_s > 65535 ? 65535 : s.still_s); sn.radar_det_cm = s.radar_cm;
  sn.epoch = fusion::epochNow(); sn.uptime_s = (now - bootMs) / 1000;
  { gp_snapnode_t& me = sn.nodes[sn.n_nodes++];
    me.node_id = NODE_ID; me.online = 1; me.radar_state = radarOk ? radarNow.state : 0; me.radar_mov_e = radarNow.moving_energy; me.radar_stat_e = radarNow.static_energy;
    me.bpm_x2 = myVital.bpm_x2; me.age_s = 0; me.flags = 1 | (radarOk ? 4 : 0) | (recording ? 8 : 0);
    me.radar_det_cm = radarNow.detect_cm; me.motion_e4 = (uint16_t)fminf(65535.0f, links::maxMotion() * 10000.0f); me.bat_mv = lastBat; }
  for (int i = 0; i < net::maxPeers() && sn.n_nodes < GP_SNAP_MAX_NODES; i++) {
    const net::Peer* p = net::peer(i);
    if (!p || !p->used || p->foreign || !p->node_id) continue;
    uint32_t age = gp_age_ms(now, p->last_ms);
    gp_snapnode_t& n = sn.nodes[sn.n_nodes++];
    n.node_id = p->node_id; n.online = age < 6000; n.age_s = (uint8_t)(age / 1000 > 255 ? 255 : age / 1000);
    n.flags = (p->sensor() ? 2 : 0) | ((p->flags & 0x02) ? 4 : 0) | ((p->flags & 0x01) ? 8 : 0); n.bat_mv = p->bat_mv;
    if (p->feat_valid && gp_age_ms(now, p->feat_ms) < 5000) {
      n.radar_state = p->feat.radar_state; n.radar_mov_e = p->feat.radar_mov_e; n.radar_stat_e = p->feat.radar_stat_e; n.radar_det_cm = p->feat.radar_det_cm;
      uint16_t mx = 0; for (int k = 0; k < p->feat.n_links && k < GP_MAX_FEAT_LINKS; k++) if (p->feat.links[k].motion_e4 > mx) mx = p->feat.links[k].motion_e4; n.motion_e4 = mx;
    } else { n.radar_state = p->radar_state; n.radar_mov_e = p->radar_mov_e; n.radar_stat_e = p->radar_stat_e; n.radar_det_cm = p->radar_cm; }
    if (p->vital_valid && gp_age_ms(now, p->vital_ms) < 3 * VITAL_MS) n.bpm_x2 = p->vital.bpm_x2;
  }
  csi::sendSnapshot(udp, sn);
}

// the baseline the fusion just learned -> NVS, so a reboot starts calibrated
void onCalibrated(float on, float off, float base, bool automatic) {
  prefs.putFloat("cal_on", on); prefs.putFloat("cal_off", off); prefs.putFloat("cal_base", base); prefs.putUChar("cal_src", automatic ? 2 : 1);
}

// ---------------------------------------------------------------------------
//  MQTT (optional, hub)
// ---------------------------------------------------------------------------
void publishLedState() { if (mqtt.connected()) mqtt.publish(tLedState, ledOn ? "on" : "off", true); }

void mqttCallback(char* topic, byte* payload, unsigned int length) {
  if (!strcmp(topic, tLedSet)) {
    String msg; for (unsigned i = 0; i < length; i++) msg += (char)payload[i];
    ledAuto = false; if (msg == "on") setLed(true); else if (msg == "off") setLed(false); else if (msg == "toggle") setLed(!ledOn);
    publishLedState(); return;
  }
  if (!strcmp(topic, T_LAB_ADDR)) { char buf[40]; unsigned n = length < sizeof(buf) - 1 ? length : sizeof(buf) - 1; memcpy(buf, payload, n); buf[n] = 0; applyLab(buf); return; }
  if (!strcmp(topic, tCmd) || !strcmp(topic, T_LAB_CMD)) {
    JsonDocument doc;
    if (deserializeJson(doc, payload, length) == DeserializationError::Ok) handleCommandJson(doc);
  }
}

bool connectMQTT() {
  if (!mqttEnabled || !wifiUp || mqtt.connected()) return mqtt.connected();
  if (millis() - lastMqttTry < 5000) return false;
  lastMqttTry = millis();
  WiFiClient probe;                                   // short reachability probe so a missing broker never stalls the loop
  if (!probe.connect(MQTT_HOST, MQTT_PORT, 700)) { lastMqttTry = millis() + 25000; return false; }
  probe.stop();
  if (mqtt.connect(DEVICE_NAME, tStatus, 0, true, "offline")) {
    Serial.println("[mqtt] connected");
    mqtt.publish(tStatus, "online", true);
    mqtt.subscribe(tLedSet); mqtt.subscribe(tCmd); mqtt.subscribe(T_LAB_CMD); mqtt.subscribe(T_LAB_ADDR);
    publishLedState();
    return true;
  }
  return false;
}

void publishRadarMqtt(const gp_radar_t& r) {
  if (!mqtt.connected()) return;
  JsonDocument doc; fillRadar(doc.to<JsonObject>(), r); doc["t"] = millis();
  char buf[512]; size_t n = serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(tRadar, (const uint8_t*)buf, n, false);
}

void publishTelemetryMqtt(const gp_stats_t& s) {
  if (!mqtt.connected()) return;
  JsonDocument doc;
  doc["fw"] = FW_VERSION; doc["node_id"] = NODE_ID; doc["role"] = "hub"; doc["hub_node"] = NODE_ID;
  doc["ip"] = WiFi.localIP().toString(); doc["rssi"] = s.wifi_rssi; doc["ch"] = WiFi.channel(); doc["heap_kb"] = s.free_heap_kb; doc["uptime_s"] = s.uptime_s;
  doc["csi_rx"] = s.csi_rx_total; doc["csi_drop"] = s.csi_dropped; doc["csi_len"] = csi::lastLen(); doc["csi_fmt"] = csi::lastFormat();
  doc["links"] = links::count(); doc["motion"] = links::maxMotion(); doc["probe_tx"] = s.probe_tx; doc["probe_rx"] = net::probeRx(); doc["probe_hz"] = s.probe_hz;
  doc["phy"] = net::phyModeName(); doc["peers"] = net::peerCount(); doc["lab"] = labAddr; doc["recording"] = recording;
  doc["radar_ok"] = radarOk; doc["radar_fw"] = radar::firmwareVersion(); doc["radar_frames"] = s.radar_frames; doc["bat_mv"] = s.bat_mv;
  doc["breath_bpm"] = myVital.bpm_x2 / 2.0f; doc["breath_conf"] = myVital.conf; doc["cadence_hz"] = myVital.cadence_e2 / 100.0f; doc["still_s"] = myVital.still_s;
  char buf[640]; size_t n = serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(tTelemetry, (const uint8_t*)buf, n, false);
}

// Home Assistant auto-discovery: one device "GroundingSense" with the room
// sensors, all reading from the retained grounding/hub/state JSON.
void publishHaEntity(const char* component, const char* id, const char* name, const char* tmpl, const char* unit, const char* dev_class, const char* icon) {
  JsonDocument d; char topic[96], uid[48];
  snprintf(topic, sizeof(topic), "homeassistant/%s/gsense/%s/config", component, id); snprintf(uid, sizeof(uid), "gsense_%s", id);
  d["name"] = name; d["unique_id"] = uid; d["state_topic"] = T_HUB_STATE; d["value_template"] = tmpl; d["availability_topic"] = tStatus;
  if (unit) d["unit_of_measurement"] = unit; if (dev_class) d["device_class"] = dev_class; if (icon) d["icon"] = icon;
  if (!strcmp(component, "binary_sensor")) { d["payload_on"] = "ON"; d["payload_off"] = "OFF"; }
  JsonObject dev = d["device"].to<JsonObject>(); dev["identifiers"].to<JsonArray>().add("groundingsense"); dev["name"] = "GroundingSense"; dev["manufacturer"] = "Team Grounding (PKNU)"; dev["model"] = "CSI-NODE + LD2410C"; dev["sw_version"] = FW_VERSION;
  char buf[640]; size_t n = serializeJson(d, buf, sizeof(buf)); mqtt.publish(topic, (const uint8_t*)buf, n, true);
}
void publishHaDiscovery() {
  if (!mqtt.connected()) return;
  publishHaEntity("binary_sensor", "occupancy", "재실", "{{ 'ON' if value_json.state != 'absent' else 'OFF' }}", nullptr, "occupancy", nullptr);
  publishHaEntity("binary_sensor", "motion", "움직임", "{{ 'ON' if value_json.state == 'moving' else 'OFF' }}", nullptr, "motion", nullptr);
  publishHaEntity("binary_sensor", "fall", "낙상 의심", "{{ 'ON' if value_json.state == 'fall_suspect' else 'OFF' }}", nullptr, "safety", "mdi:human-handsdown");
  publishHaEntity("binary_sensor", "intrusion", "침입 의심", "{{ 'ON' if value_json.intrusion else 'OFF' }}", nullptr, "safety", "mdi:shield-alert");
  publishHaEntity("sensor", "state", "방 상태", "{{ value_json.state }}", nullptr, nullptr, "mdi:home-analytics");
  publishHaEntity("sensor", "activity", "활동", "{{ value_json.activity }}", nullptr, nullptr, "mdi:walk");
  publishHaEntity("sensor", "motion_index", "모션 지수", "{{ value_json.motion_index }}", nullptr, nullptr, "mdi:wifi");
  publishHaEntity("sensor", "breath_bpm", "호흡수", "{{ value_json.breath_bpm }}", "rpm", nullptr, "mdi:lungs");
  publishHaEntity("sensor", "zone", "가장 가까운 노드", "{{ value_json.zone }}", nullptr, nullptr, "mdi:map-marker-radius");
  publishHaEntity("sensor", "people", "인원 추정", "{{ value_json.people }}", nullptr, nullptr, "mdi:account-group");
  publishHaEntity("sensor", "sleep", "수면 상태", "{{ value_json.sleep }}", nullptr, nullptr, "mdi:sleep");
  publishHaEntity("sensor", "radar_distance", "레이더 거리", "{{ value_json.radar_distance_cm }}", "cm", "distance", nullptr);
  haDiscoverySent = true;
  Serial.println("[mqtt] Home Assistant discovery published");
}
void publishHubStateMqtt() {
  if (!mqtt.connected()) return;
  if (!haDiscoverySent) publishHaDiscovery();
  const fusion::State& s = fusion::state();
  JsonDocument doc; doc["state"] = fusion::stateName(s.state); doc["activity"] = edge::className(s.activity); doc["activity_conf"] = s.activity_conf; doc["motion_index"] = s.motion;
  doc["presence_score"] = s.presence; doc["radar_state"] = s.radar_state; doc["radar_distance_cm"] = s.radar_cm; doc["n_links"] = s.n_links; doc["n_radars"] = s.n_radars;
  doc["nodes_online"] = s.nodes_online; doc["hub_node"] = NODE_ID; doc["hub_ip"] = WiFi.localIP().toString(); doc["t"] = fusion::epochNow(); doc["alert"] = s.alert;
  doc["breath_bpm"] = s.breath_bpm; doc["breath_conf"] = s.breath_conf; doc["cadence_hz"] = s.cadence_hz; doc["zone"] = s.zone_node ? fusion::zoneName(s.zone_node) : "";
  doc["zone_node"] = s.zone_node; doc["people"] = s.people; doc["sleep"] = fusion::sleepName(s.sleep_state); doc["sleep_min"] = s.sleep_min; doc["armed"] = s.armed; doc["intrusion"] = s.intrusion; doc["still_s"] = s.still_s;
  char buf[640]; size_t n = serializeJson(doc, buf, sizeof(buf));
  mqtt.publish(T_HUB_STATE, (const uint8_t*)buf, n, true);
  const fusion::Event* e = fusion::event(0);
  if (e && e->id != lastEventId) {
    lastEventId = e->id;
    char txt[96]; fusion::eventText(*e, txt, sizeof(txt));
    JsonDocument ev; ev["id"] = String(e->id); ev["kind"] = fusion::eventKind(e->kind); ev["severity"] = fusion::eventSeverity(e->severity); ev["message"] = txt; ev["t"] = e->epoch; if (e->value) ev["value"] = e->value;
    n = serializeJson(ev, buf, sizeof(buf)); mqtt.publish(T_HUB_EVENT, (const uint8_t*)buf, n, false);
  }
}

// push notifications for new warning/critical events (hub only)
void notifyNewEvents() {
  if (!wifiUp) return;
  if (!notify::enabled() && !cloud::enabled()) return;
  // events are newest-first; walk back to the last one we sent
  int n = fusion::eventCount(); int pending[8]; int np = 0;
  for (int i = 0; i < n && np < 8; i++) { const fusion::Event* e = fusion::event(i); if (!e || e->id == lastNotifiedId) break; pending[np++] = i; }
  for (int k = np - 1; k >= 0; k--) {
    const fusion::Event* e = fusion::event(pending[k]); lastNotifiedId = e->id;
    bool push = e->severity >= 1 || e->kind == fusion::EV_FALL_BREATHING || e->kind == fusion::EV_SLEEP_START || e->kind == fusion::EV_WAKE || e->kind == fusion::EV_BED_EXIT;
    if (!push) continue;
    char txt[96]; fusion::eventText(*e, txt, sizeof(txt));
    char title[48]; snprintf(title, sizeof(title), "GroundingSense %s", e->severity == 2 ? "긴급" : (e->severity == 1 ? "주의" : "알림"));
    if (notify::enabled()) notify::send(e->severity, e->kind, title, txt);
    cloud::event(fusion::eventKind(e->kind), fusion::eventSeverity(e->severity), txt,
                 fusion::stateName(fusion::state().state), fusion::state().nodes_online, FW_VERSION);
  }
}

void hubSecondTick(uint32_t now) {
  net::setHubInfo(WiFi.BSSID(), fusion::epochNow());
  assignIdsTick();
  // re-announce the server address every 10 s while streaming: a sensor that reboots
  // (or joins later) picks it up without anyone pressing a button
  static uint32_t lastLabAd = 0;
  if (recording && now - lastLabAd >= 10000) {
    lastLabAd = now;
    IPAddress ip = csi::hubIp();
    hubSend(0, CMD_LAB_ADDR, (uint32_t)ip[0] | ((uint32_t)ip[1] << 8) | ((uint32_t)ip[2] << 16) | ((uint32_t)ip[3] << 24), csi::hubPort());
    hubSend(0, CMD_RECORD, 1, 0);
  }
  const fusion::State& s = fusion::state();
  gp_state_t st = {}; st.magic[0] = 'G'; st.magic[1] = EN_STATE; st.hub_node = NODE_ID; st.state = s.state;
  st.motion_e4 = (uint16_t)fminf(65535.0f, s.motion * 10000.0f); st.presence_pct = (uint8_t)(s.presence * 100); st.n_links = s.n_links; st.n_radars = s.n_radars; st.nodes_online = s.nodes_online;
  IPAddress ip = WiFi.localIP(); for (int i = 0; i < 4; i++) st.ip[i] = ip[i];
  st.epoch = fusion::epochNow(); st.flags = (recording ? 0x01 : 0) | (s.alert ? 0x02 : 0);
  net::broadcastState(st);
  gp_statex_t sx = {}; sx.magic[0] = 'G'; sx.magic[1] = EN_STATEX; sx.hub_node = NODE_ID; sx.activity = s.activity; sx.activity_conf = (uint8_t)(s.activity_conf * 100);
  sx.bpm_x2 = (uint8_t)fminf(255.0f, s.breath_bpm * 2.0f); sx.breath_conf = (uint8_t)(s.breath_conf * 100); sx.breath_node = s.breath_node; sx.zone_node = s.zone_node; sx.people = s.people;
  sx.sleep_state = s.sleep_state; sx.flags = (s.armed ? 1 : 0) | (s.intrusion ? 2 : 0) | (s.night ? 4 : 0) | (fusion::sleepMode() == fusion::SLEEP_ON ? 8 : 0);
  sx.cadence_e2 = (uint16_t)fminf(65535.0f, s.cadence_hz * 100.0f); sx.still_s = (uint16_t)(s.still_s > 65535 ? 65535 : s.still_s); sx.sleep_min = s.sleep_min; sx.inactivity_min = s.inactivity_min;
  net::broadcastStateX(sx);
  publishHubStateMqtt();
  cloud::tick(fusion::stateName(s.state), s.nodes_online, FW_VERSION);
  notifyNewEvents();
  mirroredState = s.state; mirroredAlert = s.alert; mirroredMs = now;
  if (fusion::armed() != armedSaved) { armedSaved = fusion::armed(); prefs.putBool("armed", armedSaved); }
  if (prefs.getUChar("sleepmode", 0) != fusion::sleepMode()) prefs.putUChar("sleepmode", fusion::sleepMode());
  sendSnapshot(now);
}
#endif // GS_HUB

// ---------------------------------------------------------------------------
//  Feature hop: my links + my radar -> hub (or straight into fusion if I am the hub)
// ---------------------------------------------------------------------------
void buildFeat() {
  gp_feat_t f = {}; f.magic[0] = 'G'; f.magic[1] = EN_FEAT; f.node_id = NODE_ID; f.node_ms = millis();
  f.radar_state = radarNow.state; f.radar_mov_e = radarNow.moving_energy; f.radar_stat_e = radarNow.static_energy; f.radar_eng = radarOk ? radarNow.engineering : 0;
  f.radar_mov_cm = radarNow.moving_cm; f.radar_stat_cm = radarNow.static_cm; f.radar_det_cm = radarNow.detect_cm;
  memcpy(f.radar_gm, radarNow.moving_gate, 9); memcpy(f.radar_gs, radarNow.static_gate, 9);
  uint32_t now = millis();
  for (int i = 0; i < links::maxLinks() && f.n_links < GP_MAX_FEAT_LINKS; i++) {
    const links::Feat* L = links::get(i);
    if (!L || !L->used || now - L->last_ms > 3000 || L->rate_hz < 2) continue;
    gp_linkfeat_t& lf = f.links[f.n_links++];
    lf.src_node = L->is_ap ? 0 : L->src_node; lf.motion_e4 = (uint16_t)fminf(65535.0f, L->motion * 10000.0f); lf.jerk_e4 = (uint16_t)fminf(65535.0f, L->jerk * 10000.0f);
    lf.rate_hz = (uint8_t)fminf(255.0f, L->rate_hz); lf.rssi = L->rssi; lf.bins_div4 = L->bins / 4; lf.fmt = L->fmt;
  }
  net::setFeatPayload(f);
}

void publishTelemetry() {
  gp_stats_t s = {};
  s.uptime_s = (millis() - bootMs) / 1000; s.csi_rx_total = csi::rxTotal(); s.csi_dropped = csi::dropped(); s.udp_sent = csi::udpSent();
  s.probe_tx = net::probeTx(); s.probe_hz = net::probeHz(); s.wifi_rssi = WiFi.RSSI(); s.phy_mode = net::phyMode();
  s.bat_mv = batteryMv(); s.free_heap_kb = ESP.getFreeHeap() / 1024; s.radar_frames = radar::frames();
  lastBat = s.bat_mv;
  if (recording && canUdpNow()) csi::sendStats(udp, s);
  net::setBattery(s.bat_mv);
#if GS_HUB
  publishTelemetryMqtt(s);
#endif
}

#if GS_HUB
bool canUdpNow() { return wifiUp; }
#else
bool canUdpNow() { return NODE_ID != 0; }
#endif

// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  bootMs = millis();
  pinMode(PIN_LED, OUTPUT); setLed(false);
  delay(300);
  prefs.begin("csinode", false);
#if GS_SENSOR
  gNodeId = prefs.getUChar("nid", 0);
  if (gNodeId) snprintf(gName, sizeof(gName), "node-%u", gNodeId);
#endif
  Serial.printf("\n[csi-node] fw %s  role %s  node_id %u%s\n", FW_VERSION, GS_HUB ? "HUB" : "SENSOR", NODE_ID, NODE_ID ? "" : " (waiting for the hub to assign one)");

  selectExternalAntenna();
  radar::begin(Serial1, PIN_RADAR_RX, PIN_RADAR_TX, PIN_RADAR_OUT);

#if GS_HUB
  snprintf(tStatus,    sizeof(tStatus),    MQTT_BASE "/%s/status",    DEVICE_NAME);
  snprintf(tLedSet,    sizeof(tLedSet),    MQTT_BASE "/%s/led/set",   DEVICE_NAME);
  snprintf(tLedState,  sizeof(tLedState),  MQTT_BASE "/%s/led/state", DEVICE_NAME);
  snprintf(tRadar,     sizeof(tRadar),     MQTT_BASE "/%s/radar",     DEVICE_NAME);
  snprintf(tTelemetry, sizeof(tTelemetry), MQTT_BASE "/%s/telemetry", DEVICE_NAME);
  snprintf(tCmd,       sizeof(tCmd),       MQTT_BASE "/%s/cmd",       DEVICE_NAME);
  loadIds();
  wifiStart();
#else
  // no router: bring the radio up unassociated; net:: hunts the hub's channel
  WiFi.mode(WIFI_STA); WiFi.setSleep(false); WiFi.setHostname(DEVICE_NAME);
  esp_wifi_start();
  Serial.printf("[wifi] sensor (no router) mac=%s -- hunting the hub's channel\n", WiFi.macAddress().c_str());
  csi::setRelay(net::sendRaw);
#endif

  csi::begin(NODE_ID);
  links::begin();
#if GS_HUB
  fusion::begin();
  fusion::onCalibrated(onCalibrated);
  if (prefs.isKey("cal_on")) { fusion::setThresholds(prefs.getFloat("cal_on", 0.06f), prefs.getFloat("cal_off", 0.035f), prefs.getFloat("cal_base", -1), prefs.getUChar("cal_src", 0)); Serial.printf("[fusion] restored baseline (on %.3f / off %.3f)\n", fusion::th().motion_on, fusion::th().motion_off); }
  applyLab(LAB_IP);
#endif
  udp.begin(LAB_UDP_PORT_DEFAULT);

  net::onPeer(onPeerDiscovered);
  net::onHubHello(onHubHello);
  net::onCmd(onEspNowCmd);
  net::onState(onHubState);
  net::onStateX(onHubStateX);
#if GS_HUB
  net::onRaw(onRelayedRaw);
  notify::begin(NTFY_TOPIC, TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, WEBHOOK_URL);
  cloud::begin(GS_CLOUD_URL, GS_CLOUD_KEY);   // 공유기를 통해 케어 사이트로 상태를 올린다
#ifdef ZONE_NAME
  fusion::setZoneName(NODE_ID, ZONE_NAME);
#endif
#endif
  net::begin(NODE_ID, GS_HUB ? ROLE_HUB : ROLE_SENSOR, PROBE_HZ_DEFAULT, PROBE_TRY_HE20);
  Serial.printf("[probe] %u Hz, phy %s%s\n", net::probeHz(), net::phyModeName(), NODE_ID ? "" : " (starts once a node id is assigned)");

#if GS_HUB
  hubweb::setRecordCb(onHubRecord);
  hubweb::setNodeCmdCb(onHubNodeCmd);
  hubweb::setFillNodesCb(fillNodes);
  hubweb::setIdsCb(fillIds, resetIds);
  hubweb::setLabCb(onHubLab);
  hubweb::setWifiCb(onHubWifi);
  armedSaved = prefs.getBool("armed", false); if (armedSaved) fusion::setArmed(true, millis());
  fusion::setSleepMode(prefs.getUChar("sleepmode", 0));
  { char key[8]; for (int i = 1; i <= MAX_NODE_ID; i++) { snprintf(key, sizeof(key), "zone%d", i); String nm = prefs.getString(key, ""); if (nm.length()) fusion::setZoneName(i, nm.c_str()); } }
#endif
  { String lab = prefs.getString("lab", "");
    if (lab.length() && applyLab(lab.c_str()) && prefs.getBool("stream", false)) {
      setRecording(true);
      Serial.printf("[rec] restored: streaming to %s\n", labAddr);
    } }
  bool btDone = prefs.getBool("btoff", false);
  radarOk = radar::configure(!btDone);
  if (radarOk && !btDone) { radar::restart(); delay(1800); radarOk = radar::configure(false); prefs.putBool("btoff", true); }
  Serial.printf("[radar] %s fw=%s\n", radarOk ? "ok (engineering mode)" : "NOT responding", radar::firmwareVersion());

#if GS_HUB
  if (mqttEnabled) { mqtt.setServer(MQTT_HOST, MQTT_PORT); mqtt.setBufferSize(MQTT_BUF_SIZE); mqtt.setCallback(mqttCallback); }
  ArduinoOTA.setHostname(DEVICE_NAME);
  ArduinoOTA.setPassword(OTA_PASSWORD);
  wifiTick(millis());                                  // already connected during wifiStart()? then bring the web up now
#endif
}

// USB serial: one JSON object per line.  The laptop setup app uses this to hand the hub
// its Wi-Fi ({"wifi":{"ssid":"..","pass":".."}}) and to ask {"status":true}; no phone needed.
void serialTick() {
  static char line[200]; static size_t n = 0;
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (n) { line[n] = 0; n = 0;
        if (line[0] == '{') {
          JsonDocument doc;
          if (deserializeJson(doc, line) == DeserializationError::Ok) {
            if (doc["status"].is<bool>()) {
              Serial.printf("[status] role=%s id=%u radar=%d wifi=%d ip=%s peers=%d lab=%s streaming=%d fw=%s heap=%u/%u\n", GS_HUB ? "hub" : "sensor", NODE_ID, radarOk,
                            WiFi.status() == WL_CONNECTED, WiFi.localIP().toString().c_str(), net::peerCount(), labAddr, recording, FW_VERSION, (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMinFreeHeap());
            }
#if GS_HUB
            if (doc["scan"].is<bool>()) {                         // what 2.4 GHz networks can this hub see?  (setup diagnostics)
              int n = WiFi.scanNetworks(false, false, false, 300);
              Serial.printf("[scan] %d networks\n", n);
              for (int i = 0; i < n; i++) Serial.printf("[scan] %2d  %-32s ch%2d %4d dBm %s\n", i + 1, WiFi.SSID(i).c_str(), WiFi.channel(i), WiFi.RSSI(i), WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "open" : "");
              WiFi.scanDelete();
            }
            handleCommandJson(doc);
#else
            if (doc["reboot"].is<bool>() && doc["reboot"]) { delay(100); ESP.restart(); }
#endif
          }
        }
      }
    } else if (n < sizeof(line) - 1) line[n++] = c;
  }
}

void loop() {
  uint32_t now = millis();
  serialTick();
#if GS_HUB
  wifiTick(now);
  setupap::handle();
  if (wifiUp) { if (mqttEnabled) { if (!mqtt.connected()) connectMQTT(); mqtt.loop(); } ArduinoOTA.handle(); beaconTick(now); }
  hubweb::handle();
#else
  applyPendingId();
#endif

  radar::loop();
#if GS_HUB
  csi::pump(udp, recording && wifiUp);
#else
  csi::pump(udp, recording && NODE_ID != 0);
#endif
  net::loop(now);

  gp_radar_t r;
  if (radar::latest(r)) { radarNow = r; net::setRadar(r.state, r.detect_cm, r.moving_energy, r.static_energy); }

  if (now - lastTick >= 250) { lastTick = now; links::tick(now); }

#if GS_HUB
  net::setFlags((recording ? 0x01 : 0) | (radarOk ? 0x02 : 0) | (hubweb::running() ? 0x04 : 0));
#else
  net::setFlags((recording ? 0x01 : 0) | (radarOk ? 0x02 : 0));
#endif

  if (now - lastHop >= FEAT_MS) {
    lastHop = now;
    buildFeat();
#if GS_HUB
    fusion::step(now, NODE_ID, &radarNow, radarOk && radarNow.frame_count > 0);
#endif
    links::resetHop();
  }
  if (now - lastVital >= VITAL_MS) {
    lastVital = now;
    links::fillVital(myVital, NODE_ID, now);
    net::setVitalPayload(myVital);
#if GS_HUB
    fusion::setMyVital(myVital, now);
#endif
    if (recording && canUdpNow()) csi::sendVital(udp, myVital);
  }
  if (now - lastSec >= 1000) {
    lastSec = now;
    for (int i = 0; i < net::maxPeers(); i++) { const net::Peer* p = net::peer(i); if (p && p->used && p->foreign) csi::denyMac(p->mac); }
#if GS_HUB
    hubSecondTick(now);
#endif
  }
#if GS_HUB
  bool canUdp = wifiUp;
#else
  bool canUdp = NODE_ID != 0;
#endif
  if (recording && canUdp && now - lastRadarUdp >= 1000 / RADAR_UDP_HZ && radarNow.frame_count) { lastRadarUdp = now; csi::sendRadar(udp, radarNow); }
#if GS_HUB
  if (mqttEnabled && now - lastRadarMqtt >= RADAR_MQTT_MS && radarNow.frame_count) { lastRadarMqtt = now; publishRadarMqtt(radarNow); }
#endif
  if (now - lastTelemetry >= TELEMETRY_MS) { lastTelemetry = now; publishTelemetry(); }

  // local alarm: fall state anywhere in the room (hub's own or mirrored broadcast)
  bool fallNow = (now - mirroredMs < 5000) && (mirroredState == fusion::ST_FALL || mirroredAlert);
  // LED: hub = double blink / 2 s, sensor = single blink / 2 s, presence = on, fall = fast blink,
  //      sensor without a number yet = slow breathing so you can see it is waiting for the hub
  if (ledAuto) {
    uint32_t ph = now % 2000; bool on;
    if (fallNow) on = (now / 150) % 2;
    else if (!NODE_ID) on = ph < 1000;
    else if (mirroredState == fusion::ST_STILL || mirroredState == fusion::ST_MOVING) on = true;
    else on = ph < 60 || (GS_HUB && ph >= 200 && ph < 260);
    if (on != ledOn) setLed(on);
  }
}
