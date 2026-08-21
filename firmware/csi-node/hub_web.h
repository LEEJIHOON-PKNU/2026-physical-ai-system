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

  void start(uint8_t node_id, const char* fw);
  void stop();
  bool running();
  void handle();
  void setRecordCb(record_cb_t cb);
  void setNodeCmdCb(node_cmd_cb_t cb);
  void setFillNodesCb(fill_nodes_cb_t cb);
  void setRecording(bool on, const char* lab_addr);
}
