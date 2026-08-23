#pragma once
#include <Arduino.h>
#include "protocol.h"

// Hub-side fusion: local links + neighbours' reported links + every radar +
// every node's vital-sign report -> one room picture:
//   state        absent / present_still / moving / fall_suspect   (rules, same as hub/gsense/inference.py)
//   activity     empty / stand / sit / lie / walk / fall          (on-device decision tree, edge_model.h)
//   respiration  best bpm across nodes, with confidence           (dsp.h on each node)
//   cadence      walking rhythm (Hz) + periodicity
//   zone         node nearest to the activity, people 0 / 1 / 2+
//   sleep        resting / asleep / restless + minutes, automatic at night
//   safety       fall follow-up (breathing after a fall), abnormal breathing,
//                inactivity, armed/intrusion, node on/off
// plus an event log, a 24 h timeline and a daily summary.
namespace fusion {
  enum : uint8_t { ST_ABSENT = 0, ST_STILL = 1, ST_MOVING = 2, ST_FALL = 3 };
  enum : uint8_t { EV_PRESENCE = 0, EV_ABSENCE = 1, EV_FALL = 2, EV_LONG_STILL = 3, EV_NODE_OFF = 4, EV_NODE_ON = 5, EV_CALIBRATED = 6,
                   EV_INTRUSION = 7, EV_BREATH_ABNORMAL = 8, EV_FALL_BREATHING = 9, EV_FALL_NO_BREATH = 10, EV_SLEEP_START = 11,
                   EV_WAKE = 12, EV_BED_EXIT = 13, EV_INACTIVITY = 14, EV_ARMED = 15, EV_DISARMED = 16, EV_NO_DAY_ACTIVITY = 17, EV_COUNT = 18 };
  enum : uint8_t { SL_NONE = 0, SL_RESTING = 1, SL_ASLEEP = 2, SL_RESTLESS = 3 };
  enum : uint8_t { SLEEP_AUTO = 0, SLEEP_ON = 1, SLEEP_OFF = 2 };

  struct Thresholds {
    float    motion_on = 0.060f;
    float    motion_off = 0.035f;
    float    impulse_jerk = 0.25f;
    uint8_t  radar_presence_energy = 25;
    float    fall_window_s = 3.0f;
    float    fall_still_s = 8.0f;
    float    breath_low = 8.0f;
    float    breath_high = 26.0f;
    uint16_t inactivity_min = 120;
  };
  struct LinkView {                 // what the API shows per link
    uint8_t src_node, rx_node; bool is_ap; float motion, jerk, rate_hz; int8_t rssi; uint16_t bins; uint8_t fmt; uint32_t age_ms;
    float breath_bpm, breath_conf, cadence_hz, periodicity; uint8_t still_s;
  };
  struct NodeVital {                // per node, from gp_vital_t
    uint8_t node; float bpm, conf, snr, cadence_hz, periodicity; uint16_t still_s; uint32_t age_ms; bool valid;
  };
  struct State {
    uint8_t  state = ST_ABSENT;
    float    motion = 0, jerk = 0, presence = 0;
    uint8_t  radar_state = 0; uint16_t radar_cm = 0; float radar_stat_e = 0, radar_mov_e = 0;
    uint8_t  n_links = 0, n_radars = 0, nodes_online = 0;
    uint32_t t_ms = 0;
    bool     alert = false;         // fall / intrusion not yet acknowledged
    // v0.5
    uint8_t  activity = 0; float activity_conf = 0;          // edge model class (edge::CLS_*)
    float    breath_bpm = 0, breath_conf = 0; uint8_t breath_node = 0;
    float    cadence_hz = 0, periodicity = 0;
    uint8_t  zone_node = 0; float zone_score = 0;
    uint8_t  people = 0;
    uint8_t  sleep_state = SL_NONE; uint16_t sleep_min = 0; uint32_t sleep_start_epoch = 0;
    bool     armed = false, intrusion = false, night = false, sleep_tracking = false;
    uint32_t still_s = 0;           // seconds since the room last moved (0 while moving)
    uint16_t inactivity_min = 0;    // minutes present without moving
    // v0.7
    uint8_t  n_links_moving = 0;    // links whose motion index is above motion_on (agreement count)
    uint8_t  cal_source = 0;        // 0 defaults, 1 button/API, 2 automatic (radar saw nobody)
    uint32_t cal_epoch = 0;         // when the baseline was last set (unix s, 0 = uptime only)
    uint16_t empty_s = 0;           // seconds every radar has reported "nobody" (auto-calibration progress)
  };
  struct Event { uint16_t id; uint32_t epoch; uint32_t ms; uint8_t kind; uint8_t severity; uint8_t node; bool ack; uint16_t value; };
  struct Minute { uint8_t absent, still, moving, fall; };
  struct Summary {                  // since local midnight (or boot without NTP)
    uint32_t day_epoch; uint32_t present_s, moving_s, still_s, sleep_s; uint16_t falls, events, wakeups;
    uint32_t first_presence_epoch, last_motion_epoch; float mean_bpm; uint16_t bpm_samples;
  };

  void          begin();
  void          step(uint32_t now_ms, uint8_t my_node_id, const gp_radar_t* my_radar, bool my_radar_ok);
  void          setMyVital(const gp_vital_t& v, uint32_t now_ms);     // the hub's own links (links::fillVital)
  const State&  state();
  Thresholds&   th();
  bool          calibrate();                        // empty-room baseline from the last 10 s (button / API)
  float         baseline();
  // v0.7 radar-guided auto-calibration (runs inside step()): while every radar reports
  // "nobody" for AUTOCAL_EMPTY_S, the CSI motion seen meanwhile becomes the baseline.
  typedef void (*cal_cb_t)(float motion_on, float motion_off, float baseline, bool automatic);
  void          onCalibrated(cal_cb_t cb);          // hub saves the numbers (NVS) so they survive a reboot
  void          setThresholds(float motion_on, float motion_off, float baseline, uint8_t source);   // restore at boot
  int           linkCount(); const LinkView* link(int i);
  int           vitalCount(); const NodeVital* vital(int i);
  float         nodeActivity(uint8_t node);         // 0..~3, for the zone view
  int           eventCount(); const Event* event(int i);   // 0 = newest
  bool          ackEvent(uint16_t id);
  const char*   eventMessage(uint8_t kind);
  const char*   eventKind(uint8_t kind);            // API string
  void          eventText(const Event& e, char* buf, size_t n);   // message with the value filled in
  const char*   eventSeverity(uint8_t sev);
  const char*   stateName(uint8_t st);
  const char*   activityName(uint8_t st);           // coarse name from the state
  const char*   sleepName(uint8_t sl);
  int           timelineMinutes(); bool timelineAt(int minutes_back, Minute& out, uint32_t& minute_epoch);
  uint32_t      epochNow();                         // unix seconds or 0 when NTP not synced
  // controls
  void          setArmed(bool on, uint32_t now_ms); bool armed();
  void          setSleepMode(uint8_t mode); uint8_t sleepMode();
  void          setZoneName(uint8_t node, const char* name); const char* zoneName(uint8_t node);
  const Summary& summary();
  const char*   modelName();
}
