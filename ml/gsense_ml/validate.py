"""랩 스테이션 DB(hub/data/gsense.db)의 학습 데이터셋 검증 도구. 읽기 전용.

    cd ml
    .venv/bin/python -m gsense_ml.validate                                   # 콘솔 요약
    .venv/bin/python -m gsense_ml.validate --report models/DATA_REPORT.md    # 보고서 파일(.md + .json)

무엇을 검사하나
 1. 파일 상태. PRAGMA integrity_check, 옆에 남은 -wal/-shm (랩 스테이션이 켜진 채
    git pull 을 하면 옛 WAL 이 새 DB 에 겹쳐 파일이 깨진다. 그 경우를 잡는다)
 2. 스키마. feature_sets 가 하나인지, 특징 이름 수
 3. 세션 표. 사람, 길이, 창 수, 라벨 분포, 링크·레이더 수, 무신호 창, 예열 창, 미종료
 4. 학습에 실제로 들어가는 창. train.load_db 와 같은 규칙(버튼 타임라인 재구축, 앞 2.5 s
    절단, 저크 낮은 낙상 제거, 무신호 창 제거)을 적용한 뒤의 사람 × 클래스 표
 5. 특징 값. NaN/inf, 상수 열, 중복 행, 홉 간격
 6. 판정과 경고 목록. 어떤 사람·클래스가 비어 있어 사람 단위 교차검증이 흔들리는지
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))

CLASSES = ["empty", "still", "walk", "run", "sit", "lie", "fall"]
MIN_PER_CLASS_PERSON = 20        # 사람 한 명당 클래스별 이만큼은 있어야 그 사람을 빼고 검증할 때 뜻이 있다
QUICK_S = 8.0                    # 이보다 짧으면 빠른 캡처(5 s)로 본다


# ---------------------------------------------------------------- file / schema
def check_files(path: Path) -> dict:
    # report the name only: the JSON goes into the repo and must not carry anyone's local path
    out = {"path": path.name, "exists": path.exists(), "bytes": path.stat().st_size if path.exists() else 0}
    wal, shm = path.with_name(path.name + "-wal"), path.with_name(path.name + "-shm")
    out["wal_bytes"] = wal.stat().st_size if wal.exists() else None
    out["shm_exists"] = shm.exists()
    return out


def connect_ro(path: Path) -> sqlite3.Connection:
    """읽기 전용 연결. WAL 모드 DB 는 옆에 -shm 이 없으면(막 pull 받은 파일) mode=ro 로 열리지 않으므로
    그때는 immutable=1 로 연다(파일을 바꾸지 않고 잠금도 안 잡는다. 랩 스테이션이 쓰는 중이면 mode=ro 가 먼저 성공한다)."""
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.execute("SELECT 1 FROM sqlite_master LIMIT 1")
        return conn
    except sqlite3.OperationalError:
        return sqlite3.connect(f"file:{path}?immutable=1", uri=True)


def check_integrity(path: Path) -> tuple[str, list[str]]:
    """읽기 전용 연결로 무결성 검사. 파일은 절대 바꾸지 않는다."""
    try:
        conn = connect_ro(path)
        rows = [r[0] for r in conn.execute("PRAGMA integrity_check").fetchall()]
        conn.close()
    except sqlite3.DatabaseError as e:
        return "error", [str(e)]
    return ("ok" if rows == ["ok"] else "malformed"), rows[:5]


# ---------------------------------------------------------------- sessions
def session_table(conn: sqlite3.Connection) -> list[dict]:
    fsets = {fid: json.loads(n) for fid, n in conn.execute("SELECT id, names FROM feature_sets")}
    out = []
    for sid, name, sub, room, st, sp, scen in conn.execute(
            "SELECT id, name, subject, room, started, stopped, scenario FROM sessions ORDER BY started"):
        rows = conn.execute("SELECT t, label, n_links, n_radars, feature_set FROM windows WHERE session=? ORDER BY t", (sid,)).fetchall()
        n = len(rows)
        labs = Counter((r[1] or "") for r in rows)
        links = np.array([r[2] or 0 for r in rows]) if n else np.zeros(0)
        radars = np.array([r[3] or 0 for r in rows]) if n else np.zeros(0)
        ts = np.array([r[0] for r in rows]) if n else np.zeros(0)
        presses = conn.execute("SELECT t, label FROM labels WHERE session=? AND source IN ('manual','button') ORDER BY t", (sid,)).fetchall()
        cam = conn.execute("SELECT COUNT(*) FROM labels WHERE session=? AND source NOT IN ('manual','button')", (sid,)).fetchone()[0]
        pose = conn.execute("SELECT COUNT(*) FROM pose_frames WHERE session=?", (sid,)).fetchone()[0]
        dur = (sp - st) if (sp and st) else None
        if dur is None and n:
            dur = float(ts.max() - st) if st else None
        hop = float(np.median(np.diff(ts))) if n >= 3 else None
        gaps = int((np.diff(ts) > 3.0).sum()) if n >= 2 else 0
        span = float(ts.max() - ts.min()) if n >= 2 else 0.0
        coverage = round(min(1.0, n * 0.5 / span), 2) if span > 5 else None   # 1.0 = a window every hop
        dead = int((links == 0).sum()) if n else 0
        warm = 0
        if n and links.max() > 0:
            full = int(links.max())
            k = 0
            while k < n and links[k] < full:
                k += 1
            warm = k
        out.append({"id": sid, "name": name, "subject": (sub or "").strip(), "room": room or "", "scenario": scen or "",
                    "duration_s": None if dur is None else round(float(dur), 1), "open": sp is None,
                    "windows": n, "labelled": n - labs.get("", 0), "labels": {k: v for k, v in labs.items() if k},
                    "links_min": int(links.min()) if n else 0, "links_max": int(links.max()) if n else 0,
                    "radars_min": int(radars.min()) if n else 0, "radars_max": int(radars.max()) if n else 0,
                    "dead": dead, "warmup": warm, "hop_s": None if hop is None else round(hop, 3), "gaps": gaps, "coverage": coverage,
                    "presses": len(presses), "press_labels": [p[1] or "∅" for p in presses],
                    "camera_labels": cam, "pose_frames": pose,
                    "feature_sets": sorted({r[4] for r in rows}), "quick": bool(dur is not None and dur < QUICK_S)})
    return out


# ---------------------------------------------------------------- features
def feature_checks(X: np.ndarray, names: list[str]) -> dict:
    out: dict = {"rows": int(X.shape[0]), "cols": int(X.shape[1])}
    if X.size == 0:
        return out
    out["nan"] = int(np.isnan(X).sum())
    out["inf"] = int(np.isinf(X).sum())
    Xf = np.nan_to_num(X)
    std = Xf.std(axis=0)
    out["constant"] = [names[i] for i in np.flatnonzero(std == 0)]
    # 완전히 같은 행(센서가 멈춰 같은 값이 반복된 흔적)
    _, counts = np.unique(Xf, axis=0, return_counts=True)
    out["duplicate_rows"] = int((counts - 1).sum())
    rate = [i for i, n in enumerate(names) if n == "csi_rate_hz_mean"]
    if rate:
        r = Xf[:, rate[0]]
        out["csi_rate_hz_mean"] = {"p10": round(float(np.percentile(r[r > 0], 10)), 1) if (r > 0).any() else 0,
                                   "median": round(float(np.median(r[r > 0])), 1) if (r > 0).any() else 0}
    return out


# ---------------------------------------------------------------- effective training set
def effective_dataset(path: Path, trim_lead: float | None = None, fall_min_jerk: float | None = None,
                      fall_span: float | None = None) -> dict:
    """train.py 가 보는 그대로. 라벨 재구축 → 미라벨 제거 → 무신호 제거. None = train.py 기본값."""
    from gsense_ml import train as T
    trim_lead = T.TRIM_LEAD if trim_lead is None else trim_lead
    fall_span = T.FALL_SPAN if fall_span is None else fall_span
    fall_min_jerk = T.FALL_MIN_JERK if fall_min_jerk is None else fall_min_jerk
    X, y, names, groups, people, t = T.load_db(str(path), None, trim_lead=trim_lead, fall_min_jerk=fall_min_jerk, fall_span=fall_span)
    keep = np.array([bool(v) for v in y])
    dead = np.zeros(len(y), bool)
    if "n_links" in names:
        dead = X[:, names.index("n_links")] < 1
    per_person: dict[str, Counter] = defaultdict(Counter)
    lost_dead: Counter = Counter()
    for i in np.flatnonzero(keep):
        if dead[i]:
            lost_dead[str(y[i])] += 1
        else:
            per_person[str(people[i])][str(y[i])] += 1
    use = keep & ~dead
    return {"n_rows": int(len(y)), "n_labelled": int(keep.sum()), "n_train": int(use.sum()),
            "dropped_dead": dict(lost_dead), "per_person": {p: dict(c) for p, c in per_person.items()},
            "classes": dict(Counter(str(v) for v in y[use])), "people": sorted(per_person),
            "features": feature_checks(X[use], names), "feature_names": names,
            "trim_lead": trim_lead, "fall_span": fall_span, "fall_min_jerk": fall_min_jerk}


# ---------------------------------------------------------------- verdict
def analyse(files: dict, integ: str, sessions: list[dict], eff: dict | None, tables: dict) -> tuple[list[str], str]:
    warn: list[str] = []
    if integ != "ok":
        warn.append("DB 파일이 깨져 있다(integrity_check 실패). 랩 스테이션을 끄고 hub/data/gsense.db-wal, -shm 을 지운 뒤 "
                    "`git checkout -- hub/data/gsense.db` 로 저장소 버전을 되살린다. 원인은 대개 랩 스테이션이 켜진 채 git pull.")
    elif files.get("wal_bytes"):
        warn.append(f"옆에 -wal 파일이 {files['wal_bytes']} B 남아 있다. 랩 스테이션이 켜져 있으면 정상, 꺼져 있는데 남아 있으면 "
                    "git pull 전에 랩 스테이션을 한 번 켰다 꺼서 정리한다(안 하면 pull 뒤 DB 가 깨진다).")
    open_s = [s["id"] for s in sessions if s["open"]]
    if open_s:
        warn.append(f"중지되지 않은 세션 {len(open_s)}개 ({', '.join(open_s[:3])}{' …' if len(open_s) > 3 else ''}). 길이가 없고 창이 계속 쌓였을 수 있다.")
    unl = [s for s in sessions if s["windows"] and s["labelled"] == 0]
    if unl:
        warn.append(f"라벨이 하나도 없는 세션 {len(unl)}개, 창 {sum(s['windows'] for s in unl)}개는 학습에 안 들어간다 "
                    f"({', '.join(s['id'] for s in unl[:3])}{' …' if len(unl) > 3 else ''}).")
    dead_s = [s for s in sessions if s["windows"] and s["links_max"] == 0]
    if dead_s:
        warn.append(f"링크가 내내 0개(무신호)인 세션 {len(dead_s)}개, 창 {sum(s['windows'] for s in dead_s)}개. "
                    f"라벨이 있어도 학습에서 빠진다. 라벨: {dict(Counter(l for s in dead_s for l in s['press_labels']))}")
    partial = [s for s in sessions if s["windows"] and 0 < s["links_min"] < s["links_max"] or (s["windows"] and s["links_min"] == 0 < s["links_max"])]
    if partial:
        warm = sum(s["warmup"] for s in partial)
        warn.append(f"녹화 시작 직후 링크 예열 구간이 있는 세션 {len(partial)}개, 예열 창 {warm}개. 빠른 캡처마다 새 녹화를 열면 "
                    "앞 1~3 초가 빈다. 긴 녹화 하나를 켜 둔 채 버튼만 바꿔 누르는 편이 낫다.")
    quick = [s for s in sessions if s["quick"]]
    if quick:
        warn.append(f"5 초 빠른 캡처 세션 {len(quick)}개. 앞 {eff['trim_lead'] if eff else 2.5} s 를 잘라내면 캡처당 창 5~6개만 남는다. "
                    "같은 동작을 20~30 초 이어서 찍는 편이 창 수와 시간 맥락 모두에 유리하다.")
    holes = [s for s in sessions if s["coverage"] is not None and s["coverage"] < 0.85]
    if holes:
        warn.append(f"세션 중간에 창이 빠진 세션 {len(holes)}개 ({', '.join(s['id'] for s in holes[:3])}{' …' if len(holes) > 3 else ''}). "
                    "허브가 멈췄거나 DB 행을 손으로 지운 흔적이다. 행은 지우지 말고 학습 규칙(train.py --trim-lead / --fall-span)으로 거른다.")
    odd = sorted({l for s in sessions for l in s["labels"] if l not in CLASSES})
    if odd:
        warn.append(f"7 클래스 밖의 라벨이 있다: {', '.join(odd)}. 학습은 stand -> still 로 읽지만, 수집 쪽 어휘를 통일해야 한다.")
    slow = [s for s in sessions if s["hop_s"] and s["hop_s"] > 0.65]
    if slow:
        warn.append(f"허브 홉이 0.5 s 보다 느린 세션 {len(slow)}개 (노트북이 바빴다). 창 수가 줄고 시간 맥락이 성기게 된다.")
    nosub = [s for s in sessions if s["windows"] and s["labelled"] and not s["subject"]]
    if nosub:
        warn.append(f"이름(subject) 없는 라벨 세션 {len(nosub)}개 ({', '.join(s['id'] for s in nosub[:3])}). "
                    "사람 단위 검증에서 세션마다 다른 사람으로 취급된다. 수집 페이지에서 이름을 꼭 넣는다.")
    if eff:
        pp = eff["per_person"]
        real = [p for p in pp if p not in ("빈방",) and not p.startswith("2026")]
        for cls in CLASSES:
            if cls == "empty":
                continue                      # 빈방은 사람이 아니라 세션 단위로 센다 (아래)
            have = [p for p in real if pp[p].get(cls, 0) >= MIN_PER_CLASS_PERSON]
            if len(have) < 2:
                warn.append(f"'{cls}' 를 {MIN_PER_CLASS_PERSON}창 이상 가진 사람이 {len(have)}명({', '.join(have) or '없음'}). "
                            "사람 한 명을 빼고 검증하면 이 클래스는 다른 사람 데이터로 배워야 하는데 그럴 사람이 없다.")
        empty_groups = [p for p in pp if pp[p].get("empty", 0) >= MIN_PER_CLASS_PERSON]
        if len(empty_groups) < 2:
            warn.append(f"빈방('empty') 창을 {MIN_PER_CLASS_PERSON}개 이상 가진 세션 묶음이 {len(empty_groups)}개. "
                        "빈방은 날·시간을 달리해 2회 이상 찍어야 검증에서 배울 몫이 남는다.")
        for p in real:
            missing = [c for c in CLASSES if c != "empty" and pp[p].get(c, 0) < MIN_PER_CLASS_PERSON]
            if missing:
                warn.append(f"{p}: {', '.join(missing)} 부족(각 {MIN_PER_CLASS_PERSON}창 미만). 이 사람을 빼고 검증할 때 해당 클래스는 평가에 안 잡힌다.")
        if eff["dropped_dead"]:
            warn.append(f"라벨은 있지만 무신호라 버린 창 {sum(eff['dropped_dead'].values())}개: {eff['dropped_dead']}")
        f = eff["features"]
        if f.get("nan") or f.get("inf"):
            warn.append(f"특징에 NaN {f.get('nan')}개 / inf {f.get('inf')}개")
        if f.get("constant"):
            warn.append(f"값이 하나뿐인 특징 열 {len(f['constant'])}개: {', '.join(f['constant'][:8])}{' …' if len(f['constant']) > 8 else ''}")
        if f.get("duplicate_rows", 0) > 0.02 * max(1, f.get("rows", 1)):
            warn.append(f"완전히 같은 특징 행 {f['duplicate_rows']}개 (센서가 멈춰 같은 값이 반복된 흔적)")
    n_train = eff["n_train"] if eff else 0
    people = len(eff["people"]) if eff else 0
    if integ != "ok":
        verdict = "학습 불가. DB 를 먼저 복구한다."
    elif n_train < 300 or people < 2:
        verdict = "학습은 되지만 검증이 뜻이 없다. 사람 2명 이상, 클래스별 300 창 이상이 필요하다."
    elif any("가진 사람이" in w for w in warn):
        verdict = "학습 가능. 다만 일부 클래스는 사람 한 명 빼기 검증에서 배울 사람이 모자라 그 수치는 낮게 나온다."
    else:
        verdict = "학습 가능. 사람 단위 교차검증도 뜻이 있다."
    return warn, verdict


# ---------------------------------------------------------------- report
def _md_table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(v) for v in r) + " |")
    return "\n".join(out)


def to_markdown(rep: dict) -> str:
    files, sess, eff = rep["files"], rep["sessions"], rep.get("effective")
    L = ["# 데이터셋 검증 보고", "",
         "`python -m gsense_ml.validate` 가 만든 보고서다. DB 는 읽기만 했다.", "",
         "## 판정", "", rep["verdict"], ""]
    L += ["## 한눈에", ""]
    n_lab = sum(s["labelled"] for s in sess)
    L.append(_md_table(["항목", "값"], [
        ["DB 크기", f"{files['bytes'] / 1048576:.1f} MB"],
        ["무결성", rep["integrity"]],
        ["세션", len(sess)],
        ["창(전체)", sum(s["windows"] for s in sess)],
        ["창(라벨 있음, 저장된 그대로)", n_lab],
        ["창(학습에 실제로 들어감)", eff["n_train"] if eff else "-"],
        ["사람", ", ".join(eff["people"]) if eff else "-"],
        ["특징 수", len(eff["feature_names"]) if eff else "-"],
        ["테이블 행 수", ", ".join(f"{k} {v}" for k, v in rep["tables"].items())],
    ]))
    L.append("")
    if eff:
        L += ["## 사람 × 클래스 (학습에 들어가는 창)", "",
              f"버튼 타임라인으로 라벨을 다시 만들고(앞 {eff['trim_lead']} s 절단, 낙상 구간 {eff['fall_span']} s), 무신호 창을 뺀 수다. "
              "train.py 가 보는 표와 같다.", ""]
        rows = []
        for p in eff["people"]:
            c = eff["per_person"][p]
            rows.append([p] + [c.get(k, 0) for k in CLASSES] + [sum(c.values())])
        rows.append(["합계"] + [eff["classes"].get(k, 0) for k in CLASSES] + [eff["n_train"]])
        L.append(_md_table(["사람"] + CLASSES + ["합계"], rows))
        L.append("")
    L += ["## 경고", ""]
    L += [f"- {w}" for w in rep["warnings"]] or ["- 없음"]
    L.append("")
    if eff:
        f = eff["features"]
        L += ["## 특징 값 검사", "",
              _md_table(["항목", "값"], [["행 × 열", f"{f['rows']} × {f['cols']}"], ["NaN / inf", f"{f.get('nan', 0)} / {f.get('inf', 0)}"],
                                       ["값이 하나뿐인 열", len(f.get("constant", []))], ["완전히 같은 행", f.get("duplicate_rows", 0)],
                                       ["CSI 패킷 속도(중앙값)", f"{f.get('csi_rate_hz_mean', {}).get('median', '-')} Hz"]]), ""]
    L += ["## 세션", "", "길이(s) · 창 · 라벨 창 · 링크(최소~최대) · 레이더(최소~최대) · 무신호 창 · 예열 창 · 버튼 라벨", ""]
    rows = []
    for s in sess:
        rows.append([s["id"], s["subject"] or "(없음)", "-" if s["duration_s"] is None else s["duration_s"], s["windows"], s["labelled"],
                     f"{s['links_min']}~{s['links_max']}", f"{s['radars_min']}~{s['radars_max']}", s["dead"], s["warmup"],
                     " ".join(dict.fromkeys(s["press_labels"])) or ("카메라" if s["camera_labels"] else "-") + ("  (미종료)" if s["open"] else "")])
    L.append(_md_table(["세션", "사람", "길이", "창", "라벨", "링크", "레이더", "무신호", "예열", "라벨 종류"], rows))
    L += ["", "## 다음 수집 때", "",
          "- 같은 동작을 20~30 초 이어서 찍는다. 5 초 캡처는 앞이 잘려 창이 거의 안 남는다.",
          "- 녹화 하나를 켜 둔 채 버튼만 바꿔 누른다. 캡처마다 새 녹화를 열면 앞 1~3 초 링크가 비어 있다.",
          "- 사람마다 7 클래스를 모두 찍는다. 빠진 클래스는 그 사람을 빼고 검증할 때 배울 데이터가 없다.",
          "- 수집 페이지에 이름을 넣는다. 이름이 없으면 세션마다 다른 사람으로 취급된다.",
          "- 랩 스테이션이 켜진 채 git pull 을 하지 않는다. 끄고 나서 pull, 그 다음 다시 켠다.", ""]
    return "\n".join(L)


def print_console(rep: dict) -> None:
    files, sess, eff = rep["files"], rep["sessions"], rep.get("effective")
    print(f"[validate] {rep.get('db_path', files['path'])}  {files['bytes'] / 1048576:.1f} MB  무결성 {rep['integrity']}"
          + (f"  (-wal {files['wal_bytes']} B 남음)" if files.get("wal_bytes") else ""))
    print(f"[validate] 세션 {len(sess)}  창 {sum(s['windows'] for s in sess)}  라벨 창 {sum(s['labelled'] for s in sess)}"
          + (f"  학습 창 {eff['n_train']}  사람 {len(eff['people'])}" if eff else ""))
    if eff:
        print(f"{'사람':10s}" + "".join(f"{c:>7s}" for c in CLASSES) + f"{'합계':>7s}")
        for p in eff["people"]:
            c = eff["per_person"][p]
            print(f"{p:10s}" + "".join(f"{c.get(k, 0):7d}" for k in CLASSES) + f"{sum(c.values()):7d}")
        print(f"{'합계':10s}" + "".join(f"{eff['classes'].get(k, 0):7d}" for k in CLASSES) + f"{eff['n_train']:7d}")
    print("[validate] 경고:")
    for w in rep["warnings"]:
        print("  - " + w)
    print(f"[validate] 판정: {rep['verdict']}")


def run(db: Path, trim_lead: float | None = None, fall_min_jerk: float | None = None, fall_span: float | None = None) -> dict:
    files = check_files(db)
    if not files["exists"]:
        raise SystemExit(f"DB 없음: {db}")
    integ, detail = check_integrity(db)
    # DATA_REPORT.json 은 커밋된다.  벽시계를 넣으면 내용이 같아도 매번 diff 가 나므로
    # "언제 돌렸나" 대신 "무엇을 봤나"(DB 크기 + 무결성)로 식별한다.
    rep: dict = {"files": files, "integrity": integ, "integrity_detail": detail,
                 "build": hashlib.sha1(json.dumps([files, integ], sort_keys=True,
                                                  ensure_ascii=False).encode()).hexdigest()[:8]}
    sessions: list[dict] = []
    tables: dict = {}
    eff = None
    if integ == "ok":
        conn = connect_ro(db)
        tables = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("sessions", "labels", "pose_frames", "windows", "vitals", "states", "events")}
        rep["feature_sets"] = [(fid, len(json.loads(n))) for fid, n in conn.execute("SELECT id, names FROM feature_sets")]
        sessions = session_table(conn)
        conn.close()
        if tables["windows"]:
            eff = effective_dataset(db, trim_lead, fall_min_jerk, fall_span)
    rep["tables"] = tables
    rep["sessions"] = sessions
    rep["effective"] = eff
    rep["warnings"], rep["verdict"] = analyse(files, integ, sessions, eff, tables)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(HUB / "data" / "gsense.db"))
    ap.add_argument("--report", help="마크다운 보고서 경로(.md). 같은 이름의 .json 도 같이 쓴다")
    ap.add_argument("--trim-lead", type=float, help="기본은 train.py 의 값")
    ap.add_argument("--fall-span", type=float, help="기본은 train.py 의 값")
    a = ap.parse_args(argv)
    rep = run(Path(a.db), a.trim_lead, None, a.fall_span)
    print_console({**rep, "db_path": a.db})
    if a.report:
        out = Path(a.report)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(to_markdown(rep), encoding="utf-8")
        out.with_suffix(".json").write_text(json.dumps(rep, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print(f"[validate] 보고서 -> {out} (+ .json)")
    return rep


if __name__ == "__main__":
    main()
