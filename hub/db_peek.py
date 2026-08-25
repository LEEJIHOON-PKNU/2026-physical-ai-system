#!/usr/bin/env python3
"""gsense.db 안을 서버 없이 들여다보는 도구.

허브를 띄우면 /api/db/stats 로 같은 숫자를 볼 수 있지만, 그러려면 허브가 돌아야 하고
포트가 열려야 하고 브라우저가 있어야 한다.  이 스크립트는 그 셋 다 없이 파일만 있으면 된다.

  * 표준 라이브러리만 쓴다.  hub/.venv 를 켜지 않아도, numpy 가 없어도 돈다.
  * **읽기 전용**으로 연다.  허브가 데이터를 쓰는 중에 실행해도 DB 를 건드리지 않는다.
  * 세는 데서 그치지 않고 **학습에 쓸 수 있는 데이터인지**를 본다.  창(window) 개수보다
    라벨이 몇 개 붙었고 어떤 라벨이 몇 개인지가 실제로 중요하기 때문이다.

    python3 hub/db_peek.py                     요약
    python3 hub/db_peek.py --sessions 30       세션 목록
    python3 hub/db_peek.py --session <id>      세션 하나 자세히
    python3 hub/db_peek.py --sql "SELECT ..."  직접 질의 (SELECT 만 된다)
    python3 hub/db_peek.py --html              브라우저로 볼 파일 하나 만들기
    python3 hub/db_peek.py --db hub/data-smoke/gsense.db
"""
from __future__ import annotations

import argparse
import array
import html
import json
import math
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DB = HERE / "data" / "gsense.db"
TABLES = ("sessions", "labels", "pose_frames", "windows", "vitals", "states", "events")
#: 이 이름으로 시작하는 세션은 시험 삼아 켠 것으로 본다.
THROWAWAY = ("test", "debug", "temp", "tmp", "asdf", "ㅁㄴㅇ")
#: 학습에서 한 클래스가 살아남으려면 최소 이만큼은 있어야 한다 (train.py 의 min_per_class).
MIN_PER_CLASS = 10
#: windows.label 은 수집할 때 붙은 라벨이고, train.py 는 그걸 그대로 쓰지 않는다.
#: 수동으로 누른 세션은 누름 타임라인에서 라벨을 다시 만든다 (train.py 의 load_db).
#: 그래서 저장된 분포만 보면 "fall 이 너무 많다" 같은 잘못된 결론이 나온다.
TRAIN_PY = HERE.parent / "ml" / "gsense_ml" / "train.py"
FALLBACK_RULES = {"TRIM_LEAD": 1.0, "FALL_SPAN": 4.0}


def label_rules() -> tuple[dict, str]:
    """train.py 의 라벨 재구성 규칙.  값이 거기서 바뀌면 여기도 따라간다."""
    import re
    try:
        src = TRAIN_PY.read_text(encoding="utf-8")
        got = {}
        for k in FALLBACK_RULES:
            m = re.search(rf"^{k}\s*=\s*([\d.]+)", src, re.M)
            if m:
                got[k] = float(m.group(1))
        if len(got) == len(FALLBACK_RULES):
            return got, str(TRAIN_PY.relative_to(HERE.parent))
    except OSError:
        pass
    return dict(FALLBACK_RULES), "기본값 (train.py 를 못 읽었다)"


def rebuilt_dist(conn: sqlite3.Connection) -> tuple[list, dict, str]:
    """train.py 가 실제로 학습에 넣는 라벨 분포를 같은 규칙으로 다시 계산한다.

    수동으로 누른 세션은 누름 타임라인에서 다시 만들고, 누름이 없는 세션(카메라 라벨)은
    저장된 라벨을 그대로 쓴다.  DB 는 건드리지 않는다."""
    rules, src = label_rules()
    lead, span = rules["TRIM_LEAD"], rules["FALL_SPAN"]
    presses: dict[str, list] = {}
    for sid, tp, lab in conn.execute(
            "SELECT session, t, label FROM labels WHERE source IN ('manual','button') ORDER BY session, t"):
        presses.setdefault(sid, []).append((float(tp), lab))

    counts: dict[str, list] = {}          # label -> [창 수, {세션}]
    # n_links=0 인 창은 train.py 의 mask() 가 버린다.  CSI 링크가 죽은 동안의 창인데,
    # 예전 낙상 창의 절반이 여기 해당해서 모델이 "신호 없음 = 낙상"을 배웠던 자리다.
    for sid, t, stored in conn.execute(
            "SELECT session, t, label FROM windows WHERE n_links >= 1 ORDER BY session, t"):
        ev = presses.get(sid)
        if ev is None:
            new = stored or ""
        else:
            prev = None
            for tp, lab in ev:
                if tp <= t:
                    prev = (tp, lab)
                else:
                    break
            new = prev[1] if prev is not None and t >= prev[0] + lead else ""
            if new == "fall" and t > prev[0] + span:
                new = ""                  # 낙상 뒤에 누워 있는 구간은 낙상이 아니다
        if new:
            e = counts.setdefault(new, [0, set()])
            e[0] += 1
            e[1].add(sid)
    dist = sorted(((l, n, len(ss)) for l, (n, ss) in counts.items()), key=lambda r: -r[1])
    return dist, rules, src


# --------------------------------------------------------------------- 열기
def open_ro(path: Path) -> sqlite3.Connection:
    """읽기 전용 연결.  허브가 쓰는 중이어도 안전하고, 잘못 쓸 수가 없다."""
    if not path.exists():
        sys.exit(f"DB 가 없다: {path}\n  --db 로 경로를 주거나, 먼저 랩 스테이션에서 데이터를 모아야 한다.")
    try:
        return sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        # WAL 모드 DB 를 -wal/-shm 없이 복사해 온 경우 (백업본, 남이 보내 준 파일).
        # 읽기 전용으로는 -shm 을 못 만들어 열리지 않으니 immutable 로 다시 시도한다.
        try:
            return sqlite3.connect(f"file:{path}?immutable=1", uri=True)
        except sqlite3.OperationalError as e:
            sys.exit(f"DB 를 열지 못했다: {e}")


def ts(t) -> str:
    if not t:
        return "-"
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")


def size_str(path: Path) -> str:
    n = float(path.stat().st_size)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} GB"


def dur(sec) -> str:
    if sec is None:
        return "-"
    sec = int(sec)
    if sec < 60:
        return f"{sec}초"
    if sec < 3600:
        return f"{sec // 60}분 {sec % 60}초"
    return f"{sec // 3600}시간 {(sec % 3600) // 60}분"


# ----------------------------------------------------------------- 모아 읽기
def collect(conn: sqlite3.Connection, path: Path) -> dict:
    """요약과 HTML 이 함께 쓰는 한 벌의 사실."""
    q = conn.execute
    d: dict = {"path": str(path), "size": size_str(path)}
    d["counts"] = {t: q(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
    wal = path.with_name(path.name + "-wal")
    d["wal_bytes"] = wal.stat().st_size if wal.exists() else 0

    span = q("SELECT MIN(started), MAX(COALESCE(stopped, started)) FROM sessions").fetchone()
    d["first"], d["last"] = span[0], span[1]

    d["labelled"] = q("SELECT COUNT(*) FROM windows WHERE label IS NOT NULL AND label!=''").fetchone()[0]
    d["unlabelled"] = d["counts"]["windows"] - d["labelled"]
    d["label_dist"] = q(
        "SELECT label, COUNT(*), COUNT(DISTINCT session) FROM windows "
        "WHERE label IS NOT NULL AND label!='' GROUP BY label ORDER BY 2 DESC").fetchall()
    d["manual"] = q("SELECT label, COUNT(*) FROM labels GROUP BY label ORDER BY 2 DESC").fetchall()

    d["sessions"] = q(
        "SELECT s.id, s.name, s.subject, s.room, s.scenario, s.started, s.stopped,"
        "       (SELECT COUNT(*) FROM windows w WHERE w.session=s.id),"
        "       (SELECT COUNT(*) FROM windows w WHERE w.session=s.id AND w.label IS NOT NULL AND w.label!=''),"
        "       (SELECT COUNT(*) FROM pose_frames p WHERE p.session=s.id),"
        "       (SELECT COUNT(*) FROM events e WHERE e.session=s.id)"
        " FROM sessions s ORDER BY s.started DESC").fetchall()

    names_row = q("SELECT names FROM feature_sets ORDER BY id DESC LIMIT 1").fetchone()
    d["features"] = json.loads(names_row[0]) if names_row else []
    d["feature_sets"] = q("SELECT id, names FROM feature_sets").fetchall()
    d["events"] = q("SELECT kind, severity, COUNT(*) FROM events GROUP BY 1,2 ORDER BY 3 DESC").fetchall()
    d["train_dist"], d["train_rules"], d["train_rules_src"] = rebuilt_dist(conn)
    return d


def health(conn: sqlite3.Connection, d: dict) -> list[tuple[str, str]]:
    """('경고'|'참고', 문장) 목록.  학습을 돌리기 전에 알고 싶은 것들만 본다."""
    out: list[tuple[str, str]] = []
    q = conn.execute

    dist = d["train_dist"] or d["label_dist"]      # 학습이 실제로 보는 쪽을 본다
    thin = [(l, n) for l, n, _ in dist if n < MIN_PER_CLASS]
    for label, n in thin:
        out.append(("경고", f"'{label}' 라벨이 {n}개뿐이다. 학습에서 이 클래스는 통째로 빠진다"))

    if dist:
        top_l, top_n, _ = dist[0]
        rest = sum(n for _, n, _ in dist[1:])
        if rest and top_n > rest:
            out.append(("경고", f"'{top_l}' 하나가 라벨의 {100 * top_n / (top_n + rest):.0f}% 를 차지한다. "
                                f"나머지를 다 합친 것보다 많아서 모델이 이쪽으로 쏠린다"))

    for label, n, sess in dist:
        if n >= MIN_PER_CLASS and sess <= 2:
            out.append(("경고", f"'{label}' 창 {n:,}개가 세션 {sess}개에서만 나왔다. "
                                f"그 방·그 사람을 외울 뿐 일반화되지 않는다"))

    local = q("SELECT COUNT(*) FROM sessions WHERE dir LIKE '/%' OR dir LIKE '_:\\%' "
              "OR dir LIKE '\\\\%'").fetchone()[0]
    if local:
        out.append(("경고", f"세션 {local}개의 원본 경로가 녹화한 사람의 컴퓨터 절대경로다. "
                            f"이 파일은 git 에 올라가므로 남의 홈 경로가 같이 올라간다. "
                            f"허브로 한 번 열면(gsense.db 를 DB() 로) 상대경로로 바뀐다"))
    else:
        out.append(("정상", "세션 원본 경로에 남의 컴퓨터 경로가 없다"))

    if d["wal_bytes"]:
        out.append(("참고", f"-wal 파일이 {d['wal_bytes']:,} 바이트다. 허브가 지금 쓰고 있을 수 있어서 "
                            f"방금 들어온 몇 초는 여기 안 보일 수 있다"))

    if d["unlabelled"]:
        out.append(("참고", f"라벨 없는 창이 {d['unlabelled']:,}개다 ({100 * d['unlabelled'] / max(1, d['counts']['windows']):.0f}%). "
                            f"학습에는 안 쓰이고, 수동 라벨 타임라인으로 되살릴 수는 있다"))

    open_s = q("SELECT COUNT(*) FROM sessions WHERE stopped IS NULL").fetchone()[0]
    if open_s:
        out.append(("참고", f"끝나지 않은 세션이 {open_s}개다. 녹화를 멈추지 않고 허브를 껐을 때 이렇게 남는다"))

    empty_s = sum(1 for r in d["sessions"] if r[7] == 0)
    if empty_s:
        out.append(("참고", f"창이 하나도 없는 세션이 {empty_s}개다. 켜자마자 끈 것들이라 지워도 된다"))

    throw = [r for r in d["sessions"] if (r[1] or "").lower().startswith(THROWAWAY)]
    if throw:
        out.append(("참고", f"이름이 test/debug 로 시작하는 세션이 {len(throw)}개다"))

    if len(d["feature_sets"]) > 1:
        sizes = {fid: len(json.loads(nm)) for fid, nm in d["feature_sets"]}
        out.append(("참고", f"특징 집합이 {len(sizes)}가지다 {sizes}. 학습은 이름으로 맞춰 주지만, "
                            f"섞인 세션은 짧은 쪽 특징이 0 으로 채워진다"))

    # 특징 블롭이 실제로 읽히는지.  깨진 것이 있으면 학습이 조용히 이상해진다.
    n_feat = len(d["features"])
    bad = nan = 0
    for (fid, blob) in q("SELECT feature_set, features FROM windows"):
        if not blob:
            bad += 1
            continue
        a = array.array("f")
        a.frombytes(blob)
        if n_feat and len(a) not in {n_feat} | {len(json.loads(nm)) for _, nm in d["feature_sets"]}:
            bad += 1
        elif any(math.isnan(v) or math.isinf(v) for v in a):
            nan += 1
    if bad:
        out.append(("경고", f"특징이 비었거나 길이가 안 맞는 창이 {bad}개다"))
    if nan:
        out.append(("경고", f"특징에 NaN/무한대가 든 창이 {nan}개다. 학습 전에 걸러야 한다"))
    if not bad and not nan:
        out.append(("정상", f"창 {d['counts']['windows']:,}개의 특징 {n_feat}개가 전부 온전하다"))
    return out


# ------------------------------------------------------------------- 터미널
def bar(n: int, total: int, width: int = 26) -> str:
    filled = int(round(width * n / total)) if total else 0
    return "█" * filled + "·" * (width - filled)


def print_summary(conn: sqlite3.Connection, d: dict) -> None:
    print()
    print(f"  {Path(d['path']).name}   {d['size']}   {d['path']}")
    if d["first"]:
        print(f"  {ts(d['first'])} 부터 {ts(d['last'])} 까지")
    print()

    print("  표")
    for t in TABLES:
        extra = ""
        if t == "windows":
            extra = f"   라벨 있음 {d['labelled']:,} · 없음 {d['unlabelled']:,}"
        print(f"    {t:<13} {d['counts'][t]:>7,}{extra}")
    print()

    if d["label_dist"]:
        total = sum(n for _, n, _ in d["label_dist"])
        print(f"  저장된 라벨   windows.label 컬럼, 창 {total:,}개")
        for label, n, sess in d["label_dist"]:
            print(f"    {label:<8} {n:>5,}  {bar(n, total)} {100 * n / total:>5.1f}%   세션 {sess}개")
        print()

    if d["train_dist"]:
        total = sum(n for _, n, _ in d["train_dist"])
        r = d["train_rules"]
        print(f"  학습이 쓰는 라벨   창 {total:,}개   ({d['train_rules_src']} 의 "
              f"누름 후 {r['TRIM_LEAD']:g}초 버림 · 낙상 {r['FALL_SPAN']:g}초만 인정 · 링크 0개인 창 제외)")
        for label, n, sess in d["train_dist"]:
            mark = "   ← 너무 적다" if n < MIN_PER_CLASS else ""
            print(f"    {label:<8} {n:>5,}  {bar(n, total)} {100 * n / total:>5.1f}%   세션 {sess}개{mark}")
        print("    train.py 는 수동으로 누른 세션의 라벨을 누름 타임라인에서 다시 만든다.")
        print("    저장된 분포가 한쪽으로 쏠려 보여도 학습에 들어가는 것은 이 아래쪽이다.")
        print()

    ok = [r for r in d["sessions"] if r[8] > 0 and not (r[1] or "").lower().startswith(THROWAWAY)]
    print(f"  세션 {len(d['sessions'])}개 중 쓸 만한 것 {len(ok)}개")
    print()

    print("  점검")
    icon = {"경고": "!", "참고": "·", "정상": "+"}
    for kind, msg in health(conn, d):
        print(f"    {icon[kind]} {msg}")
    print()
    print("  세션 목록은 --sessions, 하나만 자세히 보려면 --session <id>, 브라우저로 보려면 --html")
    print()


def print_sessions(d: dict, limit: int) -> None:
    print()
    print(f"  {'세션 id':<28}{'이름':<14}{'대상':<10}{'장소':<10}{'길이':>10}{'창':>8}{'라벨':>7}{'포즈':>7}")
    print("  " + "-" * 96)
    for r in d["sessions"][:limit]:
        sid, name, subj, room, scen, started, stopped, w, lw, pf, ev = r
        length = dur((stopped - started) if (started and stopped) else None)
        flag = "  (미완료)" if not stopped else ""
        print(f"  {sid:<28}{(name or '')[:12]:<14}{(subj or '')[:8]:<10}{(room or '')[:8]:<10}"
              f"{length:>10}{w:>8,}{lw:>7,}{pf:>7,}{flag}")
    if len(d["sessions"]) > limit:
        print(f"  ... 그리고 {len(d['sessions']) - limit}개 더. --sessions {len(d['sessions'])} 로 전부 본다")
    print()


def print_session(conn: sqlite3.Connection, sid: str) -> None:
    q = conn.execute
    row = q("SELECT id,name,subject,room,scenario,started,stopped,dir,notes FROM sessions WHERE id=?", (sid,)).fetchone()
    if not row:
        like = q("SELECT id FROM sessions WHERE id LIKE ? ORDER BY started DESC LIMIT 5", (f"%{sid}%",)).fetchall()
        sys.exit(f"그런 세션이 없다: {sid}" + ("\n  비슷한 것: " + ", ".join(r[0] for r in like) if like else ""))
    print()
    print(f"  {row[0]}")
    print(f"    이름 {row[1] or '-'}   대상 {row[2] or '-'}   장소 {row[3] or '-'}   시나리오 {row[4] or '-'}")
    print(f"    {ts(row[5])} 부터 {ts(row[6])} 까지, {dur((row[6] - row[5]) if row[6] else None)}")
    if row[7]:
        print(f"    원본 CSI {row[7]}")
    if row[8]:
        print(f"    메모 {row[8]}")
    print()
    for t in ("windows", "labels", "pose_frames", "vitals", "states", "events"):
        n = q(f"SELECT COUNT(*) FROM {t} WHERE session=?", (sid,)).fetchone()[0]
        print(f"    {t:<13} {n:>6,}")
    print()
    dist = q("SELECT label, COUNT(*) FROM windows WHERE session=? AND label IS NOT NULL AND label!='' "
             "GROUP BY 1 ORDER BY 2 DESC", (sid,)).fetchall()
    if dist:
        total = sum(n for _, n in dist)
        print("    라벨")
        for label, n in dist:
            print(f"      {label:<8} {n:>5,}  {bar(n, total)} {100 * n / total:>5.1f}%")
        print()
    presses = q("SELECT t, label, source FROM labels WHERE session=? ORDER BY t", (sid,)).fetchall()
    if presses:
        t0 = row[5] or presses[0][0]
        print(f"    누른 라벨 {len(presses)}개")
        for t, label, source in presses[:20]:
            print(f"      +{t - t0:6.1f}초  {label:<8} ({source})")
        if len(presses) > 20:
            print(f"      ... {len(presses) - 20}개 더")
        print()
    evs = q("SELECT t, kind, severity, message FROM events WHERE session=? ORDER BY t LIMIT 15", (sid,)).fetchall()
    if evs:
        t0 = row[5] or evs[0][0]
        print(f"    이벤트")
        for t, kind, sev, msg in evs:
            print(f"      +{t - t0:6.1f}초  {kind:<12} {sev or '':<8} {(msg or '')[:48]}")
        print()


def run_sql(conn: sqlite3.Connection, sql: str) -> None:
    head = sql.strip().lstrip("(").split(None, 1)[0].lower()
    if head not in ("select", "with", "pragma", "explain"):
        sys.exit("SELECT / WITH / PRAGMA 만 실행한다. 이 도구는 DB 를 고치지 않는다.")
    try:
        cur = conn.execute(sql)
    except sqlite3.Error as e:
        sys.exit(f"질의가 안 된다: {e}")
    rows = cur.fetchall()
    if not rows:
        print("\n  결과 없음\n")
        return
    cols = [c[0] for c in cur.description]
    widths = [max(len(str(c)), *(len(str(r[i])) for r in rows)) for i, c in enumerate(cols)]
    widths = [min(w, 40) for w in widths]
    print()
    print("  " + "  ".join(str(c)[:w].ljust(w) for c, w in zip(cols, widths)))
    print("  " + "  ".join("-" * w for w in widths))
    for r in rows:
        print("  " + "  ".join(str(v)[:w].ljust(w) for v, w in zip(r, widths)))
    print(f"\n  {len(rows)}행\n")


# ---------------------------------------------------------------------- HTML
HTML_CSS = """
:root{--bg:#f4f6f8;--card:#fff;--ink:#16202a;--soft:#5c6b78;--rule:#d8e0e6;
      --ok:#2c7355;--warn:#96660a;--bad:#b33127;--accent:#12556e;--track:#e6ecf0}
@media (prefers-color-scheme:dark){:root{--bg:#0e1418;--card:#161e24;--ink:#e2eaf0;--soft:#9daeba;
      --rule:#2c3941;--ok:#63ba92;--warn:#d8a54a;--bad:#e5786c;--accent:#63b7d2;--track:#222c33}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 -apple-system,"Apple SD Gothic Neo",
     "Segoe UI",system-ui,sans-serif}
.wrap{max-width:1000px;margin:0 auto;padding:32px 20px 80px}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-.02em}
h2{font-size:17px;margin:36px 0 12px;letter-spacing:-.01em}
.sub{color:var(--soft);font-size:14px;margin:0 0 4px}
.card{background:var(--card);border:1px solid var(--rule);padding:18px 20px;margin:0 0 16px;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:7px 12px;border-bottom:1px solid var(--rule);white-space:nowrap}
th{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--soft)}
tr:last-child td{border-bottom:none}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;
     font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.track{background:var(--track);height:9px;width:200px;display:inline-block;vertical-align:middle}
.fill{background:var(--accent);height:9px;display:block}
.thin .fill{background:var(--bad)}
.msg{display:flex;gap:10px;padding:7px 0;border-bottom:1px solid var(--rule);font-size:14px}
.msg:last-child{border-bottom:none}
.tag{flex:none;font-size:11px;font-weight:700;letter-spacing:.06em;padding:1px 7px;border-radius:2px;
     align-self:flex-start;margin-top:4px}
.tag.경고{background:var(--bad);color:var(--card)}
.tag.참고{background:var(--soft);color:var(--card)}
.tag.정상{background:var(--ok);color:var(--card)}
.muted{color:var(--soft)}
footer{margin-top:40px;color:var(--soft);font-size:13px;border-top:1px solid var(--rule);padding-top:14px}
code{font-family:ui-monospace,Menlo,monospace;font-size:13px}
"""


def write_html(conn: sqlite3.Connection, d: dict, out: Path) -> Path:
    e = html.escape
    def dist_rows(dist):
        tot = sum(n for _, n, _ in dist) or 1
        return "".join(
            f'<tr class="{"thin" if n < MIN_PER_CLASS else ""}"><td>{e(label)}</td><td class="n">{n:,}</td>'
            f'<td><span class="track"><span class="fill" style="width:{100 * n / tot:.1f}%"></span></span></td>'
            f'<td class="n">{100 * n / tot:.1f}%</td><td class="n">{sess}</td></tr>'
            for label, n, sess in dist)
    rows_label = dist_rows(d["label_dist"])
    rows_train = dist_rows(d["train_dist"])
    r = d["train_rules"]

    rows_count = "".join(
        f'<tr><td>{t}</td><td class="n">{d["counts"][t]:,}</td><td class="muted">'
        f'{"라벨 있음 " + format(d["labelled"], ",") + " · 없음 " + format(d["unlabelled"], ",") if t == "windows" else ""}'
        f'</td></tr>' for t in TABLES)

    rows_sess = "".join(
        f'<tr><td><code>{e(r[0])}</code></td><td>{e(r[1] or "")}</td><td>{e(r[2] or "")}</td>'
        f'<td>{e(r[3] or "")}</td><td class="n">{dur((r[6] - r[5]) if (r[5] and r[6]) else None)}</td>'
        f'<td class="n">{r[7]:,}</td><td class="n">{r[8]:,}</td><td class="n">{r[9]:,}</td>'
        f'<td class="muted">{"미완료" if not r[6] else ""}</td></tr>'
        for r in d["sessions"])

    rows_health = "".join(
        f'<div class="msg"><span class="tag {k}">{k}</span><span>{e(m)}</span></div>'
        for k, m in health(conn, d))

    rows_events = "".join(
        f'<tr><td>{e(k or "")}</td><td>{e(s or "")}</td><td class="n">{n:,}</td></tr>'
        for k, s, n in d["events"])

    doc = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>gsense.db</title><style>{HTML_CSS}</style></head><body><div class="wrap">
<h1>gsense.db</h1>
<p class="sub">{e(d['path'])} · {d['size']} · {ts(d['first'])} 부터 {ts(d['last'])} 까지</p>
<p class="sub">{ts(time.time())} 에 <code>hub/db_peek.py --html</code> 로 만들었다. 읽기 전용으로 열어서 본 것이라 DB 는 그대로다.</p>

<h2>점검</h2><div class="card">{rows_health}</div>

<h2>학습이 쓰는 라벨</h2><div class="card"><table>
<thead><tr><th>라벨</th><th class="n">창</th><th></th><th class="n">비율</th><th class="n">세션</th></tr></thead>
<tbody>{rows_train}</tbody></table>
<p class="sub" style="margin-top:12px">
{e(d['train_rules_src'])} 의 규칙을 그대로 다시 적용한 결과다.
누름 뒤 {r['TRIM_LEAD']:g}초는 버리고, 낙상 누름은 {r['FALL_SPAN']:g}초만 낙상으로 치고,
링크가 0개인 창은 뺀다. 빨간 막대는 {MIN_PER_CLASS}개 미만이라 학습에서 빠지는 클래스다.</p></div>

<h2>저장된 라벨</h2><div class="card"><table>
<thead><tr><th>라벨</th><th class="n">창</th><th></th><th class="n">비율</th><th class="n">세션</th></tr></thead>
<tbody>{rows_label}</tbody></table>
<p class="sub" style="margin-top:12px">
<code>windows.label</code> 컬럼 그대로다. 수집할 때 붙은 값이라 한쪽으로 쏠려 보이지만,
학습은 위쪽 표를 쓴다. 둘을 헷갈리면 없는 문제를 고치게 된다.</p></div>

<h2>표 크기</h2><div class="card"><table><tbody>{rows_count}</tbody></table></div>

<h2>이벤트</h2><div class="card"><table>
<thead><tr><th>종류</th><th>심각도</th><th class="n">개수</th></tr></thead>
<tbody>{rows_events or '<tr><td class="muted">없음</td><td></td><td></td></tr>'}</tbody></table></div>

<h2>세션 {len(d['sessions'])}개</h2><div class="card"><table>
<thead><tr><th>id</th><th>이름</th><th>대상</th><th>장소</th><th class="n">길이</th>
<th class="n">창</th><th class="n">라벨</th><th class="n">포즈</th><th></th></tr></thead>
<tbody>{rows_sess}</tbody></table></div>

<h2>특징 {len(d['features'])}개</h2><div class="card"><p class="muted" style="margin:0">
{e(', '.join(d['features'])) or '없음'}</p></div>

<footer>이 파일은 <code>hub/data/</code> 안에 있고 git 에 올라가지 않는다.
세션 이름과 대상이 그대로 들어 있으니 그대로 공유하지 않는다.</footer>
</div></body></html>"""
    out.write_text(doc, encoding="utf-8")
    return out


# ---------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(
        description="gsense.db 를 서버 없이 읽기 전용으로 들여다본다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("    python3")[0].strip())
    ap.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"기본값 {DEFAULT_DB}")
    ap.add_argument("--sessions", nargs="?", type=int, const=25, metavar="N", help="세션 목록 (기본 25개)")
    ap.add_argument("--session", metavar="ID", help="세션 하나 자세히")
    ap.add_argument("--sql", metavar="Q", help="직접 질의 (SELECT / WITH / PRAGMA 만)")
    ap.add_argument("--html", nargs="?", const="", metavar="PATH",
                    help="브라우저로 볼 파일 하나 만들기 (기본 <db 폴더>/db_peek.html)")
    ap.add_argument("--open", action="store_true", help="--html 로 만든 파일을 바로 연다 (macOS)")
    a = ap.parse_args()

    conn = open_ro(a.db.resolve())
    try:
        if a.sql:
            run_sql(conn, a.sql)
            return 0
        if a.session:
            print_session(conn, a.session)
            return 0

        d = collect(conn, a.db.resolve())
        if a.html is not None:
            out = Path(a.html) if a.html else a.db.resolve().parent / "db_peek.html"
            write_html(conn, d, out)
            print(f"\n  만들었다: {out}\n  브라우저로 열면 된다. git 에는 안 올라간다.\n")
            if a.open:
                import subprocess
                subprocess.run(["open", str(out)], check=False)
            return 0
        if a.sessions is not None:
            print_sessions(d, a.sessions)
            return 0
        print_summary(conn, d)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
