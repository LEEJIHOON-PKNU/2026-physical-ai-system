#pragma once
// ---------------------------------------------------------------------------
// Small, dependency-free DSP used by the node for vital signs and gait.
// Pure C++ (no Arduino.h) so it compiles and is unit-tested on a laptop:
//     c++ -std=c++17 -O2 hosttest/dsp_test.cpp -o /tmp/dsp_test && /tmp/dsp_test
//
//   fft()            in-place radix-2 complex FFT (N power of two, <= FFT_N)
//   band_peak()      strongest spectral line of a short series inside a band,
//                    with the SNR against the band's median power
//   BreathEstimator  10 Hz amplitude series of K subcarrier groups, 32 s ring,
//                    respiration rate 6-36 bpm when the link is still
//   CadenceEstimator 25 Hz motion-envelope series, 5 s ring, step frequency
//                    0.5-4 Hz + periodicity (walking rhythm, waving)
// ---------------------------------------------------------------------------
#include <stdint.h>
#include <math.h>
#include <string.h>

namespace dsp {

constexpr int FFT_N = 512;

inline void fft(float* re, float* im, int n) {
  // bit reversal
  for (int i = 1, j = 0; i < n; i++) {
    int bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { float t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
  }
  for (int len = 2; len <= n; len <<= 1) {
    float ang = -2.0f * 3.14159265358979f / len;
    float wr = cosf(ang), wi = sinf(ang);
    for (int i = 0; i < n; i += len) {
      float cr = 1.0f, ci = 0.0f;
      for (int k = 0; k < len / 2; k++) {
        int a = i + k, b = i + k + len / 2;
        float tr = re[b] * cr - im[b] * ci, ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti;
        re[a] += tr;        im[a] += ti;
        float ncr = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = ncr;
      }
    }
  }
}

struct PeakResult { float freq_hz = 0; float snr = 0; float power = 0; bool valid = false; };

// x[n] sampled at fs.  Mean + linear trend removed, Hann window, zero-padded to
// nfft (power of two <= FFT_N), magnitude spectrum, strongest bin in [fmin,fmax]
// refined by parabolic interpolation.  snr = peak / median of the other band bins.
inline PeakResult band_peak(const float* x, int n, float fs, float fmin, float fmax,
                            float* re, float* im, int nfft = FFT_N) {
  PeakResult r;
  if (n < 16 || nfft < 32 || nfft > FFT_N || fs <= 0) return r;
  // detrend: least squares line
  double sx = 0, sy = 0, sxx = 0, sxy = 0;
  for (int i = 0; i < n; i++) { sx += i; sy += x[i]; sxx += (double)i * i; sxy += (double)i * x[i]; }
  double den = n * sxx - sx * sx;
  double slope = den != 0 ? (n * sxy - sx * sy) / den : 0, icpt = (sy - slope * sx) / n;
  for (int i = 0; i < n; i++) {
    float w = 0.5f - 0.5f * cosf(2.0f * 3.14159265358979f * i / (n - 1));
    re[i] = (float)((x[i] - (icpt + slope * i)) * w); im[i] = 0;
  }
  for (int i = n; i < nfft; i++) { re[i] = 0; im[i] = 0; }
  fft(re, im, nfft);
  int k0 = (int)ceilf(fmin * nfft / fs), k1 = (int)floorf(fmax * nfft / fs);
  if (k0 < 1) k0 = 1; if (k1 > nfft / 2 - 1) k1 = nfft / 2 - 1; if (k1 - k0 < 4) return r;
  static float pw[FFT_N / 2];
  int best = k0; float bestp = -1;
  for (int k = k0; k <= k1; k++) { pw[k] = re[k] * re[k] + im[k] * im[k]; if (pw[k] > bestp) { bestp = pw[k]; best = k; } }
  // median of the band excluding +-2 bins around the peak (insertion sort on a small copy)
  static float tmp[FFT_N / 2]; int m = 0;
  for (int k = k0; k <= k1; k++) if (k < best - 2 || k > best + 2) tmp[m++] = pw[k];
  if (m < 3) return r;
  for (int i = 1; i < m; i++) { float v = tmp[i]; int j = i - 1; while (j >= 0 && tmp[j] > v) { tmp[j + 1] = tmp[j]; j--; } tmp[j + 1] = v; }
  float med = tmp[m / 2]; if (med < 1e-12f) med = 1e-12f;
  // parabolic interpolation of the peak position
  float delta = 0;
  if (best > k0 && best < k1) {
    float a = pw[best - 1], b = pw[best], c = pw[best + 1]; float d = a - 2 * b + c;
    if (fabsf(d) > 1e-12f) delta = 0.5f * (a - c) / d;
  }
  r.freq_hz = (best + delta) * fs / nfft; r.power = bestp; r.snr = bestp / med; r.valid = true;
  return r;
}

// ---------------------------------------------------------------------------
// Respiration: K parallel series at FS_HZ, a ring of N samples each (int16,
// amplitude x SCALE).  The caller pushes one sample per slot; `estimate()` is
// cheap enough to run every few seconds on the ESP32-C6.
// ---------------------------------------------------------------------------
class BreathEstimator {
 public:
  static constexpr int K = 8;            // subcarrier groups tracked
  static constexpr int N = 320;          // 32 s at 10 Hz
  static constexpr float FS_HZ = 10.0f;
  static constexpr float FMIN = 0.10f;   // 6 bpm
  static constexpr float FMAX = 0.60f;   // 36 bpm
  static constexpr float SCALE = 256.0f;
  static constexpr int MIN_SAMPLES = 200; // 20 s of stillness before the first estimate

  struct Result { float bpm = 0; float conf = 0; float snr = 0; int group = -1; int samples = 0; bool valid = false; };

  BreathEstimator() { reset(); }
  void reset() { memset(ring_, 0, sizeof(ring_)); head_ = 0; filled_ = 0; valid_ = 0; }
  // motion burst: keep the history but mark everything before it as unusable
  void invalidate() { valid_ = 0; }
  void push(const float* v /* K values, normalised amplitude ~1.0 */) {
    for (int g = 0; g < K; g++) { float s = v[g] * SCALE; if (s > 32000) s = 32000; if (s < -32000) s = -32000; ring_[g][head_] = (int16_t)s; }
    head_ = (head_ + 1) % N; if (filled_ < N) filled_++; if (valid_ < N) valid_++;
  }
  int validSamples() const { return valid_; }

  Result estimate(float* re, float* im) const {
    Result out; out.samples = valid_;
    int n = valid_ < N ? valid_ : N;
    if (n < MIN_SAMPLES) return out;
    static float x[N];
    for (int g = 0; g < K; g++) {
      int start = (head_ - n + N) % N;
      for (int i = 0; i < n; i++) x[i] = ring_[g][(start + i) % N] / SCALE;
      PeakResult p = band_peak(x, n, FS_HZ, FMIN, FMAX, re, im, FFT_N);
      if (!p.valid) continue;
      if (p.snr > out.snr) { out.snr = p.snr; out.bpm = p.freq_hz * 60.0f; out.group = g; }
    }
    if (out.group < 0) return out;
    // The max over K groups x ~27 band bins of white noise reaches snr ~8, so the
    // scale starts there: snr 8 -> 0 %, snr 24 -> 100 % (see hosttest/dsp_test.cpp).
    float c = (out.snr - 8.0f) / 16.0f; if (c < 0) c = 0; if (c > 1) c = 1;
    out.conf = c; out.valid = c >= 0.25f;
    return out;
  }

 private:
  int16_t ring_[K][N];
  int head_, filled_, valid_;
};

// ---------------------------------------------------------------------------
// Gait cadence: one series (motion envelope = mean |d amplitude| per frame,
// averaged into 40 ms slots = 25 Hz), 128-sample ring (5.1 s).
// ---------------------------------------------------------------------------
class CadenceEstimator {
 public:
  static constexpr int N = 128;
  static constexpr float FS_HZ = 25.0f;
  static constexpr float FMIN = 0.5f;
  static constexpr float FMAX = 4.0f;
  struct Result { float hz = 0; float periodicity = 0; float snr = 0; bool valid = false; };

  CadenceEstimator() { reset(); }
  void reset() { memset(ring_, 0, sizeof(ring_)); head_ = 0; filled_ = 0; }
  void push(float v) { ring_[head_] = v; head_ = (head_ + 1) % N; if (filled_ < N) filled_++; }
  int filled() const { return filled_; }

  Result estimate(float* re, float* im) const {
    Result out;
    if (filled_ < N) return out;
    static float x[N];
    int start = head_;                                  // ring full: head_ is the oldest
    for (int i = 0; i < N; i++) x[i] = ring_[(start + i) % N];
    PeakResult p = band_peak(x, N, FS_HZ, FMIN, FMAX, re, im, 256);
    if (!p.valid) return out;
    out.hz = p.freq_hz; out.snr = p.snr;
    float c = (p.snr - 4.0f) / 12.0f; if (c < 0) c = 0; if (c > 1) c = 1;  // snr 4 -> 0, 16 -> 1 (noise max ~5)
    out.periodicity = c; out.valid = c >= 0.35f;
    return out;
  }

 private:
  float ring_[N];
  int head_, filled_;
};

} // namespace dsp
