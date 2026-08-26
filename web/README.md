# 케어 사이트와 대시보드 (web/, Next.js 16)

한 벌의 Next.js 앱이 두 가지를 한다. 사람이 보는 케어 화면(회원, 상태, 경보, 신고)과
팀이 보는 장비 화면(노드, 링크, 워터폴)이다. 서버 쪽은 `src/server/` 에 있고
SQLite 파일 하나를 쓴다.

```bash
cd web && npm install
npm run dev                       # http://localhost:3000
sh scripts/serve_care.sh          # 빌드 + 서버 + 인터넷에서 열리는 https 주소
```

전체 설명은 `docs/CARE.md` 에 있다. 여기에는 코드 구조만 적는다.

## 화면

| 주소 | 파일 | 내용 |
|---|---|---|
| `/` | `app/(care)/page.tsx` | 로그인 전에는 소개, 로그인 후에는 상태 한 장과 긴급 신고 |
| `/login` `/signup` | `app/(care)/…` | 로그인, 세 걸음 가입 |
| `/account` | `app/(care)/account` | 회원 정보, 주소, 보호자, 경보 설정, 허브 연결 키 |
| `/history` | `app/(care)/history` | 24시간 상태 띠, 알림, 신고 기록 |
| `/report/[id]` | `app/(care)/report` | 신고서 본문, 119 전화, 복사 |
| `/system` | `app/system` | 예전 대시보드. 노드·링크·워터폴·임계값 |
| `/collect` | `app/collect` | 학습 데이터 수집 |
| `/present` `/deck` | `app/present` `app/deck` | 발표용 |

케어 화면은 밝은 바탕에 큰 글씨를 쓰고, 장비 화면은 예전 어두운 껍데기(`components/ToolsShell.tsx`)를 그대로 쓴다.

## 서버

| 파일 | 역할 |
|---|---|
| `src/server/db.ts` | SQLite(`node:sqlite`) 스키마와 질의 도우미. 데이터 위치는 `GS_DATA_DIR` |
| `src/server/auth.ts` | 가입, 로그인, 세션 쿠키, scrypt 비밀번호. 비밀번호 해시는 응답에서 걸러 낸다 |
| `src/server/care.ts` | 상태 세 가지로 줄이기, 허브 수신, 낙상 경보, 자동 신고 판정 |
| `src/server/push.ts` | 웹 푸시(VAPID) 전송, 끊긴 구독 정리, ntfy 보조 통로 |
| `src/server/dispatch.ts` | 신고서 만들기와 내보내기 |
| `src/server/view.ts` | 첫 화면에 필요한 값을 서버에서 한 번에 만든다 |

## API

| 주소 | 쓰는 쪽 |
|---|---|
| `POST /api/ingest` | 허브. 공유기를 통해 상태와 사건을 올린다 |
| `GET /api/status` | 화면과 앱. 2초마다 부르는 가벼운 값 |
| `GET /api/me` | 첫 로딩과 새로고침 |
| `POST /api/auth/signup` `login` `logout` | 가입, 로그인 |
| `PUT /api/account` `PUT /api/settings` `POST /api/guardians` | 회원 정보 |
| `GET/POST /api/hub` | 허브 연결 키 발급과 회수 |
| `GET /api/push/key` `POST /api/push/subscribe` `POST /api/push/test` | 잠금화면 알림 |
| `POST /api/emergency` | 긴급 신고 버튼 |
| `POST /api/alerts/{id}/ack` | 괜찮습니다 |
| `GET /api/reports` `GET /api/reports/{id}` | 신고 기록 |

자동 신고는 따로 도는 스케줄러가 없다. 요청이 들어올 때마다 기한이 지난 경보를 훑는데,
허브가 5초마다 올리고 화면이 2초마다 물으므로 사실상 계속 돈다.

## 앱으로 설치하기

`public/manifest.webmanifest` 와 `public/sw.js` 가 있어서 홈 화면에 추가하면 앱이 된다.
서비스 워커가 살아 있으므로 앱을 닫아도 잠금화면에 경보가 뜬다.
아이콘은 `scripts/make_icons.py` 가 만든다. 그림을 고치려면 출력물이 아니라 이 파일을 고친다.

## 허브에 직접 붙는 옛 경로

`src/lib/hub.ts` 와 `useHub.ts` 는 그대로 남아 있고 `/system` 과 `/collect` 가 쓴다.
같은 Wi-Fi 안에서 허브(`http://groundingsense.local`)나 랩 스테이션(`http://<노트북IP>:8000`)에 붙는다.
케어 화면은 이 경로를 쓰지 않는다.
