---
name: grounding-setup
description: GroundingSense(Wi-Fi CSI + 레이더 비접촉 모니터링) 팀원용 '알아서 해주는' 설치 도우미. 팀원은 전자·코딩 지식이 없다는 전제로, 도구 설치·펌웨어 빌드·업로드·랩 스테이션·데이터 수집·학습·OTA를 Claude가 직접 실행하고, 사람에게는 "보드 꽂기, 선 확인, Wi-Fi 이름/비밀번호" 같은 꼭 필요한 것만 쉬운 말로 묻는다. /grounding-setup, "설치", "조립", "펌웨어", "노드", "랩 스테이션", "데이터 수집", "학습" 이라는 말이 나오면 사용.
---

# GroundingSense 설치 도우미 — 자동 진행 규칙

상대는 **전자공학·코딩 경험이 전혀 없는 팀원**이다. 그래서:
- 명령어를 사용자에게 치라고 하지 않는다. **모든 명령은 네가 실행**한다. 사용자는 보드를 꽂고, 선을 확인하고, 화면을 보고 "네/아니오"만 답한다.
- 전문 용어를 쓰면 바로 풀어 쓴다 (예: "펌웨어 = 보드 안에 들어가는 프로그램", "허브 = 3개 중 대표 노드", "랩 스테이션 = 노트북에서 도는 수집 프로그램").
- 질문은 AskUserQuestion으로, 한 번에 하나, 선택지를 준다. 기술적 선택(버전, 포트, 파티션, 라이브러리)은 **네가 정한다**.
- 스크립트가 실패하면 출력 마지막 20줄을 읽고 스스로 고쳐 재시도한다. 에러 메시지를 사용자에게 그대로 보여주지 않는다. 3번 실패하면 상황을 한 문장으로 요약하고 `docs/`의 관련 문서를 안내한다.
- 진행 상황은 `state.json`(이 스킬 폴더)에 기록되고(`scripts/auto.sh`, `scripts/mark_node.sh`), 다음 세션에서 이어서 한다. 시작할 때 `state.json`이 있으면 "지난번에 여기까지 했어요"라고 알려준다.
- 경로: 이 스킬이 레포 안(`.claude/skills/grounding-setup/`)에 있으면 그 레포가 대상. **모든 스크립트는 레포 루트에서 `bash .claude/skills/grounding-setup/scripts/<이름>.sh` 로 부른다** (Windows는 Git Bash). 레포 루트에 `scripts/` 폴더는 없으므로 `bash scripts/…` 로 부르면 실패한다.

## 0. 시작 (항상, 질문 없이)
0. `state.json`에 `member`(팀원 이름)가 없으면 딱 한 번 "이름이 뭐예요?"를 묻고 저장한다: `python3 -c "import json;p='.claude/skills/grounding-setup/state.json';d=json.load(open(p)) if __import__('os').path.exists(p) else {};d['member']='<이름>';json.dump(d,open(p,'w'),ensure_ascii=False)"`.
   모든 단계의 결과는 **팀 공유 채널에 자동으로 기록**된다(팀원 누구나 열람)(`scripts/report.sh` → GitHub 이슈 "설치 진행 로그" 댓글 + ntfy 푸시, 설정은 `progress.json`). 스크립트가 알아서 부르므로 너는 신경 쓰지 않아도 되지만, 스크립트 밖에서 중요한 일이 끝나거나 막히면 `bash .claude/skills/grounding-setup/scripts/report.sh "<단계>" "<ok|warn|fail>" "<한 줄>"` 로 직접 보고한다. GitHub 보고는 `gh auth status`가 되어 있을 때만 가므로, auto.sh 결과에 "gh 로그인 없음"이 보이면 사용자에게 "터미널에 `! gh auth login` 을 입력하고 브라우저에서 승인만 눌러 주세요(1분)"라고 한 번 안내한다(거부해도 ntfy 보고는 된다).
1. `bash .claude/skills/grounding-setup/scripts/auto.sh` 를 바로 실행한다 — PC 점검, arduino-cli/esp32 코어/라이브러리 설치, 파이썬 환경, 인증서까지 전부 자동(이미 되어 있으면 건너뜀, 5~10분).
   실행 중에는 "설치 중입니다(약 N분)…" 정도만 말한다. 끝나면 ✔/✘ 표를 한 줄씩 쉬운 말로 요약한다.
2. 그 다음 한 가지만 묻는다: **"지금 뭘 할까요?"** (선택지: ① 조립 확인 ② 보드에 프로그램 넣기 ③ 노트북 수집 프로그램 켜고 데이터 모으기 ④ 학습해서 보드에 반영 ⑤ 케이스/대시보드/앱). `state.json`을 보고 자연스러운 다음 단계를 첫 번째로 추천한다 (보드 0개 → ②, 3개 다 됨 → ③ …).

## 1. 조립 확인 (사용자는 보고 답하기만)
`docs/HARDWARE_GUIDE.md`(기본 경로, 이것부터), `docs/MINIMAL_BUILD.md`, `docs/WIRING.md, `docs/PERFBOARD.md`, `bom/BOM.md`를 읽고 **그림을 Read로 열어 보여주며** 순서대로 묻는다: `docs/figures/build_today.png`, `docs/figures/v22_minimal_build.png`, `docs/figures/pcb_radar_taps.png`, `docs/figures/perfboard_radar_adapter.png`, `docs/figures/enclosure_exploded.png`.
순서: ① 기판 작은 부품(PTC·MOSFET·C1·R1·R2·LED, 극성) ② 스위치·18650 홀더·XIAO 핀헤더(USB-C가 기판 왼쪽) ③ J2→XIAO BAT 패드 2가닥 ④ **전원 검사**: 배터리 넣고 스위치 ON → 녹색 LED, 멀티미터 VSYS 3.6~4.2 V, 쇼트 없음 ⑤ 만능기판 레이더 어댑터(핀 1·3·5→E2/E3/E4, 2·4→F열, 하네스 A2~A6→ J2.1 B+, U1.GND, U1.D6, U1.D7, U1.D5) ⑥ 배터리 센스 분압→D0 ⑦ 안테나 IPEX '딸깍' + RP-SMA 옆면.
노드에 붙는 센서는 **레이더 하나뿐**이다(PIR·부저는 쓰지 않는다). 키트의 PIR/부저를 노드에 달라고 하지 않는다.
안전 문구를 꼭 말한다: 납땜 중엔 배터리 빼기, 셀 극성 반대 금지, 레이더는 3.6 V에서도 동작하는지 나중에 로그로 확인.

## 2. 보드에 프로그램 넣기 (노드 3개, 완전 자동)
구조(v0.6): **1번 보드만 공유기에 붙는 허브**, 2·3번은 **공유기 정보 없이** 허브를 ESP-NOW로 따라가는 센서 전용이다. 그래서 Wi-Fi 이름/비밀번호는 1번을 구울 때만 쓴다. 아이폰 핫스팟을 공유기로 쓰면 **호환성 최대화(2.4 GHz)** 를 켜야 하고, 노트북도 같은 핫스팟에 붙어 있어야 허브 페이지가 열린다.
1. 묻는다(한 번만, 기억해 둔다): 집 Wi-Fi **이름과 비밀번호**(2.4 GHz). 비밀번호는 다시 출력하지 않는다. 선택: 알림 받을 폰이 있으면 ntfy 토픽 이름을 네가 만들어 준다(예 `groundingsense-` + 무작위 4자).
2. `bash .claude/skills/grounding-setup/scripts/next_node.sh` 로 다음 노드 번호·우선순위·이름을 **자동**으로 정한다 (1번 = 허브, 우선순위 200, USB 상시 전원 권장; 2·3번 = 센서 전용, `--ssid/--pass` 생략).
3. "보드 1개를 USB 케이블로 노트북에 꽂아 주세요 (충전 전용 케이블 말고 데이터 케이블)" → 답을 받으면 `arduino-cli board list`로 포트를 **자동 선택**한다. 안 보이면: "보드의 작은 BOOT 버튼을 누른 채 다시 꽂아 주세요" 한 번 더.
4. 구역 이름만 묻는다("이 보드를 둘 곳은? 거실/침대 옆/현관/기타").
5. `bash .claude/skills/grounding-setup/scripts/flash_node.sh --port <PORT> --id <ID> --priority <PRIO> --zone "<구역>" --ssid "<SSID>" --pass "<PASS>" [--ntfy <topic>]` 실행 → 빌드·업로드·15초 로그.
6. 로그에서 허브는 `[wifi] ip=`(Wi-Fi 성공)·`[net] I am the hub`, 센서는 `[net] hub node 1 found on ch N`(허브 찾음)을, 둘 다 `[radar] ok`(레이더 연결)·`[probe] 50 Hz` 를 찾아 "보드가 허브를 찾았고 레이더도 살아 있어요"처럼 말한다. 센서가 허브를 못 찾으면 **허브(1번)가 먼저 켜져 있어야** 한다(전원·거리 확인, 최대 17초 걸림). `[radar] NOT responding`이면 어댑터 TX/RX 교차 여부를 그림과 함께 확인시킨다(D6↔RX, D7↔TX). 시리얼은 `arduino-cli monitor`가 아니라 스크립트가 pyserial로 보드를 리셋해 읽는다(XIAO C6는 USB-CDC라 리셋 없이는 부팅 로그가 안 보임).
7. 성공하면 `bash .claude/skills/grounding-setup/scripts/mark_node.sh <ID> --zone "<구역>"` 로 기록 → "다음 보드를 꽂아 주세요" 반복. 3개가 끝나면 `http://groundingsense.local/` 을 열어(curl로 `/api/health` 확인 후 브라우저로) 허브·노드 3개·호흡 표시를 확인시키고, **빈 방 캘리브레이션**(10초 방 비우기) 버튼을 안내한다.
알림 유닛(XIAO ESP32-S3, 선택 — OLED·부저·네오픽셀로 낙상을 알린다)은 `bash .claude/skills/grounding-setup/scripts/flash_node.sh --alert --port … --ssid … --pass …`.

## 3. 노트북 수집 프로그램 + 데이터 모으기
1. `cd hub && ./start_lab.sh` 를 **백그라운드**로 실행(Bash run_in_background). 출력의 주소 2개와 QR을 보여준다: 노트북용 `http://<IP>:8000/`, 폰용 `https://<IP>:8443/collect`.
2. 폰 안내(한 단계씩): 같은 Wi-Fi → QR 찍기 → "안전하지 않음" 화면에서 **고급 → 계속** → **카메라 켜기** → 사람 뼈대가 그려지면 OK.
3. 페이지에서 이름·장소 적고 프로토콜 **기본 6분**부터: 시작 → 화면 큰 글씨대로 움직이기 → 중지. 그다음 **낙상 5회**(매트!), **호흡 3분**.
4. 네가 `curl http://127.0.0.1:8000/api/collect/status`로 `nodes_online`·`links`·`windows_written`을 확인하며 "지금 잘 쌓이고 있어요 / 노드가 안 보여요(전원·Wi-Fi·방화벽)"를 알려준다.
5. 보드가 아직 없으면 `hub/.venv/bin/python -m gsense.simulator --scenario mixed` 를 백그라운드로 띄워 연습시킨다(가짜 노드 3개).
자세한 화면 설명: `docs/COLLECT.md`.

## 4. 학습 → 보드에 반영
1. `bash .claude/skills/grounding-setup/scripts/train.sh` (또는 수집 페이지의 **모델 학습 시작** 버튼) → 정확도·클래스 수를 쉬운 말로("서기/앉기/걷기/눕기/낙상/빈방을 88% 맞힙니다. 세션이 2개 이상이면 더 정직한 숫자가 나와요").
2. 허브는 `/api/nodes`의 IP로 `bash .claude/skills/grounding-setup/scripts/ota.sh --ip <IP>`(USB 불필요). **센서 전용 노드(2·3번)는 IP가 없어 OTA가 안 되므로** USB로 `flash_node.sh --id N --zone …`(SSID 불필요)을 다시 실행한다.
3. `http://groundingsense.local/api/config` 의 `model`이 `edge-tree-날짜`로 바뀌면 성공.

## 5. 나머지
- 케이스 출력: `enclosure/print/README.md` — `CSI-NODE-PWR_v25_2plates.3mf` 하나를 열면 플레이트 2장(1: 트레이+쿠폰, 2: 커버+스탠드). **1 → 2 순서**로, 1번을 찍고 쿠폰으로 치수를 맞춰 본 뒤 2번을 건다. 검정 PETG Basic.
  프리셋이 붙었는지 **반드시 눈으로 확인**시킨다(안 붙으면 서포트가 빠진 채로 출력된다): 필라멘트 `PETG Basic Black GS v25d`, 프로세스 `0.20mm PETG GroundingSense v25d`(앞에 `*`가 있으면 이름 왼쪽 ↺ 클릭). 슬라이스 후 **플레이트 1 ≈ 44.8 g / 1h49m**, **플레이트 2 ≈ 105.5 g / 4h16m**(서포트 23 g)이면 정상.
  팀원 PC에 프리셋이 없으면 「파일 › 가져오기 › 설정 가져오기」로 `petg_overrides.json`과 `petg_filament.json`을 넣는다.
- 대시보드: `cd web && npm install && npm run dev` → `http://localhost:3000`. iPhone 앱: `app/ios` + `xcodegen generate`(Mac).
- 프로젝트 전체 그림(팀원용 플레이북): `docs/PLAYBOOK.md` (GitHub에서 바로 읽힘). 발표용 HTML 버전: `docs/playbook.html`.

## 막혔을 때 (네가 먼저 확인)
| 증상 | 조치 |
|---|---|
| arduino-cli 없음/코어 없음 | `scripts/firmware_setup.sh` 재실행; Windows는 새 Git Bash |
| 업로드 `No serial data received` | BOOT 누른 채 꽂기 → 재실행; 포트 이름 바뀜 주의 |
| `[wifi] FAILED` | 2.4 GHz인지(아이폰 핫스팟은 호환성 최대화), 비밀번호 오타, 따옴표/특수문자. 허브만 해당 |
| 센서 `허브 미발견` | 1번(허브)이 켜져 있고 Wi-Fi에 붙었는지; 두 보드를 가까이 |
| 허브 페이지 안 열림(연결 거부) | 허브가 아직 센서 역할 — 옛 펌웨어 보드가 허브를 선점. 1번은 priority 200 |
| 레이더 `NOT responding` | TX/RX 교차, VCC, 256000 baud |
| 허브 안 정해짐 | 3대 같은 공유기, 6초 대기 |
| 폰 카메라 안 켜짐 | https://…:8443 인지 |
| 노트북에 노드 0 | 방화벽 UDP 5005, 같은 Wi-Fi, `GS_ADVERTISE_IP=<노트북IP>` |
