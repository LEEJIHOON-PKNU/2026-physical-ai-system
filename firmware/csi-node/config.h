#pragma once
// ---------------------------------------------------------------------------
// CSI-NODE firmware configuration  (Seeed XIAO ESP32-C6, Arduino-ESP32 3.3.x)
// Everything that is the same on every node lives here; per-node values
// (name, id, Wi-Fi, broker, hub) live in secrets.h.
// ---------------------------------------------------------------------------
#define FW_VERSION            "0.5.0"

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
// Optional kit add-ons (the team's sensor kit; leave undefined if not wired):
//   Perfboard adapter pads: D1 (PIR), D2 (buzzer) -- see docs/PERFBOARD.md
//   HC-SR501 PIR OUT -> D1 (GPIO1): independent presence reference for labelling.
//   Passive buzzer   -> D2 (GPIO2): local fall alarm, driven by {"buzzer":"alarm"} cmd.
// #define PIN_PIR            1
// #define PIN_BUZZER         2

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
#define SLEEP_RESTING_MIN     5      // still this long -> resting
#define SLEEP_ASLEEP_MIN      15     // still this long with breathing detected -> asleep (30 min without)
#define NIGHT_START_HOUR      21     // local time; sleep tracking is automatic at night
#define NIGHT_END_HOUR        9
#define MQTT_BASE             "grounding"
#define MQTT_BUF_SIZE         1024
#define TELEMETRY_MS          2000
#define WIFI_CONNECT_TIMEOUT_MS 20000
