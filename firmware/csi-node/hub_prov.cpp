#include "hub_prov.h"
#include "config.h"
#if GS_HUB
#include <WiFi.h>
#include <WiFiProv.h>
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
    case ARDUINO_EVENT_PROV_CRED_FAIL: Serial.println("[prov] the app's Wi-Fi did not work (wrong password / not found) -- try again in the app"); break;
    case ARDUINO_EVENT_PROV_CRED_SUCCESS: Serial.println("[prov] Wi-Fi confirmed by the phone app"); break;
    case ARDUINO_EVENT_PROV_END: g_running = false; Serial.println("[prov] provisioning ended"); break;
    default: break;
  }
}
} // namespace

namespace prov {
void start() {
  if (g_running) return;
  static bool hooked = false;
  if (!hooked) { WiFi.onEvent(onEvent); hooked = true; }
  uint8_t uuid[16] = {0xb4, 0xdf, 0x5a, 0x1c, 0x3f, 0x6b, 0xf4, 0xbf, 0xea, 0x4a, 0x82, 0x03, 0x04, 0x90, 0x1a, 0x02};
  WiFiProv.beginProvision(NETWORK_PROV_SCHEME_BLE, NETWORK_PROV_SCHEME_HANDLER_FREE_BLE, NETWORK_PROV_SECURITY_1, POP, NAME, nullptr, uuid, true);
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
