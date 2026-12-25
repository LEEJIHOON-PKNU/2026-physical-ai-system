# 케어 서비스 및 장비 대시보드 (`web/`, Next.js 16)

보호자용 케어 화면(회원·상태 확인·낙상 경보·119 신고)과 팀원용 장비 대시보드(노드·링크·워터폴·데이터 수집)를 하나로 묶은 Next.js 16 웹 앱입니다. 전체 서비스 흐름은 [`../docs/CARE.md`](../docs/CARE.md)를 참고하세요.

## 빠른 실행

```bash
cd web && npm install
npm run dev                       # 로컬 개발 서버 (http://localhost:3000)
sh scripts/serve_care.sh          # 프로덕션 빌드 + 서버 기동 + 외부 접속용 HTTPS 주소 출력
```

## 화면 구성 (라우트)

| 경로 | 소스 위치 | 용도 |
|---|---|---|
| `/` | `app/(care)/page.tsx` | 로그인 전 서비스 소개 / 로그인 후 현재 상태 카드 1장 + **긴급 신고** 버튼 |
| `/login` · `/signup` | `app/(care)/…` | 로그인 및 3단계 가입 |
| `/account` | `app/(care)/account` | 회원 정보, 주소, 보호자 연락처, 경보 설정, 허브 연결 키 발급 |
| `/history` | `app/(care)/history` | 24시간 상태 띠, 알림 이력, 신고 기록 |
| `/report/[id]` | `app/(care)/report` | 119 신고서 본문 열람, 바로 전화 걸기, 복사 |
| `/system` | `app/system` | 엔지니어용 장비 대시보드 (노드·링크·워터폴·임계값, 어두운 테마 `ToolsShell.tsx`) |
| `/collect` | `app/collect` | 학습 데이터 수집 화면 |
| `/present` · `/deck` | `app/present` · `app/deck` | 시연 및 발표 자료 화면 |

## 핵심 동작 특징

- **단일 SQLite 백엔드**: `src/server/` 아래에서 내장 `node:sqlite` 파일 하나(`GS_DATA_DIR`)로 회원·상태·경보·신고서를 관리합니다.
- **PWA 잠금화면 웹 푸시**: `public/manifest.webmanifest`와 `public/sw.js`를 통해 스마트폰 홈 화면에 추가하면 앱을 닫아 두어도 잠금화면에 VAPID 웹 푸시 경보가 도착합니다(아이콘 변경 시 `scripts/make_icons.py` 수정 후 재생성).
- **무스케줄러 자동 신고**: 별도 크론/스케줄러 없이 요청 수신 시마다(허브 5초 주기 업로드, 클라이언트 2초 주기 폴링) 응답 기한이 지난 낙상 경보를 점검해 자동 신고서를 생성합니다.
- **로컬 허브 직접 연결 경로**: 케어 화면은 서버 DB만 사용하며, `/system`과 `/collect`만 `src/lib/hub.ts`·`useHub.ts`를 통해 같은 Wi-Fi의 허브(`http://groundingsense.local`) 또는 랩 스테이션(`http://<노트북IP>:8000`)에 직접 연결합니다.

<details>
<summary><b>서버 모듈 및 HTTP API 목록 보기 (클릭)</b></summary>

### 서버 모듈 (`src/server/`)

| 파일 | 역할 |
|---|---|
| `src/server/db.ts` | SQLite(`node:sqlite`) 스키마 정의 및 질의 헬퍼 (`GS_DATA_DIR`) |
| `src/server/auth.ts` | 가입, 로그인, 세션 쿠키, `scrypt` 해싱 (응답에서 해시 필드 자동 제거) |
| `src/server/care.ts` | 3상태 요약 변환, 허브 데이터 수신, 낙상 경보 생성, 기한 만료 자동 신고 판정 |
| `src/server/push.ts` | 웹 푸시(VAPID) 발송, 만료된 구독 자동 정리, `ntfy` 보조 알림 전송 |
| `src/server/dispatch.ts` | 119 신고서 생성 및 내보내기 |
| `src/server/view.ts` | 초기 화면 렌더링용 통합 상태 조립 |

### HTTP API

| 엔드포인트 | 호출 주체 및 용도 |
|---|---|
| `POST /api/ingest` | ESP 허브 → 공유기를 통해 주기적 상태 및 이벤트 업로드 |
| `GET /api/status` | 웹 화면·앱 → 2초 주기 경량 상태 폴링 |
| `GET /api/me` | 초기 로딩 및 새로고침 시 전체 사용자·상태 조회 |
| `POST /api/auth/signup` · `login` · `logout` | 회원가입, 로그인, 로그아웃 |
| `PUT /api/account` · `PUT /api/settings` · `POST /api/guardians` | 계정 정보·경보 설정·보호자 관리 |
| `GET /api/hub` · `POST /api/hub` | 허브 연결 키 발급 및 회수 |
| `GET /api/push/key` · `POST /api/push/subscribe` · `POST /api/push/test` | 잠금화면 웹 푸시 구독 및 테스트 발송 |
| `POST /api/emergency` | 긴급 신고 버튼 즉시 발동 |
| `POST /api/alerts/{id}/ack` | 낙상 경보 해제 ("괜찮습니다") |
| `GET /api/reports` · `GET /api/reports/{id}` | 신고 기록 목록 및 개별 신고서 조회 |

</details>
