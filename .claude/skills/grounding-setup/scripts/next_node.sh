#!/usr/bin/env bash
# 다음에 굽을 역할을 상태 파일에서 정한다.  출력: "hub" 또는 "sensor N/3" (v0.7: 허브 1대 + 센서 3대, 센서는 전부 같은 파일)
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
STATE="$SKILL_DIR/state.json"; [ -f "$STATE" ] || echo '{}' > "$STATE"
python3 - "$STATE" <<'EOF2'
import json, sys
d = json.load(open(sys.argv[1])); boards = d.get("boards", {})
hub = [m for m, b in boards.items() if b.get("role") == "hub"]
sensors = [m for m, b in boards.items() if b.get("role") == "sensor"]
if not hub: print("hub")
else: print(f"sensor {len(sensors)+1}/3" if len(sensors) < 3 else "done (허브 1 + 센서 3 모두 완료)")
EOF2
