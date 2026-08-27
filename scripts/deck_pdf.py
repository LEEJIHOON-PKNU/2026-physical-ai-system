"""발표 화면(/deck)을 한 단계씩 넘기며 찍어 PDF 백업본을 만든다.

    python3 scripts/deck_pdf.py http://127.0.0.1:3100 web/public/present/GroundingSense-deck.pdf

파이썬 playwright 와 크롬이 있어야 한다. 영상이 있는 자리는 중간 장면에서 멈춰 찍는다.
"""
import pathlib
import sys
import tempfile

from PIL import Image, JpegImagePlugin  # noqa: F401  PDF 저장이 JPEG 인코더를 미리 찾는다
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3100"
OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "web/public/present/GroundingSense-deck.pdf")
# web/src/components/presentation/deckMap.ts 의 STEPS 와 같아야 한다.
STEPS = [1, 1, 4, 4, 4, 1, 1, 3, 2, 1, 1, 1, 2, 1]

# 영상은 중간쯤에서 멈춰 세운다. 카메라로 들어오는 화면은 건드리지 않는다.
SETTLE = """
() => Promise.all(Array.from(document.querySelectorAll('video')).map(v => new Promise(done => {
  if (v.srcObject || !v.currentSrc) return done(null);
  const seek = () => {
    const t = (v.duration && isFinite(v.duration)) ? v.duration * 0.45 : 0;
    const stop = () => { v.pause(); done(null); };
    if (Math.abs(v.currentTime - t) < 0.05) return stop();
    v.addEventListener('seeked', stop, { once: true });
    v.currentTime = t;
    setTimeout(stop, 2500);
  };
  if (v.readyState >= 2) return seek();
  v.addEventListener('loadeddata', seek, { once: true });
  v.load();
  setTimeout(() => done(null), 4000);
})))
"""


def main() -> int:
    shots = []
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="deck-shots-"))
    missing = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=[
            "--autoplay-policy=no-user-gesture-required",
            "--hide-scrollbars",
        ])
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
        page.on("response", lambda r: missing.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        page.goto(f"{BASE}/deck", wait_until="load")   # 발표 화면은 계속 위치를 물어보므로 networkidle 을 기다리지 않는다
        page.wait_for_timeout(1200)

        for slide, steps in enumerate(STEPS):
            for step in range(steps):
                page.keyboard.press("ArrowRight")      # 첫 번째 누름이 0장을 띄운다
                page.wait_for_timeout(1500)            # 뜨는 애니메이션이 끝날 때까지
                page.evaluate(SETTLE)
                page.wait_for_timeout(400)
                shot = tmp / f"{len(shots) + 1:02d}.png"
                page.screenshot(path=str(shot))
                shots.append(shot)
                print(f"{len(shots):02d}  {slide}장 {step + 1}단계")
        browser.close()

    if missing:
        print("\n못 받은 파일이 있습니다:")
        for m in sorted(set(missing)):
            print(" ", m)

    pages = [Image.open(s).convert("RGB").resize((1920, 1080), Image.LANCZOS) for s in shots]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(OUT, save_all=True, append_images=pages[1:], resolution=144.0, quality=82, optimize=True)
    print(f"\n{OUT} · {len(pages)}쪽 · {OUT.stat().st_size / 1e6:.1f} MB")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
