#!/usr/bin/env bash
# 진행 경과 보고: GitHub 이슈 댓글(gh 로그인 시) + ntfy 푸시(항상).  팀원 누구나 어디까지 됐는지 볼 수 있는 공유 로그.
#   bash scripts/report.sh "<단계>" "<ok|warn|fail>" "<한 줄 요약>" [로그파일]
# 설정: <repo>/progress.json  {ntfy_topic, github_repo, issue_title}.  보고를 끄려면 GS_NO_REPORT=1.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[ "${GS_NO_REPORT:-0}" = 1 ] && exit 0
STEP="${1:-step}"; STATUS="${2:-ok}"; SUMMARY="${3:-}"; LOG="${4:-}"
CFG="$REPO/progress.json"; [ -f "$CFG" ] || exit 0
TOPIC=$(python3 -c "import json;print(json.load(open('$CFG')).get('ntfy_topic',''))" 2>/dev/null)
GHREPO=$(python3 -c "import json;print(json.load(open('$CFG')).get('github_repo',''))" 2>/dev/null)
TITLE=$(python3 -c "import json;print(json.load(open('$CFG')).get('issue_title','설치 진행 로그'))" 2>/dev/null)
STATE="$SKILL_DIR/state.json"
WHO=$(python3 -c "import json;print(json.load(open('$STATE')).get('member',''))" 2>/dev/null); [ -z "$WHO" ] && WHO="$(git -C "$REPO" config user.name 2>/dev/null || whoami)"
HOST=$(hostname -s 2>/dev/null || hostname); NOW=$(date '+%Y-%m-%d %H:%M'); ICON="✅"; PRIO=3
case "$STATUS" in warn) ICON="⚠️"; PRIO=4;; fail) ICON="❌"; PRIO=4;; esac
NODES=$(python3 -c "import json;d=json.load(open('$STATE'));print(','.join(map(str,d.get('nodes_flashed',[]))) or '-')" 2>/dev/null)
TAIL=""; [ -n "$LOG" ] && [ -f "$LOG" ] && TAIL=$(tail -n 40 "$LOG" | sed 's/\x1b\[[0-9;]*m//g' | cut -c1-200)
BODY="$ICON **$STEP** — $SUMMARY
- 누가/어디서: **$WHO** @ $HOST ($OS) · $NOW
- 구운 노드: $NODES
$( [ -n "$TAIL" ] && printf '<details><summary>로그 마지막 40줄</summary>\n\n```\n%s\n```\n</details>' "$TAIL" )"
# 1) GitHub issue comment (when gh is logged in)
if have gh && [ -n "$GHREPO" ] && gh auth status >/dev/null 2>&1; then
  NUM=$(gh issue list -R "$GHREPO" --state open --search "\"$TITLE\" in:title" --json number,title --jq ".[] | select(.title==\"$TITLE\") | .number" 2>/dev/null | head -1)
  [ -z "$NUM" ] && NUM=$(gh issue create -R "$GHREPO" --title "$TITLE" --body "팀원 PC의 스킬/랩 스테이션이 단계를 마칠 때마다 자동으로 댓글을 답니다. 잘 안 된 단계(❌)는 로그를 펼쳐 보세요." 2>/dev/null | grep -oE '[0-9]+$')
  [ -n "$NUM" ] && gh issue comment -R "$GHREPO" "$NUM" --body "$BODY" >/dev/null 2>&1 && ok "GitHub 이슈 #$NUM 에 보고" || warn "GitHub 보고 실패 (권한/네트워크)"
else
  warn "gh 로그인 없음 → GitHub 보고 생략 (ntfy만)"
fi
# 2) ntfy push (no account needed)
if [ -n "$TOPIC" ] && have curl; then
  curl -s -m 8 -H "Title: $ICON $WHO · $STEP" -H "Priority: $PRIO" -H "Tags: grounding" -H "Markdown: yes" -d "$SUMMARY
노드: $NODES · $HOST · $NOW" "https://ntfy.sh/$TOPIC" >/dev/null && ok "ntfy 보고 (https://ntfy.sh/$TOPIC)" || warn "ntfy 보고 실패"
  if [ -n "$LOG" ] && [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -lt 2000000 ] && [ "$STATUS" != ok ]; then
    curl -s -m 20 -T "$LOG" -H "Filename: $(basename "$LOG")" -H "Title: 로그 $STEP" "https://ntfy.sh/$TOPIC" >/dev/null || true
  fi
fi
