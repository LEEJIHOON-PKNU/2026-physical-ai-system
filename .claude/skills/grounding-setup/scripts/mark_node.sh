#!/usr/bin/env bash
# 구역 이름을 허브에 붙인다 (v0.7: 번호는 허브가 자동으로 주므로 '굽기 기록'은 flash_node.sh 가 한다).
#   bash scripts/mark_node.sh <node_id> --zone "거실"  [--hub http://groundingsense.local]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
STATE="$SKILL_DIR/state.json"; ID="$1"; shift; ZONE=""; HUB="http://groundingsense.local"
while [ $# -gt 0 ]; do case "$1" in --zone) ZONE="$2"; shift 2;; --hub) HUB="$2"; shift 2;; *) shift;; esac; done
[ -z "$ID" ] || [ -z "$ZONE" ] && { fail "mark_node.sh <번호> --zone <이름>"; exit 1; }
if curl -sf -m 4 -X POST "$HUB/api/zones" -H 'Content-Type: application/json' -d "{\"node_id\":$ID,\"name\":\"$ZONE\"}" >/dev/null; then ok "허브에 저장: node $ID = $ZONE"; else warn "허브($HUB)에 닿지 않아 로컬에만 기록"; fi
python3 - "$STATE" "$ID" "$ZONE" <<'EOF2'
import json, sys, os
p, nid, zone = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(p)) if os.path.exists(p) else {}
d.setdefault("zones", {})[str(nid)] = zone
json.dump(d, open(p, "w"), ensure_ascii=False, indent=1); print(d.get("zones"))
EOF2
