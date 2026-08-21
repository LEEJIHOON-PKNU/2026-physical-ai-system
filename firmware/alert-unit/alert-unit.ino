// ===========================================================================
//  GroundingSense ALERT UNIT  --  optional desk/wall indicator built from the
//  team sensor kit: XIAO ESP32S3 (Sense) + 0.96" SSD1306 OLED (I2C) + passive
//  buzzer + NeoPixel ring/strip + HC-SR501 PIR.
//
//  It listens to the hub's 1 Hz ESP-NOW state broadcast (no broker needed in a
//  home) and, when a broker is configured, also to MQTT.  Shows the state in
//  plain words, colour and sound, plus the hub's IP so a phone can open it:
//      ESP-NOW 'G','T'       -> state, hub IP, nodes online      (always)
//      grounding/hub/state   -> same over MQTT                   (optional)
//      grounding/hub/event   -> critical events beep             (optional)
//      grounding/<name>/pir  <- PIR level published 2x/s (labelling reference)
//
//  Build: arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32S3 .
// ===========================================================================
#include <WiFi.h>
#include <Wire.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_NeoPixel.h>
#include "secrets.h"
#include <esp_now.h>
#include <esp_wifi.h>

#define PIN_SDA        5     // XIAO ESP32S3 D4
#define PIN_SCL        6     // XIAO ESP32S3 D5
#define PIN_BUZZER     2     // D1
#define PIN_PIXELS     3     // D2
#define PIN_PIR        4     // D3
#define N_PIXELS       8

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
Adafruit_NeoPixel pixels(N_PIXELS, PIN_PIXELS, NEO_GRB + NEO_KHZ800);
WiFiClient tcp; PubSubClient mqtt(tcp);

String stateName = "...", activity = "", lastEvent = "", hubIp = "";
uint32_t lastEspNowMs = 0;
float motion = 0; int nLinks = 0;
const char* ACT_NAMES[] = {"empty", "stand", "sit", "lie", "walk", "fall"};
const char* SLEEP_NAMES[] = {"", "rest", "SLEEP", "restless"};
float bpm = 0; uint8_t people = 0, sleepState = 0, zoneNode = 0; bool armed = false, intrusion = false;
bool alarmOn = false; uint32_t alarmSince = 0, lastPir = 0, lastDraw = 0;
char tPir[64], tStatus[64];

uint32_t colorFor(const String& s) {
  if (s == "fall_suspect") return pixels.Color(255, 0, 0);
  if (s == "moving")       return pixels.Color(0, 180, 40);
  if (s == "present_still") return pixels.Color(0, 80, 255);
  return pixels.Color(20, 20, 20);
}
const char* korean(const String& s) {          // OLED has no Hangul font: use short English + icon row
  if (s == "fall_suspect") return "FALL?";
  if (s == "moving")       return "MOVING";
  if (s == "present_still") return "PRESENT";
  if (s == "absent")       return "EMPTY";
  return s.c_str();
}

void draw() {
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.setTextSize(1); oled.setCursor(0, 0);
  bool live = (millis() - lastEspNowMs) < 5000;
  oled.print(live ? hubIp : (mqtt.connected() ? "mqtt ok" : "hub ..."));
  oled.setCursor(70, 0); oled.print("links "); oled.print(nLinks);
  oled.setTextSize(3); oled.setCursor(0, 16); oled.print(korean(stateName));
  oled.setTextSize(1); oled.setCursor(0, 44); oled.print(activity); oled.print(" m="); oled.print(motion, 2);
  if (bpm > 0) { oled.print(" "); oled.print(bpm, 0); oled.print("bpm"); }
  if (sleepState >= 2) { oled.print(" "); oled.print(SLEEP_NAMES[sleepState]); }
  oled.setCursor(0, 56);
  if (intrusion) oled.print("INTRUSION!  ");
  else if (armed) oled.print("armed ");
  if (people >= 2) oled.print("2+ppl ");
  oled.print(lastEvent.substring(0, intrusion ? 9 : (armed ? 15 : 21)));
  oled.display();
}

void onMessage(char* topic, byte* payload, unsigned int len) {
  JsonDocument doc;
  if (deserializeJson(doc, payload, len)) return;
  if (strstr(topic, "/hub/state")) {
    stateName = doc["state"].as<String>(); activity = doc["activity"].as<String>();
    motion = doc["motion_index"] | 0.0f; nLinks = doc["n_links"] | 0;
    if (stateName == "fall_suspect" && !alarmOn) { alarmOn = true; alarmSince = millis(); }
    if (stateName != "fall_suspect") alarmOn = false;
  } else if (strstr(topic, "/hub/event")) {
    lastEvent = doc["message"].as<String>();
    if (doc["severity"] == "critical") { alarmOn = true; alarmSince = millis(); }
  }
  draw();
}

// ESP-NOW state broadcast from the hub: magic 'G','T' (see firmware/csi-node/protocol.h)
typedef struct __attribute__((packed)) {
  uint8_t magic[2]; uint8_t hub_node; uint8_t state; uint16_t motion_e4; uint8_t presence_pct;
  uint8_t n_links; uint8_t n_radars; uint8_t nodes_online; uint8_t ip[4]; uint32_t epoch; uint8_t flags;
} gp_state_t;
const char* STATE_NAMES[] = {"absent", "present_still", "moving", "fall_suspect"};
// v0.5 extension broadcast 'G','X': activity, respiration, zone, people, sleep (see csi-node/protocol.h gp_statex_t)
typedef struct __attribute__((packed)) {
  uint8_t magic[2]; uint8_t hub_node; uint8_t activity; uint8_t activity_conf; uint8_t bpm_x2; uint8_t breath_conf; uint8_t breath_node;
  uint8_t zone_node; uint8_t people; uint8_t sleep_state; uint8_t flags; uint16_t cadence_e2; uint16_t still_s; uint16_t sleep_min; uint16_t inactivity_min;
} gp_statex_t;

void onEspNow(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (len >= (int)sizeof(gp_statex_t) && data[0] == 'G' && data[1] == 'X') {
    const gp_statex_t* x = (const gp_statex_t*)data;
    activity = ACT_NAMES[x->activity < 6 ? x->activity : 0]; bpm = x->bpm_x2 / 2.0f; people = x->people; sleepState = x->sleep_state & 3; zoneNode = x->zone_node;
    armed = x->flags & 1; intrusion = x->flags & 2;
    if (intrusion && !alarmOn) { alarmOn = true; alarmSince = millis(); }
    return;
  }
  if (len < (int)sizeof(gp_state_t) || data[0] != 'G' || data[1] != 'T') return;
  const gp_state_t* s = (const gp_state_t*)data;
  stateName = STATE_NAMES[s->state & 3]; motion = s->motion_e4 / 10000.0f; nLinks = s->n_links;
  hubIp = String(s->ip[0]) + "." + s->ip[1] + "." + s->ip[2] + "." + s->ip[3];
  lastEspNowMs = millis();
  if (s->state == 3 && !alarmOn) { alarmOn = true; alarmSince = millis(); }
  if (s->state != 3 && !(s->flags & 0x02)) alarmOn = false;
}

void connectMQTT() {
  if (strlen(MQTT_HOST) == 0) return;
  if (mqtt.connected() || WiFi.status() != WL_CONNECTED) return;
  if (mqtt.connect(DEVICE_NAME, tStatus, 0, true, "offline")) {
    mqtt.publish(tStatus, "online", true);
    mqtt.subscribe("grounding/hub/state");
    mqtt.subscribe("grounding/hub/event");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZZER, OUTPUT); pinMode(PIN_PIR, INPUT);
  Wire.begin(PIN_SDA, PIN_SCL);
  oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  pixels.begin(); pixels.setBrightness(40); pixels.show();
  snprintf(tPir, sizeof(tPir), "grounding/%s/pir", DEVICE_NAME);
  snprintf(tStatus, sizeof(tStatus), "grounding/%s/status", DEVICE_NAME);
  WiFi.mode(WIFI_STA); WiFi.setSleep(false); WiFi.begin(SECRET_SSID, SECRET_PASS);
  uint32_t t0 = millis(); while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) delay(200);
  if (esp_now_init() == ESP_OK) esp_now_register_recv_cb(onEspNow);   // same router = same channel as the nodes
  if (strlen(MQTT_HOST)) { mqtt.setServer(MQTT_HOST, MQTT_PORT); mqtt.setBufferSize(1024); mqtt.setCallback(onMessage); }
  draw();
}

void loop() {
  connectMQTT(); mqtt.loop();
  uint32_t now = millis();
  // pixels: colour = state; alarm = red strobe
  uint32_t c = colorFor(stateName);
  if (alarmOn && ((now / 250) % 2)) c = 0;
  for (int i = 0; i < N_PIXELS; i++) pixels.setPixelColor(i, c);
  pixels.show();
  // buzzer: two-tone for 60 s max, then silent (still red) until state changes
  if (alarmOn && now - alarmSince < 60000) tone(PIN_BUZZER, ((now / 250) % 2) ? 1000 : 1500, 200);
  if (now - lastPir >= 500) {
    lastPir = now;
    if (mqtt.connected()) mqtt.publish(tPir, digitalRead(PIN_PIR) ? "1" : "0");
  }
  if (now - lastDraw >= 1000) { lastDraw = now; draw(); }
  delay(20);
}
