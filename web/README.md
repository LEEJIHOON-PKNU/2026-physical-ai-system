# web — 대시보드 (Next.js 16)

```bash
cd web && npm install && npm run dev      # http://localhost:3000
# 허브 주소: 기본 http://groundingsense.local (ESP 허브). 랩 스테이션은 http://<노트북IP>:8000 — 화면 우측 '설정'에서 저장
```

| 페이지 | 내용 |
|---|---|
| `/` | 지금 상태(큰 카드) · 노드 3개(레이더 게이트 막대, HUB 배지) · CSI 워터폴(랩 스테이션 연결 시) · 60분 타임라인 · 링크 표 · 이벤트 · 설정/캘리브레이션 |
| `/collect` | 세션 시작/중지, 수동 라벨 버튼, 세션 목록, 수집 명령어 |
| `/present` | 발표용 풀스크린 (GSAP 애니메이션 + 실시간 상태) |

1초 폴링이 기본이라 ESP 허브(WebSocket 없음)에서도 동작하고, 랩 스테이션에 붙으면 /ws로 더 빠르게 갱신된다. `npm run build`로 정적 빌드 확인됨.
