#!/usr/bin/env bash
# DB로 학습 → ml/models/latest.pkl + firmware/csi-node/model_params.h (노드용 결정 트리).  bash scripts/train.sh [--db path]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
DB="$REPO/hub/data/gsense.db"
while [ $# -gt 0 ]; do case "$1" in --db) DB="$2"; shift 2;; *) echo "unknown $1"; exit 1;; esac; done
[ -f "$DB" ] || { fail "DB 없음: $DB (먼저 세션을 녹화하거나 팀원의 gsense.db 를 hub/data/ 에 복사)"; exit 1; }
PY="$REPO/ml/.venv/bin/python"; [ -x "$PY" ] || PY=python3
step "train from $DB"
cd "$REPO/ml" && run_logged train "$PY" -m gsense_ml.train --db "$DB" -o models/latest.pkl --export-c "$REPO/firmware/csi-node/model_params.h" --report models/latest_report.json || { report "모델 학습" fail "학습 실패" "$LAST_LOG"; exit 1; }
ok "models/latest.pkl, models/latest_report.json, firmware/csi-node/model_params.h"
SUM=$(python3 -c "import json;r=json.load(open('models/latest_report.json'));cv=r.get('cv') or {};print(f\"창 {r['n']}개, 클래스 {list(r['classes'])}, CV 정확도 {cv.get('accuracy','-')}, 엣지 트리 {r.get('edge_nodes')}노드\")")
report "모델 학습" ok "$SUM" "$LAST_LOG"
echo "  다음: bash scripts/ota.sh --ip <노드IP>  (또는 flash_node.sh 로 USB 업로드)"
