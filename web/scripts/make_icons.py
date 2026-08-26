"""앱 아이콘 생성기. public/icons/*.png 는 이 파일에서만 만든다.

    python3 scripts/make_icons.py

사람 하나와 그 사람을 감싸는 신호 두 겹. 카메라가 아니라 전파로 본다는 뜻을
아이콘 하나로 남겼다. 48 px 로 줄여도 형태가 뭉개지지 않게 획을 굵게 잡았다.
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
BRAND_TOP = (17, 168, 118)
BRAND_BOTTOM = (10, 112, 78)
WHITE = (255, 255, 255, 255)


def background(size: int, radius_ratio: float) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (1, size))
    for y in range(size):
        f = y / max(1, size - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * f) for a, b in zip(BRAND_TOP, BRAND_BOTTOM)) + (255,))
    grad = grad.resize((size, size))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * radius_ratio), fill=255)
    img.paste(grad, (0, 0), mask)
    return img


def glyph(draw: ImageDraw.ImageDraw, size: int, scale: float, colour=WHITE) -> None:
    """사람 + 신호 두 겹. size 기준 비율로만 그려서 어느 크기에서나 같은 모양이 된다."""
    c = size / 2
    u = size * scale / 100.0            # 1 단위 = 아이콘 폭의 1 %

    head_r = 9 * u
    head_cy = c - 20 * u
    draw.ellipse([c - head_r, head_cy - head_r, c + head_r, head_cy + head_r], fill=colour)

    body_w, body_h = 26 * u, 26 * u
    top = head_cy + head_r + 3 * u
    draw.rounded_rectangle([c - body_w / 2, top, c + body_w / 2, top + body_h], radius=10 * u, fill=colour)

    stroke = max(2, int(5 * u))
    for i, r in enumerate((36 * u, 47 * u)):
        box = [c - r, c - r, c + r, c + r]
        for start, end in ((150, 210), (-30, 30)):
            draw.arc(box, start=start, end=end, fill=colour, width=stroke)
        del i


def write(name: str, size: int, radius_ratio: float, scale: float) -> None:
    img = background(size, radius_ratio)
    glyph(ImageDraw.Draw(img), size, scale)
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / name)
    print("wrote", OUT / name)


def write_badge(size: int = 96) -> None:
    """안드로이드 상태바 배지. 흰 글리프에 투명 배경만 쓴다."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    glyph(ImageDraw.Draw(img), size, 1.0)
    img.save(OUT / "badge.png")
    print("wrote", OUT / "badge.png")


if __name__ == "__main__":
    write("icon-192.png", 192, 0.22, 1.0)
    write("icon-512.png", 512, 0.22, 1.0)
    write("icon-maskable-512.png", 512, 0.5, 0.78)   # 마스크가 잘라도 남게 안쪽으로
    write("apple-touch-icon.png", 180, 0.0, 1.0)     # iOS 는 스스로 모서리를 깎는다
    write_badge()
