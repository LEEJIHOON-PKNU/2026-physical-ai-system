#pragma once
// ---------------------------------------------------------------------------
// Wire formats.  Two transports:
//   * UDP  node -> lab station (laptop, only while recording): gp_header_t + payload
//   * ESP-NOW node <-> node: sounding probes, HELLO (election), FEAT (features to
//     the hub), CMD (hub -> nodes), STATE (hub broadcast).  Magic 'G' + type char.
// Every struct is packed little-endian and size-checked; hub/gsense/protocol.py
// mirrors the UDP side byte for byte.
// ---------------------------------------------------------------------------
#include <stdint.h>

// Age of a millis() timestamp.  Timestamps written by the Wi-Fi task (recv callbacks)
// can be a few ms *newer* than the 'now' captured at the top of loop(); an unsigned
// 'now - t' then wraps to ~4e9 and a fresh peer looks dead.  Clamp at 0 instead.
static inline uint32_t gp_age_ms(uint32_t now, uint32_t t) { int32_t d = (int32_t)(now - t); return d < 0 ? 0 : (uint32_t)d; }

#define GP_MAGIC0   'G'
#define GP_MAGIC1   'S'
#define GP_VERSION  1

enum : uint8_t { GP_TYPE_CSI = 1, GP_TYPE_RADAR = 2, GP_TYPE_STATS = 3, GP_TYPE_VITAL = 4, GP_TYPE_SNAPSHOT = 5 };

enum : uint8_t {
  GP_FLAG_FIRST_WORD_INVALID = 0x01,
  GP_FLAG_PROMISC            = 0x02,
  GP_FLAG_SRC_IS_AP          = 0x04,
  GP_FLAG_SRC_IS_NODE        = 0x08,
};

typedef struct __attribute__((packed)) {
  uint8_t  magic[2];      // 'G','S'
  uint8_t  version;       // GP_VERSION
  uint8_t  type;          // GP_TYPE_*
  uint8_t  node_id;       // receiving node
  uint8_t  flags;         // GP_FLAG_*
  uint16_t seq;
  uint32_t node_us;
  uint8_t  src_mac[6];
  int8_t   rssi;
  int8_t   noise_floor;
  uint8_t  channel;
  uint8_t  bb_format;     // wifi_rx_bb_format_t: 0 11b,1 11g,2 HT,4 HE_SU,5 HE_MU
  uint8_t  rate;
  uint8_t  src_node_id;   // transmitter node id if known, else 0
  uint16_t rx_seq;
  uint32_t rx_timestamp;
  uint16_t payload_len;
} gp_header_t;            // 32 bytes

typedef struct __attribute__((packed)) {
  uint8_t  state;           // 0 none, 1 moving, 2 static, 3 both
  uint8_t  engineering;
  uint16_t moving_cm;
  uint8_t  moving_energy;
  uint16_t static_cm;
  uint8_t  static_energy;
  uint16_t detect_cm;
  uint8_t  max_moving_gate;
  uint8_t  max_static_gate;
  uint8_t  moving_gate[9];
  uint8_t  static_gate[9];
  uint8_t  light;
  uint8_t  out_pin;
  uint32_t frame_count;
} gp_radar_t;               // 36 bytes

typedef struct __attribute__((packed)) {
  uint32_t uptime_s;
  uint32_t csi_rx_total;
  uint32_t csi_dropped;
  uint32_t udp_sent;
  uint32_t probe_tx;
  uint16_t probe_hz;
  int8_t   wifi_rssi;
  uint8_t  phy_mode;
  uint16_t bat_mv;
  uint16_t free_heap_kb;
  uint32_t radar_frames;
} gp_stats_t;               // 32 bytes

// ----------------------------------------------------------------- ESP-NOW
enum : uint8_t { EN_PROBE = 'P', EN_HELLO = 'H', EN_FEAT = 'F', EN_CMD = 'C', EN_STATE = 'T', EN_VITAL = 'V', EN_STATEX = 'X', EN_RAW = 'R' };
enum : uint8_t { ROLE_SENSOR = 0, ROLE_HUB = 1 };

// 50 Hz broadcast sounding frame; exists to be received (its CSI is the data).
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','P'
  uint8_t  node_id;
  uint8_t  version;
  uint16_t seq;
  uint32_t us;
  uint8_t  radar_state;
  uint16_t moving_cm;
  uint16_t static_cm;
} gp_probe_t;               // 15 bytes

// 1 Hz broadcast: who am I, what role, how good a hub would I be.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','H'
  uint8_t  node_id;
  uint8_t  role;            // ROLE_*
  uint8_t  priority;        // v0.7: always 0 (no election; kept for wire compatibility)
  uint8_t  peers;           // peers this node currently hears
  uint8_t  ip[4];
  uint8_t  channel;
  uint32_t uptime_s;
  uint8_t  radar_state;
  uint16_t radar_cm;
  uint8_t  radar_mov_e;
  uint8_t  radar_stat_e;
  uint16_t bat_mv;
  uint8_t  flags;           // bit0 recording, bit1 radar ok, bit2 hub web up, bit3 sensor (no router; v0.7: all sensors)
  uint8_t  fw;              // minor version
  uint8_t  bssid[6];        // v0.6: router BSSID the hub is on (sensors use it to keep AP-frame CSI)
  uint32_t epoch;           // v0.6: hub's unix time (0 = unknown); sensors set their clock from it
} gp_hello_t;               // 34 bytes

// v0.6 sensor -> hub unicast while recording: one lab datagram (gp_header_t + payload)
// that the sensor cannot send itself because it has no IP.  The hub forwards it
// verbatim over UDP.  Max 2 + 32 + CSI_MAX_BYTES (612) = 646 B < ESP-NOW v2 1470 B.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','R'
  gp_header_t h;
  // payload follows (h.payload_len bytes)
} gp_raw_t;                 // 34 bytes + payload

typedef struct __attribute__((packed)) {
  uint8_t  src_node;        // transmitter of the sounding frames (0 = AP)
  uint16_t motion_e4;       // motion index x 10000
  uint16_t jerk_e4;         // peak frame-to-frame delta x 10000
  uint8_t  rate_hz;
  int8_t   rssi;
  uint8_t  bins_div4;       // 60 = HE20 (242), 16 = HT20 (64)
  uint8_t  fmt;             // bb_format
} gp_linkfeat_t;            // 9 bytes

#define GP_MAX_FEAT_LINKS 6
// 2 Hz unicast sensor -> hub: my links' features + my radar.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','F'
  uint8_t  node_id;
  uint8_t  n_links;
  uint8_t  radar_state;
  uint8_t  radar_mov_e;
  uint8_t  radar_stat_e;
  uint8_t  radar_eng;
  uint16_t radar_mov_cm;
  uint16_t radar_stat_cm;
  uint16_t radar_det_cm;
  uint8_t  radar_gm[9];
  uint8_t  radar_gs[9];
  uint32_t node_ms;
  gp_linkfeat_t links[GP_MAX_FEAT_LINKS];
} gp_feat_t;                // 90 bytes

enum : uint8_t { CMD_PROBE_HZ = 1, CMD_LAB_ADDR = 2, CMD_RECORD = 3, CMD_LED = 4, CMD_BUZZER = 5,
                 CMD_REBOOT = 6, CMD_ACCEPT_ALL = 7, CMD_ARM = 8, CMD_SLEEP_MODE = 9,
                 CMD_SET_ID = 10 };        // v0.7 hub -> one sensor (unicast): arg0 = the node id it must use
// hub -> node(s).  target 0 = everyone.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','C'
  uint8_t  cmd;
  uint8_t  target;
  uint32_t arg0;            // CMD_LAB_ADDR: ip as u32 (network order bytes), CMD_PROBE_HZ: hz, CMD_RECORD: 0/1
  uint32_t arg1;            // CMD_LAB_ADDR: port
} gp_cmd_t;                 // 12 bytes

// 1 Hz hub broadcast: fused room state for alert units and for nodes to mirror.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','T'
  uint8_t  hub_node;
  uint8_t  state;           // 0 absent, 1 present_still, 2 moving, 3 fall_suspect
  uint16_t motion_e4;
  uint8_t  presence_pct;
  uint8_t  n_links;
  uint8_t  n_radars;
  uint8_t  nodes_online;
  uint8_t  ip[4];
  uint32_t epoch;           // unix time if NTP synced, else 0
  uint8_t  flags;           // bit0 recording, bit1 alert active
} gp_state_t;               // 19 bytes

// ------------------------------------------------------------ v0.5 vitals
// Per-link vital signs and gait rhythm computed on the node (dsp.h).
typedef struct __attribute__((packed)) {
  uint8_t  src_node;        // transmitter (0 = AP)
  uint8_t  bpm_x2;          // respiration rate x 2 (0 = none)
  uint8_t  conf;            // 0..100
  uint8_t  snr_x4;          // spectral peak / band median, x4 (saturates)
  uint16_t cadence_e2;      // dominant motion-envelope frequency x 100 (0 = not periodic)
  uint8_t  periodicity;     // 0..100
  uint8_t  still_s;         // seconds without motion on this link (saturates at 255)
} gp_linkvital_t;           // 8 bytes

// 0.4 Hz unicast sensor -> hub (and UDP to the lab while recording, type 4):
// my best respiration estimate + per-link detail.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','V'
  uint8_t  node_id;
  uint8_t  n;               // valid entries in links[]
  uint8_t  best_link;       // index of the link the node-level bpm comes from
  uint8_t  bpm_x2;          // node-level respiration rate x 2 (0 = none)
  uint8_t  conf;            // 0..100
  uint8_t  snr_x4;
  uint16_t cadence_e2;      // node-level max cadence x 100
  uint8_t  periodicity;     // 0..100 for that cadence
  uint8_t  still_s;         // seconds since this node last saw motion (saturates)
  uint32_t node_ms;
  gp_linkvital_t links[GP_MAX_FEAT_LINKS];
} gp_vital_t;               // 64 bytes

// 1 Hz hub broadcast, extension of gp_state_t for alert units / displays.
typedef struct __attribute__((packed)) {
  uint8_t  magic[2];        // 'G','X'
  uint8_t  hub_node;
  uint8_t  activity;        // edge::CLS_* (0 empty 1 still 2 walk 3 run 4 lie 5 sit 6 fall)
  uint8_t  activity_conf;   // 0..100
  uint8_t  bpm_x2;          // room respiration rate x 2 (0 = none)
  uint8_t  breath_conf;     // 0..100
  uint8_t  breath_node;     // node that measured it
  uint8_t  zone_node;       // node nearest to the activity (0 = unknown)
  uint8_t  people;          // 0, 1, 2 (= 2 or more)
  uint8_t  sleep_state;     // 0 awake/none 1 resting 2 asleep 3 restless
  uint8_t  flags;           // bit0 armed, bit1 intrusion, bit2 night, bit3 sleep_mode_forced
  uint16_t cadence_e2;
  uint16_t still_s;         // seconds without motion in the room (saturates)
  uint16_t sleep_min;       // minutes asleep in the current session
  uint16_t inactivity_min;  // minutes since the last 'moving' while present
} gp_statex_t;              // 20 bytes

// ------------------------------------------------------------ v0.7 snapshot
// 1 Hz hub -> server (UDP type 5, after gp_header_t): the whole installation in one
// small datagram -- fused room state + one line per node (the hub itself first).
// Small enough (142 B) to forward to a cloud endpoint later; the raw CSI stream
// stays a separate, optional, LAN-only thing for training.
typedef struct __attribute__((packed)) {
  uint8_t  node_id;
  uint8_t  online;          // 1 = heard < 6 s ago
  uint8_t  radar_state;     // 0 none, 1 moving, 2 static, 3 both
  uint8_t  radar_mov_e;
  uint8_t  radar_stat_e;
  uint8_t  bpm_x2;          // this node's respiration estimate x2 (0 = none)
  uint8_t  age_s;           // seconds since last report (saturates)
  uint8_t  flags;           // bit0 hub, bit1 espnow-only sensor, bit2 radar ok, bit3 streaming raw
  uint16_t radar_det_cm;
  uint16_t motion_e4;       // max CSI motion index over this node's links x 10000
  uint16_t bat_mv;          // 0 = unknown (USB / no divider)
} gp_snapnode_t;            // 14 bytes

#define GP_SNAP_MAX_NODES 8
typedef struct __attribute__((packed)) {
  uint8_t  state;           // fusion::ST_* (0 absent, 1 still, 2 moving, 3 fall)
  uint8_t  activity;        // edge::CLS_*
  uint8_t  activity_conf;   // 0..100
  uint8_t  presence_pct;
  uint8_t  bpm_x2;          // room respiration x2
  uint8_t  breath_conf;     // 0..100
  uint8_t  zone_node;
  uint8_t  people;
  uint8_t  sleep_state;
  uint8_t  nodes_online;
  uint8_t  n_nodes;         // valid entries in nodes[]
  uint8_t  flags;           // bit0 alert, bit1 armed, bit2 intrusion, bit3 raw streaming, bit4 calibrated, bit5 wifi up
  uint16_t motion_e4;
  uint16_t jerk_e4;
  uint16_t cadence_e2;
  uint16_t still_s;
  uint16_t radar_det_cm;
  uint32_t epoch;           // unix time (0 = no NTP yet)
  uint32_t uptime_s;
  gp_snapnode_t nodes[GP_SNAP_MAX_NODES];
} gp_snapshot_t;            // 30 + 8*14 = 142 bytes

_Static_assert(sizeof(gp_header_t) == 32, "gp_header_t must be 32 bytes");
_Static_assert(sizeof(gp_snapnode_t) == 14, "gp_snapnode_t must be 14 bytes");
_Static_assert(sizeof(gp_snapshot_t) == 142, "gp_snapshot_t must be 142 bytes");
_Static_assert(sizeof(gp_linkvital_t) == 8, "gp_linkvital_t must be 8 bytes");
_Static_assert(sizeof(gp_vital_t) == 64, "gp_vital_t must be 64 bytes");
_Static_assert(sizeof(gp_statex_t) == 20, "gp_statex_t must be 20 bytes");
_Static_assert(sizeof(gp_radar_t) == 36, "gp_radar_t must be 36 bytes");
_Static_assert(sizeof(gp_stats_t) == 32, "gp_stats_t must be 32 bytes");
_Static_assert(sizeof(gp_probe_t) == 15, "gp_probe_t must be 15 bytes");
_Static_assert(sizeof(gp_hello_t) == 34, "gp_hello_t must be 34 bytes");
_Static_assert(sizeof(gp_raw_t) == 34, "gp_raw_t must be 34 bytes");
_Static_assert(sizeof(gp_linkfeat_t) == 9, "gp_linkfeat_t must be 9 bytes");
_Static_assert(sizeof(gp_feat_t) == 90, "gp_feat_t must be 90 bytes");
_Static_assert(sizeof(gp_cmd_t) == 12, "gp_cmd_t must be 12 bytes");
_Static_assert(sizeof(gp_state_t) == 19, "gp_state_t must be 19 bytes");
