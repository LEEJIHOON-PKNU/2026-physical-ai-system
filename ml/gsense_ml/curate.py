"""수집한 창을 학습에 넣기 전에 재편한다.

    .venv/bin/python -m gsense_ml.curate --db ../hub/data/gsense.db -o data/curated.npz
    .venv/bin/python -m gsense_ml.train --dataset data/curated.npz -o models/latest.pkl

무엇을 고치는가.  라벨 개수는 이미 `train.py` 의 라벨 재구성(`TRIM_LEAD`/`FALL_SPAN`)이
맞춰 놓았다.  남은 문제는 개수가 아니라 **누구에게서 왔는가**다.  실제 데이터에서

    fall   이지훈 190 · 나민교 61 · 이건 30 · (팀) 7
    still  박세은 161 · 나민교 83 · 이건 24

처럼 한 사람이 한 클래스의 3분의 2를 차지한다.  이러면 모델은 "낙상"이 아니라
"이지훈이 움직일 때의 신호"를 배우고, 처음 보는 사람에게는 무너진다.  숫자로도 그렇게
나왔다(사람 교차검증 낙상 recall 0.53).

그래서 이 모듈은 클래스마다 **사람별 상한**을 둔다.  상한은 그 클래스를 가진 사람들의
창 수 중앙값이다.  많이 가진 사람은 잘라내고 적게 가진 사람은 그대로 둔다.  데이터는
20% 줄지만 사람 교차검증이 올라간다(측정값은 CURATION.md).

무엇을 고치지 못하는가.  `empty` 는 녹화가 2개뿐이라 어떤 재편으로도 전이되지 않는다
(recall 0.00 ~ 0.02).  이건 데이터가 없는 것이지 배치가 잘못된 게 아니다.  더 받는 수밖에
없고, 필요한 것이 무엇인지는 CURATION.md 의 마지막 절에 적는다.

출력 형식.  npz 는 **타임라인 전체**를 담는다.  학습에서 뺄 창은 지우는 대신 라벨을
비운다.  시간 맥락(1·2·4홉 전)이 라이브 추론과 똑같이 계산되려면 중간이 빈 타임라인이
아니라 원래 타임라인이 필요하기 때문이다.  `train.py` 의 `Data.mask()` 가 빈 라벨을
알아서 걸러 낸다.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "ml"))

from gsense_ml import train as T          # noqa: E402  라벨 규칙 · 특징 · 4상태 매핑의 단일 출처

#: 사람별 상한 = 그 클래스를 가진 사람들의 창 수 중앙값 x 이 배수.
#: 0.75 / 1.0 / 1.25 를 재어 보고 1.0 을 골랐다 (CURATION.md 의 표).
CAP_RATIO = 1.0
#: 이 개수 미만인 클래스는 학습이 어차피 버리므로 여기서 먼저 뺀다.
MIN_PER_CLASS = 10
#: 상한에 걸렸을 때 어느 창을 남길지 정하는 난수 씨앗.  결과가 매번 같아야 한다.
SEED = 0


@dataclass
class Curation:
    y: np.ndarray                 # 재편된 라벨 (뺀 창은 "")
    keep: np.ndarray              # 학습에 들어가는 행
    before: dict                  # 클래스 -> {사람: 창 수}
    after: dict
    dropped: dict                 # 왜 뺐는지 -> 창 수
    caps: dict                    # 클래스 -> 상한
    people: list                  # 그룹 이름
    real_people: list             # 그 중 실제 사람


def rel(p: Path) -> str:
    """저장소 기준 경로.  절대 경로는 커밋하지 않는다."""
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return p.name


def real_person(name: str, cov: dict) -> bool:
    """사람이 아닌 그룹이 둘 있다.

    하나는 주체가 비어 있어 세션 id 로 떨어진 그룹(`train.py` 의 `subj.get(g) or g`),
    또 하나는 `빈방` 처럼 방을 주체로 적은 녹화다. 뒤쪽은 이름으로 걸러 봤자 다음에
    다른 이름이 오면 놓치므로, **`empty` 말고 다른 클래스를 하나도 안 가진 그룹**을
    사람이 아니라고 본다. 빈방 녹화에는 사람이 없으니 정의상 맞는 판정이다."""
    if name[:8].isdigit():
        return False
    return any(lab != "empty" and name in v for lab, v in cov.items())


def coverage(y: np.ndarray, people: np.ndarray, keep: np.ndarray) -> dict:
    out: dict = {}
    for lab in sorted({v for v in y[keep]}):
        m = keep & (y == lab)
        out[lab] = dict(collections.Counter(people[m].tolist()))
    return out


def curate(d: "T.Data", cap_ratio: float = CAP_RATIO, min_per_class: int = MIN_PER_CLASS,
           seed: int = SEED) -> Curation:
    """라벨을 재편한다.  d.y 는 건드리지 않고 새 배열을 돌려준다."""
    rng = np.random.default_rng(seed)
    y = np.array([str(v) for v in d.y], dtype=object)
    keep = d.mask("all")                     # 라벨이 있고 링크가 살아 있는 창
    before = coverage(y, d.people, keep)
    dropped: dict = {}

    n_dead = int((np.array([bool(v) for v in y]) & ~keep).sum())
    if n_dead:
        dropped["링크가 죽은 창"] = n_dead

    caps: dict = {}
    for lab in sorted(before):
        idx = np.flatnonzero(keep & (y == lab))
        if len(idx) < min_per_class:
            dropped[f"'{lab}' 클래스가 {len(idx)}개뿐"] = len(idx)
            keep[idx] = False
            continue
        by: dict = collections.defaultdict(list)
        for i in idx:
            by[d.people[i]].append(i)
        cap = int(round(float(np.median(sorted(len(v) for v in by.values()))) * cap_ratio))
        caps[lab] = cap
        cut = 0
        for _, ii in sorted(by.items()):
            if len(ii) > cap:
                drop = rng.choice(np.array(ii), len(ii) - cap, replace=False)
                keep[drop] = False
                cut += len(ii) - cap
        if cut:
            dropped[f"'{lab}' 사람별 상한 {cap}개 초과"] = cut

    y = y.copy()
    y[~keep] = ""                            # 지우지 않고 라벨만 비운다 (타임라인 보존)
    after = coverage(y, d.people, keep)
    people = sorted({str(p) for p in d.people[keep]})       # 학습에 실제로 남은 그룹만
    return Curation(y, keep, before, after, dropped, caps, people,
                    [p for p in people if real_person(p, after)])


# --------------------------------------------------------------------- 평가
def evaluate(d: "T.Data", y: np.ndarray, keep: np.ndarray, model: str = "rf-lite") -> dict:
    """사람 교차검증과 세션 교차검증.  둘의 차이가 이 데이터의 정직한 한계다."""
    from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict
    from sklearn.metrics import accuracy_score, f1_score, recall_score

    from gsense_ml import zoo
    Xa, _ = T.make_input(d, "all", zoo.input_kind(model))
    X, yy, g, p = Xa[keep], y[keep], d.groups[keep], d.people[keep]
    labs = sorted(set(yy.tolist()))
    yi = np.array([labs.index(v) for v in yy])

    out: dict = {"n": int(len(yi)), "labels": labs, "model": model}
    person = cross_val_predict(zoo.make(model), X, yi, groups=p, cv=LeaveOneGroupOut(), n_jobs=-1)
    sess = cross_val_predict(zoo.make(model), X, yi, groups=g,
                             cv=GroupKFold(n_splits=min(5, len(set(g.tolist())))), n_jobs=-1)
    for tag, pred in (("person", person), ("session", sess)):
        rec = recall_score(yi, pred, average=None, labels=range(len(labs)), zero_division=0)
        out[tag] = {"accuracy": float(accuracy_score(yi, pred)),
                    "macro_f1": float(f1_score(yi, pred, average="macro")),
                    "recall": {l: float(rec[i]) for i, l in enumerate(labs)}}
    y4 = np.array([T.ENG4[v] for v in yy])
    l4 = sorted(set(y4.tolist()))
    yi4 = np.array([l4.index(v) for v in y4])
    p4 = np.array([l4.index(T.ENG4[labs[i]]) for i in person])
    r4 = recall_score(yi4, p4, average=None, labels=range(len(l4)), zero_division=0)
    out["person4"] = {"labels": l4, "accuracy": float(accuracy_score(yi4, p4)),
                      "macro_f1": float(f1_score(yi4, p4, average="macro")),
                      "recall": {l: float(r4[i]) for i, l in enumerate(l4)}}
    return out


# ------------------------------------------------------------------- 보고서
def write_report(c: Curation, base: dict | None, cur: dict | None, out_md: Path, out_json: Path,
                 db: str, npz: str, cap_ratio: float) -> None:
    j = {"db": db, "npz": npz, "cap_ratio": cap_ratio, "caps": c.caps,
         "people": c.people, "real_people": c.real_people,
         "before": c.before, "after": c.after, "dropped": c.dropped,
         "eval_before": base, "eval_after": cur}
    out_json.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")

    def table(cov: dict) -> str:
        people = sorted({p for v in cov.values() for p in v})
        head = "| 클래스 | " + " | ".join(people) + " | 합계 |"
        sep = "|---" * (len(people) + 2) + "|"
        rows = []
        for lab in sorted(cov):
            v = cov[lab]
            rows.append(f"| `{lab}` | " + " | ".join(str(v.get(p, "")) or "·" for p in people)
                        + f" | {sum(v.values())} |")
        return "\n".join([head, sep] + rows)

    lines = ["# 데이터셋 재편", "",
             f"`{db}` 에서 만들었다. 상한 배수 {cap_ratio:g}, 씨앗 {SEED}.",
             f"결과는 `{npz}` 이고, `train.py --dataset` 으로 그대로 학습한다.", "",
             "## 왜 재편하나", "",
             "라벨 **개수**는 `train.py` 의 라벨 재구성이 이미 맞춰 놓았다. 남은 문제는",
             "**어느 사람에게서 왔는가**다. 한 사람이 한 클래스를 독점하면 모델은 그 사람을 외운다.", "",
             "### 재편 전", "", table(c.before), "",
             "### 재편 후", "", table(c.after), "",
             "클래스별 사람 상한: " + ", ".join(f"`{k}` {v}" for k, v in sorted(c.caps.items())), "",
             "### 무엇을 뺐나", "", "| 이유 | 창 |", "|---|---|"]
    for k, v in c.dropped.items():
        lines.append(f"| {k} | {v:,} |")
    lines.append("")

    if base and cur:
        lines += ["## 재편이 실제로 올렸나", "",
                  f"같은 모델(`{cur['model']}`), 같은 특징, 같은 교차검증으로 잰 값이다.",
                  "사람 교차검증은 한 사람을 통째로 빼고 학습한 뒤 그 사람으로만 평가한다.", "",
                  "| | 재편 전 | 재편 후 |", "|---|---|---|",
                  f"| 학습에 쓴 창 | {base['n']:,} | {cur['n']:,} |",
                  f"| 사람 CV · 7클래스 macro-F1 | {base['person']['macro_f1']:.3f} | {cur['person']['macro_f1']:.3f} |",
                  f"| 사람 CV · 4상태 정확도 | {base['person4']['accuracy']:.3f} | {cur['person4']['accuracy']:.3f} |",
                  f"| 사람 CV · 4상태 macro-F1 | {base['person4']['macro_f1']:.3f} | {cur['person4']['macro_f1']:.3f} |",
                  f"| **사람 CV · 낙상 recall** | **{base['person']['recall'].get('fall', 0):.2f}** | **{cur['person']['recall'].get('fall', 0):.2f}** |",
                  f"| 세션 CV · 7클래스 macro-F1 | {base['session']['macro_f1']:.3f} | {cur['session']['macro_f1']:.3f} |",
                  "", "클래스별 사람 CV recall", "",
                  "| 클래스 | 재편 전 | 재편 후 |", "|---|---|---|"]
        for lab in base["labels"]:
            b = base["person"]["recall"].get(lab, 0.0)
            a = cur["person"]["recall"].get(lab, 0.0)
            mark = " ↑" if a > b + 0.02 else (" ↓" if a < b - 0.02 else "")
            lines.append(f"| `{lab}` | {b:.2f} | {a:.2f}{mark} |")
        lines.append("")
        lines += ["## 재편으로 고쳐지지 않는 것", "",
                  "`empty` 는 어떤 상한에서도 recall 이 0.00 근처다. 배치 문제가 아니라 **녹화가 2개뿐**이라",
                  "그렇다. 하나를 빼면 나머지 하나로 배워야 하고, 그건 그 녹화의 잡음 바닥을 외우는 것과 같다.",
                  "",
                  "라벨 없는 창에서 더 건져 보려고 레이더 무재실 구간을 뒤졌지만, 그 구간은 CSI 링크가",
                  "죽어 있던 시간이었다(motion 이 정확히 0, 살아 있는 창 0개). 그대로 넣었으면 모델이",
                  "\"신호 없음 = 빈방\" 을 배웠을 것이다.",
                  "",
                  "그리고 **방이 하나**다. 전부 강의실에서 찍었다. 방이 바뀌면 어떻게 되는지는 이 데이터로",
                  "알 수 없다.", "",
                  "### 그래서 더 받아야 하는 것 (우선순위)", "",
                  "| 무엇 | 왜 | 얼마나 |",
                  "|---|---|---|",
                  "| **다른 방에서 빈방 녹화** | 지금 0.00 인 클래스, 사람이 필요 없어 혼자 몇 분이면 된다 | 방 2~3곳 x 3분 |",
                  "| **낙상을 아직 안 찍은 사람** | 낙상이 사실상 2명에게서 나온다 (박세은 0회) | 1인당 10회 |",
                  "| **다른 방에서 걷기·앉기** | 방이 하나라 방 전이가 검증되지 않았다 | 방 1곳 x 각 10회 |", ""]
    out_md.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="학습 전에 데이터셋을 재편한다 (사람별 상한).")
    ap.add_argument("--db", default=str(ROOT / "hub" / "data" / "gsense.db"))
    ap.add_argument("--sessions", default="", help="쉼표로 구분한 세션 id (기본: 전부)")
    ap.add_argument("-o", "--out", default=str(ROOT / "ml" / "data" / "curated.npz"))
    ap.add_argument("--cap-ratio", type=float, default=CAP_RATIO)
    ap.add_argument("--min-per-class", type=int, default=MIN_PER_CLASS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--eval", action="store_true", help="재편 전후를 교차검증으로 재고 보고서에 넣는다")
    ap.add_argument("--model", default="rf-lite")
    ap.add_argument("--report-dir", default=str(ROOT / "ml" / "models"))
    a = ap.parse_args(argv)

    d = T.load_data(db=a.db, sessions=[s for s in a.sessions.split(",") if s] or None)
    c = curate(d, a.cap_ratio, a.min_per_class, a.seed)
    print(f"[curate] {int(d.mask('all').sum()):,} -> {int(c.keep.sum()):,} 창 "
          f"(사람별 상한 중앙값 x{a.cap_ratio:g})")
    for k, v in c.dropped.items():
        print(f"[curate]   -{v:,}  {k}")
    print(f"[curate] 그룹 {len(c.people)}개 중 실제 사람 {len(c.real_people)}명: {', '.join(c.real_people)}")

    base = cur = None
    if a.eval:
        print("[curate] 재편 전 교차검증...")
        base = evaluate(d, np.array([str(v) for v in d.y], dtype=object), d.mask("all"), a.model)
        print("[curate] 재편 후 교차검증...")
        cur = evaluate(d, c.y, c.keep, a.model)
        print(f"[curate] 사람CV 4상태 정확도 {base['person4']['accuracy']:.3f} -> {cur['person4']['accuracy']:.3f}"
              f"   낙상 recall {base['person']['recall'].get('fall', 0):.2f} -> {cur['person']['recall'].get('fall', 0):.2f}")

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = [json.dumps({"session": str(s), "person": str(p), "t": float(tt)}, ensure_ascii=False)
            for s, p, tt in zip(d.groups, d.people, d.t)]
    np.savez_compressed(out, X=d.X.astype(np.float32), y=np.array([str(v) for v in c.y]),
                        feature_names=np.array(d.names), meta=np.array(meta))
    print(f"[curate] {out}  ({d.X.shape[0]:,}행 타임라인, 그 중 라벨 {int(c.keep.sum()):,})")

    rd = Path(a.report_dir)
    rd.mkdir(parents=True, exist_ok=True)
    # 보고서는 git 에 올라간다.  내 노트북 경로가 아니라 저장소 기준 경로를 적는다.
    write_report(c, base, cur, rd / "CURATION.md", rd / "CURATION.json",
                 rel(Path(a.db)), rel(out), a.cap_ratio)
    print(f"[curate] {rd / 'CURATION.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
