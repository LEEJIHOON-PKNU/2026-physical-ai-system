"""라벨과 신호가 서로 어긋나는 녹화를 찾아낸다.

    .venv/bin/python -m gsense_ml.audit                      # 화면으로
    .venv/bin/python -m gsense_ml.audit --md models/AUDIT.md # 보고서로

왜 필요한가
-----------
"앉아 있는데 낙상이라고 뜬다"를 쫓다가, 원인이 판정 코드가 아니라 학습 데이터에
있다는 것이 나왔다. `fall` 이라고 붙은 창 1117개 가운데

  * 330여 개는 **링크가 죽은 채** 녹화된 전부 0 인 창이다. 모델이 "신호 없음 =
    낙상" 을 배운다.
  * 800여 개는 버튼을 눌러 놓고 40~80초를 켜 둔 녹화다. 그 구간의 움직임 지수
    중앙값은 0.218 로, **빈 방(0.216)과 같다**. 사람이 서성인 신호에 낙상이라고
    적혀 있는 것이다.
  * 실제로 넘어지는 순간이 담긴 5초짜리 녹화는 15개, 170창 남짓이다.

같은 데이터에서 `sit` 의 움직임 지수 중앙값은 0.276, 저크 중앙값은 1.45 로
`fall`(0.218 / 0.85)보다 **크다**. 이런 데이터로 학습하면 "낙상 = 조용한 신호"
가 되고, 가만히 앉아 있는 사람이 곧바로 낙상으로 읽힌다.

이 도구는 그 상태를 눈에 보이게 만들고, 다시 그렇게 되면 CI 에서 걸리게 한다.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "hub"))

from gsense.db import DB          # noqa: E402

#: 한 번의 낙상 버튼이 이보다 오래 이어지면 "버튼을 켜 둔 것"으로 본다.
#: 사람은 80초 동안 넘어져 있지 않는다. 그 구간은 낙상 시점과 맞출 수 없다.
FALL_PRESS_MAX_S = 20.0
#: 클래스가 빈 방과 구별되려면 움직임 지수 중앙값이 이 배수는 돼야 한다.
EMPTY_RATIO_MIN = 1.10


def audit(db: DB) -> dict:
    X, y, names, groups, t = db.dataset(return_t=True, include_unlabelled=True)
    i = {n: k for k, n in enumerate(names)}
    y = np.array([str(v) if v else "" for v in y], dtype=object)
    motion = X[:, i["csi_motion_index_max"]]
    jerk = X[:, i["csi_peak_jerk_max"]]

    dead, long_press, per_class = [], [], {}
    for sid in sorted(set(groups)):
        m = groups == sid
        labs = set(y[m]) - {""}
        if not labs:
            continue
        if motion[m].max() <= 0.0:
            dead.append((sid, sorted(labs), int(m.sum())))
            continue
        if "fall" in labs:
            span = float(t[m].max() - t[m].min())
            if span > FALL_PRESS_MAX_S:
                long_press.append((sid, round(span, 1), int((y[m] == "fall").sum())))

    for lab in sorted(set(y) - {""}):
        m = y == lab
        per_class[lab] = {"n": int(m.sum()),
                          "motion": float(np.median(motion[m])),
                          "jerk": float(np.median(jerk[m]))}
    empty_motion = per_class.get("empty", {}).get("motion", 0.0)
    return {"dead": dead, "long_press": long_press, "per_class": per_class,
            "empty_motion": empty_motion, "n_windows": int(len(y)),
            "n_labelled": int((y != "").sum())}


def report(a: dict) -> tuple[list[str], bool]:
    L, ok = [], True
    L.append(f"창 {a['n_windows']}개 중 라벨이 붙은 것 {a['n_labelled']}개")
    L.append("")

    L.append("클래스별 신호 (빈 방과 비교)")
    L.append(f"  {'클래스':<8}{'창':>7}{'움직임중앙':>11}{'저크중앙':>10}{'빈방대비':>10}")
    em = a["empty_motion"]
    for lab, d in sorted(a["per_class"].items(), key=lambda kv: -kv[1]["n"]):
        ratio = d["motion"] / em if em else float("nan")
        flag = ""
        if lab not in ("empty",) and em and ratio < EMPTY_RATIO_MIN:
            flag = "  <- 빈 방과 구별되지 않는다"
            ok = False
        L.append(f"  {lab:<8}{d['n']:7d}{d['motion']:11.3f}{d['jerk']:10.2f}{ratio:10.2f}{flag}")
    L.append("")

    if a["dead"]:
        ok = False
        n = sum(w for _, _, w in a["dead"])
        L.append(f"링크가 죽은 채 녹화된 세션 {len(a['dead'])}개 ({n}창). 전부 0 인 신호에 라벨이 붙어 있다.")
        for sid, labs, w in a["dead"][:8]:
            L.append(f"  {sid}  {','.join(labs)}  {w}창")
        if len(a["dead"]) > 8:
            L.append(f"  ... 그 밖에 {len(a['dead']) - 8}개")
        L.append("")

    if a["long_press"]:
        ok = False
        L.append(f"낙상 버튼을 {FALL_PRESS_MAX_S:.0f}초 넘게 켜 둔 세션 {len(a['long_press'])}개. "
                 "넘어진 시점을 신호와 맞출 수 없다.")
        for sid, span, w in a["long_press"]:
            L.append(f"  {sid}  {span:.0f}초  {w}창")
        L.append("")

    L.append("판정: " + ("문제 없음" if ok else "위 항목을 고치기 전에는 낙상 모델을 믿을 수 없다"))
    return L, ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "hub/data/gsense.db"))
    ap.add_argument("--md", help="결과를 이 마크다운 파일로도 쓴다")
    ap.add_argument("--strict", action="store_true", help="문제가 있으면 0 이 아닌 값으로 끝낸다")
    a = ap.parse_args(argv)

    db = DB(a.db)
    res = audit(db)
    db.close()
    lines, ok = report(res)
    print("\n".join(lines))
    if a.md:
        Path(a.md).write_text("# 수집 데이터 점검\n\n```\n" + "\n".join(lines) + "\n```\n", encoding="utf-8")
        print(f"\n-> {a.md}")
    return 0 if (ok or not a.strict) else 1


if __name__ == "__main__":
    raise SystemExit(main())
