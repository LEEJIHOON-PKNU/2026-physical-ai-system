#include "link_engine.h"
#include "config.h"
#include "dsp.h"
#include <math.h>
#include <string.h>

#ifndef BREATH_MOTION_MAX
#define BREATH_MOTION_MAX 0.05f        // link motion above this = not still enough for breathing
#endif
#ifndef BREATH_STILL_MS
#define BREATH_STILL_MS 20000          // stillness required before the first estimate
#endif

namespace {

constexpr int MAX_LINKS = 6;
constexpr int MAX_BINS  = 256;
constexpr int WARMUP    = 25;
constexpr uint32_t LINK_TIMEOUT_MS = 3000;
constexpr int NGRP = dsp::BreathEstimator::K;

struct Link {
  links::Feat f;
  float    mean[MAX_BINS];
  float    var[MAX_BINS];
  float    inv[MAX_BINS];       // 1/mean, refreshed at tick
  int16_t  prev[MAX_BINS];
  uint8_t  sel[MAX_BINS];       // selected bin indices, ascending
  uint16_t n_sel;
  uint16_t n_pkts_warm;
  float    alpha;
  uint32_t win_pkts;
  uint32_t win_start_ms;
  uint32_t last_sel_ms;
  float    jerk_hop;
  // vitals
  dsp::BreathEstimator  breath;
  dsp::CadenceEstimator cadence;
  float    grp_sum[NGRP]; uint16_t grp_cnt[NGRP]; float grp_last[NGRP];
  uint32_t slot10;              // last 100 ms slot index pushed
  float    env_sum; uint16_t env_cnt; float env_last;
  uint32_t slot25;              // last 40 ms slot index pushed
  uint32_t last_cad_ms;
};

Link g_links[MAX_LINKS];
static float g_re[dsp::FFT_N], g_im[dsp::FFT_N];   // FFT scratch shared by all links

inline int amp_of(int8_t im, int8_t re) {
  int a = re < 0 ? -re : re, b = im < 0 ? -im : im;
  int mx = a > b ? a : b, mn = a > b ? b : a;
  return mx + (mn * 3) / 8;                       // alpha-max beta-min |H| (~3 % error)
}

Link* find_or_alloc(const gp_header_t& h, uint32_t now) {
  Link* oldest = nullptr;
  for (auto& L : g_links) {
    if (L.f.used && memcmp(L.f.mac, h.src_mac, 6) == 0) return &L;
  }
  for (auto& L : g_links) if (!L.f.used) { oldest = &L; break; }
  if (!oldest) {                                   // evict the stalest
    for (auto& L : g_links) if (!oldest || L.f.last_ms < oldest->f.last_ms) oldest = &L;
    if (now - oldest->f.last_ms < LINK_TIMEOUT_MS) return nullptr;
  }
  memset(oldest, 0, sizeof(Link));
  oldest->breath.reset(); oldest->cadence.reset();
  oldest->f.used = true;
  memcpy(oldest->f.mac, h.src_mac, 6);
  oldest->f.src_node = h.src_node_id;
  oldest->f.is_ap = (h.flags & GP_FLAG_SRC_IS_AP) != 0;
  oldest->f.breath_group = -1;
  oldest->alpha = 0.01f;
  oldest->win_start_ms = now;
  oldest->f.still_since_ms = now;
  for (int g = 0; g < NGRP; g++) oldest->grp_last[g] = 1.0f;
  return oldest;
}

void select_bins(Link& L) {
  // NBVI-style: keep the half of the bins with the largest std/mean, after
  // discarding guard/null bins whose mean amplitude is tiny.
  float maxmean = 0;
  for (int k = 0; k < L.f.bins; k++) if (L.mean[k] > maxmean) maxmean = L.mean[k];
  float floor_ = maxmean * 0.05f + 1e-3f;
  static float score[MAX_BINS];
  static uint8_t idx[MAX_BINS];
  int n = 0;
  for (int k = 0; k < L.f.bins; k++) {
    if (L.mean[k] <= floor_) continue;
    L.inv[k] = 1.0f / L.mean[k];
    score[n] = sqrtf(L.var[k]) * L.inv[k];
    idx[n] = k; n++;
  }
  if (n == 0) { L.n_sel = 0; return; }
  int keep = n / 2; if (keep < 4) keep = n < 4 ? n : 4;
  // partial selection sort of the top `keep` scores (n <= 256, keep <= 128)
  for (int i = 0; i < keep; i++) {
    int best = i;
    for (int j = i + 1; j < n; j++) if (score[j] > score[best]) best = j;
    float ts = score[i]; score[i] = score[best]; score[best] = ts;
    uint8_t ti = idx[i]; idx[i] = idx[best]; idx[best] = ti;
  }
  // ascending bin order so the 8 breathing groups are contiguous in frequency
  for (int i = 1; i < keep; i++) { uint8_t v = idx[i]; int j = i - 1; while (j >= 0 && idx[j] > v) { idx[j + 1] = idx[j]; j--; } idx[j + 1] = v; }
  L.n_sel = keep;
  memcpy(L.sel, idx, keep);
}

inline void push_breath_slot(Link& L) {
  float v[NGRP];
  for (int g = 0; g < NGRP; g++) { if (L.grp_cnt[g]) L.grp_last[g] = L.grp_sum[g] / L.grp_cnt[g]; v[g] = L.grp_last[g]; L.grp_sum[g] = 0; L.grp_cnt[g] = 0; }
  L.breath.push(v);
}
inline void push_env_slot(Link& L) {
  if (L.env_cnt) L.env_last = L.env_sum / L.env_cnt;
  L.cadence.push(L.env_last); L.env_sum = 0; L.env_cnt = 0;
}
// time-align the slot rings even when frames are missing (max 5 catch-up slots)
void catch_up(Link& L, uint32_t now) {
  uint32_t s10 = now / 100, s25 = now / 40;
  for (int i = 0; i < 5 && L.slot10 && s10 > L.slot10; i++) { push_breath_slot(L); L.slot10++; }
  if (s10 > L.slot10) L.slot10 = s10;
  for (int i = 0; i < 5 && L.slot25 && s25 > L.slot25; i++) { push_env_slot(L); L.slot25++; }
  if (s25 > L.slot25) L.slot25 = s25;
}

} // namespace

namespace links {

void begin() { memset(g_links, 0, sizeof(g_links)); for (auto& L : g_links) { L.breath.reset(); L.cadence.reset(); } }
int maxLinks() { return MAX_LINKS; }

void onPacket(const gp_header_t& h, const int8_t* iq, uint16_t len) {
  uint32_t now = millis();
  Link* Lp = find_or_alloc(h, now);
  if (Lp) {                                        // v0.7: a sensor's id can be assigned after its link exists
    Lp->f.src_node = h.src_node_id;
    Lp->f.is_ap = (h.flags & GP_FLAG_SRC_IS_AP) != 0;
  }
  if (!Lp) return;
  Link& L = *Lp;
  uint16_t bins = len / 2; if (bins > MAX_BINS) bins = MAX_BINS;
  if (h.flags & GP_FLAG_FIRST_WORD_INVALID) { iq += 4; if (bins >= 2) bins -= 2; }
  if (L.f.bins != bins) {                          // PHY format changed: restart statistics
    L.f.bins = bins; L.n_pkts_warm = 0; L.n_sel = 0; L.breath.reset(); L.cadence.reset();
  }
  L.f.fmt = h.bb_format; L.f.rssi = h.rssi; L.f.last_ms = now; L.f.count++;
  L.win_pkts++;

  if (L.n_pkts_warm < WARMUP) {                    // seed the EWMA with plain averages
    L.n_pkts_warm++;
    float w = 1.0f / L.n_pkts_warm;
    for (int k = 0; k < bins; k++) {
      int a = amp_of(iq[2 * k], iq[2 * k + 1]);
      L.mean[k] += (a - L.mean[k]) * w;
      L.prev[k] = a;
    }
    return;
  }
  float alpha = L.alpha, beta = 1.0f - alpha;
  static int16_t cur[MAX_BINS];
  for (int k = 0; k < bins; k++) cur[k] = amp_of(iq[2 * k], iq[2 * k + 1]);
  // jerk: mean over the informative bins of |a(t) - a(t-1)| / mean  (impulse detector)
  if (L.n_sel) {
    float jd = 0;
    for (int i = 0; i < L.n_sel; i++) { int k = L.sel[i]; int d = cur[k] - L.prev[k]; jd += (d < 0 ? -d : d) * L.inv[k]; }
    jd /= L.n_sel;
    if (jd > L.jerk_hop) L.jerk_hop = jd;
    // motion envelope (25 Hz slots) for the cadence estimator
    catch_up(L, now);
    L.env_sum += jd; L.env_cnt++;
    // normalised amplitude of 8 contiguous subcarrier groups (10 Hz slots) for breathing
    int per = L.n_sel / NGRP; if (per < 1) per = 1;
    for (int g = 0; g < NGRP; g++) {
      int i0 = g * per, i1 = (g == NGRP - 1) ? L.n_sel : i0 + per; if (i0 >= L.n_sel) break;
      float s = 0; for (int i = i0; i < i1; i++) { int k = L.sel[i]; s += cur[k] * L.inv[k]; }
      L.grp_sum[g] += s / (i1 - i0); L.grp_cnt[g]++;
    }
  }
  for (int k = 0; k < bins; k++) {
    float d = cur[k] - L.mean[k];
    L.mean[k] += alpha * d;
    L.var[k] = beta * (L.var[k] + alpha * d * d);
    L.prev[k] = cur[k];
  }
}

void tick(uint32_t now) {
  for (auto& L : g_links) {
    if (!L.f.used) continue;
    if (now - L.f.last_ms > LINK_TIMEOUT_MS * 5) { L.f.used = false; continue; }
    // packet rate over a 2 s window
    if (now - L.win_start_ms >= 2000) {
      L.f.rate_hz = L.win_pkts * 1000.0f / (now - L.win_start_ms);
      L.win_pkts = 0; L.win_start_ms = now;
      float a = 1.0f / (L.f.rate_hz * 2.0f + 1.0f);
      if (a < 0.004f) a = 0.004f; if (a > 0.1f) a = 0.1f;
      L.alpha = a;
    }
    if (L.n_pkts_warm < WARMUP) continue;
    if (now - L.last_sel_ms >= 1000 || L.n_sel == 0) { select_bins(L); L.last_sel_ms = now; }
    float m = 0;
    for (int i = 0; i < L.n_sel; i++) { int k = L.sel[i]; m += sqrtf(L.var[k]) * L.inv[k]; }
    L.f.motion = L.n_sel ? m / L.n_sel : 0;
    L.f.jerk = L.jerk_hop;
    catch_up(L, now);
    // stillness gate for respiration
    if (L.f.motion > BREATH_MOTION_MAX) { L.f.still_since_ms = now; L.breath.invalidate(); if (L.f.breath_bpm) { L.f.breath_bpm = 0; L.f.breath_conf = 0; L.f.breath_group = -1; } }
    // cadence every second (5 s ring)
    if (now - L.last_cad_ms >= 1000) {
      L.last_cad_ms = now;
      if (L.f.motion > BREATH_MOTION_MAX * 0.6f) {
        dsp::CadenceEstimator::Result c = L.cadence.estimate(g_re, g_im);
        L.f.cadence_hz = c.valid ? c.hz : 0; L.f.periodicity = c.periodicity;
      } else { L.f.cadence_hz = 0; L.f.periodicity = 0; }
    }
    // respiration every 5 s once the link has been still for BREATH_STILL_MS
    if (now - L.f.breath_ms >= 5000 && now - L.f.still_since_ms >= BREATH_STILL_MS) {
      L.f.breath_ms = now;
      dsp::BreathEstimator::Result r = L.breath.estimate(g_re, g_im);
      L.f.breath_snr = r.snr; L.f.breath_conf = r.conf; L.f.breath_group = r.group;
      L.f.breath_bpm = r.valid ? r.bpm : 0;
    }
  }
}

int count() {
  uint32_t now = millis(); int n = 0;
  for (auto& L : g_links) if (L.f.used && now - L.f.last_ms < LINK_TIMEOUT_MS && L.n_pkts_warm >= WARMUP) n++;
  return n;
}
const Feat* get(int i) { return (i >= 0 && i < MAX_LINKS) ? &g_links[i].f : nullptr; }
float maxMotion() { float m = 0; uint32_t now = millis(); for (auto& L : g_links) if (L.f.used && now - L.f.last_ms < LINK_TIMEOUT_MS && L.f.motion > m) m = L.f.motion; return m; }
float maxJerk() { float m = 0; uint32_t now = millis(); for (auto& L : g_links) if (L.f.used && now - L.f.last_ms < LINK_TIMEOUT_MS && L.f.jerk > m) m = L.f.jerk; return m; }
void resetHop() { for (auto& L : g_links) { L.jerk_hop = 0; } }

void fillVital(gp_vital_t& v, uint8_t node_id, uint32_t now) {
  memset(&v, 0, sizeof(v));
  v.magic[0] = 'G'; v.magic[1] = EN_VITAL; v.node_id = node_id; v.node_ms = now;
  float best_snr = 0, best_per = 0; uint32_t min_still = 0xFFFFFFFF; bool any = false;
  for (int i = 0; i < MAX_LINKS && v.n < GP_MAX_FEAT_LINKS; i++) {
    const Feat& f = g_links[i].f;
    if (!f.used || now - f.last_ms > LINK_TIMEOUT_MS || g_links[i].n_pkts_warm < WARMUP) continue;
    gp_linkvital_t& lv = v.links[v.n];
    lv.src_node = f.is_ap ? 0 : f.src_node;
    lv.bpm_x2 = (uint8_t)fminf(255.0f, f.breath_bpm * 2.0f); lv.conf = (uint8_t)(f.breath_conf * 100); lv.snr_x4 = (uint8_t)fminf(255.0f, f.breath_snr * 4.0f);
    lv.cadence_e2 = (uint16_t)fminf(65535.0f, f.cadence_hz * 100.0f); lv.periodicity = (uint8_t)(f.periodicity * 100);
    uint32_t still = now - f.still_since_ms; lv.still_s = (uint8_t)(still / 1000 > 255 ? 255 : still / 1000);
    if (still < min_still) min_still = still;
    if (f.breath_bpm > 0 && f.breath_snr > best_snr) { best_snr = f.breath_snr; v.best_link = v.n; v.bpm_x2 = lv.bpm_x2; v.conf = lv.conf; v.snr_x4 = lv.snr_x4; }
    if (f.cadence_hz > 0 && f.periodicity > best_per) { best_per = f.periodicity; v.cadence_e2 = lv.cadence_e2; v.periodicity = lv.periodicity; }
    any = true; v.n++;
  }
  v.still_s = any ? (uint8_t)(min_still / 1000 > 255 ? 255 : min_still / 1000) : 0;
}

} // namespace links
