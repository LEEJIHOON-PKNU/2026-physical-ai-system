"""전체 빌드: DRC -> Gerber/드릴/BOM/CPL -> EAGLE(.sch/.brd) -> 미리보기.

    python3 build.py

DRC 가 실패하면 제조 파일을 만들지 않고 종료한다.
"""
import os
import sys
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "out")


def main():
    import design as D
    import drc
    import fab
    import eagle
    import preview
    import gerbercheck

    print("=" * 68)
    print(f"  {D.TITLE} {D.REV}   {D.BOARD_W:.0f} x {D.BOARD_H:.0f} mm, "
          f"2-layer, {D.BOARD_THICKNESS}mm")
    print("=" * 68)

    errs, warns, worst = drc.run()
    if errs:
        print("\nDRC 실패 - 제조 파일을 생성하지 않는다.")
        return 1

    info = fab.build(OUT)
    print(f"\n[FAB] {os.path.basename(info['zip'])}")
    print(f"      드릴 PTH {info['pth']}개 {info['pth_tools']}mm / "
          f"NPTH {info['npth']}개 {info['npth_tools']}mm")

    b, s = eagle.build(OUT)
    print(f"[EAGLE] {os.path.basename(b)}  {os.path.getsize(b):,}B")
    print(f"[EAGLE] {os.path.basename(s)}  {os.path.getsize(s):,}B")

    import eaglecheck
    if eaglecheck.run(b, s):
        print("\nEAGLE 파일 검증 실패.")
        return 1

    for side in ("top", "bottom"):
        preview.render(os.path.join(OUT, f"preview_{side}.png"), side)
        gerbercheck.render(OUT, D.TITLE,
                           os.path.join(OUT, f"gerber_{side}.png"), side)
    print("[PNG] preview_{top,bottom}.png, gerber_{top,bottom}.png")

    # 거버를 다시 파싱해서 보드 크기가 맞는지 최종 확인
    edge, _ = gerbercheck.parse_gerber(os.path.join(OUT, f"{D.TITLE}.GKO"))
    xs = [p[0] for st, _ in edge for p in st]
    ys = [p[1] for st, _ in edge for p in st]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    ok = abs(w - D.BOARD_W) < 0.01 and abs(h - D.BOARD_H) < 0.01
    print(f"[CHECK] 거버 외형 재측정 {w:.2f} x {h:.2f} mm  "
          f"-> {'일치' if ok else '불일치!'}")

    print(f"\n출력 폴더: {OUT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
