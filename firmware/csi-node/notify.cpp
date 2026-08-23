#include "notify.h"
#include "config.h"
#if GS_HUB
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <string.h>

namespace {
const char* g_ntfy = ""; const char* g_tg_token = ""; const char* g_tg_chat = ""; const char* g_hook = "";
uint32_t g_sent = 0, g_failed = 0; char g_err[48] = "";
uint32_t g_last_ms[32];                       // per kind throttle
constexpr uint32_t THROTTLE_MS = 60000;

bool post(const char* url, const char* body, const char* content_type, const char* extra_hdr_name = nullptr, const char* extra_hdr_val = nullptr) {
  if (WiFi.status() != WL_CONNECTED) return false;
  HTTPClient http; http.setTimeout(3500); http.setReuse(false);
  bool ok = false;
  if (!strncmp(url, "https://", 8)) {
    WiFiClientSecure cli; cli.setInsecure();                // ntfy/telegram certs are not pinned; payload is a notification text
    if (!http.begin(cli, url)) return false;
    http.addHeader("Content-Type", content_type);
    if (extra_hdr_name) http.addHeader(extra_hdr_name, extra_hdr_val);
    int code = http.POST((uint8_t*)body, strlen(body)); ok = code >= 200 && code < 300;
    if (!ok) snprintf(g_err, sizeof(g_err), "%d %s", code, url + 8);
    http.end();
  } else {
    WiFiClient cli;
    if (!http.begin(cli, url)) return false;
    http.addHeader("Content-Type", content_type);
    if (extra_hdr_name) http.addHeader(extra_hdr_name, extra_hdr_val);
    int code = http.POST((uint8_t*)body, strlen(body)); ok = code >= 200 && code < 300;
    if (!ok) snprintf(g_err, sizeof(g_err), "%d %s", code, url + 7);
    http.end();
  }
  return ok;
}

void json_escape(const char* in, char* out, size_t n) {
  size_t j = 0;
  for (size_t i = 0; in[i] && j + 2 < n; i++) {
    if (in[i] == '"' || in[i] == '\\') { out[j++] = '\\'; out[j++] = in[i]; }
    else if (in[i] == '\n') { out[j++] = '\\'; out[j++] = 'n'; }
    else out[j++] = in[i];
  }
  out[j] = 0;
}
} // namespace

namespace notify {

void begin(const char* ntfy_topic, const char* telegram_token, const char* telegram_chat, const char* webhook_url) {
  g_ntfy = ntfy_topic ? ntfy_topic : ""; g_tg_token = telegram_token ? telegram_token : ""; g_tg_chat = telegram_chat ? telegram_chat : "";
  g_hook = webhook_url ? webhook_url : ""; memset(g_last_ms, 0, sizeof(g_last_ms));
}
bool enabled() { return *g_ntfy || (*g_tg_token && *g_tg_chat) || *g_hook; }
uint32_t sent() { return g_sent; } uint32_t failed() { return g_failed; }
const char* lastError() { return g_err; }

bool send(uint8_t severity, uint8_t kind, const char* title, const char* message) {
  if (!enabled()) return false;
  uint32_t now = millis(); kind &= 31;
  if (severity < 2 && g_last_ms[kind] && now - g_last_ms[kind] < THROTTLE_MS) return false;
  g_last_ms[kind] = now;
  bool any = false, ok = false;
  char t[96], m[256]; json_escape(title, t, sizeof(t)); json_escape(message, m, sizeof(m));
  if (*g_ntfy) {
    char url[128]; snprintf(url, sizeof(url), "https://ntfy.sh/%s", g_ntfy);
    char body[400]; snprintf(body, sizeof(body), "{\"topic\":\"%s\",\"title\":\"%s\",\"message\":\"%s\",\"priority\":%d,\"tags\":[\"%s\"]}",
                             g_ntfy, t, m, severity == 2 ? 5 : (severity == 1 ? 4 : 3), severity == 2 ? "rotating_light" : (severity == 1 ? "warning" : "information_source"));
    any = true; ok |= post("https://ntfy.sh/", body, "application/json");
  }
  if (*g_tg_token && *g_tg_chat) {
    char url[160]; snprintf(url, sizeof(url), "https://api.telegram.org/bot%s/sendMessage", g_tg_token);
    char body[420]; snprintf(body, sizeof(body), "{\"chat_id\":\"%s\",\"text\":\"%s%s\\n%s\"}", g_tg_chat, severity == 2 ? "\xF0\x9F\x9A\xA8 " : (severity == 1 ? "\xE2\x9A\xA0\xEF\xB8\x8F " : ""), t, m);
    any = true; ok |= post(url, body, "application/json");
  }
  if (*g_hook) {
    char body[420]; snprintf(body, sizeof(body), "{\"source\":\"groundingsense\",\"severity\":\"%s\",\"title\":\"%s\",\"message\":\"%s\",\"uptime_s\":%lu}",
                             severity == 2 ? "critical" : (severity == 1 ? "warning" : "info"), t, m, (unsigned long)(now / 1000));
    any = true; ok |= post(g_hook, body, "application/json");
  }
  if (any) { if (ok) g_sent++; else g_failed++; }
  return ok;
}

} // namespace notify
#endif // GS_HUB
