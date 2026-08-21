#pragma once
#include <Arduino.h>
#include "protocol.h"

// Per-link incremental CSI features, computed on the node itself so that only
// a few bytes per link per half-second have to travel to the hub.
//
//   motion      : mean over the informative subcarriers of  std(|H|) / mean(|H|)
//                 (2 s exponential window)  -- the number the room state hinges on
//   jerk        : largest frame-to-frame change of the normalised amplitude inside
//                 the last hop  -- impulsive motion (a fall starts with one)
//   rate_hz     : sounding frames actually received (link quality)
//   v0.5 vitals (dsp.h):
//   breath_bpm  : respiration rate from the 0.1-0.6 Hz line of the amplitude
//                 series of 8 subcarrier groups, only after >= 20 s of stillness
//   cadence_hz  : dominant frequency of the motion envelope (0.5-4 Hz): walking
//                 rhythm / waving; periodicity = how rhythmic (0..1)
//   still_ms    : time since this link last saw motion above BREATH_MOTION_MAX
namespace links {
  struct Feat {
    bool     used;
    uint8_t  src_node;        // 0 when the transmitter is the AP
    bool     is_ap;
    uint8_t  mac[6];
    uint16_t bins;
    uint8_t  fmt;
    float    motion;          // latest (updated every tick)
    float    jerk;            // max over the last hop, reset by takeHop()
    float    rate_hz;
    int8_t   rssi;
    uint32_t last_ms;
    uint32_t count;
    // vitals
    float    breath_bpm;      // 0 when no confident estimate
    float    breath_conf;     // 0..1
    float    breath_snr;
    int8_t   breath_group;    // subcarrier group the estimate came from (-1 none)
    float    cadence_hz;      // 0 when motion is not periodic
    float    periodicity;     // 0..1
    uint32_t still_since_ms;  // millis() when the link was last "not still"
    uint32_t breath_ms;       // millis() of the last breath estimate
  };

  void        begin();
  void        onPacket(const gp_header_t& h, const int8_t* iq, uint16_t len);  // loop context
  void        tick(uint32_t now_ms);          // every ~250 ms: rates, bin selection, motion, vitals
  int         count();                        // live links (seen < 3 s ago)
  const Feat* get(int i);                     // i in [0, MAX_LINKS)
  float       maxMotion();
  float       maxJerk();
  void        resetHop();                     // clears the per-hop jerk maxima
  int         maxLinks();
  // node-level vitals summary (best link by breathing SNR; max cadence by periodicity)
  void        fillVital(gp_vital_t& v, uint8_t node_id, uint32_t now_ms);
}
