#pragma once
#include <Arduino.h>
#include <ArduinoJson.h>

// Tiny HTTP API + page served by whichever node is the hub.  Same JSON shapes
// as the lab station (hub/gsense/api.py), so the Next.js dashboard and the
// iPhone app work against either.  http://groundingsense.local/
namespace hubweb {
  typedef void (*record_cb_t)(bool on, const char* lab_addr);
  typedef bool (*node_cmd_cb_t)(uint8_t node_id, JsonDocument& cmd);   // 0 = all
  typedef void (*fill_nodes_cb_t)(JsonDocument& doc);                   // node table incl. myself
  typedef void (*fill_ids_cb_t)(JsonDocument& doc);                     // v0.7: MAC -> node id table
  typedef void (*reset_ids_cb_t)();                                     // v0.7: forget the table (re-number on next HELLO)
  typedef bool (*lab_cb_t)(const char* addr);                           // v0.7: server address without starting the raw stream
  typedef void (*wifi_cb_t)(const char* ssid, const char* pass);          // v0.7: new Wi-Fi from the web (school / new home)

  void start(uint8_t node_id, const char* fw);
  void stop();
  bool running();
  void handle();
  void setRecordCb(record_cb_t cb);
  void setNodeCmdCb(node_cmd_cb_t cb);
  void setFillNodesCb(fill_nodes_cb_t cb);
  void setIdsCb(fill_ids_cb_t fill, reset_ids_cb_t reset);
  void setLabCb(lab_cb_t cb);
  void setWifiCb(wifi_cb_t cb);
  void setWifiInfo(bool up, const char* ssid);                          // shown on the page / health
  void setRecording(bool on, const char* lab_addr);
}
