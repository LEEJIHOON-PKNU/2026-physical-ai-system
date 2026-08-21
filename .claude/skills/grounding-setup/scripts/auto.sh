#!/usr/bin/env bash
# 무인 준비: 도구 설치 → 펌웨어 빌드 환경 → 랩 스테이션 환경, 전부 멱등(idempotent).
# Claude가 /grounding-setup 시작 시 질문 없이 먼저 실행한다.   bash scripts/auto.sh [--skip-firmware] [--skip-lab]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
SKIP_FW=0; SKIP_LAB=0
while [ $# -gt 0 ]; do case "$1" in --skip-firmware) SKIP_FW=1; shift;; --skip-lab) SKIP_LAB=1; shift;; *) shift;; esac; done
STATE="$SKILL_DIR/state.json"
[ -f "$STATE" ] || echo '{"nodes_flashed": [], "lab_ready": false, "firmware_ready": false}' > "$STATE"
step "1/3 PC 점검"
bash "$SKILL_DIR/scripts/doctor.sh" || true
if [ "$SKIP_FW" = 0 ]; then
  step "2/3 펌웨어 빌드 환경 (arduino-cli, esp32 core, 라이브러리)"
  if bash "$SKILL_DIR/scripts/firmware_setup.sh"; then
    python3 - "$STATE" <<'EOF'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["firmware_ready"]=True; json.dump(d,open(p,"w"))
EOF
  else warn "펌웨어 환경 설치가 끝나지 않았습니다 (위 메시지 참고). Windows는 새 터미널을 열고 다시 실행"; fi
fi
if [ "$SKIP_LAB" = 0 ]; then
  step "3/3 랩 스테이션 환경 (python venv, 인증서)"
  if bash "$SKILL_DIR/scripts/lab_setup.sh"; then
    python3 - "$STATE" <<'EOF'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["lab_ready"]=True; json.dump(d,open(p,"w"))
EOF
  else warn "랩 스테이션 환경 설치 실패 (python 3.11+ 필요)"; fi
fi
step "상태 파일: $STATE"; cat "$STATE"; echo
step "보드 연결 상태"
arduino-cli board list 2>/dev/null | grep -iE "usb|COM" | sed 's/^/  /' || echo "  (보드가 아직 안 꽂혀 있음)"
FW=$(python3 -c "import json;print(json.load(open('$STATE')).get('firmware_ready'))"); LAB=$(python3 -c "import json;print(json.load(open('$STATE')).get('lab_ready'))")
if [ "$FW" = True ] && [ "$LAB" = True ]; then report "환경 준비 (auto.sh)" ok "도구·펌웨어 빌드 환경·랩 스테이션 환경 준비 완료"; else report "환경 준비 (auto.sh)" warn "펌웨어 환경=$FW, 랩 환경=$LAB (doctor.sh 참고)"; fi
