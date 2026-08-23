#pragma once
#include <Arduino.h>

// v0.7 hub: phone-app Wi-Fi onboarding over Bluetooth (Espressif provisioning protocol).
// While the hub has no working Wi-Fi it advertises as "PROV_GroundingSense"; the phone app
// (App Store / Play "ESP BLE Provisioning", later our own app with the same SDK) finds it,
// lists the Wi-Fi networks the hub can see, the person picks one and types the password.
// Nothing to type on the phone but the password; no addresses.  QR payload for stickers:
//   {"ver":"v1","name":"PROV_GroundingSense","pop":"grounding","transport":"ble"}
namespace prov {
  void start();                 // advertise (idempotent)
  void stop();                  // Wi-Fi is up -> stop advertising, free BLE memory
  bool running();
  bool takeCredentials(char* ssid, size_t ssid_n, char* pass, size_t pass_n);   // credentials the app sent (once)
}
