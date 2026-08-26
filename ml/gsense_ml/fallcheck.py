"""낙상 판정을 기록된 세션으로 재생해서 오경보를 숫자로 잰다.

    .venv/bin/python -m gsense_ml.fallcheck                    # 옛 규칙 vs 지금 규칙
    .venv/bin/python -m gsense_ml.fallcheck --md models/FALLCHECK.md

무엇을 재나
-----------
"앉아 있는데 낙상이라고 뜬다"는 보고를 코드로 되풀이할 수 있게 만든 도구다.
허브의 낙상 판정(hub/gsense/fall.py)은 홉마다 여섯 개의 스칼라만 본다. 그 여섯
개는 저장된 창 특징에 그대로 들어 있으므로, 원본 CSI 없이도 판정을 그대로
재생할 수 있다.

두 가지를 나란히 돌린다.

  옛 규칙   절대 문턱(motion_on 0.06 / motion_off 0.035 / jerk 0.25)에
            "충격 뒤 11초 정지" 를 얹은 것. 2026-08-26 이전 버전.
  지금 규칙 fall.py. 이 방의 분포에 대한 상대값 + 모델 거부권.

시나리오
--------
녹화는 대부분 5초짜리 조각이라 그것만으로는 11초 정지 조건을 건드리지 못한다.
그래서 실제 상황의 순서대로 이어 붙인다.

  걸어와서 앉는다   walk 세션 -> sit 세션 -> still 세션 여러 개
  걸어와서 눕는다   walk 세션 -> lie 세션 -> still 세션 여러 개
  넘어진다          fall 세션 (충격이 실제로 있는 것만) -> still 세션 여러 개
  아무도 없다       빈방 세션

앞의 둘에서 낙상이 뜨면 오경보다. 셋째에서 안 뜨면 놓친 것이다.
"""
from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "hub"))

from gsense.context import ContextBuffer, augment_names        # noqa: E402
from gsense.db import DB                                       # noqa: E402
from gsense.fall import FallRule                               # noqa: E402
from gsense.inference import ModelBundle                       # noqa: E402
from gsense.smoother import ActivitySmoother                   # noqa: E402

SCALARS = ["csi_motion_index_max", "csi_peak_jerk_max", "r_state_max",
           "r_stat_e_max", "r_mov_e_max", "r_det_cm_max"]


class LegacyRule:
    """2026-08-26 이전의 판정. 비교용으로만 남긴다 -- 고치지 말 것."""
    MOTION_ON, MOTION_OFF, IMPULSE_JERK = 0.06, 0.035, 0.25
    FALL_WINDOW_S, FALL_STILL_S = 3.0, 8.0

    def __init__(self) -> None:
        self.hist: list[tuple[float, float]] = []
        self.impulse_t = 0.0
        self.state = "absent"

    def update(self, now: float, motion: float, jerk: float, radar_present: bool,
               p: dict | None = None) -> bool:
        prev = self.state
        csi_moving = motion >= self.MOTION_ON or (prev == "moving" and motion >= self.MOTION_OFF)
        present = radar_present or csi_moving
        if jerk >= self.IMPULSE_JERK and csi_moving:
            self.impulse_t = now
        # 모델이 낙상을 조금이라도 의심하면 홉마다 충격 시계를 되감던 자리
        if p and p.get("fall", 0.0) >= 0.5:
            self.impulse_t = now
        self.hist.append((now, motion))
        state = "absent"
        if present:
            state = "moving" if csi_moving else "present_still"
        span = self.FALL_WINDOW_S + self.FALL_STILL_S
        if self.impulse_t and now - self.impulse_t <= span:
            recent = [m for (t, m) in self.hist if t > self.impulse_t + self.FALL_WINDOW_S]
            if now - self.impulse_t >= span and recent and max(recent) < self.MOTION_OFF and radar_present:
                state = "fall_suspect"
        if prev == "fall_suspect" and state != "moving" and now - self.impulse_t < 60:
            state = "fall_suspect"
        # 모델이 확신하면 규칙과 무관하게 올려 버리던 자리
        if p and p.get("fall", 0.0) > 0.7:
            state = "fall_suspect"
        self.state = state
        return state == "fall_suspect"


def sessions_by_label(db: DB) -> dict[str, list[str]]:
    out: dict[str, list[str]] = collections.defaultdict(list)
    for sid, lab in db.conn.execute(
            "select session, label from windows where label is not null group by session, label"):
        out[str(lab)].append(sid)
    return out


def hops(db: DB, sids: list[str]) -> list[tuple]:
    """세션들을 시간순으로 이어 붙여 (motion, jerk, radar_present, 참라벨, 특징행) 로."""
    out = []
    for sid in sids:
        X, y, names, _, t = db.dataset([sid], return_t=True, include_unlabelled=True)
        if X.size == 0:
            continue
        i = {n: k for k, n in enumerate(names)}
        for k in np.argsort(t):
            m = float(X[k][i["csi_motion_index_max"]])
            j = float(X[k][i["csi_peak_jerk_max"]])
            rs, stat, mov = (float(X[k][i[n]]) for n in ("r_state_max", "r_stat_e_max", "r_mov_e_max"))
            present = rs in (1, 2, 3) and (stat >= 25 or mov >= 30)
            out.append((m, j, present, str(y[k]) if y[k] else "", X[k], names))
    return out


def run(rule, seq, model=None, inject: dict | None = None) -> tuple[int, int, int]:
    """(낙상이 뜬 홉 수, 가장 길게 이어진 홉 수, 전체 홉 수).

    inject 를 주면 모델 확률을 그 값으로 덮어쓴다. 모델이 학습 때 못 본 방에서
    엉뚱하게 낙상을 확신하는 상황을 재현하는 데 쓴다 -- 실제 보고된 증상이다.
    """
    cb, sm = ContextBuffer(), ActivitySmoother()
    fired = run_len = best = 0
    for k, (m, j, present, lab, row, names) in enumerate(seq):
        p = None
        if model is not None:
            xi = cb.push(k * 0.5, row)
            probs = model.predict_proba(xi, augment_names(names))
            sm.update(probs, model.labels)
            p = {l: float(v) for l, v in zip(model.labels, sm.p_ema)}
        if inject is not None:
            p = dict(inject)
        v = rule.update(k * 0.5, m, j, present, p)
        hit = v.fall if hasattr(v, "fall") else v    # FallRule 은 판정 객체, LegacyRule 은 bool
        if hit:
            fired += 1
            run_len += 1
            best = max(best, run_len)
        else:
            run_len = 0
    return fired, best, len(seq)


def real_fall_sessions(db: DB, sids: list[str]) -> list[str]:
    """충격이 실제로 남아 있는 낙상 녹화만. 죽은 스트림과 버튼만 눌린 것은 뺀다."""
    keep = []
    for sid in sids:
        X, y, names, _, t = db.dataset([sid], return_t=True, include_unlabelled=True)
        if X.size == 0:
            continue
        i = {n: k for k, n in enumerate(names)}
        m = X[:, i["csi_motion_index_max"]]
        if m.max() <= 0.0:                       # 링크가 죽은 채 녹화된 창
            continue
        if len(X) > 40:                          # 버튼을 눌러 놓고 오래 켜 둔 녹화
            continue
        keep.append(sid)
    return keep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "hub/data/gsense.db"))
    ap.add_argument("--model", default=str(ROOT / "ml/models/latest.pkl"))
    ap.add_argument("--md", help="결과를 이 마크다운 파일로도 쓴다")
    a = ap.parse_args(argv)

    db = DB(a.db)
    by = sessions_by_label(db)
    model = ModelBundle(a.model) if Path(a.model).exists() else None

    still = by.get("still", [])[:6]
    # 학습 때 못 본 방에서 모델이 낙상을 확신해 버리는 상황. 보고된 증상이 이것이다.
    blind = {"fall": 0.80, "sit": 0.08, "lie": 0.04, "still": 0.05, "walk": 0.02, "run": 0.01, "empty": 0.0}
    scen = [
        ("걸어와서 앉는다", by.get("walk", [])[:1] + by.get("sit", [])[:1] + still, False, None),
        ("걸어와서 눕는다", by.get("walk", [])[:1] + by.get("lie", [])[:1] + still, False, None),
        ("앉았는데 모델이 헛본다", by.get("sit", [])[:1] + still, False, blind),
        ("넘어진다", real_fall_sessions(db, by.get("fall", []))[:1] + still, True, None),
        ("아무도 없다", by.get("empty", [])[:2], False, None),
    ]

    rows = []
    for name, sids, want, inject in scen:
        if not sids:
            continue
        seq = hops(db, sids)
        old_f, old_run, n = run(LegacyRule(), seq, model, inject)
        new_f, new_run, _ = run(FallRule(), seq, model, inject)
        rows.append((name, n, old_f, old_run, new_f, new_run, want))

    # ---- 세션 전수 조사. 시나리오 하나씩으로는 표본이 너무 적다.
    # 세션마다 "그 녹화 + 정지 꼬리" 를 만들어 두 규칙을 돌리고, 클래스별로
    # 낙상이 뜬 세션 수를 센다. fall 말고는 전부 0 이어야 한다.
    tail = still[:4]
    sweep: dict[str, list[int]] = collections.defaultdict(lambda: [0, 0, 0])   # [세션, 옛, 지금]
    real_falls = set(real_fall_sessions(db, by.get("fall", [])))
    for lab in ("empty", "still", "sit", "lie", "walk", "run", "fall"):
        for sid in by.get(lab, []):
            if lab == "fall" and sid not in real_falls:
                continue                       # 충격이 없는 녹화는 재현율을 재는 데 못 쓴다
            seq = hops(db, [sid] + tail)
            if not seq:
                continue
            o, _, _ = run(LegacyRule(), seq, model)
            n_, _, _ = run(FallRule(), seq, model)
            s = sweep[lab]
            s[0] += 1; s[1] += bool(o); s[2] += bool(n_)

    hdr = f"{'시나리오':<24}{'홉':>5}{'옛: 뜬홉':>10}{'옛: 최장':>10}{'지금: 뜬홉':>12}{'지금: 최장':>12}   판정"
    lines = [hdr, "-" * 92]
    ok = True
    for name, n, old_f, old_run, new_f, new_run, want in rows:
        if want:
            verdict = "잡음" if new_f else "놓침"
            ok &= bool(new_f)
        else:
            verdict = "정상" if new_f == 0 else f"오경보 {new_f}홉"
            ok &= new_f == 0
        lines.append(f"{name:<24}{n:5d}{old_f:10d}{old_run:10d}{new_f:12d}{new_run:12d}   {verdict}")
    print("\n".join(lines))
    print("\n숫자는 낙상이 뜬 홉 수(홉 0.5초). '넘어진다' 말고는 전부 0 이어야 한다.")

    lines2 = ["", "세션 전수 조사 (녹화 + 정지 꼬리, 낙상이 뜬 세션 수)", "",
              f"{'참라벨':<8}{'세션':>6}{'옛 규칙':>10}{'지금':>8}   판정", "-" * 46]
    for lab in ("empty", "still", "sit", "lie", "walk", "run", "fall"):
        if lab not in sweep:
            continue
        n, o, w = sweep[lab]
        if lab == "fall":
            verdict = f"재현율 {w}/{n}"
            ok &= w > 0
        else:
            verdict = "정상" if w == 0 else f"오경보 {w}건"
            ok &= w == 0
        lines2.append(f"{lab:<8}{n:6d}{o:10d}{w:8d}   {verdict}")
    print("\n".join(lines2))
    print("\nfall 말고는 전부 0 이어야 한다.")

    if a.md:
        out = Path(a.md)
        md = ["# 낙상 오경보 점검", "",
              "`ml/gsense_ml/fallcheck.py` 가 기록된 세션을 재생한 결과다. 홉은 0.5 초.", "",
              "## 시나리오", "",
              "| 시나리오 | 홉 | 옛: 뜬 홉 | 옛: 최장 | 지금: 뜬 홉 | 지금: 최장 |",
              "|---|---:|---:|---:|---:|---:|"]
        for name, n, of, orun, nf, nrun, _ in rows:
            md.append(f"| {name} | {n} | {of} | {orun} | {nf} | {nrun} |")
        md += ["", "## 세션 전수 조사", "",
               "세션마다 그 녹화에 정지 꼬리를 이어 붙여 돌렸다. 숫자는 낙상이 뜬 세션 수이고,",
               "fall 말고는 전부 0 이어야 한다.", "",
               "| 참라벨 | 세션 | 옛 규칙 | 지금 규칙 |", "|---|---:|---:|---:|"]
        for lab in ("empty", "still", "sit", "lie", "walk", "run", "fall"):
            if lab in sweep:
                n, o, w = sweep[lab]
                md.append(f"| {lab} | {n} | {o} | {w} |")
        out.write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"\n-> {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
