#pragma once
// ---------------------------------------------------------------------------
// On-device activity classifier: a decision tree exported by ml/gsense_ml/train.py
// (--export-c) into model_params.h.  The hub evaluates it every hop on the fused
// feature vector below, so the activity label (empty / still / walk / run / lie /
// sit / fall) comes from data the team collected (manual labelling), not only
// from hand-written thresholds.  A placeholder tree ships in model_params.h so
// the firmware builds before any data exists.
//
// Feature order is part of the contract with the trainer (EDGE_FEATURES in
// ml/gsense_ml/train.py):
//   0 motion        max CSI motion index over live links
//   1 jerk          max frame-to-frame delta
//   2 cadence_hz    dominant motion-envelope frequency (0 when not periodic)
//   3 periodicity   0..1 rhythm strength
//   4 radar_state   0 none 1 moving 2 still 3 both
//   5 radar_mov_e   0..100
//   6 radar_stat_e  0..100
//   7 radar_m       detect distance in metres
//   8 breath_conf   0..1
//   9 still_min     minutes without motion (capped 60)
// ---------------------------------------------------------------------------
#include <stdint.h>
#include "model_params.h"

namespace edge {
  enum : uint8_t { CLS_EMPTY = 0, CLS_STILL = 1, CLS_WALK = 2, CLS_RUN = 3, CLS_LIE = 4, CLS_SIT = 5, CLS_FALL = 6, CLS_COUNT = 7 };
  constexpr int N_FEATURES = 10;

  inline const char* className(uint8_t c) {
    switch (c) { case CLS_STILL: return "still"; case CLS_WALK: return "walk"; case CLS_RUN: return "run";
                 case CLS_LIE: return "lie"; case CLS_SIT: return "sit"; case CLS_FALL: return "fall"; default: return "empty"; }
  }

  // Returns the class; *conf receives the leaf purity (0..1).
  inline uint8_t predict(const float* f, float* conf) {
    int node = 0, guard = 0;
    while (MODEL_LEFT[node] >= 0 && guard++ < 256) {
      node = (f[MODEL_FEAT[node]] <= MODEL_THR[node]) ? MODEL_LEFT[node] : MODEL_RIGHT[node];
    }
    if (conf) *conf = MODEL_PURITY[node] / 255.0f;
    return MODEL_CLASS[node];
  }
}
