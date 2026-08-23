#include "hub_prov.h"
#include "config.h"
#if GS_HUB
#include <WiFi.h>
#include <WiFiProv.h>
#include <network_provisioning/manager.h>
#include <network_provisioning/scheme_ble.h>
#include <esp_wifi.h>
#include <string.h>

namespace {
bool g_running = false, g_have = false;
char g_ssid[33] = "", g_pass[65] = "";
const char* POP = "grounding";
const char* NAME = "PROV_GroundingSense";

void onEvent(arduino_event_t* e) {
  switch (e->event_id) {
    case ARDUINO_EVENT_PROV_START: Serial.println("[prov] phone app can find 'PROV_GroundingSense' over Bluetooth (PoP 'grounding')"); break;
    case ARDUINO_EVENT_PROV_CRED_RECV:
      strncpy(g_ssid, (const char*)e->event_info.prov_cred_recv.ssid, sizeof(g_ssid) - 1);
      strncpy(g_pass, (const char*)e->event_info.prov_cred_recv.password, sizeof(g_pass) - 1);
      g_have = true;
      Serial.printf("[prov] Wi-Fi '%s' received from the phone app\n", g_ssid);
      break;
    case ARDUINO_EVENT_PROV_CRED_FAIL:
      Serial.printf("[prov] the app's Wi-Fi did not work (%s) -- the app can try again\n", e->event_info.prov_fail_reason == NETWORK_PROV_WIFI_STA_AUTH_ERROR ? "wrong password" : "network not found on 2.4 GHz");
      network_prov_mgr_reset_wifi_sm_state_on_failure();          // keep advertising; let the person pick again
      break;
    case ARDUINO_EVENT_PROV_CRED_SUCCESS: {                       // the manager connected with them: read them back
      wifi_config_t c; if (esp_wifi_get_config(WIFI_IF_STA, &c) == ESP_OK && c.sta.ssid[0]) {
        strncpy(g_ssid, (const char*)c.sta.ssid, sizeof(g_ssid) - 1); strncpy(g_pass, (const char*)c.sta.password, sizeof(g_pass) - 1); g_have = true; }
      Serial.printf("[prov] Wi-Fi '%s' confirmed by the phone app\n", g_ssid); break; }
    case ARDUINO_EVENT_PROV_END: g_running = false; Serial.println("[prov] provisioning ended"); break;
    case ARDUINO_EVENT_PROV_DEINIT: g_running = false; break;
    default: break;
  }
}
} // namespace

namespace prov {
void start() {
  if (g_running) return;
  static bool hooked = false;
  if (!hooked) { WiFi.onEvent(onEvent); hooked = true; }
  // the manager directly (WiFiProv cannot be started a second time): BLE scheme, keep the
  // BLE stack so setup can be reopened after every failure / Wi-Fi loss
  network_prov_mgr_config_t cfg = {};
  cfg.scheme = network_prov_scheme_ble;
  network_prov_event_handler_t none = NETWORK_PROV_EVENT_HANDLER_NONE; cfg.scheme_event_handler = none;
  if (network_prov_mgr_init(cfg) != ESP_OK) { Serial.println("[prov] manager init failed"); return; }
  uint8_t uuid[16] = {0xb4, 0xdf, 0x5a, 0x1c, 0x3f, 0x6b, 0xf4, 0xbf, 0xea, 0x4a, 0x82, 0x03, 0x04, 0x90, 0x1a, 0x02};
  network_prov_scheme_ble_set_service_uuid(uuid);
  network_prov_mgr_disable_auto_stop(1000);                     // we stop it ourselves once Wi-Fi is really up
  if (network_prov_mgr_start_provisioning(NETWORK_PROV_SECURITY_1, POP, NAME, nullptr) != ESP_OK) { Serial.println("[prov] start failed"); network_prov_mgr_deinit(); return; }
  g_running = true;
  Serial.println("[prov] Bluetooth setup on: open the phone app, pick 'PROV_GroundingSense', choose your Wi-Fi");
}
void stop() {
  if (!g_running) return;
  network_prov_mgr_stop_provisioning();
  g_running = false;
}
bool running() { return g_running; }
bool takeCredentials(char* ssid, size_t ssid_n, char* pass, size_t pass_n) {
  if (!g_have) return false;
  g_have = false;
  strncpy(ssid, g_ssid, ssid_n - 1); ssid[ssid_n - 1] = 0; strncpy(pass, g_pass, pass_n - 1); pass[pass_n - 1] = 0;
  return true;
}
} // namespace prov
#endif // GS_HUB
