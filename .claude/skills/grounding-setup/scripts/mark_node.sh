#!/usr/bin/env bash
# 노드 N 굽기 성공을 상태 파일에 기록.  bash scripts/mark_node.sh 1 [--zone "거실"]
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
STATE="$SKILL_DIR/state.json"; ID="$1"; ZONE="${3:-}"
python3 - "$STATE" "$ID" "$ZONE" <<'EOF'
import json,sys,time
p,nid,zone=sys.argv[1],int(sys.argv[2]),sys.argv[3]
d=json.load(open(p)) if __import__("os").path.exists(p) else {}
d.setdefault("nodes_flashed",[]); d.setdefault("zones",{})
if nid not in d["nodes_flashed"]: d["nodes_flashed"].append(nid)
if zone: d["zones"][str(nid)]=zone
d["last_flash"]=time.strftime("%Y-%m-%d %H:%M")
json.dump(d,open(p,"w"),ensure_ascii=False); print(d)
EOF
