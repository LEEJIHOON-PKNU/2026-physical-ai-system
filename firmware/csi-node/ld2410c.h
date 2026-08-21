#pragma once
#include <Arduino.h>
#include "protocol.h"

// HLK-LD2410C 24 GHz presence radar over UART (protocol V1.07).
// Frames:  data   F4 F3 F2 F1 | len(2) | data | F8 F7 F6 F5
//          cmd    FD FC FB FA | len(2) | cmd(2) val(n) | 04 03 02 01
namespace radar {
  void     begin(HardwareSerial& port, int rx_pin, int tx_pin, int out_pin);
  void     loop();                        // feed parser; call often
  bool     latest(gp_radar_t& out);       // true if a new frame arrived since last call
  uint32_t frames();
  bool     outPin();
  uint32_t lastFrameMs();

  // Configuration (each wraps enable-config / end-config).
  bool     configure(bool disable_bluetooth);   // engineering mode on (+ BT off)
  bool     setEngineering(bool on);
  bool     setMaxGates(uint8_t moving_gate, uint8_t static_gate, uint16_t unoccupied_s);
  bool     setSensitivity(uint8_t gate /*0xFF = all*/, uint8_t moving, uint8_t still);
  bool     setResolution(bool fine_20cm);
  bool     setBluetooth(bool on);
  bool     restart();
  bool     factoryReset();
  const char* firmwareVersion();
}
