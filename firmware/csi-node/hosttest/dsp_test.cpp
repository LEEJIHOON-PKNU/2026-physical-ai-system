// Host-side unit test for dsp.h (no hardware needed):
//   c++ -std=c++17 -O2 -I.. dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
#include "../dsp.h"
#include <cstdio>
#include <cstdlib>
#include <random>

static float g_re[dsp::FFT_N], g_im[dsp::FFT_N];
static int fails = 0;
#define CHECK(cond, ...) do { if (!(cond)) { fails++; printf("  FAIL: " __VA_ARGS__); printf("\n"); } else { printf("  ok:   " __VA_ARGS__); printf("\n"); } } while (0)

// Simulated link: 8 groups of normalised amplitude around 1.0; one group carries a
// breathing oscillation (amplitude a_breath), all groups carry white noise sigma.
static dsp::BreathEstimator::Result run_breath(float bpm, float a_breath, float sigma, int seconds, unsigned seed = 1) {
  std::mt19937 rng(seed); std::normal_distribution<float> nz(0.f, sigma);
  dsp::BreathEstimator est;
  const float fs = dsp::BreathEstimator::FS_HZ;
  for (int i = 0; i < seconds * (int)fs; i++) {
    float t = i / fs, v[dsp::BreathEstimator::K];
    for (int g = 0; g < dsp::BreathEstimator::K; g++) v[g] = 1.0f + nz(rng) + (g == 3 ? a_breath * sinf(2 * 3.14159265f * bpm / 60.0f * t) : 0.f);
    est.push(v);
  }
  return est.estimate(g_re, g_im);
}

static dsp::CadenceEstimator::Result run_cadence(float step_hz, float burst, float sigma, unsigned seed = 2) {
  std::mt19937 rng(seed); std::normal_distribution<float> nz(0.f, sigma);
  dsp::CadenceEstimator est;
  const float fs = dsp::CadenceEstimator::FS_HZ;
  for (int i = 0; i < 200; i++) {
    float t = i / fs;
    // walking: envelope = rectified sinusoid (each step a burst) + noise
    float s = step_hz > 0 ? burst * fabsf(sinf(3.14159265f * step_hz * t)) : 0.f;
    est.push(0.05f + s + fabsf(nz(rng)));
  }
  return est.estimate(g_re, g_im);
}

int main() {
  printf("fft sanity\n");
  {
    const int n = 64; float re[n], im[n];
    for (int i = 0; i < n; i++) { re[i] = cosf(2 * 3.14159265f * 5 * i / n); im[i] = 0; }
    dsp::fft(re, im, n);
    int best = 0; float bp = 0; for (int k = 1; k < n / 2; k++) { float p = re[k] * re[k] + im[k] * im[k]; if (p > bp) { bp = p; best = k; } }
    CHECK(best == 5, "5-cycle tone lands in bin 5 (got %d)", best);
  }
  printf("band_peak\n");
  {
    const int n = 300; static float x[n];
    for (int i = 0; i < n; i++) x[i] = 3.0f + 0.001f * i + 0.2f * sinf(2 * 3.14159265f * 0.25f * i / 10.0f);   // 0.25 Hz = 15 bpm + drift
    auto p = dsp::band_peak(x, n, 10.0f, 0.1f, 0.6f, g_re, g_im);
    CHECK(p.valid && fabsf(p.freq_hz - 0.25f) < 0.02f, "0.25 Hz line found at %.3f Hz (snr %.1f)", p.freq_hz, p.snr);
  }
  printf("breathing (10 Hz, 30 s, 15 bpm, 8 groups)\n");
  {
    auto r = run_breath(15.0f, 0.20f, 0.05f, 30);
    CHECK(r.valid && fabsf(r.bpm - 15.0f) < 1.0f, "clean: %.1f bpm conf %.2f snr %.1f group %d", r.bpm, r.conf, r.snr, r.group);
    r = run_breath(12.0f, 0.10f, 0.10f, 30);
    CHECK(r.valid && fabsf(r.bpm - 12.0f) < 1.2f, "noisy (amp 0.10, sigma 0.10): %.1f bpm conf %.2f snr %.1f", r.bpm, r.conf, r.snr);
    r = run_breath(24.0f, 0.08f, 0.10f, 30);
    CHECK(r.valid && fabsf(r.bpm - 24.0f) < 1.5f, "fast breathing 24 bpm: %.1f bpm conf %.2f snr %.1f", r.bpm, r.conf, r.snr);
    r = run_breath(15.0f, 0.00f, 0.10f, 30);
    CHECK(!r.valid, "pure noise is rejected (conf %.2f snr %.1f)", r.conf, r.snr);
    r = run_breath(15.0f, 0.20f, 0.05f, 15);
    CHECK(!r.valid && r.samples == 150, "needs 20 s of samples first (has %d)", r.samples);
  }
  printf("gait cadence (25 Hz envelope)\n");
  {
    auto c = run_cadence(1.8f, 0.5f, 0.05f);
    CHECK(c.valid && fabsf(c.hz - 1.8f) < 0.25f, "1.8 Hz steps: %.2f Hz periodicity %.2f snr %.1f", c.hz, c.periodicity, c.snr);
    c = run_cadence(2.4f, 0.3f, 0.08f);
    CHECK(c.valid && fabsf(c.hz - 2.4f) < 0.3f, "2.4 Hz steps: %.2f Hz periodicity %.2f snr %.1f", c.hz, c.periodicity, c.snr);
    c = run_cadence(0.0f, 0.0f, 0.10f);
    CHECK(!c.valid, "random motion has low periodicity (%.2f, snr %.1f)", c.periodicity, c.snr);
  }
  printf("%s (%d failures)\n", fails ? "DSP TEST FAILED" : "DSP TEST OK", fails);
  return fails ? 1 : 0;
}
