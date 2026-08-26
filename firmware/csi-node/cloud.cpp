#include "cloud.h"
#include "config.h"
#if GS_HUB
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <string.h>

namespace {
char g_url[128] = "";
char g_key[64] = "";
uint32_t g_sent = 0, g_failed = 0, g_last_ok = 0, g_last_try = 0;
char g_err[48] = "";
char g_last_state[16] = "";

constexpr uint32_t PERIOD_MS = 5000;      // 평상시 보고 간격
constexpr uint32_t MIN_GAP_MS = 900;      // 상태가 자주 튀어도 이보다 자주는 안 보낸다

void json_escape(const char* in, char* out, size_t n) {
  size_t j = 0;
  for (size_t i = 0; in && in[i] && j + 2 < n; i++) {
    if (in[i] == '"' || in[i] == '\\') { out[j++] = '\\'; out[j++] = in[i]; }
    else if (in[i] == '\n') { out[j++] = '\\'; out[j++] = 'n'; }
    else out[j++] = in[i];
  }
  out[j] = 0;
}

bool post(const char* body) {
  if (WiFi.status() != WL_CONNECTED || !*g_url) return false;
  HTTPClient http; http.setTimeout(4000); http.setReuse(false);
  bool ok = false; int code = 0;
  if (!strncmp(g_url, "https://", 8)) {
    WiFiClientSecure cli; cli.setInsecure();     // 인증서 고정은 하지 않는다. 나가는 값은 상태 이름 하나다
    if (!http.begin(cli, g_url)) return false;
    http.addHeader("Content-Type", "application/json");
    code = http.POST((uint8_t*)body, strlen(body));
    ok = code >= 200 && code < 300;
    http.end();
  } else {
    WiFiClient cli;
    if (!http.begin(cli, g_url)) return false;
    http.addHeader("Content-Type", "application/json");
    code = http.POST((uint8_t*)body, strlen(body));
    ok = code >= 200 && code < 300;
    http.end();
  }
  if (ok) { g_sent++; g_last_ok = millis(); g_err[0] = 0; }
  else { g_failed++; snprintf(g_err, sizeof(g_err), "http %d", code); }
  return ok;
}

void send(const char* state, uint8_t nodes_online, const char* fw,
          const char* kind, const char* severity, const char* message) {
  g_last_try = millis();
  char body[420];
  if (kind) {
    char k[24], sv[16], m[192];
    json_escape(kind, k, sizeof(k)); json_escape(severity ? severity : "info", sv, sizeof(sv));
    json_escape(message ? message : "", m, sizeof(m));
    snprintf(body, sizeof(body),
             "{\"key\":\"%s\",\"state\":\"%s\",\"nodes_online\":%u,\"fw\":\"%s\","
             "\"event\":{\"kind\":\"%s\",\"severity\":\"%s\",\"message\":\"%s\"}}",
             g_key, state, (unsigned)nodes_online, fw, k, sv, m);
  } else {
    snprintf(body, sizeof(body), "{\"key\":\"%s\",\"state\":\"%s\",\"nodes_online\":%u,\"fw\":\"%s\"}",
             g_key, state, (unsigned)nodes_online, fw);
  }
  post(body);
}
} // namespace

namespace cloud {

void begin(const char* default_url, const char* default_key) {
  Preferences p;
  if (p.begin("cloud", true)) {
    String u = p.getString("url", ""), k = p.getString("key", "");
    p.end();
    if (u.length()) strlcpy(g_url, u.c_str(), sizeof(g_url));
    if (k.length()) strlcpy(g_key, k.c_str(), sizeof(g_key));
  }
  if (!*g_url && default_url) strlcpy(g_url, default_url, sizeof(g_url));
  if (!*g_key && default_key) strlcpy(g_key, default_key, sizeof(g_key));
}

bool configure(const char* url, const char* key) {
  strlcpy(g_url, url ? url : "", sizeof(g_url));
  strlcpy(g_key, key ? key : "", sizeof(g_key));
  Preferences p;
  if (!p.begin("cloud", false)) return false;
  p.putString("url", g_url); p.putString("key", g_key); p.end();
  g_last_state[0] = 0;                       // 다음 tick 에서 바로 한 번 보낸다
  g_err[0] = 0;
  return true;
}

bool enabled() { return *g_url && *g_key; }
const char* url() { return g_url; }
const char* key() { return g_key; }
uint32_t sent() { return g_sent; }
uint32_t failed() { return g_failed; }
uint32_t lastOkMs() { return g_last_ok; }
const char* lastError() { return g_err; }

void tick(const char* state, uint8_t nodes_online, const char* fw) {
  if (!enabled() || WiFi.status() != WL_CONNECTED) return;
  uint32_t now = millis();
  bool changed = strncmp(state, g_last_state, sizeof(g_last_state)) != 0;
  if (changed && now - g_last_try < MIN_GAP_MS) return;
  if (!changed && now - g_last_try < PERIOD_MS) return;
  strlcpy(g_last_state, state, sizeof(g_last_state));
  send(state, nodes_online, fw, nullptr, nullptr, nullptr);
}

void event(const char* kind, const char* severity, const char* message,
           const char* state, uint8_t nodes_online, const char* fw) {
  if (!enabled() || WiFi.status() != WL_CONNECTED) return;
  strlcpy(g_last_state, state, sizeof(g_last_state));
  send(state, nodes_online, fw, kind, severity, message);
}

} // namespace cloud
#endif // GS_HUB
