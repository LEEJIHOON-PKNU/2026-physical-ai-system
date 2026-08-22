#pragma once
#include <Arduino.h>
#include "protocol.h"

// ESP-NOW side of the node: sounding probes, neighbour table, hub election,
// feature reports to the hub, commands from the hub, hub state broadcast.
//
// Election rule (deterministic, no configuration needed):
//   1. a node that already announces ROLE_HUB keeps it unless a node with a
//      strictly higher HUB_PRIORITY (or same priority and lower MAC) is alive;
//   2. with no hub alive, after a 6 s listening grace, the best of
//      (priority desc, MAC asc) among {me + alive peers} claims ROLE_HUB;
//   3. a peer is alive while its HELLO is < 6 s old, so a dead hub is replaced
//      within ~8 s and a returning hub does not steal the role back.
namespace net {
  struct Peer {
    bool     used;
    // v0.6: a board that announces an id already taken (my own, or the hub's, with a
    // different MAC) belongs to somebody else's network -- ignore it everywhere.
    bool     foreign;
    uint8_t  mac[6];
    uint8_t  node_id, role, priority, peers, channel, flags, fw;
    uint8_t  ip[4];
    uint32_t uptime_s, last_ms;
    uint8_t  radar_state, radar_mov_e, radar_stat_e;
    uint16_t radar_cm, bat_mv;
    bool     feat_valid; uint32_t feat_ms; gp_feat_t feat;
    bool     vital_valid; uint32_t vital_ms; gp_vital_t vital;     // v0.5 respiration / cadence report
  };
  typedef void (*cmd_cb_t)(const gp_cmd_t& c);
  typedef void (*state_cb_t)(const gp_state_t& s);
  typedef void (*statex_cb_t)(const gp_statex_t& s);
  typedef void (*peer_cb_t)(const uint8_t mac[6], uint8_t node_id);
  typedef void (*hub_cb_t)(const uint8_t mac[6], uint8_t channel, const uint8_t bssid[6], uint32_t epoch);
  typedef void (*raw_cb_t)(const uint8_t* datagram, size_t len);   // hub: forward to the lab station

  void     begin(uint8_t node_id, uint8_t priority, uint16_t probe_hz, bool try_he20);
  // v0.6 sensor-only mode: this node never joins the router and never becomes hub.
  // It hops channels 1..13 until it hears a hub HELLO, then stays on that channel.
  void     setSensorOnly(bool on);
  bool     sensorOnly();
  bool     channelLocked();                       // sensor-only: hub found and channel fixed
  uint8_t  channel();                             // current Wi-Fi channel
  void     setHubInfo(const uint8_t bssid[6], uint32_t epoch);   // hub fills its HELLO with these
  bool     sendRaw(const uint8_t* datagram, size_t len);         // sensor -> hub (recording relay)
  uint32_t rawSent(); uint32_t rawDropped();
  void     loop(uint32_t now_ms);                 // hello tx, election, feat tx, state tx
  void     setProbeHz(uint16_t hz);
  uint16_t probeHz();
  uint8_t  phyMode(); const char* phyModeName();
  uint32_t probeTx(); uint32_t probeRx();

  // things the node tells its neighbours
  void     setRadar(uint8_t state, uint16_t cm, uint8_t mov_e, uint8_t stat_e);
  void     setFeatPayload(const gp_feat_t& f);    // filled by the node every hop
  void     setVitalPayload(const gp_vital_t& v);  // filled every VITAL_MS (sent to the hub at that pace)
  void     setFlags(uint8_t flags);
  void     setBattery(uint16_t mv);

  // role
  uint8_t  role();                                // ROLE_SENSOR / ROLE_HUB
  bool     hubKnown(); const uint8_t* hubMac(); const uint8_t* hubIp(); uint8_t hubNode();
  int      peerCount(); const Peer* peer(int i); int maxPeers();
  int      foreignCount();                        // peers rejected as somebody else's node

  // hub -> nodes
  bool     sendCmd(const gp_cmd_t& c, const uint8_t* mac /* nullptr = broadcast */);
  void     broadcastState(const gp_state_t& s);
  void     broadcastStateX(const gp_statex_t& s);

  void     onCmd(cmd_cb_t cb);
  void     onState(state_cb_t cb);
  void     onStateX(statex_cb_t cb);
  void     onPeer(peer_cb_t cb);                  // new neighbour (for the CSI allow-list)
  void     onHubHello(hub_cb_t cb);               // sensor: hub heard (channel, BSSID, time)
  void     onRaw(raw_cb_t cb);                    // hub: relayed lab datagram from a sensor
}
