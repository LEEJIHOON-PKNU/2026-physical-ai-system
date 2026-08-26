#include "hub_web.h"
#include "config.h"
#if GS_HUB
#include "fusion.h"
#include "espnow_net.h"
#include "edge_model.h"
#include "notify.h"
#include "cloud.h"
#include "hub_setup.h"
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <uri/UriBraces.h>
#include <time.h>

namespace {

WebServer* g_server = nullptr;
bool g_running = false, g_recording = false;
char g_lab[32] = "";
uint8_t g_node_id = 0; const char* g_fw = "";
hubweb::record_cb_t g_record_cb = nullptr; hubweb::node_cmd_cb_t g_cmd_cb = nullptr; hubweb::fill_nodes_cb_t g_fill_nodes = nullptr;
hubweb::fill_ids_cb_t g_fill_ids = nullptr; hubweb::reset_ids_cb_t g_reset_ids = nullptr; hubweb::lab_cb_t g_lab_cb = nullptr; hubweb::wifi_cb_t g_wifi_cb = nullptr;
bool g_wifi_up = false; char g_ssid[33] = "";

const char PAGE[] PROGMEM = R"HTML(<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GroundingSense</title><style>
body{margin:0;font-family:-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;background:#0f1614;color:#e7eeeb}
.w{max-width:720px;margin:0 auto;padding:16px}.c{border-radius:16px;padding:20px;margin-bottom:14px;background:#172020;border:1px solid #2b3937}
.s{font-size:40px;font-weight:800;margin:4px 0}.m{opacity:.8;font-size:14px}.absent{background:#3a4744}.present_still{background:#0f5d8a}.moving{background:#1d7a4a}.fall_suspect{background:#b23a2e;animation:p 1s infinite}
@keyframes p{50%{filter:brightness(1.3)}} .n{display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px solid #2b3937;font-size:14px}
.b{display:flex;gap:2px;height:28px;align-items:flex-end}.b i{flex:1;background:#3fb7b8;display:block}.b i.s{background:#4a8df0}
button{background:#0f8b8d;color:#fff;border:0;border-radius:8px;padding:8px 12px;font-size:14px;margin:4px 4px 0 0}button.r{background:#b23a2e}
.e{font-size:13px;padding:6px 0;border-bottom:1px solid #2b3937}.e.critical{color:#ff8f85}.e.warning{color:#f0c070}h3{margin:0 0 8px;font-size:15px;opacity:.8}
</style></head><body><div class="w">
<div id="st" class="c absent"><div class="m">GroundingSense · 허브 <span id="hub"></span></div><div class="s" id="sn">…</div><div class="m" id="sm"></div><div class="m" id="vt"></div></div>
<div class="c"><h3>노드</h3><div id="nodes"></div></div>
<div class="c"><h3>동작</h3><button onclick="post('/api/calibrate')">빈 방 기준선 지금 잡기 (보통 자동)</button><button onclick="rec(1)">서버 주소 직접 입력</button><button class="r" onclick="rec(0)">서버 전송 중지</button><button id="arm" onclick="arm()">경계 모드</button><button onclick="sleepmode()">수면 추적: <span id="slm">auto</span></button><div class="m" id="rec"></div><div class="m" id="cal"></div></div>
<div class="c"><h3>이벤트</h3><div id="ev"></div></div>
<div class="c"><h3>케어 사이트 연결</h3><div class="m">이 값을 넣으면 허브가 공유기를 통해 상태를 올립니다. 그때부터 폰이 집 Wi-Fi 밖에 있어도 상태와 낙상 경보를 받습니다. 값은 케어 사이트의 내 정보 &gt; 허브 연결에서 복사합니다.</div><div class="m" id="cl"></div><button onclick="cloud()">주소와 키 넣기</button><button class="r" onclick="cloudOff()">연결 끊기</button></div>
<div class="c"><h3>Wi-Fi 바꾸기 (학교·새 집)</h3><div class="m">다른 곳으로 가져가기 전에 여기서 그곳 Wi-Fi를 미리 넣어 두세요. 현장에서는 폰 앱(블루투스) 또는 Wi-Fi 'GroundingSense-Setup'으로도 됩니다.</div><a href="/setup"><button>Wi-Fi 설정 열기</button></a></div>
<div class="m">링크·타임라인·그래프는 Next.js 대시보드(web/)에서. 이 페이지는 허브 보드가 직접 서비스합니다.</div>
</div><script>
const L={absent:'부재',present_still:'재실 · 정지',moving:'활동 중',fall_suspect:'낙상 의심'};
async function j(u,o){const r=await fetch(u,o);return r.json()}
function post(u,b){return j(u,{method:'POST',headers:{'Content-Type':'application/json'},body:b?JSON.stringify(b):'{}'})}
function rec(on){if(on){const lab=prompt('서버(노트북) 주소 ip:5005. 보통은 노트북에서 start_lab.sh 를 켜면 자동으로 잡힙니다',localStorage.lab||'');if(!lab)return;localStorage.lab=lab;post('/api/record/start',{lab,name:'hub'})}else post('/api/record/stop')}
async function tick(){try{const s=await j('/api/state');const d=document.getElementById('st');d.className='c '+s.state;document.getElementById('sn').textContent=L[s.state]||s.state;
document.getElementById('sm').textContent=`모션 ${s.motion_index.toFixed(3)} · 재실 ${Math.round(s.presence_score*100)}% · 레이더 ${['없음','이동','정지','이동+정지'][s.radar_state]} ${s.radar_distance_cm||''}${s.radar_distance_cm?'cm':''} · 링크 ${s.n_links} · 노드 ${s.nodes_online}`;
document.getElementById('hub').textContent=`node-${s.hub.node_id} (${s.hub.ip})`;document.getElementById('rec').textContent=s.recording?'● 서버로 보내는 중 → '+s.lab:(s.lab?'서버 주소 '+s.lab+' (전송 꺼짐)':'서버 없음. 노트북에서 start_lab.sh 를 켜면 자동 연결');
const C={0:'기본값',1:'버튼으로 설정',2:'자동(레이더가 빈 방 확인)'};document.getElementById('cal').textContent=`빈 방 기준선: ${C[s.calibration.source]||''}${s.calibration.baseline>=0?' · 기준 '+s.calibration.baseline.toFixed(4):''} · 빈 방 ${s.calibration.empty_s}초째 · 움직이는 링크 ${s.n_links_moving}/${s.n_links}`;
const A={empty:'비어 있음',still:'가만히 있음',walk:'걷는 중',run:'뛰는 중',lie:'눕기',sit:'앉기',fall:'낙상'},SL={awake:'깨어 있음',resting:'휴식',asleep:'수면 중',restless:'뒤척임'};
document.getElementById('vt').textContent=`활동 ${A[s.activity]||s.activity} · 호흡 ${s.vitals.bpm?s.vitals.bpm.toFixed(1)+'회/분':'—'} · 걸음 ${s.cadence_hz?s.cadence_hz.toFixed(1)+'Hz':'—'} · 구역 ${s.zone.name||'—'} · 인원 ${s.people>=2?'2+':s.people} · 수면 ${SL[s.sleep.state]||''}${s.sleep.minutes?' '+s.sleep.minutes+'분':''}${s.armed?' · 경계 중':''}${s.intrusion?' · 침입 의심!':''}`;
const ab=document.getElementById('arm');ab.textContent=s.armed?'경계 해제':'경계 모드';ab.className=s.armed?'r':'';document.getElementById('slm').textContent=s.sleep.mode;}catch(e){document.getElementById('sn').textContent='허브 연결 끊김'}}
async function cloudTick(){try{const c=await j('/api/cloud');document.getElementById('cl').textContent=c.enabled?`연결됨 → ${c.url} · 보낸 횟수 ${c.sent} · 실패 ${c.failed}${c.last_error?' · '+c.last_error:''}`:'아직 연결하지 않았습니다';}catch(e){}}
async function cloud(){const url=prompt('보내는 주소',localStorage.gsurl||'https://groundingsense.vercel.app/api/ingest');if(!url)return;const key=prompt('허브 연결 키 (hub_ 로 시작)',localStorage.gskey||'');if(!key)return;localStorage.gsurl=url;localStorage.gskey=key;await post('/api/cloud',{url,key});cloudTick()}
async function cloudOff(){await post('/api/cloud',{url:'',key:''});cloudTick()}
async function arm(){const s=await j('/api/state');await post('/api/arm',{armed:!s.armed});tick()}
async function sleepmode(){const s=await j('/api/state');const m={auto:'on',on:'off',off:'auto'}[s.sleep.mode]||'auto';await post('/api/sleep_mode',{mode:m});tick()}
async function nodes(){try{const n=await j('/api/nodes');const el=document.getElementById('nodes');el.innerHTML='';Object.values(n.nodes).sort((a,b)=>a.node_id-b.node_id).forEach(x=>{const r=x.radar;const bars=r?`<div class="b">${r.gates_m.map((v,i)=>`<i style="height:${Math.min(100,v)}%"></i><i class="s" style="height:${Math.min(100,r.gates_s[i])}%"></i>`).join('')}</div>`:'';
el.insertAdjacentHTML('beforeend',`<div class="n"><div><b>${x.name}</b> ${x.role==='hub'?'(허브)':''}${x.id_clash?' ⚠ 남의 보드':''}<br><span class="m">${x.online?'online':'offline'} · ${x.ip||''} · ${x.mac?'…'+x.mac.slice(-5):''} · ${x.stats&&x.stats.bat_mv?(x.stats.bat_mv/1000).toFixed(2)+' V':'USB'}</span></div><div style="min-width:140px">${r?`레이더 ${['없음','이동','정지','이동+정지'][r.state]} ${r.det_cm} cm`:'레이더 -'}${bars}</div></div>`)})}catch(e){}}
async function ev(){try{const es=await j('/api/events?limit=20');const el=document.getElementById('ev');el.innerHTML=es.length?'':'<div class="m">이벤트 없음</div>';es.forEach(e=>el.insertAdjacentHTML('beforeend',`<div class="e ${e.severity}">${e.iso.slice(11,19)} ${e.message} ${(!e.ack&&e.severity!=='info')?`<button onclick="post('/api/events/${e.id}/ack')">확인</button>`:''}</div>`))}catch(e){}}
tick();nodes();ev();cloudTick();setInterval(tick,1000);setInterval(nodes,2000);setInterval(ev,5000);setInterval(cloudTick,5000);
</script></body></html>)HTML";

void cors() {
  g_server->sendHeader("Access-Control-Allow-Origin", "*");
  g_server->sendHeader("Access-Control-Allow-Methods", "GET,POST,OPTIONS");
  g_server->sendHeader("Access-Control-Allow-Headers", "Content-Type");
}
void send_json(JsonDocument& doc, int code = 200) {
  String out; serializeJson(doc, out);
  cors(); g_server->send(code, "application/json", out);
}
void iso_from(uint32_t epoch, uint32_t ms, char* buf, size_t n) {
  if (epoch) { time_t t = epoch; struct tm tmv; localtime_r(&t, &tmv); strftime(buf, n, "%Y-%m-%dT%H:%M:%S", &tmv); }
  else snprintf(buf, n, "uptime+%02lu:%02lu:%02lu", (unsigned long)(ms / 3600000), (unsigned long)(ms / 60000 % 60), (unsigned long)(ms / 1000 % 60));
}
double t_now() { uint32_t ep = fusion::epochNow(); return ep ? (double)ep : millis() / 1000.0; }

void h_root() { cors(); g_server->send_P(200, "text/html", PAGE); }

void h_health() {
  JsonDocument d; d["ok"] = true; d["kind"] = "esp-hub"; d["node_id"] = g_node_id; d["ip"] = WiFi.localIP().toString();
  d["fw"] = g_fw; d["uptime_s"] = millis() / 1000; d["epoch"] = fusion::epochNow(); d["heap_kb"] = ESP.getFreeHeap() / 1024;
  d["advertise"] = WiFi.localIP().toString() + ":80"; d["wifi_up"] = g_wifi_up; d["ssid"] = g_ssid; d["role"] = "hub"; send_json(d);
}

void fill_state(JsonDocument& d) {
  const fusion::State& s = fusion::state();
  d["state"] = fusion::stateName(s.state); d["activity"] = fusion::activityName(s.state); d["confidence"] = 0.6;
  d["motion_index"] = serialized(String(s.motion, 4)); d["presence_score"] = serialized(String(s.presence, 3));
  d["radar_state"] = s.radar_state; d["radar_distance_cm"] = s.radar_cm; d["n_links"] = s.n_links; d["n_radars"] = s.n_radars;
  d["t"] = t_now(); d["model"] = "rules-esp"; d["recording"] = g_recording; d["session_id"] = nullptr; d["nodes_online"] = s.nodes_online;
  d["jerk"] = serialized(String(s.jerk, 4)); d["radar_static_e"] = s.radar_stat_e; d["radar_moving_e"] = s.radar_mov_e; d["alert"] = s.alert;
  d["thresholds"]["on"] = fusion::th().motion_on; d["thresholds"]["off"] = fusion::th().motion_off;
  d["hub"]["node_id"] = g_node_id; d["hub"]["ip"] = WiFi.localIP().toString(); d["lab"] = g_lab;
  // v0.5
  d["activity"] = edge::className(s.activity); d["confidence"] = serialized(String(s.activity_conf, 2)); d["model"] = fusion::modelName();
  d["vitals"]["bpm"] = serialized(String(s.breath_bpm, 1)); d["vitals"]["conf"] = serialized(String(s.breath_conf, 2)); d["vitals"]["node"] = s.breath_node;
  d["cadence_hz"] = serialized(String(s.cadence_hz, 2)); d["periodicity"] = serialized(String(s.periodicity, 2));
  d["zone"]["node"] = s.zone_node; d["zone"]["name"] = s.zone_node ? fusion::zoneName(s.zone_node) : ""; d["zone"]["score"] = serialized(String(s.zone_score, 2));
  d["people"] = s.people; d["still_s"] = s.still_s; d["inactivity_min"] = s.inactivity_min;
  d["sleep"]["state"] = fusion::sleepName(s.sleep_state); d["sleep"]["minutes"] = s.sleep_min; d["sleep"]["tracking"] = s.sleep_tracking; d["sleep"]["night"] = s.night;
  d["sleep"]["mode"] = fusion::sleepMode() == fusion::SLEEP_ON ? "on" : (fusion::sleepMode() == fusion::SLEEP_OFF ? "off" : "auto"); if (s.sleep_start_epoch) d["sleep"]["since"] = s.sleep_start_epoch;
  d["armed"] = s.armed; d["intrusion"] = s.intrusion; d["fw"] = g_fw;
  d["n_links_moving"] = s.n_links_moving;                                   // v0.7: how many links agree
  d["calibration"]["source"] = s.cal_source; d["calibration"]["epoch"] = s.cal_epoch; d["calibration"]["baseline"] = serialized(String(fusion::baseline(), 4)); d["calibration"]["empty_s"] = s.empty_s;
  d["wifi"]["up"] = g_wifi_up; d["wifi"]["ssid"] = g_ssid;
  JsonObject links = d["links"].to<JsonObject>();
  for (int i = 0; i < fusion::linkCount(); i++) { const fusion::LinkView* l = fusion::link(i); char k[16]; snprintf(k, sizeof(k), "%s->n%u", l->is_ap ? "ap" : (String("n") + l->src_node).c_str(), l->rx_node); links[k] = serialized(String(l->motion, 4)); }
}
void h_state() { JsonDocument d; fill_state(d); send_json(d); }

void fill_links(JsonObject links) {
  for (int i = 0; i < fusion::linkCount(); i++) {
    const fusion::LinkView* l = fusion::link(i);
    char k[16]; snprintf(k, sizeof(k), "%s->n%u", l->is_ap ? "ap" : (String("n") + l->src_node).c_str(), l->rx_node);
    JsonObject o = links[k].to<JsonObject>();
    o["bins"] = l->bins; o["rate_hz"] = l->rate_hz; o["count"] = 0; o["rssi"] = l->rssi; o["age_s"] = l->age_ms / 1000.0;
    o["fmt"] = l->fmt == 4 ? "HE_SU" : (l->fmt == 2 ? "HT" : (l->fmt == 5 ? "HE_MU" : "11g"));
    o["motion"] = serialized(String(l->motion, 4)); o["jerk"] = serialized(String(l->jerk, 4));
    o["breath_bpm"] = serialized(String(l->breath_bpm, 1)); o["breath_conf"] = serialized(String(l->breath_conf, 2));
    o["cadence_hz"] = serialized(String(l->cadence_hz, 2)); o["periodicity"] = serialized(String(l->periodicity, 2)); o["still_s"] = l->still_s;
  }
}
void h_nodes() {
  JsonDocument d; d["t"] = t_now();
  if (g_fill_nodes) g_fill_nodes(d);
  fill_links(d["links"].to<JsonObject>());
  d["recording"] = g_recording; d["hub"]["node_id"] = g_node_id; d["hub"]["ip"] = WiFi.localIP().toString();
  send_json(d);
}
void h_links() { JsonDocument d; fill_links(d.to<JsonObject>()); send_json(d); }

void h_events() {
  int limit = g_server->hasArg("limit") ? g_server->arg("limit").toInt() : 50; if (limit > 64) limit = 64;
  JsonDocument d; JsonArray arr = d.to<JsonArray>();
  for (int i = 0; i < fusion::eventCount() && i < limit; i++) {
    const fusion::Event* e = fusion::event(i); JsonObject o = arr.add<JsonObject>();
    char iso[32]; iso_from(e->epoch, e->ms, iso, sizeof(iso));
    o["id"] = String(e->id); o["t"] = e->epoch ? (double)e->epoch : e->ms / 1000.0; o["iso"] = iso;
    char txt[96]; fusion::eventText(*e, txt, sizeof(txt));
    o["kind"] = fusion::eventKind(e->kind); o["severity"] = fusion::eventSeverity(e->severity); o["message"] = txt; o["ack"] = e->ack; if (e->node) o["node_id"] = e->node; if (e->value) o["value"] = e->value;
  }
  send_json(d);
}
void h_ack() { uint16_t id = g_server->pathArg(0).toInt(); JsonDocument d; d["ok"] = fusion::ackEvent(id); send_json(d); }

void h_timeline() {
  int minutes = g_server->hasArg("minutes") ? g_server->arg("minutes").toInt() : 60; if (minutes > 1440) minutes = 1440; if (minutes < 1) minutes = 1;
  int step = g_server->hasArg("step_s") ? g_server->arg("step_s").toInt() / 60 : 1; if (step < 1) step = 1;
  JsonDocument d; JsonArray arr = d.to<JsonArray>();
  for (int back = minutes - 1; back >= 0; back -= step) {
    uint32_t a = 0, s = 0, m = 0, f = 0, ep = 0; bool any = false;
    for (int k = 0; k < step && back - k >= 0; k++) { fusion::Minute mm; uint32_t e; if (fusion::timelineAt(back - k, mm, e)) { any = true; a += mm.absent; s += mm.still; m += mm.moving; f += mm.fall; if (e) ep = e; } }
    uint32_t n = a + s + m + f; if (!any || !n) continue;
    JsonObject o = arr.add<JsonObject>(); char iso[32]; iso_from(ep, millis() - (uint32_t)back * 60000UL, iso, sizeof(iso));
    o["t"] = ep ? (double)ep : (millis() / 1000.0 - back * 60); o["iso"] = ep ? String(iso).substring(11, 16) : String(iso);
    o["absent"] = a / (float)n; o["present_still"] = s / (float)n; o["moving"] = m / (float)n; o["fall_suspect"] = f / (float)n; o["motion"] = 0; o["samples"] = n;
  }
  send_json(d);
}

void h_thresholds_get() { JsonDocument d; auto& t = fusion::th(); d["motion_on"] = t.motion_on; d["motion_off"] = t.motion_off; d["impulse_jerk"] = t.impulse_jerk; d["radar_presence_energy"] = t.radar_presence_energy; d["fall_still_s"] = t.fall_still_s; d["fall_window_s"] = t.fall_window_s; d["breath_low"] = t.breath_low; d["breath_high"] = t.breath_high; d["inactivity_min"] = t.inactivity_min; d["baseline"] = fusion::baseline(); send_json(d); }
void h_thresholds_set() {
  JsonDocument in; if (deserializeJson(in, g_server->arg("plain"))) { JsonDocument e; e["ok"] = false; send_json(e, 400); return; }
  String name = in["name"] | ""; float v = in["value"] | 0.0f; auto& t = fusion::th(); bool ok = true;
  if (name == "motion_on") t.motion_on = v; else if (name == "motion_off") t.motion_off = v; else if (name == "impulse_jerk") t.impulse_jerk = v;
  else if (name == "radar_presence_energy") t.radar_presence_energy = (uint8_t)v; else if (name == "fall_still_s") t.fall_still_s = v; else if (name == "fall_window_s") t.fall_window_s = v;
  else if (name == "breath_low") t.breath_low = v; else if (name == "breath_high") t.breath_high = v; else if (name == "inactivity_min") t.inactivity_min = (uint16_t)v; else ok = false;
  JsonDocument d; d["ok"] = ok; send_json(d, ok ? 200 : 400);
}
void h_calibrate() { JsonDocument d; bool ok = fusion::calibrate(); d["ok"] = ok; if (ok) { d["baseline"] = fusion::baseline(); d["motion_on"] = fusion::th().motion_on; d["motion_off"] = fusion::th().motion_off; } else d["reason"] = "not enough history"; send_json(d); }
void h_record_start() {
  JsonDocument in; deserializeJson(in, g_server->arg("plain"));
  const char* lab = in["lab"] | g_lab;
  if (g_record_cb) g_record_cb(true, lab);
  JsonDocument d; d["ok"] = true; d["lab"] = lab; d["session_id"] = "lab-station"; send_json(d);
}
void h_record_stop() { if (g_record_cb) g_record_cb(false, g_lab); JsonDocument d; d["ok"] = true; send_json(d); }
void h_record_status() { JsonDocument d; d["recording"] = g_recording; d["lab"] = g_lab; send_json(d); }
void h_node_cmd() {
  String who = g_server->pathArg(0); uint8_t id = (who == "all") ? 0 : (uint8_t)who.toInt();
  if (who.startsWith("node-")) id = (uint8_t)who.substring(5).toInt();
  JsonDocument in; if (deserializeJson(in, g_server->arg("plain"))) { JsonDocument e; e["ok"] = false; send_json(e, 400); return; }
  JsonDocument cmd; cmd.set(in["cmd"].isNull() ? in.as<JsonVariant>() : in["cmd"].as<JsonVariant>());
  bool ok = g_cmd_cb ? g_cmd_cb(id, cmd) : false;
  JsonDocument d; d["ok"] = ok; d["node"] = who; send_json(d);
}
void h_vitals() {
  JsonDocument d; const fusion::State& s = fusion::state(); d["t"] = t_now();
  d["room"]["bpm"] = serialized(String(s.breath_bpm, 1)); d["room"]["conf"] = serialized(String(s.breath_conf, 2)); d["room"]["node"] = s.breath_node;
  d["room"]["cadence_hz"] = serialized(String(s.cadence_hz, 2)); d["room"]["periodicity"] = serialized(String(s.periodicity, 2)); d["room"]["still_s"] = s.still_s;
  d["room"]["breath_low"] = fusion::th().breath_low; d["room"]["breath_high"] = fusion::th().breath_high;
  JsonArray arr = d["nodes"].to<JsonArray>();
  for (int i = 0; i < fusion::vitalCount(); i++) {
    const fusion::NodeVital* v = fusion::vital(i); JsonObject o = arr.add<JsonObject>();
    o["node_id"] = v->node; o["bpm"] = serialized(String(v->bpm, 1)); o["conf"] = serialized(String(v->conf, 2)); o["snr"] = serialized(String(v->snr, 1));
    o["cadence_hz"] = serialized(String(v->cadence_hz, 2)); o["periodicity"] = serialized(String(v->periodicity, 2)); o["still_s"] = v->still_s; o["age_s"] = v->age_ms / 1000.0;
  }
  send_json(d);
}
void h_sleep() {
  JsonDocument d; const fusion::State& s = fusion::state(); const fusion::Summary& sm = fusion::summary();
  d["state"] = fusion::sleepName(s.sleep_state); d["minutes"] = s.sleep_min; d["tracking"] = s.sleep_tracking; d["night"] = s.night;
  d["mode"] = fusion::sleepMode() == fusion::SLEEP_ON ? "on" : (fusion::sleepMode() == fusion::SLEEP_OFF ? "off" : "auto");
  if (s.sleep_start_epoch) d["since"] = s.sleep_start_epoch; d["today_sleep_min"] = sm.sleep_s / 60; d["wakeups"] = sm.wakeups;
  d["breath_bpm"] = serialized(String(s.breath_bpm, 1)); d["mean_bpm_today"] = serialized(String(sm.mean_bpm, 1)); d["still_s"] = s.still_s;
  send_json(d);
}
void h_sleep_mode() {
  JsonDocument in; deserializeJson(in, g_server->arg("plain")); String m = in["mode"] | "auto";
  fusion::setSleepMode(m == "on" ? fusion::SLEEP_ON : (m == "off" ? fusion::SLEEP_OFF : fusion::SLEEP_AUTO));
  JsonDocument d; d["ok"] = true; d["mode"] = m; send_json(d);
}
void h_summary() {
  JsonDocument d; const fusion::Summary& sm = fusion::summary(); const fusion::State& s = fusion::state();
  d["day_epoch"] = sm.day_epoch; d["present_min"] = sm.present_s / 60; d["moving_min"] = sm.moving_s / 60; d["still_min"] = sm.still_s / 60; d["sleep_min"] = sm.sleep_s / 60;
  d["falls"] = sm.falls; d["events"] = sm.events; d["wakeups"] = sm.wakeups; d["first_presence"] = sm.first_presence_epoch; d["last_motion"] = sm.last_motion_epoch;
  d["mean_bpm"] = serialized(String(sm.mean_bpm, 1)); d["bpm_samples"] = sm.bpm_samples; d["state"] = fusion::stateName(s.state); d["activity"] = edge::className(s.activity);
  d["nodes_online"] = s.nodes_online; d["t"] = t_now(); send_json(d);
}
void h_arm_get() { JsonDocument d; d["armed"] = fusion::armed(); d["intrusion"] = fusion::state().intrusion; send_json(d); }
void h_arm_set() {
  JsonDocument in; deserializeJson(in, g_server->arg("plain")); bool on = in["armed"] | false;
  fusion::setArmed(on, millis()); JsonDocument d; d["ok"] = true; d["armed"] = fusion::armed(); send_json(d);
}
void h_zones_get() {
  JsonDocument d; const fusion::State& s = fusion::state(); d["zone_node"] = s.zone_node; d["people"] = s.people;
  JsonArray arr = d["nodes"].to<JsonArray>();
  auto add = [&](uint8_t id) { JsonObject o = arr.add<JsonObject>(); o["node_id"] = id; o["name"] = fusion::zoneName(id); o["activity"] = serialized(String(fusion::nodeActivity(id), 2)); o["nearest"] = id == s.zone_node; };
  add(g_node_id);
  for (int i = 0; i < net::maxPeers(); i++) { const net::Peer* p = net::peer(i); if (p && p->used && p->node_id && millis() - p->last_ms < 6000) add(p->node_id); }
  send_json(d);
}
void h_zones_set() {
  JsonDocument in; if (deserializeJson(in, g_server->arg("plain"))) { JsonDocument e; e["ok"] = false; send_json(e, 400); return; }
  uint8_t node = in["node_id"] | 0; const char* name = in["name"] | "";
  if (node && *name) fusion::setZoneName(node, name);
  JsonDocument d; d["ok"] = node && *name; d["node_id"] = node; d["name"] = fusion::zoneName(node); send_json(d);
}
void h_config() {
  JsonDocument d; d["fw"] = g_fw; d["model"] = fusion::modelName(); d["notify"]["enabled"] = notify::enabled(); d["notify"]["sent"] = notify::sent(); d["notify"]["failed"] = notify::failed(); d["notify"]["last_error"] = notify::lastError();
  auto& t = fusion::th(); d["thresholds"]["breath_low"] = t.breath_low; d["thresholds"]["breath_high"] = t.breath_high; d["thresholds"]["inactivity_min"] = t.inactivity_min;
  d["features"].to<JsonArray>(); for (const char* f : {"presence", "motion", "fall", "activity_edge_model", "respiration", "gait_cadence", "zone", "people", "sleep", "inactivity", "armed_intrusion", "fall_breathing_check", "daily_summary", "push_notify", "ha_discovery"}) d["features"].add(f);
  send_json(d);
}
// v0.7: which board got which number (MAC -> id), and a way to forget it
void h_ids() { JsonDocument d; d["hub"] = g_node_id; if (g_fill_ids) g_fill_ids(d); send_json(d); }
void h_ids_reset() { if (g_reset_ids) g_reset_ids(); JsonDocument d; d["ok"] = true; d["note"] = "sensors are re-numbered in the order they are heard"; send_json(d); }
// v0.7: server address only (the beacon sets this automatically; this is the manual fallback)
void h_lab_set() {
  JsonDocument in; deserializeJson(in, g_server->arg("plain")); const char* addr = in["addr"] | in["lab"] | "";
  bool ok = g_lab_cb ? g_lab_cb(addr) : false;
  JsonDocument d; d["ok"] = ok; d["lab"] = g_lab; send_json(d, ok ? 200 : 400);
}
// v0.7: change Wi-Fi from the web -- the same page as the setup portal, reachable while still connected
void h_setup_page() { cors(); g_server->send(200, "text/html", setupap::page()); }
void h_setup_save() {                                      // form POST from /setup (also accepts JSON {"ssid","pass"})
  String ssid = g_server->arg("ssid"), pass = g_server->arg("pass");
  if (!ssid.length()) { JsonDocument in; deserializeJson(in, g_server->arg("plain")); ssid = in["ssid"] | ""; pass = in["pass"] | ""; }
  if (!ssid.length()) { g_server->send(400, "text/plain", "ssid?"); return; }
  if (g_wifi_cb) g_wifi_cb(ssid.c_str(), pass.c_str());
  cors(); g_server->send(200, "text/html", String("<!doctype html><meta charset=utf-8><body style='font-family:sans-serif;padding:24px'><h2>저장됨: ") + ssid + "</h2><p>허브가 30초 안에 이 Wi-Fi로 옮겨 갑니다. 새 네트워크에서 <b>http://groundingsense.local/</b> 로 다시 접속하세요. (연결에 실패하면 1분 뒤 폰 설정용 Wi-Fi 'GroundingSense-Setup' 과 블루투스 설정이 열립니다)</p></body>");
}
// 케어 사이트 연결. 펌웨어를 다시 굽지 않고 주소와 키를 넣는다 (NVS 저장).
void h_cloud_get() {
  JsonDocument d; d["enabled"] = cloud::enabled(); d["url"] = cloud::url();
  d["key_set"] = *cloud::key() != 0; d["sent"] = cloud::sent(); d["failed"] = cloud::failed();
  d["last_ok_s"] = cloud::lastOkMs() ? (millis() - cloud::lastOkMs()) / 1000 : -1;
  d["last_error"] = cloud::lastError();
  send_json(d);
}
void h_cloud_set() {
  JsonDocument in; if (deserializeJson(in, g_server->arg("plain"))) { JsonDocument e; e["ok"] = false; send_json(e, 400); return; }
  const char* url = in["url"] | ""; const char* key = in["key"] | "";
  bool ok = cloud::configure(url, key);
  JsonDocument d; d["ok"] = ok; d["enabled"] = cloud::enabled(); d["url"] = cloud::url(); send_json(d, ok ? 200 : 500);
}
void h_wifi_scan() { setupap::rescan(); JsonDocument d; d["ok"] = true; send_json(d); }
void h_notfound() {
  if (g_server->method() == HTTP_OPTIONS) { cors(); g_server->send(204); return; }
  cors(); g_server->send(404, "application/json", "{\"error\":\"not found\"}");
}

} // namespace

namespace hubweb {

void start(uint8_t node_id, const char* fw) {
  if (g_running) return;
  g_node_id = node_id; g_fw = fw;
  g_server = new WebServer(80);
  g_server->on("/", HTTP_GET, h_root);
  g_server->on("/api/health", HTTP_GET, h_health);
  g_server->on("/api/state", HTTP_GET, h_state);
  g_server->on("/api/nodes", HTTP_GET, h_nodes);
  g_server->on("/api/links", HTTP_GET, h_links);
  g_server->on("/api/events", HTTP_GET, h_events);
  g_server->on(UriBraces("/api/events/{}/ack"), HTTP_POST, h_ack);
  g_server->on("/api/timeline", HTTP_GET, h_timeline);
  g_server->on("/api/thresholds", HTTP_GET, h_thresholds_get);
  g_server->on("/api/thresholds", HTTP_POST, h_thresholds_set);
  g_server->on("/api/calibrate", HTTP_POST, h_calibrate);
  g_server->on("/api/record/start", HTTP_POST, h_record_start);
  g_server->on("/api/record/stop", HTTP_POST, h_record_stop);
  g_server->on("/api/record/status", HTTP_GET, h_record_status);
  g_server->on(UriBraces("/api/nodes/{}/cmd"), HTTP_POST, h_node_cmd);
  g_server->on("/api/vitals", HTTP_GET, h_vitals);
  g_server->on("/api/sleep", HTTP_GET, h_sleep);
  g_server->on("/api/sleep_mode", HTTP_POST, h_sleep_mode);
  g_server->on("/api/summary", HTTP_GET, h_summary);
  g_server->on("/api/arm", HTTP_GET, h_arm_get);
  g_server->on("/api/arm", HTTP_POST, h_arm_set);
  g_server->on("/api/zones", HTTP_GET, h_zones_get);
  g_server->on("/api/zones", HTTP_POST, h_zones_set);
  g_server->on("/api/config", HTTP_GET, h_config);
  g_server->on("/api/ids", HTTP_GET, h_ids);
  g_server->on("/api/ids/reset", HTTP_POST, h_ids_reset);
  g_server->on("/api/lab", HTTP_POST, h_lab_set);
  g_server->on("/setup", HTTP_GET, h_setup_page);
  g_server->on("/save", HTTP_POST, h_setup_save);
  g_server->on("/api/wifi", HTTP_POST, h_setup_save);
  g_server->on("/api/wifi/scan", HTTP_POST, h_wifi_scan);
  g_server->on("/api/cloud", HTTP_GET, h_cloud_get);
  g_server->on("/api/cloud", HTTP_POST, h_cloud_set);
  g_server->onNotFound(h_notfound);
  g_server->begin();
  if (MDNS.begin("groundingsense")) MDNS.addService("http", "tcp", 80);
  g_running = true;
  Serial.printf("[web] hub API on http://%s/  (http://groundingsense.local/)\n", WiFi.localIP().toString().c_str());
}

void stop() {
  if (!g_running) return;
  g_server->stop(); delete g_server; g_server = nullptr;
  MDNS.end();
  g_running = false;
  Serial.println("[web] stopped (no longer hub)");
}
bool running() { return g_running; }
void handle() { if (g_running && g_server) g_server->handleClient(); }
void setRecordCb(record_cb_t cb) { g_record_cb = cb; }
void setNodeCmdCb(node_cmd_cb_t cb) { g_cmd_cb = cb; }
void setFillNodesCb(fill_nodes_cb_t cb) { g_fill_nodes = cb; }
void setRecording(bool on, const char* lab) { g_recording = on; if (lab) strncpy(g_lab, lab, sizeof(g_lab) - 1); }
void setIdsCb(fill_ids_cb_t fill, reset_ids_cb_t reset) { g_fill_ids = fill; g_reset_ids = reset; }
void setLabCb(lab_cb_t cb) { g_lab_cb = cb; }
void setWifiCb(wifi_cb_t cb) { g_wifi_cb = cb; }
void setWifiInfo(bool up, const char* ssid) { g_wifi_up = up; if (ssid) { strncpy(g_ssid, ssid, sizeof(g_ssid) - 1); g_ssid[sizeof(g_ssid) - 1] = 0; } }

} // namespace hubweb
#endif // GS_HUB
