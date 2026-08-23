#pragma once
// ---------------------------------------------------------------------------
// CSI-NODE firmware configuration  (Seeed XIAO ESP32-C6, Arduino-ESP32 3.3.x)
// Everything that is the same on every node lives here; per-node values
// (name, id, Wi-Fi, broker, hub) live in secrets.h.
// ---------------------------------------------------------------------------
#define FW_VERSION            "0.7.0"

// --- role (v0.7) -------------------------------------------------------------
// One source tree, two binaries.  build.sh passes -DGS_ROLE=1 (hub) or 2 (sensor)
// through compiler.cpp.extra_flags; opening the sketch in the IDE builds a hub.
//   hub    : joins the home router (secrets.h), is always the hub, serves the web
//            API, streams everything to the server, assigns ids to sensors.
//   sensor : no configuration at all -- hunts the hub's channel over ESP-NOW,
//            gets its node id from the hub, relays its data through the hub.
#ifndef GS_ROLE
#define GS_ROLE               1
#endif
#define GS_HUB                (GS_ROLE == 1)
#define GS_SENSOR             (GS_ROLE == 2)
#if !GS_HUB && !GS_SENSOR
#error "GS_ROLE must be 1 (hub) or 2 (sensor)"
#endif
#define HUB_NODE_ID           1      // the hub is always node 1; sensors get 2..8 from the hub
#define MAX_NODE_ID           8

// --- XIAO ESP32-C6 pins -----------------------------------------------------
#define PIN_LED               15   // built-in LED, active-low
#define PIN_WIFI_ENABLE       3    // RF switch enable (drive LOW)
#define PIN_WIFI_ANT_CFG      14   // HIGH = external U.FL antenna (A24-HABUF-P5I)
#define PIN_RADAR_RX          17   // D7  <- LD2410C TX   (carrier THT hole U1.D7)
#define PIN_RADAR_TX          16   // D6  -> LD2410C RX   (carrier THT hole U1.D6)
#define PIN_RADAR_OUT         23   // D5  <- LD2410C OUT  (perfboard adapter -> carrier U1.D5 hole)
// Battery sense: 100k:100k divider VSYS -> D0/A0 (GPIO0), fitted on the perfboard
// adapter (R8/R9). Comment out if the adapter has no divider.
#define PIN_BAT_SENSE      0
// The node's only sensors are Wi-Fi CSI and the LD2410C radar. D1/D2 are left
// free on purpose -- no PIR, no buzzer on the node (alarms go out as phone
// pushes from notify.cpp, and to the optional alert unit over ESP-NOW).

// --- LD2410C radar ----------------------------------------------------------
#define RADAR_BAUD            256000
#define RADAR_UDP_HZ          10     // radar frames forwarded to the hub (UDP)
#define RADAR_MQTT_MS         500    // radar JSON on MQTT (dashboards)

// --- CSI / ESP-NOW sounding -------------------------------------------------
#define PROBE_HZ_DEFAULT      50     // sounding frames per node per second
#define PROBE_TRY_HE20        1      // 1: request Wi-Fi 6 HE20 PPDUs, fall back to HT20
#define CSI_FROM_AP           1      // 1: also keep CSI of the AP's own frames (beacons)
#define CSI_QUEUE_SLOTS       48
#define CSI_MAX_BYTES         612    // HE20 ~532 B, HT20 128 B, legacy 64/128 B

// --- lab station / MQTT -----------------------------------------------------
#define LAB_UDP_PORT_DEFAULT  5005   // raw CSI stream target while recording
#define LAB_BEACON_PORT       5006   // v0.7: the server announces itself here ("GSLAB" + u16 port), hub listens
#define SNAPSHOT_MS           1000   // v0.7: hub -> server summary datagram (type 5)
#define WIFI_RETRY_MS         30000  // v0.7 hub: one short connect attempt this often while the router is away
#define SETUP_AP_SSID         "GroundingSense-Setup"   // v0.7 hub: captive portal when no Wi-Fi credentials work
#define HELLO_MS              1000
#define FEAT_MS               500    // feature hop (also the fusion step on the hub)
#define VITAL_MS              2500   // respiration / cadence report sensor -> hub (and UDP while recording)

// --- v0.5 sensing (see dsp.h, fusion.cpp) -----------------------------------
#define BREATH_MOTION_MAX     0.05f  // link motion index above this = too much motion for respiration
#define BREATH_STILL_MS       20000  // stillness before the first respiration estimate
#define BREATH_BPM_LOW        8.0f   // outside [low, high] for BREATH_ALERT_S while still -> warning
#define BREATH_BPM_HIGH       26.0f
#define BREATH_ALERT_S        90
#define FALL_BREATH_CHECK_S   45     // after a fall: breathing seen within this -> info, else critical escalation
#define INACTIVITY_MIN_DEFAULT 120   // present but no 'moving' for this long (daytime) -> warning
// v0.7 radar-guided auto-calibration: while every radar says "nobody" for this long,
// the CSI motion seen meanwhile is the empty-room baseline (no button, no app).
#define AUTOCAL_EMPTY_S       30
#define AUTOCAL_REPEAT_S      600    // refresh at most every 10 min
#define SLEEP_RESTING_MIN     5      // still this long -> resting
#define SLEEP_ASLEEP_MIN      15     // still this long with breathing detected -> asleep (30 min without)
#define NIGHT_START_HOUR      21     // local time; sleep tracking is automatic at night
#define NIGHT_END_HOUR        9
#define MQTT_BASE             "grounding"
#define MQTT_BUF_SIZE         1024
#define TELEMETRY_MS          2000
#define WIFI_CONNECT_TIMEOUT_MS 20000
