#include "fusion.h"
#include "config.h"
#if GS_HUB        // the sensor binary carries none of this (the hub fuses; sensors only mirror its state)
#include "link_engine.h"
#include "espnow_net.h"
#include "edge_model.h"
#include <time.h>
#include <string.h>

namespace {

fusion::Thresholds g_th;
fusion::State g_st;
fusion::LinkView g_links[16]; int g_nlinks = 0;
fusion::NodeVital g_vitals[9]; int g_nvitals = 0;
gp_vital_t g_my_vital = {}; uint32_t g_my_vital_ms = 0; bool g_my_vital_valid = false;

constexpr int MAX_EVENTS = 64;
fusion::Event g_events[MAX_EVENTS]; int g_ev_head = 0, g_ev_count = 0; uint16_t g_ev_next_id = 1;

constexpr int TL_MINUTES = 1440;
fusion::Minute g_tl[TL_MINUTES]; uint32_t g_tl_epoch[TL_MINUTES]; int g_tl_idx = 0; uint32_t g_tl_cur_min = 0;

// short history for calibration + fall logic (hops of 0.5 s)
constexpr int HIST = 120;                         // 60 s
struct Hop { uint32_t ms; float motion; float jerk; bool present; };
Hop g_hist[HIST]; int g_hist_idx = 0, g_hist_n = 0;
uint32_t g_last_impulse_ms = 0;
uint32_t g_still_since_ms = 0;                    // room-level: last time state was MOVING (or presence began)
uint32_t g_moving_since_ms = 0;
uint32_t g_present_since_ms = 0;
bool g_inactivity_fired = false;
float g_baseline = -1;
bool g_node_off[256];
// v0.7 auto-calibration
uint32_t g_empty_since_ms = 0, g_last_autocal_ms = 0; uint8_t g_cal_source = 0; uint32_t g_cal_epoch = 0;
fusion::cal_cb_t g_cal_cb = nullptr;

// per-node activity (zones / people): slot table by node id
constexpr int MAX_NODES = 8, MH = 20;             // 10 s of hops
uint8_t g_slot_node[MAX_NODES]; float g_slot_act[MAX_NODES]; float g_slot_hist[MAX_NODES][MH]; int g_mh_idx = 0;
char g_zone_name[MAX_NODES][24];
int slot_for(uint8_t node, bool create) {
  for (int i = 0; i < MAX_NODES; i++) if (g_slot_node[i] == node) return i;
  if (!create) return -1;
  for (int i = 0; i < MAX_NODES; i++) if (g_slot_node[i] == 0) { g_slot_node[i] = node; snprintf(g_zone_name[i], sizeof(g_zone_name[i]), "node-%u", node); return i; }
  return -1;
}

// safety / sleep state
bool     g_armed = false, g_intrusion = false; uint8_t g_sleep_mode = fusion::SLEEP_AUTO;
uint32_t g_fall_ms = 0; bool g_fall_breath_checked = false;
uint32_t g_breath_abn_since = 0; bool g_breath_abn_fired = false;
uint32_t g_last_breath_ms = 0; float g_last_breath_bpm = 0;
uint8_t  g_sleep = fusion::SL_NONE; uint32_t g_sleep_start_ms = 0, g_sleep_start_epoch = 0; float g_sleep_s = 0; uint32_t g_last_still_burst_ms = 0; int g_bursts = 0; uint32_t g_burst_ms[6];
uint32_t g_present_hops = 0;
fusion::Summary g_sum = {}; uint32_t g_sum_day = 0; float g_sum_bpm_acc = 0;
char g_model_name[40] = MODEL_NAME;

uint32_t epoch_now() { time_t t = time(nullptr); return t > 1700000000 ? (uint32_t)t : 0; }

// ---------------------------------------------------------------- 낙상 판정
// hub/gsense/fall.py 와 같은 정의. 절대 문턱 대신 이 방의 분포에 대한 상대값을
// 쓰고, 온디바이스 트리에 거부권을 준다. 왜 그렇게 바꿨는지는 fall.py 의 머리말에
// 적혀 있다 (요약: 빈 방의 움직임 지수가 0.216 인데 문턱이 0.06 이었다).
constexpr float REL_MOVING = 1.00f;      // 이 방 평소보다 확실히 크게 움직임
constexpr float REL_STILL  = 0.35f;      // 이 방의 조용한 수준
constexpr float JERK_OUTLIER_K = 1.5f;   // 충격으로 인정할 저크의 튐 정도
constexpr float SPREAD_MIN = 1e-3f;
constexpr int   BASELINE_MIN = 20;       // 분포를 믿기 시작하는 표본 수
constexpr int   STILL_Q = 75;            // 정지 판정 분위수 (max 가 아니라)
constexpr float PRESENT_FRAC = 0.5f;     // 정지 구간에서 레이더가 사람을 본 비율
constexpr uint32_t FALL_LATCH_MS = 60000;

float g_rel_hist[HIST]; bool g_pres_hist[HIST];   // g_hist 와 같은 인덱스를 쓴다
// 내려앉던 순간에 트리가 뭐라 했는지. 앉기/눕기였으면 낙상으로 보지 않는다.
uint32_t g_latched_ms = 0;
// 내려앉는 창(충격 ~ +3초)에서 트리가 뭐라고 했는지 센다. 트리 하나가 순간
// 튀는 것으로 낙상을 켜지 않기 위해, "대부분의 홉에서 낙상" 을 요구한다.
uint8_t g_descent_hops = 0, g_descent_fall_hops = 0, g_descent_seat_hops = 0;
// 트리 판정 3홉 디바운스. 한 홉짜리 오답을 충격으로 접수하지 않는다.
uint8_t g_tree_ring[3] = {255, 255, 255}; uint8_t g_tree_ring_i = 0;

// 정렬 없이 분위수: 값 하나를 정하고 그보다 작은 표본을 센다 (표본 120개, 2 Hz).
float pct(const float* v, int n, int q) {
  if (n <= 0) return 0;
  float lo = v[0], hi = v[0];
  for (int i = 1; i < n; i++) { if (v[i] < lo) lo = v[i]; if (v[i] > hi) hi = v[i]; }
  int want = (n * q) / 100;
  for (int it = 0; it < 24 && hi - lo > 1e-4f; it++) {
    float mid = 0.5f * (lo + hi); int c = 0;
    for (int i = 0; i < n; i++) if (v[i] <= mid) c++;
    if (c > want) hi = mid; else lo = mid;
  }
  return 0.5f * (lo + hi);
}

int local_hour() { time_t t = time(nullptr); if (t < 1700000000) return -1; struct tm tmv; localtime_r(&t, &tmv); return tmv.tm_hour; }

void push_event(uint8_t kind, uint8_t sev, uint8_t node, uint32_t now, uint16_t value = 0) {
  fusion::Event& e = g_events[g_ev_head];
  e.id = g_ev_next_id++; e.epoch = epoch_now(); e.ms = now; e.kind = kind; e.severity = sev; e.node = node; e.ack = false; e.value = value;
  g_ev_head = (g_ev_head + 1) % MAX_EVENTS; if (g_ev_count < MAX_EVENTS) g_ev_count++;
  g_sum.events++;
  char txt[96]; fusion::eventText(e, txt, sizeof(txt));
  Serial.printf("[fusion] event %s (%s)\n", txt, fusion::eventSeverity(sev));
}

void timeline_add(uint8_t st, uint32_t now) {
  uint32_t ep = epoch_now();
  uint32_t minute = ep ? ep / 60 : now / 60000;     // fall back to uptime minutes
  if (minute != g_tl_cur_min) {
    g_tl_cur_min = minute; g_tl_idx = (g_tl_idx + 1) % TL_MINUTES;
    g_tl[g_tl_idx] = {0, 0, 0, 0}; g_tl_epoch[g_tl_idx] = ep ? minute * 60 : 0;
  }
  fusion::Minute& m = g_tl[g_tl_idx];
  switch (st) { case fusion::ST_ABSENT: if (m.absent < 250) m.absent++; break; case fusion::ST_STILL: if (m.still < 250) m.still++; break;
                case fusion::ST_MOVING: if (m.moving < 250) m.moving++; break; default: if (m.fall < 250) m.fall++; }
}

void summary_roll(uint32_t now) {
  uint32_t ep = epoch_now();
  uint32_t day = ep ? (ep + 9 * 3600) / 86400 : 0;   // local (KST) day index
  if (day != g_sum_day) { memset(&g_sum, 0, sizeof(g_sum)); g_sum_day = day; g_sum.day_epoch = ep ? (day * 86400 - 9 * 3600) : 0; g_sum_bpm_acc = 0; }
  (void)now;
}

float pearson(const float* a, const float* b, int n) {
  float ma = 0, mb = 0; for (int i = 0; i < n; i++) { ma += a[i]; mb += b[i]; } ma /= n; mb /= n;
  float sab = 0, saa = 0, sbb = 0;
  for (int i = 0; i < n; i++) { float da = a[i] - ma, db = b[i] - mb; sab += da * db; saa += da * da; sbb += db * db; }
  if (saa < 1e-9f || sbb < 1e-9f) return 1.0f;      // flat = not independent evidence
  return sab / sqrtf(saa * sbb);
}

void vital_from(const gp_vital_t& v, uint32_t age_ms, fusion::NodeVital& out) {
  out.node = v.node_id; out.bpm = v.bpm_x2 / 2.0f; out.conf = v.conf / 100.0f; out.snr = v.snr_x4 / 4.0f;
  out.cadence_hz = v.cadence_e2 / 100.0f; out.periodicity = v.periodicity / 100.0f; out.still_s = v.still_s; out.age_ms = age_ms; out.valid = true;
}

} // namespace

namespace fusion {

bool calibrate_window(uint32_t now, uint32_t window_ms, bool automatic);   // below

void begin() {
  memset(g_tl, 0, sizeof(g_tl)); memset(g_tl_epoch, 0, sizeof(g_tl_epoch)); memset(g_node_off, 0, sizeof(g_node_off));
  memset(g_slot_node, 0, sizeof(g_slot_node)); memset(g_slot_hist, 0, sizeof(g_slot_hist)); memset(g_zone_name, 0, sizeof(g_zone_name));
  memset(&g_sum, 0, sizeof(g_sum));
}
Thresholds& th() { return g_th; }
const State& state() { return g_st; }
float baseline() { return g_baseline; }
uint32_t epochNow() { return epoch_now(); }
void setMyVital(const gp_vital_t& v, uint32_t now) { g_my_vital = v; g_my_vital_ms = now; g_my_vital_valid = true; }
void setArmed(bool on, uint32_t now) { if (on == g_armed) return; g_armed = on; if (!on) g_intrusion = false; push_event(on ? EV_ARMED : EV_DISARMED, 0, 0, now); if (!on) g_st.alert = false; }
bool armed() { return g_armed; }
void setSleepMode(uint8_t m) { g_sleep_mode = m > 2 ? 0 : m; }
uint8_t sleepMode() { return g_sleep_mode; }
void setZoneName(uint8_t node, const char* name) { int s = slot_for(node, true); if (s >= 0 && name && *name) { strncpy(g_zone_name[s], name, sizeof(g_zone_name[s]) - 1); g_zone_name[s][sizeof(g_zone_name[s]) - 1] = 0; } }
const char* zoneName(uint8_t node) { int s = slot_for(node, false); return s >= 0 ? g_zone_name[s] : ""; }
float nodeActivity(uint8_t node) { int s = slot_for(node, false); return s >= 0 ? g_slot_act[s] : 0; }
const Summary& summary() { return g_sum; }
const char* modelName() { return g_model_name; }

void step(uint32_t now, uint8_t my_id, const gp_radar_t* my_radar, bool my_radar_ok) {
  summary_roll(now);
  // ---- collect links: local (from link_engine) + remote (peers' FEAT reports)
  g_nlinks = 0; g_nvitals = 0;
  float motion = 0, jerk = 0;
  float act_me = 0;
  for (int i = 0; i < links::maxLinks(); i++) {
    const links::Feat* f = links::get(i);
    if (!f || !f->used || gp_age_ms(now, f->last_ms) > 3000 || f->rate_hz < 2) continue;
    if (g_nlinks < 16) g_links[g_nlinks++] = {f->src_node, my_id, f->is_ap, f->motion, f->jerk, f->rate_hz, f->rssi, f->bins, f->fmt, gp_age_ms(now, f->last_ms),
                                               f->breath_bpm, f->breath_conf, f->cadence_hz, f->periodicity, (uint8_t)((now - f->still_since_ms) / 1000 > 255 ? 255 : (now - f->still_since_ms) / 1000)};
    if (f->motion > motion) motion = f->motion;
    if (f->jerk > jerk) jerk = f->jerk;
    if (f->motion > act_me) act_me = f->motion;
  }
  // ---- radars: mine + neighbours (HELLO carries a summary, FEAT the full one)
  uint8_t r_state = 0; uint16_t r_cm = 0; float r_stat = 0, r_mov = 0; int n_radars = 0; int nodes_online = 1;
  int me_slot = slot_for(my_id, true);
  float act_score[MAX_NODES] = {0}; uint16_t radar_cm_by_slot[MAX_NODES] = {0}; float radar_mov_by_slot[MAX_NODES] = {0};
  if (my_radar_ok && my_radar) {
    n_radars++; r_state = my_radar->state; r_cm = my_radar->detect_cm; r_stat = my_radar->static_energy; r_mov = my_radar->moving_energy;
    if (me_slot >= 0) { radar_cm_by_slot[me_slot] = my_radar->detect_cm; radar_mov_by_slot[me_slot] = my_radar->moving_energy; }
  }
  if (me_slot >= 0) {
    float a = act_me / fmaxf(g_th.motion_on, 1e-6f);
    if (my_radar_ok && my_radar) { a = fmaxf(a, my_radar->moving_energy / 60.0f); if (my_radar->state) a = fmaxf(a, my_radar->static_energy / 120.0f); }
    act_score[me_slot] = a;
  }
  if (g_my_vital_valid && now - g_my_vital_ms < 3 * VITAL_MS && g_nvitals < 9) vital_from(g_my_vital, now - g_my_vital_ms, g_vitals[g_nvitals++]);

  for (int i = 0; i < net::maxPeers(); i++) {
    const net::Peer* p = net::peer(i);
    if (!p || !p->used || p->foreign) continue;      // somebody else's board claiming one of our ids
    bool alive = gp_age_ms(now, p->last_ms) < 6000;
    if (p->node_id) {
      if (!alive && !g_node_off[p->node_id] && p->last_ms) { g_node_off[p->node_id] = true; push_event(EV_NODE_OFF, 1, p->node_id, now); }
      if (alive && g_node_off[p->node_id]) { g_node_off[p->node_id] = false; push_event(EV_NODE_ON, 0, p->node_id, now); }
    }
    if (!alive) continue;
    nodes_online++;
    int ps = p->node_id ? slot_for(p->node_id, true) : -1;
    float pa = 0;
    if (p->feat_valid && gp_age_ms(now, p->feat_ms) < 3000) {
      for (int k = 0; k < p->feat.n_links && k < GP_MAX_FEAT_LINKS; k++) {
        const gp_linkfeat_t& lf = p->feat.links[k];
        float m = lf.motion_e4 / 10000.0f, j = lf.jerk_e4 / 10000.0f;
        // vitals detail for the same link, if the peer reported them
        float bb = 0, bc = 0, ch = 0, pe = 0; uint8_t ss = 0;
        if (p->vital_valid && gp_age_ms(now, p->vital_ms) < 3 * VITAL_MS) for (int q = 0; q < p->vital.n && q < GP_MAX_FEAT_LINKS; q++) if (p->vital.links[q].src_node == lf.src_node) { bb = p->vital.links[q].bpm_x2 / 2.0f; bc = p->vital.links[q].conf / 100.0f; ch = p->vital.links[q].cadence_e2 / 100.0f; pe = p->vital.links[q].periodicity / 100.0f; ss = p->vital.links[q].still_s; }
        if (g_nlinks < 16) g_links[g_nlinks++] = {lf.src_node, p->node_id, lf.src_node == 0, m, j, (float)lf.rate_hz, lf.rssi, (uint16_t)(lf.bins_div4 * 4), lf.fmt, gp_age_ms(now, p->feat_ms), bb, bc, ch, pe, ss};
        if (m > motion) motion = m;
        if (j > jerk) jerk = j;
        if (m > pa) pa = m;
      }
      pa /= fmaxf(g_th.motion_on, 1e-6f);
      if (p->feat.radar_eng || p->feat.radar_state) {
        n_radars++;
        if (p->feat.radar_state > r_state || (p->feat.radar_state == r_state && p->feat.radar_stat_e > r_stat)) { r_state = p->feat.radar_state; r_cm = p->feat.radar_det_cm; }
        if (p->feat.radar_stat_e > r_stat) r_stat = p->feat.radar_stat_e;
        if (p->feat.radar_mov_e > r_mov) r_mov = p->feat.radar_mov_e;
        pa = fmaxf(pa, p->feat.radar_mov_e / 60.0f); if (p->feat.radar_state) pa = fmaxf(pa, p->feat.radar_stat_e / 120.0f);
        if (ps >= 0) { radar_cm_by_slot[ps] = p->feat.radar_det_cm; radar_mov_by_slot[ps] = p->feat.radar_mov_e; }
      }
    } else if (p->flags & 0x02) {                 // radar ok per HELLO, no FEAT yet
      n_radars++;
      if (p->radar_state > r_state) { r_state = p->radar_state; r_cm = p->radar_cm; }
      if (p->radar_stat_e > r_stat) r_stat = p->radar_stat_e;
      if (p->radar_mov_e > r_mov) r_mov = p->radar_mov_e;
      pa = fmaxf(pa, p->radar_mov_e / 60.0f);
      if (ps >= 0) { radar_cm_by_slot[ps] = p->radar_cm; radar_mov_by_slot[ps] = p->radar_mov_e; }
    }
    if (ps >= 0) act_score[ps] = pa;
    if (p->vital_valid && gp_age_ms(now, p->vital_ms) < 3 * VITAL_MS && g_nvitals < 9) vital_from(p->vital, gp_age_ms(now, p->vital_ms), g_vitals[g_nvitals++]);
  }

  // ---- v0.7 auto-calibration: every radar says "nobody" -> the CSI we see is the empty room
  bool radar_empty = n_radars > 0 && r_state == 0 && r_mov < 10;
  if (radar_empty) { if (!g_empty_since_ms) g_empty_since_ms = now; } else g_empty_since_ms = 0;
  uint32_t empty_ms = g_empty_since_ms ? now - g_empty_since_ms : 0;
  if (empty_ms >= (uint32_t)AUTOCAL_EMPTY_S * 1000 && (!g_last_autocal_ms || now - g_last_autocal_ms >= (uint32_t)AUTOCAL_REPEAT_S * 1000)) {
    g_last_autocal_ms = now;                         // try again later even if this window was rejected
    calibrate_window(now, 20000, true);
  }

  // ---- rules (mirror of inference.py)
  bool radar_present = (r_state == 1 || r_state == 2 || r_state == 3) && (r_stat >= g_th.radar_presence_energy || r_mov >= 30);
  uint8_t prev = g_st.state;
  bool csi_moving = false, present = false;      // 아래 방 분포로 정해진다
  // ---- 이 방의 분포 (절대 문턱을 대신한다)
  float mh[HIST], jh[HIST]; int nh = 0;
  for (int i = 0; i < g_hist_n; i++) { mh[nh] = g_hist[i].motion; jh[nh] = g_hist[i].jerk; nh++; }
  bool scale_ready = nh >= BASELINE_MIN;
  float rel = 0.5f;                                  // 표본이 모자라면 중립
  bool jerk_outlier = false;
  if (scale_ready) {
    float mlo = pct(mh, nh, 20), mhi = pct(mh, nh, 80);
    rel = (motion - mlo) / fmaxf(mhi - mlo, SPREAD_MIN);
    float jlo = pct(jh, nh, 20), jhi = pct(jh, nh, 80);
    jerk_outlier = jerk >= jhi + JERK_OUTLIER_K * fmaxf(jhi - jlo, SPREAD_MIN);
  }
  // 방의 분포가 잡히기 전(10초)에는 옛 절대 문턱으로 버틴다. 재실·움직임 표시가
  // 멈춰 있으면 안 되기 때문이다. 낙상 판정만 그동안 쉰다 (scale_ready 조건).
  if (scale_ready) csi_moving = rel >= REL_MOVING || (prev == ST_MOVING && rel > REL_STILL);
  else             csi_moving = motion >= g_th.motion_on || (prev == ST_MOVING && motion >= g_th.motion_off);
  present = radar_present || csi_moving;

  // ① 충격. 트리가 낙상으로 넘어가는 순간도 충격으로 접수하지만 **올라가는 순간
  // 한 번만**이다. 홉마다 다시 접수하면 앉아 있는 동안 시계가 계속 되감긴다.
  // g_st.activity 는 **직전 홉**의 트리 판정이다 (트리는 st 를 입력으로 쓰므로
  // 이 아래에서 돈다). 홉이 0.5 초, 내려앉는 구간이 3 초라 한 홉 지연은 감수한다.
  g_tree_ring[g_tree_ring_i] = g_st.activity; g_tree_ring_i = (g_tree_ring_i + 1) % 3;
  int ring_fall = 0, ring_n = 0;
  for (int i = 0; i < 3; i++) if (g_tree_ring[i] != 255) { ring_n++; if (g_tree_ring[i] == edge::CLS_FALL) ring_fall++; }
  bool tree_fall = ring_n > 0 && ring_fall * 2 >= ring_n;      // 3홉 중 과반
  static bool s_prev_tree_fall = false;
  bool rising = tree_fall && !s_prev_tree_fall;
  s_prev_tree_fall = tree_fall;
  if (radar_present && (jerk_outlier || rising)) {
    g_last_impulse_ms = now;
    g_descent_hops = g_descent_fall_hops = g_descent_seat_hops = 0;   // 새 충격이면 새로 센다
  }
  // 내려앉는 창에서 트리가 무엇이라고 했는지 센다
  if (g_last_impulse_ms && now - g_last_impulse_ms <= (uint32_t)(g_th.fall_window_s * 1000)) {
    if (g_descent_hops < 250) g_descent_hops++;
    if (g_st.activity == edge::CLS_FALL) g_descent_fall_hops++;
    if (g_st.activity == edge::CLS_SIT || g_st.activity == edge::CLS_LIE) g_descent_seat_hops++;
  }

  g_hist[g_hist_idx] = {now, motion, jerk, present};
  g_rel_hist[g_hist_idx] = rel; g_pres_hist[g_hist_idx] = radar_present;
  g_hist_idx = (g_hist_idx + 1) % HIST; if (g_hist_n < HIST) g_hist_n++;

  uint8_t st = ST_ABSENT;
  if (present) st = (csi_moving || r_mov >= 40) ? ST_MOVING : ST_STILL;

  if (g_latched_ms) {
    // ---- 이미 걸린 낙상: 푸는 조건만 본다. 시계는 절대 되감기지 않는다.
    bool release = (rel >= REL_MOVING)                                  // 일어나 움직인다
                || (g_st.activity == edge::CLS_SIT)                     // 앉아 있다로 정정
                || (now - g_latched_ms >= FALL_LATCH_MS);               // 유지 상한
    if (release) { g_latched_ms = 0; g_last_impulse_ms = 0; }
    else st = ST_FALL;
  } else if (g_last_impulse_ms) {
    uint32_t span = (uint32_t)((g_th.fall_window_s + g_th.fall_still_s) * 1000);
    uint32_t since = now - g_last_impulse_ms;
    if (since > span + FALL_LATCH_MS) {
      g_last_impulse_ms = 0;                                            // 오래된 충격은 만료
    } else if (since >= span && scale_ready) {
      // ②③④ 직전 fall_still_s 초를 통째로 본다. 홉 하나가 튀어도 무너지지 않게
      // max 가 아니라 분위수로, 레이더 존재도 비율로 본다.
      float rw[HIST]; int nw = 0, npres = 0;
      uint32_t t0 = now - (uint32_t)(g_th.fall_still_s * 1000);
      for (int i = 0; i < g_hist_n; i++) {
        if (g_hist[i].ms > t0 && g_hist[i].ms <= now) { rw[nw++] = g_rel_hist[i]; if (g_pres_hist[i]) npres++; }
      }
      bool enough = nw >= (int)(g_th.fall_still_s * 1000 / FEAT_MS * 0.6f);
      bool seen = nw > 0 && (float)npres / nw >= PRESENT_FRAC;
      bool quiet = nw > 0 && pct(rw, nw, STILL_Q) <= REL_STILL;
      // ⑤ 거부권. 온디바이스 트리는 7클래스 정확도가 0.45 라, 순간 판정 하나로
      // 경보를 켜게 두면 걷다가 멈추는 것도 낙상이 된다. 그래서 **내려앉는 창의
      // 과반**이 낙상이어야 하고, 앉기·눕기가 낙상보다 많으면 거부한다.
      // 이 조건을 붙였을 때 기록된 세션 165개 중 오경보 1건, 낙상 12/16 이었다
      // (조건 없이는 오경보 34건). 측정은 ml/models/FALLCHECK.md.
      bool majority_fall = g_descent_hops > 0 && g_descent_fall_hops * 2 >= g_descent_hops;
      bool vetoed = !majority_fall || g_descent_seat_hops > g_descent_fall_hops;
      if (enough && seen && quiet && !vetoed) { st = ST_FALL; g_latched_ms = now; }
    }
  }

  if (st != prev) {
    if (st == ST_FALL) { push_event(EV_FALL, 2, 0, now); g_st.alert = true; g_fall_ms = now; g_fall_breath_checked = false; g_sum.falls++; }
    else if (prev == ST_ABSENT && st != ST_ABSENT) { push_event(EV_PRESENCE, 0, 0, now); g_present_since_ms = now; g_still_since_ms = now; g_inactivity_fired = false; if (!g_sum.first_presence_epoch) g_sum.first_presence_epoch = epoch_now(); }
    else if (st == ST_ABSENT) push_event(EV_ABSENCE, 0, 0, now);
    if (st == ST_MOVING) g_st.alert = g_intrusion;    // motion clears a fall alert, not an intrusion
  }
  if (st == ST_MOVING) { g_still_since_ms = now; if (!g_moving_since_ms) g_moving_since_ms = now; g_sum.last_motion_epoch = epoch_now(); }
  else g_moving_since_ms = 0;
  uint32_t still_s = (st == ST_MOVING || st == ST_ABSENT) ? 0 : (now - g_still_since_ms) / 1000;

  // ---- vitals: best respiration estimate in the room, strongest cadence
  float bpm = 0, bconf = 0, bsnr = -1; uint8_t bnode = 0; float cad = 0, per = 0;
  for (int i = 0; i < g_nvitals; i++) {
    const NodeVital& v = g_vitals[i];
    if (v.bpm > 0 && v.conf > 0 && (v.conf > bconf || (v.conf == bconf && v.snr > bsnr))) { bpm = v.bpm; bconf = v.conf; bsnr = v.snr; bnode = v.node; }
    if (v.cadence_hz > 0 && v.periodicity > per) { per = v.periodicity; cad = v.cadence_hz; }
  }
  if (st == ST_MOVING || st == ST_ABSENT) { bpm = 0; bconf = 0; }   // respiration only means something while still
  if (bpm > 0 && bconf >= 0.3f) { g_last_breath_ms = now; g_last_breath_bpm = bpm; g_sum_bpm_acc += bpm; g_sum.bpm_samples++; g_sum.mean_bpm = g_sum_bpm_acc / g_sum.bpm_samples; }

  // ---- zone + people
  int ms_idx = g_mh_idx; g_mh_idx = (g_mh_idx + 1) % MH;
  int best_slot = -1; float best_act = 0; int active = 0; int active_slots[MAX_NODES]; int na = 0;
  for (int s = 0; s < MAX_NODES; s++) {
    if (!g_slot_node[s]) continue;
    g_slot_act[s] = act_score[s]; g_slot_hist[s][ms_idx] = act_score[s];
    if (act_score[s] > best_act) { best_act = act_score[s]; best_slot = s; }
    if (act_score[s] >= 1.0f) { active++; if (na < MAX_NODES) active_slots[na++] = s; }
  }
  uint8_t people = present ? 1 : 0;
  if (present && active >= 2) {
    float min_corr = 1.0f;
    for (int a = 0; a < na; a++) for (int b = a + 1; b < na; b++) { float c = pearson(g_slot_hist[active_slots[a]], g_slot_hist[active_slots[b]], MH); if (c < min_corr) min_corr = c; }
    bool far_apart = false;
    for (int a = 0; a < na; a++) for (int b = a + 1; b < na; b++) { int sa = active_slots[a], sb = active_slots[b]; if (radar_mov_by_slot[sa] >= 30 && radar_mov_by_slot[sb] >= 30 && abs((int)radar_cm_by_slot[sa] - (int)radar_cm_by_slot[sb]) > 150) far_apart = true; }
    if (min_corr < 0.35f || far_apart) people = 2;
  }
  uint8_t zone_node = (present && best_slot >= 0 && best_act > 0.2f) ? g_slot_node[best_slot] : 0;

  // ---- on-device activity classifier
  float feats[edge::N_FEATURES] = { motion, jerk, cad, per, (float)r_state, r_mov, r_stat, r_cm / 100.0f, bconf, fminf(60.0f, still_s / 60.0f) };
  float aconf = 0; uint8_t act = edge::predict(feats, &aconf);
  if (st == ST_ABSENT) { act = edge::CLS_EMPTY; aconf = 0.9f; }
  // ST_FALL 이라고 해서 트리의 답을 낙상으로 덮어쓰지 않는다. 덮어쓰면 트리가
  // "앉기"라고 말해도 그 의견이 사라져, 다음 홉의 거부권·해제 판단에 쓸 수 없다.
  else if (st == ST_FALL && act != edge::CLS_SIT) { act = edge::CLS_FALL; aconf = 0.8f; }
  // "moving" per the room state machine but the model called it empty/still (contradiction) -> default to walk.
  // Leave run/sit/lie/fall alone -- those are legitimate motion-type predictions the model may already have made.
  else if (st == ST_MOVING && (act == edge::CLS_EMPTY || act == edge::CLS_STILL)) { act = edge::CLS_WALK; aconf = fmaxf(aconf, 0.5f); }
  // "still" per the room state machine but the model called it a motion class -> the room isn't moving, so it's still
  // (no more guessing sit vs. lie from stillness duration -- "still" is its own class now; sit/lie are the brief
  // transition motions the model should catch directly).
  else if (st == ST_STILL && (act == edge::CLS_WALK || act == edge::CLS_RUN || act == edge::CLS_EMPTY)) { act = edge::CLS_STILL; aconf = 0.4f; }

  // ---- safety follow-ups
  if (g_fall_ms && !g_fall_breath_checked) {
    if (bpm > 0 && bconf >= 0.3f && now - g_fall_ms >= 5000) { push_event(EV_FALL_BREATHING, 0, bnode, now, (uint16_t)bpm); g_fall_breath_checked = true; }
    else if (now - g_fall_ms > (uint32_t)FALL_BREATH_CHECK_S * 1000) { if (st == ST_FALL) push_event(EV_FALL_NO_BREATH, 2, 0, now); g_fall_breath_checked = true; }
  }
  if (st != ST_FALL && g_fall_ms && now - g_fall_ms > 120000) g_fall_ms = 0;
  if (st == ST_STILL && bpm > 0 && bconf >= 0.3f && (bpm < g_th.breath_low || bpm > g_th.breath_high)) {
    if (!g_breath_abn_since) g_breath_abn_since = now;
    else if (!g_breath_abn_fired && now - g_breath_abn_since > (uint32_t)BREATH_ALERT_S * 1000) { push_event(EV_BREATH_ABNORMAL, 1, bnode, now, (uint16_t)bpm); g_breath_abn_fired = true; }
  } else { g_breath_abn_since = 0; if (st != ST_STILL) g_breath_abn_fired = false; }
  int hour = local_hour();
  bool night = hour >= 0 && (hour >= NIGHT_START_HOUR || hour < NIGHT_END_HOUR);
  if (g_armed && present && !g_intrusion) { g_intrusion = true; g_st.alert = true; push_event(EV_INTRUSION, 2, zone_node, now); }
  if (present && st != ST_MOVING && !night && !g_inactivity_fired && still_s >= (uint32_t)g_th.inactivity_min * 60) { push_event(EV_INACTIVITY, 1, 0, now, (uint16_t)(still_s / 60)); g_inactivity_fired = true; }
  if (st == ST_MOVING) g_inactivity_fired = false;

  // ---- sleep tracking (automatic at night, or forced on / off)
  bool tracking = g_sleep_mode == SLEEP_ON || (g_sleep_mode == SLEEP_AUTO && night);
  uint8_t sleep = g_sleep;
  if (!present) {
    if (sleep >= SL_ASLEEP) { push_event(EV_BED_EXIT, 0, 0, now, (uint16_t)(g_sleep_s / 60)); g_sum.wakeups++; }
    sleep = SL_NONE; g_sleep_s = 0; g_bursts = 0;
  } else if (st == ST_MOVING) {
    if (sleep >= SL_ASLEEP) {
      // short burst = restless; >= 60 s of motion = awake
      if (g_moving_since_ms && now - g_moving_since_ms >= 60000) { push_event(EV_WAKE, 0, 0, now, (uint16_t)(g_sleep_s / 60)); g_sum.wakeups++; sleep = SL_NONE; g_sleep_s = 0; g_bursts = 0; }
      else {
        if (now - g_last_still_burst_ms > 5000) { g_burst_ms[g_bursts % 6] = now; g_bursts++; g_last_still_burst_ms = now; }
        int recent = 0; for (int i = 0; i < 6 && i < g_bursts; i++) if (now - g_burst_ms[i] < 180000) recent++;
        sleep = recent >= 2 ? SL_RESTLESS : SL_ASLEEP;
      }
    } else sleep = SL_NONE;
  } else {                                          // present & still
    uint32_t still_min = still_s / 60;
    bool breath_recent = g_last_breath_ms && now - g_last_breath_ms < 300000;
    if (sleep >= SL_ASLEEP) { int recent = 0; for (int i = 0; i < 6 && i < g_bursts; i++) if (now - g_burst_ms[i] < 180000) recent++; sleep = recent >= 2 ? SL_RESTLESS : SL_ASLEEP; }
    else if (tracking && ((still_min >= SLEEP_ASLEEP_MIN && breath_recent) || still_min >= 2 * SLEEP_ASLEEP_MIN)) { sleep = SL_ASLEEP; g_sleep_start_ms = now; g_sleep_start_epoch = epoch_now(); push_event(EV_SLEEP_START, 0, 0, now); }
    else if (still_min >= SLEEP_RESTING_MIN) sleep = SL_RESTING;
    else sleep = SL_NONE;
  }
  if (sleep >= SL_ASLEEP) { g_sleep_s += FEAT_MS / 1000.0f; g_sum.sleep_s += FEAT_MS / 1000; }
  g_sleep = sleep;

  // ---- summary counters
  if (present) g_sum.present_s += FEAT_MS / 1000; if (st == ST_MOVING) g_sum.moving_s += FEAT_MS / 1000; if (st == ST_STILL) g_sum.still_s += FEAT_MS / 1000;
  if (!night && hour == 20 && g_sum.present_s < 300 && g_sum.day_epoch && !g_node_off[255]) { g_node_off[255] = true; push_event(EV_NO_DAY_ACTIVITY, 1, 0, now); }
  if (hour == 21) g_node_off[255] = false;

  float presence = (radar_present ? 0.5f : 0.0f) + fminf(0.5f, motion / fmaxf(g_th.motion_on, 1e-6f) * 0.5f);
  g_st.state = st; g_st.motion = motion; g_st.jerk = jerk; g_st.presence = presence > 1 ? 1 : presence;
  g_st.radar_state = r_state; g_st.radar_cm = r_cm; g_st.radar_stat_e = r_stat; g_st.radar_mov_e = r_mov;
  g_st.n_links = g_nlinks; g_st.n_radars = n_radars; g_st.nodes_online = nodes_online; g_st.t_ms = now;
  g_st.activity = act; g_st.activity_conf = aconf; g_st.breath_bpm = bpm; g_st.breath_conf = bconf; g_st.breath_node = bnode;
  g_st.cadence_hz = cad; g_st.periodicity = per; g_st.zone_node = zone_node; g_st.zone_score = best_act; g_st.people = people;
  g_st.sleep_state = sleep; g_st.sleep_min = (uint16_t)(g_sleep_s / 60); g_st.sleep_start_epoch = sleep >= SL_ASLEEP ? g_sleep_start_epoch : 0;
  g_st.armed = g_armed; g_st.intrusion = g_intrusion; g_st.night = night; g_st.sleep_tracking = tracking;
  g_st.still_s = still_s; g_st.inactivity_min = (uint16_t)((present && st != ST_MOVING) ? still_s / 60 : 0);
  { int nm = 0; for (int i = 0; i < g_nlinks; i++) if (g_links[i].motion >= g_th.motion_on) nm++; g_st.n_links_moving = (uint8_t)nm; }
  g_st.cal_source = g_cal_source; g_st.cal_epoch = g_cal_epoch; g_st.empty_s = (uint16_t)(empty_ms / 1000 > 65535 ? 65535 : empty_ms / 1000);
  timeline_add(st, now);
}

// Empty-room baseline = 90th percentile of the motion index over the last window_ms.
// Thresholds follow the baseline (x2.2 on, x1.4 off) with floors so a very quiet room
// does not become hypersensitive, and a ceiling so a person the radar missed cannot
// push the thresholds out of reach.
bool calibrate_window(uint32_t now, uint32_t window_ms, bool automatic) {
  float vals[HIST]; int n = 0;
  for (int i = 0; i < g_hist_n; i++) if (now - g_hist[i].ms <= window_ms) vals[n++] = g_hist[i].motion;
  if (n < 5) return false;
  for (int i = 0; i < n; i++) for (int j = i + 1; j < n; j++) if (vals[j] < vals[i]) { float t = vals[i]; vals[i] = vals[j]; vals[j] = t; }
  float base = vals[(int)(0.9f * (n - 1))];
  if (automatic && base > 0.06f) return false;      // too much motion for an "empty" room: somebody is there, radar or not
  g_baseline = base;
  g_th.motion_on = fminf(0.12f, fmaxf(0.02f, base * 2.2f));
  g_th.motion_off = fminf(0.08f, fmaxf(0.012f, base * 1.4f));
  g_cal_source = automatic ? 2 : 1; g_cal_epoch = epoch_now();
  push_event(EV_CALIBRATED, 0, 0, now, (uint16_t)(base * 10000));
  Serial.printf("[fusion] %s calibration: baseline %.4f -> on %.3f / off %.3f\n", automatic ? "auto" : "manual", base, g_th.motion_on, g_th.motion_off);
  if (g_cal_cb) g_cal_cb(g_th.motion_on, g_th.motion_off, g_baseline, automatic);
  return true;
}

bool calibrate() { return calibrate_window(millis(), 10000, false); }
void onCalibrated(cal_cb_t cb) { g_cal_cb = cb; }
void setThresholds(float on, float off, float base, uint8_t source) { g_th.motion_on = on; g_th.motion_off = off; g_baseline = base; g_cal_source = source; }

int linkCount() { return g_nlinks; }
const LinkView* link(int i) { return (i >= 0 && i < g_nlinks) ? &g_links[i] : nullptr; }
int vitalCount() { return g_nvitals; }
const NodeVital* vital(int i) { return (i >= 0 && i < g_nvitals) ? &g_vitals[i] : nullptr; }
int eventCount() { return g_ev_count; }
const Event* event(int i) { if (i < 0 || i >= g_ev_count) return nullptr; int idx = (g_ev_head - 1 - i + MAX_EVENTS * 2) % MAX_EVENTS; return &g_events[idx]; }
bool ackEvent(uint16_t id) { for (int i = 0; i < MAX_EVENTS; i++) if (g_events[i].id == id) { g_events[i].ack = true; g_st.alert = false; if (g_events[i].kind == EV_INTRUSION) g_intrusion = false; return true; } return false; }
const char* eventMessage(uint8_t kind) {
  switch (kind) {
    case EV_PRESENCE: return "재실 감지"; case EV_ABSENCE: return "부재 전환";
    case EV_FALL: return "낙상 의심: 급격한 움직임 후 장시간 정지"; case EV_LONG_STILL: return "2시간 이상 움직임 없음";
    case EV_NODE_OFF: return "노드 오프라인"; case EV_NODE_ON: return "노드 복구"; case EV_CALIBRATED: return "빈 방 기준선 설정";
    case EV_INTRUSION: return "경계 모드 중 재실 감지 (침입 의심)"; case EV_BREATH_ABNORMAL: return "호흡수 이상: %u회/분";
    case EV_FALL_BREATHING: return "낙상 의심 후 호흡 감지됨 (%u회/분)"; case EV_FALL_NO_BREATH: return "낙상 의심 후 호흡 미감지. 즉시 확인";
    case EV_SLEEP_START: return "수면 시작"; case EV_WAKE: return "기상 (%u분 수면)"; case EV_BED_EXIT: return "침대 이탈 (%u분 수면 후)";
    case EV_INACTIVITY: return "장시간 움직임 없음: %u분"; case EV_ARMED: return "경계 모드 켬"; case EV_DISARMED: return "경계 모드 끔";
    case EV_NO_DAY_ACTIVITY: return "오늘 낮 동안 활동이 거의 없음";
    default: return "?";
  }
}
const char* eventKind(uint8_t kind) {
  switch (kind) {
    case EV_PRESENCE: case EV_ABSENCE: return "presence"; case EV_FALL: return "fall_suspect"; case EV_LONG_STILL: case EV_INACTIVITY: return "long_stillness";
    case EV_NODE_OFF: return "node_offline"; case EV_NODE_ON: return "node_online"; case EV_CALIBRATED: return "calibrated";
    case EV_INTRUSION: return "intrusion"; case EV_BREATH_ABNORMAL: return "breath_abnormal"; case EV_FALL_BREATHING: return "fall_breathing";
    case EV_FALL_NO_BREATH: return "fall_no_breath"; case EV_SLEEP_START: return "sleep_start"; case EV_WAKE: return "wake"; case EV_BED_EXIT: return "bed_exit";
    case EV_ARMED: return "armed"; case EV_DISARMED: return "disarmed"; case EV_NO_DAY_ACTIVITY: return "no_day_activity";
    default: return "event";
  }
}
void eventText(const Event& e, char* buf, size_t n) { snprintf(buf, n, eventMessage(e.kind), (unsigned)e.value); }
const char* eventSeverity(uint8_t s) { return s == 2 ? "critical" : (s == 1 ? "warning" : "info"); }
const char* stateName(uint8_t st) { switch (st) { case ST_STILL: return "present_still"; case ST_MOVING: return "moving"; case ST_FALL: return "fall_suspect"; default: return "absent"; } }
const char* activityName(uint8_t st) { switch (st) { case ST_STILL: return "still"; case ST_MOVING: return "walk"; case ST_FALL: return "fall"; default: return "empty"; } }
const char* sleepName(uint8_t sl) { switch (sl) { case SL_RESTING: return "resting"; case SL_ASLEEP: return "asleep"; case SL_RESTLESS: return "restless"; default: return "awake"; } }
int timelineMinutes() { return TL_MINUTES; }
bool timelineAt(int back, Minute& out, uint32_t& ep) {
  if (back < 0 || back >= TL_MINUTES) return false;
  int idx = (g_tl_idx - back + TL_MINUTES) % TL_MINUTES;
  out = g_tl[idx]; ep = g_tl_epoch[idx];
  return (out.absent + out.still + out.moving + out.fall) > 0;
}

} // namespace fusion

#endif // GS_HUB
