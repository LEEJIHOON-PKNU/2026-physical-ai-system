---
name: grounding-setup
description: GroundingSense(Wi-Fi CSI + 레이더 비접촉 모니터링) 팀원용 '알아서 해주는' 설치 도우미. 팀원은 전자·코딩 지식이 없다는 전제로, 도구 설치·펌웨어 빌드·업로드·랩 스테이션·데이터 수집·학습·OTA를 Claude가 직접 실행하고, 사람에게는 "보드 꽂기, 선 확인, 블루투스 설정 페이지에서 Wi-Fi 고르기" 같은 꼭 필요한 것만 쉬운 말로 묻는다(Wi-Fi 비밀번호는 묻지 않는다. 사람이 그 페이지에 직접 넣는다). /grounding-setup, "설치", "조립", "펌웨어", "노드", "랩 스테이션", "데이터 수집", "학습" 이라는 말이 나오면 사용.
---

# GroundingSense 설치 도우미 (자동 진행 규칙)

상대는 **전자공학·코딩 경험이 전혀 없는 팀원**이다. 그래서:
- 명령어를 사용자에게 치라고 하지 않는다. **모든 명령은 네가 실행**한다. 사용자는 보드를 꽂고, 선을 확인하고, 화면을 보고 "네/아니오"만 답한다.
- 전문 용어를 쓰면 바로 풀어 쓴다 (예: "펌웨어 = 보드 안에 들어가는 프로그램", "허브 = 4개 중 대표 보드 1대", "센서 = 나머지 3대, 설정 없음", "랩 스테이션(서버) = 노트북에서 도는 수집 프로그램").
- 질문은 AskUserQuestion으로, 한 번에 하나, 선택지를 준다. 기술적 선택(버전, 포트, 파티션, 라이브러리)은 **네가 정한다**.
- 스크립트가 실패하면 출력 마지막 20줄을 읽고 스스로 고쳐 재시도한다. 에러 메시지를 사용자에게 그대로 보여주지 않는다. 3번 실패하면 상황을 한 문장으로 요약하고 `docs/`의 관련 문서를 안내한다.
- 진행 상황은 `state.json`(이 스킬 폴더)에 기록되고(`scripts/auto.sh`, `scripts/mark_node.sh`), 다음 세션에서 이어서 한다. 시작할 때 `state.json`이 있으면 "지난번에 여기까지 했어요"라고 알려준다.
- 경로: 이 스킬이 레포 안(`.claude/skills/grounding-setup/`)에 있으면 그 레포가 대상. **모든 스크립트는 레포 루트에서 `bash .claude/skills/grounding-setup/scripts/<이름>.sh` 로 부른다** (Windows는 Git Bash). 레포 루트에 `scripts/` 폴더는 없으므로 `bash scripts/…` 로 부르면 실패한다.

## 0. 시작 (항상, 질문 없이)
0. `state.json`에 `member`(팀원 이름)가 없으면 딱 한 번 "이름이 뭐예요?"를 묻고 저장한다: `python3 -c "import json;p='.claude/skills/grounding-setup/state.json';d=json.load(open(p)) if __import__('os').path.exists(p) else {};d['member']='<이름>';json.dump(d,open(p,'w'),ensure_ascii=False)"`.
   모든 단계의 결과는 **팀 공유 채널에 자동으로 기록**된다(팀원 누구나 열람)(`scripts/report.sh` → GitHub 이슈 "설치 진행 로그" 댓글 + ntfy 푸시, 설정은 `progress.json`). 스크립트가 알아서 부르므로 너는 신경 쓰지 않아도 되지만, 스크립트 밖에서 중요한 일이 끝나거나 막히면 `bash .claude/skills/grounding-setup/scripts/report.sh "<단계>" "<ok|warn|fail>" "<한 줄>"` 로 직접 보고한다. GitHub 보고는 `gh auth status`가 되어 있을 때만 가므로, auto.sh 결과에 "gh 로그인 없음"이 보이면 사용자에게 "터미널에 `! gh auth login` 을 입력하고 브라우저에서 승인만 눌러 주세요(1분)"라고 한 번 안내한다(거부해도 ntfy 보고는 된다).
1. `bash .claude/skills/grounding-setup/scripts/auto.sh` 를 바로 실행한다. PC 점검, arduino-cli/esp32 코어/라이브러리 설치, 파이썬 환경, 인증서까지 전부 자동(이미 되어 있으면 건너뜀, 5~10분).
   실행 중에는 "설치 중입니다(약 N분)…" 정도만 말한다. 끝나면 ✔/✘ 표를 한 줄씩 쉬운 말로 요약한다.
2. 그 다음 한 가지만 묻는다: **"지금 뭘 할까요?"** (선택지: ① 조립 확인 ② 보드에 프로그램 넣기 ③ 노트북 수집 프로그램 켜고 데이터 모으기 ④ 학습해서 보드에 반영 ⑤ 케이스/대시보드/앱). `state.json`의 `boards`를 보고 자연스러운 다음 단계를 첫 번째로 추천한다 (허브 없음 → ② 허브, 센서 3개 미만 → ② 센서, 다 됨 → ③ …).

## 1. 조립 확인 (사용자는 보고 답하기만)
`docs/HARDWARE_GUIDE.md`(이것만 따라 하면 된다)와 `bom/BOM.md`를 읽고 **그림을 Read로 열어 보여주며** 순서대로 묻는다: `docs/figures/node_wiring.png`(점퍼선 5가닥), `docs/figures/node_exploded.png`(케이스에 넣기), `docs/figures/power_path.svg`(전원), `docs/figures/roles_and_ids.svg`(역할·번호).
**인두도 납도 쓰지 않는다.** 순서: ① 점퍼선 5가닥을 XIAO 와 레이더 핀에 꽂기(5V–VCC 빨강, GND–GND 검정, D7–TX 초록, D6–RX 노랑, D5–OUT 보라) ② 안테나 IPEX 를 XIAO 소켓에 '딸깍' ③ 안테나 막대를 케이스 오른쪽 끝 구멍에 끼우고 너트 조이기 ④ XIAO(USB-C 가 왼쪽 벽)와 레이더(무늬면 위)를 각자 자리에 얹기 ⑤ 남는 선을 아래 빈 공간으로 밀어 넣고 뚜껑 '딸깍' ⑥ USB 꽂고 시리얼에 `[radar] ok` 확인.
노드에 붙는 센서는 **레이더 하나뿐**이다(PIR·부저는 쓰지 않는다). 키트의 PIR/부저를 노드에 달라고 하지 않는다.
꼭 말할 것: 빨강·검정을 반대로 꽂으면 레이더가 죽는다. 커넥터가 덜 들어가면 보드가 자리에 안 앉으니 억지로 누르지 말고 다시 꽂는다. 배터리는 이번에 쓰지 않는다.

## 2. 보드에 프로그램 넣기 (보드 4개 = 허브 1 + 센서 3, 완전 자동)
구조(v0.7, `docs/FIRMWARE_GUIDE.md`): 프로그램은 두 가지뿐이다. **`hub.bin`은 딱 1대**(집 공유기에 붙는 대표), **`sensor.bin`은 나머지 3대에 똑같이**(설정 0. Wi-Fi 비밀번호도 번호도 없고 허브가 번호 2·3·4를 자동으로 준다). 서버(노트북 `start_lab.sh`)는 허브가 비콘으로 스스로 찾고, 빈 방 기준선도 레이더를 보고 자동으로 잡는다. 보드 4대 모두 이 구조로 구워져 검증까지 끝났다(허브 = MAC A0:F2:62:85:C6:C0).
**Wi-Fi 는 절대 USB 로 넣지 않는다.** USB 는 프로그램을 넣을 때만 쓴다. 허브는 자격증명이 없으면 부팅하면서 블루투스 프로비저닝(`PROV_GroundingSense`, PoP `grounding`)을 열고, 사람은 **노트북 크롬에서 https://pknu-leejihoon.github.io/groundingsense-setup/ → [허브 찾기]** 로 Wi-Fi 를 넣는다. 그러니 Wi-Fi 이름·비밀번호를 **묻지 마라**. 예비 수단은 폰 앱 "ESP BLE Provisioning"(QR `docs/figures/prov_qr.png`)과 폰 Wi-Fi 목록의 `GroundingSense-Setup` 설정 화면.

0. **가장 쉬운 길(기본)**: 보드를 전부 꽂게 한 뒤 `hub/.venv/bin/python firmware/setup_all.py` 한 번이면 된다. 찾기·역할·굽기까지 USB 로 하고, 그다음 설정 페이지를 열어 주고 허브가 Wi-Fi 에 붙기를 기다린 뒤 번호 확인·서버·화면 열기를 이어서 한다. Wi-Fi 만 다시 넣으려면 `--wifi-only`(보드를 꽂지 않아도 된다). 아래 1~6은 한 대씩 할 때.
1. `bash .claude/skills/grounding-setup/scripts/next_node.sh` → `hub` 또는 `sensor N/3` 이 나온다. 허브가 이미 있으면 센서만 남은 것.
2. 허브든 센서든 **아무것도 묻지 않는다.** Wi-Fi 이름·비밀번호는 굽는 단계에서 필요 없다(블루투스로 넣는다).
3. "보드 1개를 USB 케이블로 노트북에 꽂아 주세요 (충전 전용 케이블 말고 데이터 케이블)" → `arduino-cli board list`로 포트를 **자동 선택**한다. 안 보이면: "보드의 작은 BOOT 버튼을 누른 채 다시 꽂아 주세요".
4. `bash .claude/skills/grounding-setup/scripts/flash_node.sh --role hub --port <PORT> [--ntfy <topic>]` 또는 `… --role sensor --port <PORT>` → 빌드(`firmware/build.sh`)·MAC 확인(허브 보드에 센서를 덮어쓰면 멈춤)·업로드·시리얼 로그. 결과는 `state.json`의 `boards`에 MAC별로 기록된다.
5. 로그에서 허브는 `[prov]`(블루투스 설정 대기 = 정상. 설정 페이지로 안내한다)·Wi-Fi 를 넣은 뒤에는 `[wifi] ip=`·`[web] hub API`, 센서는 `[net] hub node 1 found on ch N` + `[id] hub assigned node N (saved)`, 둘 다 `[radar] ok`·`[probe] 50 Hz`를 찾아 "보드가 허브를 찾았고 번호 N을 받았고 레이더도 살아 있어요"처럼 말한다. 센서가 허브를 못 찾으면 **허브(1대)가 먼저 켜져 있어야** 한다(전원·거리, 최대 20초). `[radar] NOT responding`이면 어댑터 TX/RX 교차 여부를 그림과 함께 확인시킨다(D6↔RX, D7↔TX).
6. 구역 이름은 나중에 허브 페이지에서: `bash .claude/skills/grounding-setup/scripts/mark_node.sh <번호> --zone "거실"` (허브 `/api/zones`에 저장). "다음 보드를 꽂아 주세요" 반복. 다 끝나면 `http://groundingsense.local/`을 열어(curl `/api/health` 확인 후 브라우저로) 허브·센서·호흡 표시를 확인시킨다. 빈 방 보정은 **자동**(방을 30초 비우면 됨)이라 버튼을 누르라고 하지 않는다.
알림 유닛(XIAO ESP32-S3, 선택. OLED·부저·네오픽셀로 낙상을 알린다)은 `bash .claude/skills/grounding-setup/scripts/flash_node.sh --alert --port … --ssid … --pass …`. 이 보드만 블루투스 프로비저닝이 없어서 Wi-Fi 를 구울 때 넣는다.

## 3. 노트북 수집 프로그램 + 데이터 모으기
1. `cd hub && ./start_lab.sh` 를 **백그라운드**로 실행(Bash run_in_background). 출력의 주소 2개와 QR을 보여준다: 노트북용 `http://<IP>:8000/`, 폰용 `https://<IP>:8443/collect`.
2. 폰 안내(한 단계씩): 같은 Wi-Fi → QR 찍기 → "안전하지 않음" 화면에서 **고급 → 계속** → 1번 칸에서 **카메라를 쓸지 고르기**(카메라로 자동 라벨 / 카메라 없이) → 시작을 누르면 카메라(고른 경우)와 노드 신호를 확인한 뒤 녹화가 시작된다. 카메라 세션이면 사람 뼈대가 그려지면 OK. 수집 중 신호 알약이 빨강이면 프로토콜이 저절로 멈추고 기다린다.
3. 페이지에서 이름·장소 적고 프로토콜 **기본 6분**부터: 시작 → 화면 큰 글씨대로 움직이기 → 중지. 그다음 **낙상 5회**(매트!), **호흡 3분**.
4. 네가 `curl http://127.0.0.1:8000/api/collect/status`로 `nodes_online`·`links`·`windows_written`을 확인하며 "지금 잘 쌓이고 있어요 / 노드가 안 보여요(전원·Wi-Fi·방화벽)"를 알려준다.
5. 보드가 아직 없으면 `hub/.venv/bin/python -m gsense.simulator --scenario mixed` 를 백그라운드로 띄워 연습시킨다(가짜 노드 4개).
자세한 화면 설명: `docs/COLLECT.md`.

## 4. 학습 → 보드에 반영
1. `bash .claude/skills/grounding-setup/scripts/train.sh` (또는 수집 페이지의 **모델 학습 시작** 버튼) → 정확도·클래스 수를 쉬운 말로("서기/앉기/걷기/눕기/낙상/빈방을 88% 맞힙니다. 세션이 2개 이상이면 더 정직한 숫자가 나와요").
2. 허브는 `/api/nodes`의 IP로 `bash .claude/skills/grounding-setup/scripts/ota.sh --ip <IP>`(USB 불필요). **센서는 IP가 없어 OTA가 안 되므로** USB로 `flash_node.sh --role sensor --port …`를 다시 실행한다(번호는 그대로 유지된다).
3. `http://groundingsense.local/api/config` 의 `model`이 `edge-tree-날짜`로 바뀌면 성공.

## 5. 나머지
- 케이스 출력은 `enclosure/print/README.md` 대로. **쿠폰 판(`CSI-NODE_v27_coupon.3mf`)을 맨 처음 한 번** 찍어 실제 XIAO 에 점퍼선을 꽂은 채 얹어 보고, 덜컹거리지 않으면 **노드 판(`CSI-NODE_v27_node.3mf`)을 노드 수만큼** 찍는다. 검정 PETG Basic, 서포트는 쓰지 않는다.
  설정이 붙었는지 **눈으로 확인**시킨다. 프로세스 이름은 `* 0.20mm Standard @BBL A1M`로 뜨는 게 정상이고(프리셋을 안 넣은 컴퓨터에서는 프로젝트가 들고 온 값이 "수정됨"으로 얹힌다), 이름 대신 **강도 › 벽 수 = 3(주황색)** 과 **서포트 › 서포트 활성화 = 꺼짐**을 보게 한다. 프로세스 이름 왼쪽 **↺ 는 절대 누르지 않게** 한다(누르면 서포트가 켜진 기본값으로 돌아간다). 슬라이스 후 **쿠폰 ≈ 11 g / 44분**, **노드 판 ≈ 46 g / 2h16m**(서포트 0)이면 정상.
  팀원 PC에 프리셋이 없으면 「파일 › 가져오기 › 설정 가져오기」로 `petg_process.json`과 `petg_filament.json`을 넣는다.
  치수가 어긋나면 `enclosure/spec.py`의 `DUPONT_SHELL_LEN_MM`을 실측값으로 고치고 `python3 enclosure/build.py` → `enclosure/print/make_print.sh`.
- 대시보드: `cd web && npm install && npm run dev` → `http://localhost:3000`. iPhone 앱: `app/ios` + `xcodegen generate`(Mac).
- 프로젝트 전체 그림(팀원용 플레이북): `docs/PLAYBOOK.md` (GitHub에서 바로 읽힘). 발표용 HTML 버전: `docs/playbook.html`.

## 막혔을 때 (네가 먼저 확인)
| 증상 | 조치 |
|---|---|
| arduino-cli 없음/코어 없음 | `scripts/firmware_setup.sh` 재실행; Windows는 새 Git Bash |
| 업로드 `No serial data received` | BOOT 누른 채 꽂기 → 재실행; 포트 이름 바뀜 주의 |
| 허브 `[wifi] … not reachable` / `[setup]` | 2.4 GHz인지(아이폰 핫스팟은 호환성 최대화), 비밀번호 오타. 폰으로 `GroundingSense-Setup`에 붙어 다시 넣으면 됨. 허브만 해당 |
| 센서 `허브 미발견` / LED 1초 켜짐·꺼짐 | 허브가 켜져 있는지(공유기는 없어도 됨); 두 보드를 가까이 |
| 허브 페이지 안 열림 | 허브가 Wi-Fi에 못 붙음(`[setup]` 로그) → 폰으로 Wi-Fi 설정; 폰/노트북이 같은 Wi-Fi인지 |
| 레이더 `NOT responding` | TX/RX 교차, VCC, 256000 baud |
| 같은 보드에 번호 두 개 | `curl -X POST http://groundingsense.local/api/ids/reset` 후 센서 재부팅 |
| 폰 카메라 안 켜짐 | https://…:8443 인지 |
| 노트북에 노드 0 | 노트북과 허브가 **같은 Wi-Fi**인지(비콘은 같은 망에서만), 방화벽 UDP 5005/5006, `GS_ADVERTISE_IP=<노트북IP>` |
