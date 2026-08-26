#pragma once
#include <Arduino.h>

// 허브 -> 클라우드. 집 공유기를 통해 밖으로 나가는 한 방향 HTTPS POST 다.
// 공유기에 포트를 열지 않아도 되고, 보는 사람의 폰이 같은 Wi-Fi 에 없어도 된다.
//
//   POST {url}   {"key":"hub_...","state":"moving","nodes_online":4,"fw":"0.8"}
//   낙상 같은 사건이 나면 같은 요청에 "event" 를 실어 즉시 보낸다.
//
// 주소와 키는 NVS 에 있다(케어 사이트의 내 정보 > 허브 연결에서 복사). 펌웨어를
// 다시 굽지 않고 허브 화면에서 넣을 수 있고, secrets.h 의 값은 처음 한 번의 기본값이다.
// secrets.h 에 없으면 꺼진 상태로 시작한다. 허브 화면에서 넣으면 NVS 에 저장된다.
#ifndef GS_CLOUD_URL
#define GS_CLOUD_URL ""
#endif
#ifndef GS_CLOUD_KEY
#define GS_CLOUD_KEY ""
#endif

namespace cloud {
  void begin(const char* default_url, const char* default_key);
  bool configure(const char* url, const char* key);   // NVS 저장, 빈 문자열이면 끄기
  bool enabled();
  const char* url();
  const char* key();

  // 매 초 부른다. 상태가 바뀌면 즉시, 아니면 PERIOD_S 마다 보낸다.
  void tick(const char* state, uint8_t nodes_online, const char* fw);
  // 사건(낙상 등)은 다음 초를 기다리지 않는다.
  void event(const char* kind, const char* severity, const char* message,
             const char* state, uint8_t nodes_online, const char* fw);

  uint32_t sent(); uint32_t failed(); uint32_t lastOkMs(); const char* lastError();
}
