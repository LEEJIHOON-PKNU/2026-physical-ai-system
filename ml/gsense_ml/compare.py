"""GroundingSun 모델 라인업 비교 러너.

다른 사람(또는 다른 AI 세션)이 저장소만 받아서 순서대로 실행할 수 있게 만든 도구다.

    cd ml
    .venv/bin/python -m gsense_ml.compare                     # 1) 전 모델 로드 검증 + 수치 비교표
    .venv/bin/python -m gsense_ml.compare --replay <세션id>   # 2) 한 세션을 배포 추론 스택 그대로 재생
    .venv/bin/python -m gsense_ml.compare --list-sessions     # 재생할 세션 고르기

무엇을 검증하나
  * 각 .pkl 이 허브가 쓰는 ModelBundle 로 열리고 확률 추론이 되는가 (배포 가능성)
  * 학습 때 저장된 정직한 수치(사람 한 명 빼고 학습)의 한눈 비교
  * --replay: 시간 맥락 버퍼 + EMA 평활 + 히스테리시스 + 낙상 fast-path 까지
    라이브와 같은 경로로 라벨 타임라인을 뽑아 실제 동작을 눈으로 확인

모델을 배포하려면: 원하는 .pkl 을 models/latest.pkl 로 복사하고 랩 스테이션을
재시작한다 (또는 GS_MODEL=<경로> 환경변수).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))


def _md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def _fall_recall(rep: dict) -> float | None:
    m4 = (rep.get("cv_person") or {}).get("merged4") or {}
    labs, cm = m4.get("labels"), m4.get("confusion")
    if not labs or "낙상" not in labs:
        return None
    i = labs.index("낙상")
    row = cm[i]
    return (row[i] / sum(row)) if sum(row) else None


def load_lineup(models_dir: Path):
    from gsense.inference import ModelBundle
    deployed = _md5(models_dir / "latest.pkl") if (models_dir / "latest.pkl").exists() else ""
    rows = []
    for p in sorted(models_dir.glob("*.pkl")) + sorted((models_dir / "zoo").glob("*.pkl")):
        if p.name == "latest.pkl":
            continue
        try:
            m = ModelBundle(p)
            x = np.zeros(len(m.feature_names), np.float32)
            pr = m.predict_proba(x, m.feature_names)
            ok = abs(float(pr.sum()) - 1.0) < 1e-3
        except Exception as e:  # noqa: BLE001
            rows.append({"file": p.name, "ok": False, "err": str(e)[:60]})
            continue
        rep_p = p.with_name(p.stem + "_report.json")
        rep = json.loads(rep_p.read_text()) if rep_p.exists() else {}
        cvp = rep.get("cv_person") or {}
        rows.append({"file": p.relative_to(models_dir).as_posix(), "ok": ok, "name": m.meta.get("name", "?"),
                     "classes": len(m.labels), "feats": len(m.feature_names),
                     "mb": round(p.stat().st_size / 1048576, 1),
                     "sess_cv": (rep.get("cv") or {}).get("accuracy"),
                     "person_cv": cvp.get("accuracy"),
                     "state4_cv": (cvp.get("merged4") or {}).get("accuracy"),
                     "fall": _fall_recall(rep),
                     "deployed": _md5(p) == deployed, "bundle": m})
    return rows


def print_table(rows) -> None:
    f = lambda v: "  -- " if v is None else f"{v:5.3f}"
    print(f"{'모델':<28}{'클래스':>4}{'MB':>6}  {'세션CV':>6} {'사람CV':>6} {'4분류':>6} {'낙상재현':>7}  비고")
    for r in rows:
        if not r["ok"]:
            print(f"{r['file']:<28}  로드 실패: {r.get('err')}")
            continue
        note = "<- 배포 중 (latest.pkl)" if r["deployed"] else ""
        print(f"{r['file']:<28}{r['classes']:>4}{r['mb']:>6}  {f(r['sess_cv'])} {f(r['person_cv'])} "
              f"{f(r['state4_cv'])} {f(r['fall'])}  {note}")
    print("\n  세션CV = 세션 하나 빼고(낙관적) / 사람CV = 사람 한 명 빼고(정직) / 4분류 = 부재·재실·움직임·낙상")


def replay(rows, db_path: str, sid: str) -> None:
    from gsense.context import ContextBuffer, augment_names, sequence_names
    from gsense.db import DB
    from gsense.smoother import ActivitySmoother
    db = DB(db_path)
    X, y, names, groups, t = db.dataset([sid], return_t=True, include_unlabelled=True)
    db.close()
    if X.size == 0:
        raise SystemExit(f"세션 {sid} 에 창이 없다")
    order = np.argsort(t)
    KO = {"empty": "빈", "still": "정", "walk": "걷", "run": "뛰", "lie": "눕", "sit": "앉", "fall": "낙",
          "absent": "빈", "present": "정", "moving": "동"}
    truth = "".join(KO.get(str(v), "·") for v in np.array(y)[order])
    print(f"세션 {sid}: 창 {len(order)}개")
    print(f"{'정답':<24} {truth}")
    for r in rows:
        if not r["ok"]:
            continue
        m = r["bundle"]
        cb, sm = ContextBuffer(), ActivitySmoother()
        na = sequence_names(names, m.seq_len) if m.seq_len else (augment_names(names) if m.wants_context else names)
        nl_i = names.index("n_links") if "n_links" in names else None
        nr_i = names.index("n_radars") if "n_radars" in names else None
        out = []
        for i in order:
            dead = (m.needs_csi and nl_i is not None and X[i][nl_i] < 1) or                    (not m.needs_csi and nr_i is not None and X[i][nr_i] < 1)
            if dead:
                out.append("-")                    # 배포 가드: CSI 죽으면 모델 대신 규칙 엔진
                continue
            x_in = X[i]
            if m.wants_context or m.seq_len:
                x_in = cb.push(float(t[i]), X[i])
                if m.seq_len:
                    x_in = cb.sequence(m.seq_len)
            act, _ = sm.update(m.predict_proba(x_in, na), m.labels)
            out.append(act)
        lab = np.array(y)[order]
        mvalid = np.array([bool(v) for v in lab])
        pairs = [(o, g) for o, g in zip(np.array(out)[mvalid], lab[mvalid]) if o != "-"]
        agree = float(np.mean([KO.get(o, "?") == KO.get(str(g), "?") or (o in ("walk", "run") and str(g) in ("walk", "run"))
                               for o, g in pairs])) if pairs else float("nan")
        print(f"{r['file']:<28} {''.join('-' if o == '-' else KO.get(o, '?') for o in out)}   일치 {agree:.0%} (- = 규칙 후퇴)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=str(Path(__file__).resolve().parents[1] / "models"))
    ap.add_argument("--db", default=str(HUB / "data" / "gsense.db"))
    ap.add_argument("--replay", metavar="SESSION_ID", help="이 세션을 배포 추론 스택으로 재생")
    ap.add_argument("--list-sessions", action="store_true")
    a = ap.parse_args(argv)
    if a.list_sessions:
        from gsense.db import DB
        db = DB(a.db)
        for sid, sub in db.conn.execute("SELECT id, subject FROM sessions ORDER BY started DESC LIMIT 20"):
            print(f"  {sid}  ({sub})")
        db.close()
        return
    rows = load_lineup(Path(a.models))
    print_table(rows)
    if a.replay:
        print()
        replay(rows, a.db, a.replay)


if __name__ == "__main__":
    main()
