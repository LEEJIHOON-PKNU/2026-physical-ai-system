#include "hub_setup.h"
#include "config.h"
#if GS_HUB
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <Preferences.h>

namespace {

WebServer* g_srv = nullptr; DNSServer* g_dns = nullptr; bool g_running = false;
char g_pend_ssid[33] = "", g_pend_pass[65] = ""; bool g_pending = false;
char g_status[96] = "";
char g_ap_ip[20] = "192.168.4.1";

const char PAGE[] PROGMEM = R"HTML(<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GroundingSense 설정</title><style>body{font-family:-apple-system,"Apple SD Gothic Neo",sans-serif;background:#0f1614;color:#e7eeeb;margin:0}
.w{max-width:420px;margin:0 auto;padding:24px}.c{background:#172020;border:1px solid #2b3937;border-radius:16px;padding:20px}
input{width:100%;box-sizing:border-box;font-size:18px;padding:12px;border-radius:10px;border:1px solid #2b3937;background:#0f1614;color:#fff;margin:6px 0 14px}
button{width:100%;font-size:18px;padding:14px;border:0;border-radius:10px;background:#0f8b8d;color:#fff}.m{opacity:.8;font-size:14px;line-height:1.5}</style></head>
<body><div class="w"><div class="c"><h2 style="margin:0 0 6px">집 Wi-Fi 연결</h2><div class="m">이 장치(허브)가 집 공유기에 붙어야 폰·노트북에서 상태를 볼 수 있어요. <b>2.4 GHz</b> Wi-Fi 이름과 비밀번호를 한 번만 넣어 주세요.</div>
<form method="POST" action="/save"><label>주변 Wi-Fi (목록에서 고르면 이름 실수가 없어요)</label><select name="pick" onchange="document.getElementById('s').value=this.value" style="width:100%;font-size:18px;padding:12px;border-radius:10px;margin:6px 0 14px;background:#0f1614;color:#fff;border:1px solid #2b3937"><option value="">— 목록에서 선택 —</option>%LIST%</select><label>Wi-Fi 이름</label><input id="s" name="ssid" placeholder="목록에 없으면 직접 입력 (대소문자 정확히)" required autocomplete="off"><label>비밀번호</label><input name="pass" type="password" placeholder="공유기 비밀번호"><button type="submit">저장하고 연결</button></form><div class="m" style="margin-top:8px"><a href="/?rescan=1" style="color:#8fd">목록 새로고침</a></div>
<div class="m" style="margin-top:14px">%STATUS%</div></div></div></body></html>)HTML";

String g_list;                                             // <option> rows from the last scan
void do_scan() {
  int n = WiFi.scanNetworks(false, false, false, 300);
  g_list = "";
  for (int i = 0; i < n && i < 20; i++) {
    if (WiFi.SSID(i).length() == 0) continue;
    g_list += "<option value=\"" + WiFi.SSID(i) + "\">" + WiFi.SSID(i) + "  (" + String(WiFi.RSSI(i)) + " dBm" + (WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? ", 비밀번호 없음" : "") + ")</option>";
  }
  WiFi.scanDelete();
}
String build_page() {
  String html = FPSTR(PAGE); html.replace("%STATUS%", g_status[0] ? String(g_status) : String("저장 후 30초 안에 연결됩니다. 연결되면 이 Wi-Fi(GroundingSense-Setup)는 사라집니다."));
  html.replace("%LIST%", g_list);
  return html;
}
void send_page() { if (g_srv->hasArg("rescan")) do_scan(); g_srv->send(200, "text/html", build_page()); }
void h_save() {
  String ssid = g_srv->arg("ssid"), pass = g_srv->arg("pass");
  if (!ssid.length()) { g_srv->send(400, "text/plain", "ssid?"); return; }
  strncpy(g_pend_ssid, ssid.c_str(), sizeof(g_pend_ssid) - 1); strncpy(g_pend_pass, pass.c_str(), sizeof(g_pend_pass) - 1);
  setupap::save(g_pend_ssid, g_pend_pass); g_pending = true;
  snprintf(g_status, sizeof(g_status), "'%s'에 연결 중… 30초 뒤에도 이 페이지가 열리면 비밀번호를 다시 확인해 주세요.", g_pend_ssid);
  send_page();
}
void h_redirect() { g_srv->sendHeader("Location", String("http://") + g_ap_ip + "/", true); g_srv->send(302, "text/plain", ""); }

} // namespace

namespace setupap {

bool load(char* ssid, size_t ssid_n, char* pass, size_t pass_n) {
  Preferences p; if (!p.begin("wifi", true)) return false;
  String s = p.getString("ssid", ""), w = p.getString("pass", ""); p.end();
  if (!s.length()) return false;
  strncpy(ssid, s.c_str(), ssid_n - 1); ssid[ssid_n - 1] = 0; strncpy(pass, w.c_str(), pass_n - 1); pass[pass_n - 1] = 0;
  return true;
}
void save(const char* ssid, const char* pass) { Preferences p; p.begin("wifi", false); p.putString("ssid", ssid); p.putString("pass", pass ? pass : ""); p.end(); }
void clear() { Preferences p; p.begin("wifi", false); p.clear(); p.end(); }

void start() {
  if (g_running) return;
  WiFi.mode(WIFI_AP_STA);                                   // STA keeps trying the router; ESP-NOW keeps working
  do_scan();                                                // list first, while the radio is quiet
  WiFi.softAP(SETUP_AP_SSID);
  strncpy(g_ap_ip, WiFi.softAPIP().toString().c_str(), sizeof(g_ap_ip) - 1);
  g_dns = new DNSServer(); g_dns->start(53, "*", WiFi.softAPIP());
  g_srv = new WebServer(80);
  g_srv->on("/", HTTP_GET, send_page);
  g_srv->on("/save", HTTP_POST, h_save);
  g_srv->on("/generate_204", h_redirect); g_srv->on("/gen_204", h_redirect);           // Android
  g_srv->on("/hotspot-detect.html", h_redirect); g_srv->on("/library/test/success.html", h_redirect);   // iOS / macOS
  g_srv->on("/connecttest.txt", h_redirect); g_srv->on("/ncsi.txt", h_redirect);     // Windows
  g_srv->onNotFound(h_redirect);
  g_srv->begin();
  g_running = true;
  Serial.printf("[setup] no Wi-Fi -- open AP '%s' (http://%s/) for phone setup; sensing continues\n", SETUP_AP_SSID, g_ap_ip);
}
void stop() {
  if (!g_running) return;
  g_srv->stop(); delete g_srv; g_srv = nullptr;
  g_dns->stop(); delete g_dns; g_dns = nullptr;
  WiFi.softAPdisconnect(true); WiFi.mode(WIFI_STA);
  g_running = false;
  Serial.println("[setup] Wi-Fi connected -- setup AP closed");
}
bool running() { return g_running; }
void handle() { if (!g_running) return; g_dns->processNextRequest(); g_srv->handleClient(); }
bool takePending(char* ssid, size_t ssid_n, char* pass, size_t pass_n) {
  if (!g_pending) return false;
  g_pending = false;
  strncpy(ssid, g_pend_ssid, ssid_n - 1); ssid[ssid_n - 1] = 0; strncpy(pass, g_pend_pass, pass_n - 1); pass[pass_n - 1] = 0;
  return true;
}
void setPending(const char* ssid, const char* pass) {
  if (!ssid || !*ssid) return;
  strncpy(g_pend_ssid, ssid, sizeof(g_pend_ssid) - 1); strncpy(g_pend_pass, pass ? pass : "", sizeof(g_pend_pass) - 1);
  save(g_pend_ssid, g_pend_pass); g_pending = true;
}
String page() { if (!g_list.length()) do_scan(); return build_page(); }
void rescan() { do_scan(); }
void setStatus(const char* text) { strncpy(g_status, text ? text : "", sizeof(g_status) - 1); }
const char* apIp() { return g_ap_ip; }

} // namespace setupap
#endif // GS_HUB
