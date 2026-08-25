"""모델 동물원 벤치마크. 같은 데이터, 같은 정직한 기준(사람 한 명 빼고 학습)으로 후보를 겨루게 한다.

    cd ml
    .venv/bin/python -m gsense_ml.bench                                  # 전 후보, 'all' 특징
    .venv/bin/python -m gsense_ml.bench --models rf,et,dnn --views all,csi,radar
    .venv/bin/python -m gsense_ml.bench --save                           # 후보별 .pkl 을 models/zoo/ 에 저장
    .venv/bin/python -m gsense_ml.bench --quick                          # 세션CV 생략 (빠른 확인)

무엇을 재나 (전부 사람 한 명 빼기 = 그 사람 창이 학습에 하나도 없는 상태에서 맞힌 비율)
    7클래스   정확도 / macro-F1
    4분류     부재·재실·움직임·낙상 (확률 병합, meta.merge4) 정확도 / macro-F1 / 낙상 재현율·정밀도
    배포 스택 위 확률을 시간 순으로 smoother(전이 개연성 + EMA + 히스테리시스 + 낙상 fast-path)에
              통과시킨 뒤의 4분류 수치. 화면에 실제로 뜨는 라벨을 채점한 것
    세션CV    세션 5묶음 교차검증 7클래스 정확도 (같은 사람이 양쪽에 섞여 낙관적. 옛 표와 비교용)
    학습 시간, 추론 시간(행 하나), 배포 파일 크기
결과: models/BENCHMARK.md + models/benchmark.json.  models/zoo/*.pkl 은 --save 때만.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict

from . import zoo
from . import train as T
from .train import MERGE4, AugmentedClassifier, load_data, make_bundle, make_input

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))
from gsense.smoother import ActivitySmoother   # noqa: E402

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
LABS4 = ["낙상", "부재", "움직임", "재실"]


# ------------------------------------------------------------------ metrics
def merge_proba(proba: np.ndarray, labels: list[str]) -> np.ndarray:
    P4 = np.zeros((len(proba), len(LABS4)))
    for j, l in enumerate(labels):
        P4[:, LABS4.index(MERGE4[l])] += proba[:, j]
    return P4


def score(y_idx: np.ndarray, labels: list[str], pred_idx: np.ndarray, pred4: np.ndarray) -> dict:
    y4 = np.array([LABS4.index(MERGE4[labels[k]]) for k in y_idx])
    cm4 = confusion_matrix(y4, pred4, labels=list(range(len(LABS4))))
    f = LABS4.index("낙상")
    tp, fn, fp = cm4[f, f], cm4[f].sum() - cm4[f, f], cm4[:, f].sum() - cm4[f, f]
    return {"acc7": float(accuracy_score(y_idx, pred_idx)), "f1_7": float(f1_score(y_idx, pred_idx, average="macro")),
            "acc4": float(accuracy_score(y4, pred4)), "f1_4": float(f1_score(y4, pred4, average="macro")),
            "fall_recall": float(tp / max(1, tp + fn)), "fall_precision": float(tp / max(1, tp + fp)),
            "confusion4": cm4.tolist()}


def smooth_replay(proba: np.ndarray, labels: list[str], t: np.ndarray, groups: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """inference.py 와 같은 경로: 세션마다 시간 순으로 smoother 를 돌려 활동과 4분류를 얻는다."""
    act = np.zeros(len(proba), dtype=int)
    st4 = np.zeros(len(proba), dtype=int)
    for g in np.unique(groups):
        idx = np.flatnonzero(groups == g)
        idx = idx[np.argsort(t[idx])]
        sm = ActivitySmoother()
        for i in idx:
            a, conf = sm.update(proba[i], labels)
            agg = {}
            for j, l in enumerate(labels):
                agg[MERGE4[l]] = agg.get(MERGE4[l], 0.0) + float(sm.p_ema[j])
            s4 = max(agg, key=agg.get)
            if a == "fall" and conf > 0.7:
                s4 = "낙상"
            act[i] = labels.index(a)
            st4[i] = LABS4.index(s4)
    return act, st4


# ------------------------------------------------------------------ one candidate
def evaluate(name: str, view: str, d, augment: int, quick: bool, save_dir: Path | None, seed: int = 0) -> dict:
    kind = zoo.input_kind(name)
    Xin_full, names_in = make_input(d, view, kind)
    keep = d.mask(view)
    Xin, y, groups, people, t = Xin_full[keep], d.y[keep].astype(str), d.groups[keep], d.people[keep], d.t[keep]
    labels = sorted(set(y.tolist()))
    yi = np.array([labels.index(v) for v in y])
    row: dict = {"model": name, "view": view, "input": kind, "features": len(names_in), "n": int(len(y)),
                 "desc": zoo.MODELS[name]["desc"]}

    def build():
        clf = zoo.make(name, seed=seed)
        return AugmentedClassifier(clf, names_in, copies=augment) if augment > 0 else clf

    t0 = time.perf_counter()
    proba = cross_val_predict(build(), Xin, yi, groups=people, cv=LeaveOneGroupOut(), method="predict_proba")
    row["lopo_s"] = round(time.perf_counter() - t0, 1)
    pred = np.argmax(proba, axis=1)
    pred4 = np.argmax(merge_proba(proba, labels), axis=1)
    row["person"] = score(yi, labels, pred, pred4)
    act, st4 = smooth_replay(proba, labels, t, groups)
    row["deployed"] = score(yi, labels, act, st4)
    # per held-out person: how well the others' data transfers to them (4-state accuracy)
    y4 = np.array([LABS4.index(MERGE4[labels[k]]) for k in yi])
    row["per_person_acc4"] = {p: float((pred4[people == p] == y4[people == p]).mean()) for p in sorted(set(people.tolist()))}
    if not quick and len(set(groups.tolist())) >= 2:
        pk = cross_val_predict(build(), Xin, yi, groups=groups, cv=GroupKFold(n_splits=min(5, len(set(groups.tolist())))))
        row["session_acc7"] = float(accuracy_score(yi, pk))
    t0 = time.perf_counter()
    clf = build().fit(Xin, yi)
    row["fit_s"] = round(time.perf_counter() - t0, 1)
    ship = zoo.shippable(clf)
    row["pkl_mb"] = round(len(pickle.dumps(ship)) / 1048576, 2)
    x1 = Xin[:1]
    ship.predict_proba(x1)
    t0 = time.perf_counter()
    for _ in range(50):
        ship.predict_proba(x1)
    row["infer_ms"] = round((time.perf_counter() - t0) / 50 * 1000, 2)
    row["train_acc7"] = float(accuracy_score(yi, np.argmax(ship.predict_proba(Xin), axis=1)))
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)
        tag = name if view == "all" else f"{name}-{view}"
        cv_person = {"accuracy": row["person"]["acc7"],
                     "merged4": {"labels": LABS4, "accuracy": row["person"]["acc4"], "confusion": row["person"]["confusion4"]}}
        cv = {"accuracy": row["session_acc7"]} if "session_acc7" in row else None
        bundle = make_bundle(clf, names_in, labels, f"GroundingSun-{tag}", kind, len(y), sorted(set(groups.tolist())), name,
                             MERGE4, cv, cv_person)
        (save_dir / f"{tag}.pkl").write_bytes(pickle.dumps(bundle))
        rep = {"n": int(len(y)), "classes": dict(Counter(y.tolist())), "features": len(names_in), "model": name, "view": view,
               "cv": cv, "cv_person": {**cv_person, "people": sorted(set(people.tolist())), "f1_7": row["person"]["f1_7"],
                                       "f1_4": row["person"]["f1_4"], "deployed": row["deployed"]}}
        (save_dir / f"{tag}_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2))
        row["saved"] = f"zoo/{tag}.pkl"            # relative: benchmark.json is committed
    return row


# ------------------------------------------------------------------ report
def fmt(v, nd=3):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def table_rows(rows: list[dict]) -> list[list]:
    out = []
    for r in rows:
        p, dp = r["person"], r["deployed"]
        out.append([r["model"] if r["view"] == "all" else f"{r['model']} ({r['view']})", r["input"], r["n"],
                    fmt(p["acc7"]), fmt(p["f1_7"]), fmt(p["acc4"]), fmt(p["f1_4"]), fmt(p["fall_recall"]), fmt(p["fall_precision"]),
                    fmt(dp["acc4"]), fmt(dp["f1_4"]), fmt(dp["fall_recall"]), fmt(r.get("session_acc7")),
                    fmt(r["fit_s"], 1), fmt(r["infer_ms"], 2), fmt(r["pkl_mb"], 1)])
    return out


HEAD = ["모델", "입력", "학습 창", "7cls acc", "7cls F1", "4분류 acc", "4분류 F1", "낙상 재현", "낙상 정밀",
        "배포 4분류 acc", "배포 4분류 F1", "배포 낙상 재현", "세션CV acc", "학습 s", "추론 ms", "크기 MB"]


def print_table(rows: list[dict]) -> None:
    widths = [max(len(h), *(len(str(r[i])) for r in table_rows(rows))) for i, h in enumerate(HEAD)]
    print("  ".join(h.ljust(w) for h, w in zip(HEAD, widths)))
    for r in table_rows(rows):
        print("  ".join(str(v).ljust(w) for v, w in zip(r, widths)))


def write_md(path: Path, rows: list[dict], data: dict, args: dict) -> None:
    best = max(rows, key=lambda r: (r["person"]["f1_4"], r["person"]["fall_recall"]))
    best_dep = max(rows, key=lambda r: (r["deployed"]["f1_4"], r["deployed"]["fall_recall"]))
    L = ["# 모델 벤치마크", "",
         "`python -m gsense_ml.bench` 가 만든 표다. 모든 수치는 **사람 한 명 빼고 학습**(그 사람의 창이 학습에 하나도 없는 상태)이라 "
         "정직한 기준이다. 같은 사람이 학습·평가에 섞이는 세션CV 는 맨 오른쪽에 비교용으로만 둔다.", "",
         "## 데이터", "",
         f"- 학습 창 {data['n']}개, 사람 {len(data['people'])}명 ({', '.join(data['people'])}), 특징 {data['n_features']}개(맥락 전)",
         f"- 클래스: {', '.join(f'{k} {v}' for k, v in sorted(data['classes'].items()))}",
         f"- 라벨 규칙: 버튼 타임라인 재구축, 앞 {args['trim_lead']} s 절단, 낙상 구간 {args['fall_span'] or '다음 버튼까지'} s, 무신호 창 제외, 증강 {args['augment']}배 (`--label-sweep` 으로 정함, `models/LABEL_SWEEP.md`)",
         "", "## 결과", ""]
    L.append("| " + " | ".join(HEAD) + " |")
    L.append("|" + "---|" * len(HEAD))
    for r in table_rows(rows):
        L.append("| " + " | ".join(str(v) for v in r) + " |")
    persons = sorted({p for r in rows for p in r["per_person_acc4"]})
    L += ["", "### 사람별 4분류 정확도 (그 사람을 빼고 학습했을 때)", "",
          "| 모델 | " + " | ".join(persons) + " |", "|" + "---|" * (len(persons) + 1)]
    for r in rows:
        tag = r["model"] if r["view"] == "all" else f"{r['model']} ({r['view']})"
        L.append(f"| {tag} | " + " | ".join(f"{r['per_person_acc4'].get(p, float('nan')):.3f}" for p in persons) + " |")
    L += ["", "읽는 법",
          "- 7cls = empty/still/walk/run/sit/lie/fall 7클래스. 4분류 = 부재·재실·움직임·낙상(확률 병합). 낙상 재현 = 실제 낙상 창 중 낙상으로 판정한 비율.",
          "- 배포 = 같은 확률을 smoother(전이 개연성 + EMA + 히스테리시스 + 낙상 fast-path)에 시간 순으로 통과시킨 뒤 채점. 화면에 뜨는 라벨 기준.",
          "- 학습 s = 전체 데이터 1회 학습 시간. 추론 ms = 창 하나 판정 시간(허브는 0.5 s 마다 한 번). 크기 = 배포 .pkl.",
          "- (csi) / (radar) 는 그 센서 특징만 쓴 것. radar 뷰는 CSI 링크가 죽은 창도 학습에 넣으므로 학습 창 수가 다르다(허브도 CSI 가 죽으면 이 모델만 쓸 수 있다).",
          "", "## 고른 것", "",
          f"- 사람 빼기 4분류 F1 최고: **{best['model']}** ({best['view']}) F1 {best['person']['f1_4']:.3f}, 낙상 재현 {best['person']['fall_recall']:.3f}",
          f"- 배포 스택 4분류 F1 최고: **{best_dep['model']}** ({best_dep['view']}) F1 {best_dep['deployed']['f1_4']:.3f}, 낙상 재현 {best_dep['deployed']['fall_recall']:.3f}",
          "", "## 후보 설명", ""]
    for r in rows:
        L.append(f"- `{r['model']}` ({r['input']}, 특징 {r['features']}개): {r['desc']}")
    L += ["", "## 배포하려면", "",
          "```bash", "cd ml",
          ".venv/bin/python -m gsense_ml.bench --save                 # models/zoo/<이름>.pkl 생성",
          "cp models/zoo/<이름>.pkl models/latest.pkl                  # 또는 train.py --model <이름> -o models/latest.pkl",
          "# 랩 스테이션 재시작 -> /test 화면 '모델' 칸의 이름으로 확인", "```", "",
          "어느 것을 배포본(latest.pkl)으로 삼았고 왜인지는 `MODELS.md` 에 적었다.", ""]
    path.write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ label-rule sweep
SWEEP_TRIM = (0.0, 0.5, 1.0, 1.5, 2.5)
SWEEP_SPAN = (3.0, 4.0, 5.0, None)


def label_sweep(a, sessions, fall_min_jerk) -> list[dict]:
    """라벨 규칙 스윕. 모델은 고정(--models 첫 후보), 절단 시간 × 낙상 구간을 바꿔 가며 사람 빼기 수치를 잰다."""
    name = a.models.split(",")[0]
    rows = []
    for trim in SWEEP_TRIM:
        for span in SWEEP_SPAN:
            d = load_data(a.db, None, sessions, trim, fall_min_jerk, span)
            r = evaluate(name, "all", d, a.augment, True, None, a.seed)
            r.update(trim_lead=trim, fall_span=span, classes=dict(Counter(d.y[d.mask("all")].astype(str).tolist())))
            rows.append(r)
            p, dp = r["person"], r["deployed"]
            print(f"[sweep] trim {trim:3.1f}  span {str(span):4s}  n {r['n']:4d} fall {r['classes'].get('fall', 0):3d} | "
                  f"7cls F1 {p['f1_7']:.3f}  4분류 F1 {p['f1_4']:.3f}  낙상 재현 {p['fall_recall']:.3f} 정밀 {p['fall_precision']:.3f} | "
                  f"배포 4분류 F1 {dp['f1_4']:.3f} 낙상 {dp['fall_recall']:.3f}", flush=True)
    out = write_sweep_md(rows, name, MODELS_DIR / "LABEL_SWEEP.md")
    out.with_name("label_sweep.json").write_text(json.dumps({"model": name, "rows": rows}, ensure_ascii=False, indent=1))
    return rows


def pick_rule(rows: list[dict], tol: float = 0.01) -> dict:
    """가장 높은 4분류 F1 과 tol 안에 드는 규칙 중 학습 창을 가장 많이 남기는 것.
    F1 0.01 차이는 사람 7명 데이터에서 잡음이고, 창이 많을수록 데이터가 늘 때 규칙이 오래 간다."""
    top = max(r["person"]["f1_4"] for r in rows)
    near = [r for r in rows if r["person"]["f1_4"] >= top - tol]
    return max(near, key=lambda r: (r["n"], r["person"]["f1_4"]))


def write_sweep_md(rows: list[dict], name: str, out: Path) -> Path:
    best = pick_rule(rows)
    top = max(rows, key=lambda r: r["person"]["f1_4"])
    head = ["절단 s", "낙상 구간 s", "학습 창", "낙상 창", "7cls F1", "4분류 F1", "낙상 재현", "낙상 정밀", "배포 4분류 F1", "배포 낙상 재현"]
    L = ["# 라벨 규칙 스윕", "",
         f"`python -m gsense_ml.bench --label-sweep --models {name}` 결과. 모델은 `{name}` 으로 고정하고 버튼 라벨을 창에 입히는 규칙만 바꿨다. "
         "수치는 전부 사람 한 명 빼기.", "",
         "- 절단 s = 버튼 누른 뒤 이만큼은 라벨을 안 붙인다(자세 잡는 시간). 빠른 캡처는 카운트다운 뒤에 버튼이 눌리므로 동작이 이미 진행 중이다.",
         "- 낙상 구간 s = 낙상 버튼 뒤 이만큼만 '낙상'. 그 뒤는 매트에 누워 있는 정지 구간이라 라벨을 비운다. '다음 버튼까지' 는 옛 규칙.",
         "- 고르는 법: 4분류 F1 최고와 0.01 안에 드는 규칙 중 학습 창을 가장 많이 남기는 것. 굵은 줄이 고른 규칙이다.", "",
         "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        p, dp = r["person"], r["deployed"]
        b = "**" if r is best else ""
        L.append(f"| {b}{r['trim_lead']}{b} | {b}{r['fall_span'] or '다음 버튼까지'}{b} | {r['n']} | {r['classes'].get('fall', 0)} | {p['f1_7']:.3f} | {p['f1_4']:.3f} | "
                 f"{p['fall_recall']:.3f} | {p['fall_precision']:.3f} | {dp['f1_4']:.3f} | {dp['fall_recall']:.3f} |")
    old = [r for r in rows if r["trim_lead"] == 2.5 and r["fall_span"] is None]
    L += ["", f"고른 것: 절단 {best['trim_lead']} s, 낙상 구간 {best['fall_span'] or '다음 버튼까지'} s "
          f"(4분류 F1 {best['person']['f1_4']:.3f}, 낙상 재현 {best['person']['fall_recall']:.3f}, 정밀 {best['person']['fall_precision']:.3f}, 창 {best['n']}개). "
          f"F1 최고는 절단 {top['trim_lead']} s · 구간 {top['fall_span'] or '다음 버튼까지'} s 의 {top['person']['f1_4']:.3f} 이지만 창이 {top['n']}개로 적다. "
          "train.py 의 TRIM_LEAD / FALL_SPAN 기본값이 고른 값이다."]
    if old:
        o = old[0]
        L.append(f"옛 규칙(절단 2.5 s, 다음 버튼까지)은 4분류 F1 {o['person']['f1_4']:.3f}, 낙상 재현 {o['person']['fall_recall']:.3f}, 정밀 {o['person']['fall_precision']:.3f} 이었다. "
                 "낙상 구간 상한 하나로 낙상 정밀도가 두 배가 된다. 누워 있는 정지 구간을 낙상이라 가르치던 것이 오경보의 원인이었다.")
    L.append("")
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"\n[sweep] picked: trim {best['trim_lead']} span {best['fall_span']} -> {out}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(HUB / "data" / "gsense.db"))
    ap.add_argument("--sessions")
    ap.add_argument("--models", default=",".join(zoo.available()), help="쉼표 구분 (기본: 설치된 전 후보)")
    ap.add_argument("--views", default="all", help="all,csi,radar 중 쉼표 구분 (--models 전부를 이 뷰들로 돌린다)")
    ap.add_argument("--ablate", default="rf,hgb", help="csi / radar 뷰로도 돌려 볼 후보 (특징 기여 비교). 빈 문자열이면 생략")
    ap.add_argument("--augment", type=int, default=1)
    ap.add_argument("--trim-lead", type=float, default=T.TRIM_LEAD)
    ap.add_argument("--fall-span", type=float, default=T.FALL_SPAN or 0.0, help="0 = 다음 버튼까지")
    ap.add_argument("--fall-min-jerk", type=float, default=T.FALL_MIN_JERK or 0.0, help="0 = 끔")
    ap.add_argument("--label-sweep", action="store_true",
                    help="모델 대신 라벨 규칙(절단 시간 × 낙상 구간)을 스윕한다. --models 의 첫 후보로, 세션CV 생략")
    ap.add_argument("--quick", action="store_true", help="세션CV 생략")
    ap.add_argument("--save", action="store_true", help="후보별 배포 번들을 models/zoo/ 에 저장")
    ap.add_argument("--out", default=str(MODELS_DIR / "BENCHMARK.md"))
    ap.add_argument("--append", action="store_true",
                    help="기존 benchmark.json 의 행을 유지하고 이번 후보만 갈아 끼운다 (후보 하나 추가할 때 전체를 다시 안 돌려도 된다)")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    fall_min_jerk = a.fall_min_jerk if a.fall_min_jerk > 0 else None
    fall_span = a.fall_span if a.fall_span > 0 else None
    sessions = [s for s in a.sessions.split(",") if s] if a.sessions else None
    if a.label_sweep:
        return label_sweep(a, sessions, fall_min_jerk)
    d = load_data(a.db, None, sessions, a.trim_lead, fall_min_jerk, fall_span)
    keep = d.mask("all")
    data = {"n": int(keep.sum()), "people": sorted(set(d.people[keep].tolist())), "n_features": len(d.names),
            "classes": dict(Counter(d.y[keep].astype(str).tolist()))}
    print(f"[bench] 학습 창 {data['n']}  사람 {len(data['people'])}  클래스 {data['classes']}")
    models = [m for m in a.models.split(",") if m]
    unknown = [m for m in models if m not in zoo.MODELS]
    if unknown:
        raise SystemExit(f"unknown model(s): {unknown}; choose from {list(zoo.MODELS)}")
    rows: list[dict] = []
    save_dir = MODELS_DIR / "zoo" if a.save else None
    views = [v for v in a.views.split(",") if v]
    plan = [(v, m) for v in views for m in models]
    plan += [(v, m) for v in ("csi", "radar") if v not in views for m in a.ablate.split(",") if m and m in models]
    for view, name in plan:
        if True:
            t0 = time.perf_counter()
            print(f"[bench] {name} ({view}) ...", flush=True)
            try:
                r = evaluate(name, view, d, a.augment, a.quick, save_dir, a.seed)
            except ImportError as e:
                print(f"[bench]   skipped: {e}")
                continue
            rows.append(r)
            p, dp = r["person"], r["deployed"]
            print(f"[bench]   사람CV 7cls {p['acc7']:.3f}/F1 {p['f1_7']:.3f}  4분류 {p['acc4']:.3f}/F1 {p['f1_4']:.3f}  "
                  f"낙상 재현 {p['fall_recall']:.3f} 정밀 {p['fall_precision']:.3f} | 배포 4분류 F1 {dp['f1_4']:.3f} 낙상 {dp['fall_recall']:.3f} "
                  f"| {r['pkl_mb']} MB  {time.perf_counter() - t0:.0f} s", flush=True)
    if not rows:
        raise SystemExit("nothing evaluated")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    prev_path = out.with_name("benchmark.json")
    if a.append and prev_path.exists():
        prev = json.loads(prev_path.read_text())
        done = {(r["model"], r["view"]) for r in rows}
        rows = [r for r in prev["rows"] if (r["model"], r["view"]) not in done] + rows
        order = list(zoo.MODELS)
        rows.sort(key=lambda r: (r["view"] != "all", r["view"], order.index(r["model"]) if r["model"] in order else 99))
    print()
    print_table(rows)
    args = {"trim_lead": a.trim_lead, "fall_span": fall_span, "fall_min_jerk": a.fall_min_jerk, "augment": a.augment,
            "views": a.views, "models": models, "ablate": a.ablate}
    write_md(out, rows, data, args)
    # No wall clock: benchmark.json is committed, and a timestamp made every rerun a diff
    # even when the numbers were identical.  What identifies a run is the data and the
    # settings it used, so hash those instead (train.py does the same for the model).
    build = hashlib.sha1(json.dumps({"data": data, "args": args}, sort_keys=True,
                                    ensure_ascii=False).encode()).hexdigest()[:8]
    out.with_name("benchmark.json").write_text(json.dumps({"build": build, "data": data, "args": args,
                                                           "rows": rows}, ensure_ascii=False, indent=1))
    print(f"\n[bench] -> {out}, {out.with_name('benchmark.json')}")
    return rows


if __name__ == "__main__":
    main()
