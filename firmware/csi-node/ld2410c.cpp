#include "ld2410c.h"
#include "config.h"

namespace {

HardwareSerial* g_port = nullptr;
int g_out_pin = -1;

// ---- frame parser ----------------------------------------------------------
enum State { S_SYNC, S_LEN0, S_LEN1, S_DATA, S_TAIL };
State    g_st = S_SYNC;
uint8_t  g_sync[4];
uint8_t  g_synclen = 0;
bool     g_is_cmd = false;
uint16_t g_len = 0, g_pos = 0;
uint8_t  g_frame[96];
uint8_t  g_tail_pos = 0;

gp_radar_t g_latest = {};
volatile bool g_new = false;
uint32_t g_frames = 0;
uint32_t g_last_ms = 0;

// last ACK
volatile bool g_ack_ready = false;
uint16_t g_ack_cmd = 0;
uint8_t  g_ack[64];
uint16_t g_ack_len = 0;
char     g_fw[24] = "?";

const uint8_t HDR_DATA[4] = {0xF4,0xF3,0xF2,0xF1};
const uint8_t END_DATA[4] = {0xF8,0xF7,0xF6,0xF5};
const uint8_t HDR_CMD[4]  = {0xFD,0xFC,0xFB,0xFA};
const uint8_t END_CMD[4]  = {0x04,0x03,0x02,0x01};

void handle_data_frame(const uint8_t* d, uint16_t n) {
  // d[0] type (01 eng / 02 basic), d[1] 0xAA, d[2] state, d[3..4] mov cm,
  // d[5] mov energy, d[6..7] stat cm, d[8] stat energy, d[9..10] det cm
  if (n < 13 || d[1] != 0xAA) return;
  gp_radar_t r = {};
  r.state = d[2];
  r.moving_cm = d[3] | (d[4] << 8);
  r.moving_energy = d[5];
  r.static_cm = d[6] | (d[7] << 8);
  r.static_energy = d[8];
  r.detect_cm = d[9] | (d[10] << 8);
  if (d[0] == 0x01 && n >= 15) {
    r.engineering = 1;
    r.max_moving_gate = d[11];
    r.max_static_gate = d[12];
    uint16_t i = 13;
    uint8_t nm = r.max_moving_gate + 1; if (nm > 9) nm = 9;
    uint8_t ns = r.max_static_gate + 1; if (ns > 9) ns = 9;
    for (uint8_t g = 0; g < nm && i < n; g++) r.moving_gate[g] = d[i++];
    for (uint8_t g = 0; g < ns && i < n; g++) r.static_gate[g] = d[i++];
    if (i < n) r.light = d[i++];
    if (i < n) r.out_pin = d[i++];
  } else {
    r.out_pin = (g_out_pin >= 0) ? digitalRead(g_out_pin) : 0;
  }
  r.frame_count = ++g_frames;
  g_latest = r; g_new = true; g_last_ms = millis();
}

void handle_cmd_frame(const uint8_t* d, uint16_t n) {
  if (n < 4) return;
  g_ack_cmd = d[0] | (d[1] << 8);            // cmd | 0x0100
  g_ack_len = n - 2; if (g_ack_len > sizeof(g_ack)) g_ack_len = sizeof(g_ack);
  memcpy(g_ack, d + 2, g_ack_len);
  g_ack_ready = true;
}

void feed(uint8_t b) {
  switch (g_st) {
    case S_SYNC:
      g_sync[0] = g_sync[1]; g_sync[1] = g_sync[2]; g_sync[2] = g_sync[3]; g_sync[3] = b;
      if (memcmp(g_sync, HDR_DATA, 4) == 0) { g_is_cmd = false; g_st = S_LEN0; }
      else if (memcmp(g_sync, HDR_CMD, 4) == 0) { g_is_cmd = true; g_st = S_LEN0; }
      break;
    case S_LEN0: g_len = b; g_st = S_LEN1; break;
    case S_LEN1:
      g_len |= (b << 8); g_pos = 0;
      if (g_len == 0 || g_len > sizeof(g_frame)) { g_st = S_SYNC; memset(g_sync, 0, 4); }
      else g_st = S_DATA;
      break;
    case S_DATA:
      g_frame[g_pos++] = b;
      if (g_pos >= g_len) { g_tail_pos = 0; g_st = S_TAIL; }
      break;
    case S_TAIL: {
      const uint8_t* tail = g_is_cmd ? END_CMD : END_DATA;
      if (b == tail[g_tail_pos]) {
        if (++g_tail_pos == 4) {
          if (g_is_cmd) handle_cmd_frame(g_frame, g_len); else handle_data_frame(g_frame, g_len);
          g_st = S_SYNC; memset(g_sync, 0, 4);
        }
      } else { g_st = S_SYNC; memset(g_sync, 0, 4); }
      break;
    }
  }
}

bool send_cmd(uint16_t cmd, const uint8_t* val, uint8_t vlen, uint32_t timeout_ms = 400) {
  if (!g_port) return false;
  uint16_t len = 2 + vlen;
  uint8_t buf[64]; uint8_t i = 0;
  memcpy(buf + i, HDR_CMD, 4); i += 4;
  buf[i++] = len & 0xFF; buf[i++] = len >> 8;
  buf[i++] = cmd & 0xFF; buf[i++] = cmd >> 8;
  for (uint8_t k = 0; k < vlen; k++) buf[i++] = val[k];
  memcpy(buf + i, END_CMD, 4); i += 4;
  g_ack_ready = false;
  g_port->write(buf, i);
  g_port->flush();
  uint32_t t0 = millis();
  while (millis() - t0 < timeout_ms) {
    radar::loop();
    if (g_ack_ready && g_ack_cmd == (cmd | 0x0100)) {
      return g_ack_len >= 2 && g_ack[0] == 0 && g_ack[1] == 0;   // ACK status 0 = ok
    }
    delay(1);
  }
  return false;
}

bool enable_cfg() { const uint8_t v[2] = {0x01, 0x00}; return send_cmd(0x00FF, v, 2); }
bool end_cfg()    { return send_cmd(0x00FE, nullptr, 0); }

} // namespace

namespace radar {

void begin(HardwareSerial& port, int rx_pin, int tx_pin, int out_pin) {
  g_port = &port; g_out_pin = out_pin;
  if (out_pin >= 0) pinMode(out_pin, INPUT);
  port.setRxBufferSize(2048);
  port.begin(RADAR_BAUD, SERIAL_8N1, rx_pin, tx_pin);
}

void loop() {
  if (!g_port) return;
  int budget = 512;
  while (budget-- > 0 && g_port->available()) feed((uint8_t)g_port->read());
}

bool latest(gp_radar_t& out) {
  out = g_latest;
  bool n = g_new; g_new = false;
  return n;
}
uint32_t frames() { return g_frames; }
bool outPin() { return g_out_pin >= 0 ? digitalRead(g_out_pin) : false; }
uint32_t lastFrameMs() { return g_last_ms; }
const char* firmwareVersion() { return g_fw; }

bool setEngineering(bool on) {
  if (!enable_cfg()) return false;
  bool ok = send_cmd(on ? 0x0062 : 0x0063, nullptr, 0);
  end_cfg();
  return ok;
}

bool setMaxGates(uint8_t moving_gate, uint8_t static_gate, uint16_t unoccupied_s) {
  if (!enable_cfg()) return false;
  uint8_t v[18] = {
    0x00,0x00, moving_gate,0,0,0,
    0x01,0x00, static_gate,0,0,0,
    0x02,0x00, (uint8_t)(unoccupied_s & 0xFF),(uint8_t)(unoccupied_s >> 8),0,0 };
  bool ok = send_cmd(0x0060, v, sizeof(v));
  end_cfg();
  return ok;
}

bool setSensitivity(uint8_t gate, uint8_t moving, uint8_t still) {
  if (!enable_cfg()) return false;
  uint16_t g = (gate == 0xFF) ? 0xFFFF : gate;
  uint8_t v[18] = {
    0x00,0x00, (uint8_t)(g & 0xFF),(uint8_t)(g >> 8),0,0,
    0x01,0x00, moving,0,0,0,
    0x02,0x00, still,0,0,0 };
  bool ok = send_cmd(0x0064, v, sizeof(v));
  end_cfg();
  return ok;
}

bool setResolution(bool fine_20cm) {
  if (!enable_cfg()) return false;
  uint8_t v[2] = { (uint8_t)(fine_20cm ? 0x01 : 0x00), 0x00 };
  bool ok = send_cmd(0x00AA, v, 2);
  end_cfg();
  return ok;
}

bool setBluetooth(bool on) {
  if (!enable_cfg()) return false;
  uint8_t v[2] = { (uint8_t)(on ? 0x01 : 0x00), 0x00 };
  bool ok = send_cmd(0x00A4, v, 2);
  end_cfg();
  return ok;
}

bool restart() {
  if (!enable_cfg()) return false;
  bool ok = send_cmd(0x00A3, nullptr, 0);
  return ok;               // module reboots itself; no end-config
}

bool factoryReset() {
  if (!enable_cfg()) return false;
  bool ok = send_cmd(0x00A2, nullptr, 0);
  end_cfg();
  return ok;
}

bool configure(bool disable_bluetooth) {
  // The radar needs ~1 s after power-up before it answers.
  bool ok = false;
  for (int attempt = 0; attempt < 5 && !ok; attempt++) {
    ok = enable_cfg();
    if (!ok) delay(300);
  }
  if (!ok) return false;
  if (send_cmd(0x00A0, nullptr, 0)) {            // read firmware version
    // ack: status(2) type(2) major(2) minor(4)
    if (g_ack_len >= 10)
      snprintf(g_fw, sizeof(g_fw), "V%u.%02u.%02u%02u%02u%02u",
               g_ack[5], g_ack[4], g_ack[9], g_ack[8], g_ack[7], g_ack[6]);
  }
  if (disable_bluetooth) { const uint8_t v[2] = {0x00, 0x00}; send_cmd(0x00A4, v, 2); }
  ok = send_cmd(0x0062, nullptr, 0);              // engineering mode: per-gate energies
  end_cfg();
  return ok;
}

} // namespace radar
