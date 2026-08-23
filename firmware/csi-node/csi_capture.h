#pragma once
#include <Arduino.h>
#include <WiFiUdp.h>
#include "protocol.h"

// CSI capture: registers the Wi-Fi CSI callback, queues every accepted frame
// in a pre-allocated ring and ships it to the hub as one UDP datagram each.
namespace csi {
  void     begin(uint8_t node_id);
  void     setNodeId(uint8_t node_id);                 // v0.7 sensor: id assigned by the hub later
  void     setHub(IPAddress ip, uint16_t port);
  bool     hubSet();
  IPAddress hubIp();
  uint16_t hubPort();

  // Source filtering.  CSI is generated for every frame the radio decodes;
  // only frames from known transmitters are useful, so keep an allow-list.
  void     allowMac(const uint8_t mac[6], uint8_t node_id, bool is_ap);
  void     denyMac(const uint8_t mac[6]);              // revoke (a board that turned out to be foreign)
  void     setAcceptAll(bool on);
  bool     acceptAll();
  void     setPromiscuous(bool on);

  // v0.6: a node without an IP (sensor-only) hands every lab datagram to this
  // relay instead of UDP; the hub forwards it.  nullptr = send UDP myself.
  typedef bool (*relay_t)(const uint8_t* datagram, size_t len);
  void     setRelay(relay_t r);
  bool     canStream();                                // hub address known (UDP) or a relay is set

  void     pump(WiFiUDP& udp, bool stream);            // call from loop(); stream = also UDP to the lab station
  void     sendRadar(WiFiUDP& udp, const gp_radar_t& r);
  void     sendStats(WiFiUDP& udp, const gp_stats_t& s);
  void     sendVital(WiFiUDP& udp, const gp_vital_t& v);     // v0.5: respiration / cadence report (type 4)
  void     sendSnapshot(WiFiUDP& udp, const gp_snapshot_t& s); // v0.7 hub: whole-installation summary (type 5)

  uint32_t rxTotal();
  uint32_t dropped();
  uint32_t udpSent();
  uint16_t lastLen();
  uint8_t  lastFormat();
}
