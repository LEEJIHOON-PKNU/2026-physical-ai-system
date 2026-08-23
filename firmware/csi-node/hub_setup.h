#pragma once
#include <Arduino.h>

// v0.7 hub: Wi-Fi credentials that a person can set from a phone, no laptop, no code.
//   * credentials live in NVS ("wifi" namespace); secrets.h is only the factory default
//   * when nothing works for a while the hub opens an open access point
//     "GroundingSense-Setup"; joining it pops the setup page (captive portal) where
//     the home Wi-Fi name/password are typed once.  Sensing over ESP-NOW keeps
//     running meanwhile (AP+STA mode).
namespace setupap {
  bool load(char* ssid, size_t ssid_n, char* pass, size_t pass_n);   // NVS -> buffers, false if none saved
  void save(const char* ssid, const char* pass);
  void clear();
  void start();                       // open the setup AP + captive DNS + page
  void stop();
  bool running();
  void handle();                      // call from loop() while running
  bool takePending(char* ssid, size_t ssid_n, char* pass, size_t pass_n);   // credentials just typed in (once)
  void setPending(const char* ssid, const char* pass);                      // same, from USB serial / API (saved too)
  void setStatus(const char* text);   // shown on the page ("connecting to X ...", "wrong password?")
  const char* apIp();
  String page();                      // the setup page HTML (also served by the hub web at /setup)
  void rescan();                      // refresh the Wi-Fi list shown on the page
}
