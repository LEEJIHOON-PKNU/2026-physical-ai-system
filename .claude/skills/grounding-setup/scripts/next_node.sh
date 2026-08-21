#!/usr/bin/env bash
# 다음에 굽을 노드 번호와 허브 우선순위를 상태 파일에서 자동으로 정한다.  출력: "ID PRIORITY NAME"
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
STATE="$SKILL_DIR/state.json"; [ -f "$STATE" ] || echo '{"nodes_flashed": []}' > "$STATE"
python3 - "$STATE" <<'EOF'
import json,sys
d=json.load(open(sys.argv[1])); done=set(int(x) for x in d.get("nodes_flashed",[]))
nid=next(i for i in range(1,9) if i not in done)
prio=10 if nid==1 else 0          # 첫 노드 = 허브 고정(USB 상시 전원 권장), 나머지 자동 선출 후보
print(nid, prio, {1:"node-a",2:"node-b",3:"node-c"}.get(nid, f"node-{nid}"))
EOF
