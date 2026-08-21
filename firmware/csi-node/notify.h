#pragma once
#include <Arduino.h>

// Push notifications from the hub node, no server in between:
//   * ntfy.sh topic      -> free push to the ntfy app (iOS/Android) and browsers
//   * Telegram bot       -> message to a chat
//   * generic webhook    -> JSON POST (Home Assistant webhook, n8n, Slack, ...)
// All optional (empty string = off).  Throttled per kind so a flapping state
// cannot spam; critical events always go through.
namespace notify {
  void begin(const char* ntfy_topic, const char* telegram_token, const char* telegram_chat, const char* webhook_url);
  bool enabled();
  // severity 0 info, 1 warning, 2 critical
  bool send(uint8_t severity, uint8_t kind, const char* title, const char* message);
  uint32_t sent(); uint32_t failed();
  const char* lastError();
}
