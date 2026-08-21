"""Assemble the assembly-guide HTML, embedding the rendered figures.

Numbers in the guide are read from enclosure_spec.py rather than typed, so the
document cannot quietly disagree with the parts it describes.
"""
from __future__ import annotations

import base64
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIGURES = HERE / "figures"
EXPORTS = HERE / "exports"
OUT = HERE / "assembly_guide.html"
SPEC_PATH = (Path.home() / "Library" / "Application Support" / "Autodesk"
             / "Autodesk Fusion 360" / "API" / "Scripts" / "CsiNodeEnclosure"
             / "enclosure_spec.py")


def load_spec():
    loader = importlib.util.spec_from_file_location("enclosure_spec", str(SPEC_PATH))
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    return module


def data_uri(name: str) -> str:
    raw = (FIGURES / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def stl_volume_cm3(name: str) -> float:
    import struct
    data = (EXPORTS / name).read_bytes()
    count = struct.unpack("<I", data[80:84])[0]
    total, off = 0.0, 84
    for _ in range(count):
        v = struct.unpack("<12fH", data[off:off + 50])
        a, b, c = (v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])
        total += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        off += 50
    return abs(total) / 1000.0


def fig(name: str, caption: str, alt: str) -> str:
    return (f'<figure class="plate">\n'
            f'  <img src="{data_uri(name)}" alt="{alt}">\n'
            f'  <figcaption>{caption}</figcaption>\n</figure>')


def step(n: int, title: str, body: str) -> str:
    return (f'<li class="step">\n  <div class="step-n">{n:02d}</div>\n'
            f'  <div class="step-body"><h3>{title}</h3>{body}</div>\n</li>')


def main():
    S = load_spec()
    section_svg = (FIGURES / "snap_section.svg").read_text()

    vol_tray = stl_volume_cm3("CSI-NODE-PWR_Enclosure_Tray.stl")
    vol_cover = stl_volume_cm3("CSI-NODE-PWR_Enclosure_Cover.stl")
    vol_coupon = stl_volume_cm3("CSI-NODE-PWR_Clearance_Coupon.stl")

    lever = S.BOARD_TOP_Z + S.SWITCH_LEVER_HEIGHT_MM - S.LOW_CEIL_Z
    arm_len = S.SNAP_ARM_TOP_Z - S.FLOOR_TOP_Z

    steps = "\n".join([
        step(1, "쿠폰을 먼저 뽑는다", f"""
<p>트레이와 커버를 뽑기 전에 <b>클리어런스 쿠폰</b>을 먼저 출력한다. 20분이면 끝나고,
이 설계에서 유일하게 보드 도면으로 확인할 수 없었던 세 치수 — XIAO 기판 높이,
USB-C 셸 높이, 토글 레버 높이 — 를 실물로 확인해 준다.</p>
<p class="note">쿠폰의 도어웨이에 USB-C 케이블이 걸림 없이 들어가고, 레버가 슬롯 위로
{lever:.1f} mm 올라오면 통과다. 안 맞으면 <code>enclosure_spec.py</code>의
<code>HEADER_STANDOFF_MM</code>·<code>USB_C_SHELL_HEIGHT_MM</code>·<code>SWITCH_LEVER_HEIGHT_MM</code>을
실측값으로 고치고 다시 생성한다.</p>"""),
        step(2, "트레이와 커버를 출력한다", """
<p>둘 다 서포트가 필요 없다. 커버는 열린 림이 바닥에 닿는 방향이 이미 모델의 기본
자세라 그대로 얹으면 되고, 지붕은 벽 사이를 브리징하며 마지막에 덮인다.</p>"""),
        step(3, "RP-SMA 벌크헤드를 커버에 단다", f"""
<p>커버 오른쪽 끝벽의 ø{S.RPSMA_HOLE_DIA_MM} mm 구멍에 피그테일 커넥터를
<b>안쪽에서 바깥으로</b> 밀어 넣는다. 육각 플랜지가 안쪽 벽면에 그대로 앉는다 —
스폿페이싱은 필요 없다. 바깥에서 별와셔·너트로 조인다.</p>
<p class="note">벽 두께 {S.WALL_MM:.0f} mm는 1/4-36 UNS 나사 길이보다 훨씬 얇아
너트 체결에 여유가 있다.</p>"""),
        step(4, "IPEX를 XIAO에 끼운다", """
<p>피그테일 반대쪽 U.FL 커넥터를 XIAO의 소켓에 <b>수직으로</b> 눌러 딸깍 끼운다.
보드를 트레이에 넣기 전에 하는 편이 훨씬 쉽다. 비스듬히 누르면 소켓이 뜯긴다.</p>"""),
        step(5, "보드를 트레이에 내려놓는다", """
<p>USB-C가 왼쪽 끝을 향하게 해서 리테이닝 프레임 안쪽으로 수직으로 내린다. 보드는
바닥이 아니라 양옆 레일 위에 앉는다 — 스루홀 핀 다리가 바닥에 닿지 않게 하려는 것이다.
보드에는 나사 구멍이 없고, 아래 레일·옆 프레임·위 뚜껑 세 방향으로 물린다.</p>"""),
        step(6, "동축을 정리한다", """
<p>남는 동축은 보드 가장자리를 따라 오른쪽으로 돌린다. 배터리 홀더 밑으로 꺾어 넣지
않는다. PCB 오른쪽 끝의 ø3.2 mm 케이블타이 구멍 두 쌍 중 한 쌍으로 묶어 스트레인
릴리프를 잡는다.</p>"""),
        step(7, "18650을 넣는다", """
<p>홀더에 위에서 눌러 끼운다. <b>극성은 홀더 옆 실크의 + / − 를 따른다.</b>
보호회로 내장 볼록형 셀 기준이며, 이 홀더 계열은 보호회로 셀의 여유 길이를 수용한다.</p>"""),
        step(8, "뚜껑을 덮는다", f"""
<p>네 가지가 동시에 맞아야 한다 — 토글 레버가 슬롯으로, LED가 창으로, USB-C가
왼쪽 도어웨이로, 커버의 혀가 트레이 림의 홈으로. 맞물린 뒤 <b>양 옆을 손으로 눌러</b>
스냅 4개를 채운다.</p>
<p class="note">체결 확인은 눈으로 한다. 옆면 창 4개에 황동색이 아니라 후크의 평면이
꽉 차 보이면 물린 것이다.</p>"""),
        step(9, "안테나를 조인다", """
<p>5 dBi 로드 안테나(수)를 벌크헤드(암)에 손으로 돌려 조인다. 공구를 쓰지 않는다.
안테나는 보드면에서 수직으로 서게 되며, 실내 CSI 측정에서는 이 편파가 유리하다.</p>"""),
    ])

    html = f"""<title>CSI-NODE-PWR 인클로저</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+Condensed:wght@600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap">
<style>
:root {{
  --ground: #F2F4F3;
  --plate: #EAEEEC;
  --surface: #FFFFFF;
  --ink: #101614;
  --muted: #5C6B64;
  --accent: #186A4B;
  --brass: #8A6714;
  --rule: #D3DAD6;
  --shadow: 0 1px 2px rgba(16,22,20,.06), 0 8px 24px rgba(16,22,20,.05);
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --ground: #0E1412;
    --plate: #E3E8E5;
    --surface: #161E1B;
    --ink: #E4EAE6;
    --muted: #93A29B;
    --accent: #52C892;
    --brass: #D6AC4C;
    --rule: #26312C;
    --shadow: 0 1px 2px rgba(0,0,0,.4), 0 10px 28px rgba(0,0,0,.35);
  }}
}}
:root[data-theme="dark"] {{
  --ground: #0E1412;
  --plate: #E3E8E5;
  --surface: #161E1B;
  --ink: #E4EAE6;
  --muted: #93A29B;
  --accent: #52C892;
  --brass: #D6AC4C;
  --rule: #26312C;
  --shadow: 0 1px 2px rgba(0,0,0,.4), 0 10px 28px rgba(0,0,0,.35);
}}

* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: var(--ground);
  color: var(--ink);
  font-family: "IBM Plex Sans", -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", sans-serif;
  font-size: 16px;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}}
.wrap {{ max-width: 940px; margin: 0 auto; padding: 0 24px 96px; }}

h1, h2, h3 {{
  font-family: "IBM Plex Sans Condensed", "IBM Plex Sans", sans-serif;
  font-weight: 600;
  text-wrap: balance;
  margin: 0;
}}
h1 {{ font-size: clamp(2.1rem, 5vw, 3.1rem); line-height: 1.08; letter-spacing: -.01em; }}
h2 {{ font-size: 1.5rem; letter-spacing: .01em; }}
h3 {{ font-size: 1.12rem; }}
p {{ margin: 0 0 .85em; max-width: 68ch; }}
p:last-child {{ margin-bottom: 0; }}
code {{
  font-family: "IBM Plex Mono", ui-monospace, monospace;
  font-size: .88em;
  background: color-mix(in srgb, var(--accent) 10%, transparent);
  padding: .1em .35em;
  border-radius: 3px;
}}
b {{ font-weight: 600; }}

header.masthead {{
  padding: 72px 0 34px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}}
.eyebrow {{
  font-family: "IBM Plex Mono", monospace;
  font-size: .74rem;
  letter-spacing: .16em;
  text-transform: uppercase;
  color: var(--accent);
}}
.lede {{ font-size: 1.1rem; color: var(--muted); max-width: 60ch; }}

.specs {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 1px;
  background: var(--rule);
  border: 1px solid var(--rule);
  border-radius: 8px;
  overflow: hidden;
  margin-top: 8px;
}}
.spec {{ background: var(--surface); padding: 14px 16px; }}
.spec dt {{
  font-family: "IBM Plex Mono", monospace;
  font-size: .68rem;
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
  margin-bottom: 4px;
}}
.spec dd {{
  margin: 0;
  font-family: "IBM Plex Mono", monospace;
  font-size: 1.02rem;
  font-variant-numeric: tabular-nums;
  font-weight: 500;
}}

section {{ margin-top: 60px; }}
.sec-head {{
  display: flex;
  align-items: baseline;
  gap: 14px;
  border-top: 2px solid var(--ink);
  padding-top: 12px;
  margin-bottom: 22px;
}}
.sec-head .idx {{
  font-family: "IBM Plex Mono", monospace;
  font-size: .8rem;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}}

.plate {{
  margin: 22px 0 8px;
  background: var(--plate);
  border: 1px solid var(--rule);
  border-radius: 10px;
  padding: 10px 10px 0;
  box-shadow: var(--shadow);
}}
.plate img, .plate svg {{ display: block; width: 100%; height: auto; border-radius: 5px; }}
.plate figcaption {{
  font-size: .85rem;
  color: #4A5852;
  padding: 10px 6px 12px;
  border-top: 1px solid rgba(16,22,20,.1);
  margin-top: 8px;
}}
.plate .tray {{ fill: #7A808A; }}
.plate .cover {{ fill: #B6BCC4; }}
.plate .board {{ fill: #1C5C42; }}
.plate .leader {{ stroke: #4A5852; stroke-width: 1.2; }}
.plate .dot {{ fill: #4A5852; }}
.plate .lbl {{ font-family: "IBM Plex Sans", sans-serif; font-size: 15px; fill: #1B211E; }}

.gate {{
  border-left: 3px solid var(--brass);
  background: color-mix(in srgb, var(--brass) 8%, transparent);
  padding: 16px 20px;
  border-radius: 0 8px 8px 0;
  margin: 24px 0;
}}
.gate h3 {{ color: var(--brass); margin-bottom: 6px; }}

.tablewrap {{ overflow-x: auto; margin: 20px 0; }}
table {{ border-collapse: collapse; width: 100%; min-width: 520px; font-size: .92rem; }}
th, td {{ text-align: left; padding: 10px 14px; border-bottom: 1px solid var(--rule); }}
th {{
  font-family: "IBM Plex Mono", monospace;
  font-size: .68rem;
  letter-spacing: .1em;
  text-transform: uppercase;
  color: var(--muted);
  border-bottom: 1px solid var(--ink);
}}
td.num {{ font-family: "IBM Plex Mono", monospace; font-variant-numeric: tabular-nums; }}
td.file {{ font-family: "IBM Plex Mono", monospace; font-size: .82rem; word-break: break-all; }}

ol.steps {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }}
.step {{ display: grid; grid-template-columns: 62px 1fr; gap: 18px; padding: 20px 0; border-bottom: 1px solid var(--rule); }}
.step:last-child {{ border-bottom: 0; }}
.step-n {{
  font-family: "IBM Plex Mono", monospace;
  font-size: 1.3rem;
  font-weight: 500;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
  line-height: 1.3;
}}
.step-body h3 {{ margin-bottom: 8px; }}
.note {{ color: var(--muted); font-size: .93rem; }}

ul.plain {{ margin: 0 0 1em; padding-left: 1.15em; }}
ul.plain li {{ margin-bottom: .4em; max-width: 66ch; }}

footer {{ margin-top: 72px; padding-top: 20px; border-top: 1px solid var(--rule); color: var(--muted); font-size: .87rem; }}

@media (max-width: 620px) {{
  .step {{ grid-template-columns: 44px 1fr; gap: 12px; }}
  header.masthead {{ padding-top: 48px; }}
}}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; transition: none !important; }} }}
</style>

<div class="wrap">
<header class="masthead">
  <div class="eyebrow">PKNU Physical AI · Grounding</div>
  <h1>CSI-NODE-PWR 인클로저</h1>
  <p class="lede">CSI-NODE-PWR v2.2 스틱 보드를 담는 3D 프린팅 케이스.
  부품 3개를 따로 출력해 나사 없이 조립한다.</p>
  <dl class="specs">
    <div class="spec"><dt>외형</dt><dd>{S.OUTER_LENGTH_MM:.0f} × {S.OUTER_WIDTH_MM:.0f} × {S.OUTER_HEIGHT_MM:.1f}</dd></div>
    <div class="spec"><dt>출력 부품</dt><dd>3</dd></div>
    <div class="spec"><dt>나사 · 인서트</dt><dd>0</dd></div>
    <div class="spec"><dt>체결</dt><dd>스냅 {len(S.SNAP_POSITIONS_X) * 2}개</dd></div>
  </dl>
</header>

<section>
  <div class="sec-head"><span class="idx">01</span><h2>출력</h2></div>
  <p>세 부품은 서로 물려 있지 않으므로 <b>각각 따로 출력</b>한다. 세 개 다 서포트가
  필요 없고, 220 × 220 베드면 한 판에 올라간다.</p>
  {fig("print_layout.png",
       "출력 자세. 트레이는 바닥면이, 커버와 쿠폰은 열린 림이 베드에 닿는다. 세 부품 모두 오버행이 45° 이내라 서포트가 없다.",
       "print bed layout of tray, cover and coupon")}
  <div class="tablewrap">
  <table>
    <thead><tr><th>부품</th><th>STL</th><th>부피</th><th>베드 접촉면</th></tr></thead>
    <tbody>
      <tr><td>트레이</td><td class="file">CSI-NODE-PWR_Enclosure_Tray.stl</td><td class="num">{vol_tray:.1f} cm³</td><td>바깥 바닥면</td></tr>
      <tr><td>커버</td><td class="file">CSI-NODE-PWR_Enclosure_Cover.stl</td><td class="num">{vol_cover:.1f} cm³</td><td>열린 림</td></tr>
      <tr><td>클리어런스 쿠폰</td><td class="file">CSI-NODE-PWR_Clearance_Coupon.stl</td><td class="num">{vol_coupon:.1f} cm³</td><td>열린 림</td></tr>
    </tbody>
  </table>
  </div>
  <h3>슬라이서 설정</h3>
  <ul class="plain">
    <li><b>재질은 PETG를 권한다.</b> 스냅 암이 베드에서 수직으로 서기 때문에, 암을 휘면
    적층면이 인장을 받는다. PLA도 되지만 층 분리로 부러질 여지가 PETG보다 크다.</li>
    <li>레이어 0.2 mm, 벽 3줄. 암 두께가 {S.SNAP_ARM_THICK_MM:.1f} mm라 벽 3줄이면 사실상 속이 찬다.</li>
    <li>채움 20 %, 서포트 없음, 브림은 필요 없음.</li>
  </ul>
</section>

<section>
  <div class="sec-head"><span class="idx">02</span><h2>스냅이 물리는 방식</h2></div>
  <p>트레이 바닥에서 올라온 캔틸레버 암 4개가 커버 옆벽의 창에 걸린다. 후크의 위아래가
  모두 경사져 있어 손으로 눌러 닫고 당겨 열 수 있고, 창은 물림을 눈으로 확인하고
  손톱으로 밀어 푸는 통로가 된다.</p>
  <figure class="plate">
    {section_svg}
    <figcaption>스냅 위치에서 자른 단면. 치수는 모두 <code>enclosure_spec.py</code>에서 직접 그렸다.</figcaption>
  </figure>
  <p>암은 림이 아니라 <b>바닥에서</b> 시작한다. 림에서 내렸다면 자유 길이가
  {S.PARTING_Z - S.FLOOR_TOP_Z:.1f} mm뿐이라 휘지 못하고 부러졌을 것이다. 바닥에서 세우면
  {arm_len:.1f} mm가 나온다. 뿌리의 계단 테이퍼는 굽힘 응력이 한 층에 몰리는 것을 막는다.</p>
</section>

<section>
  <div class="sec-head"><span class="idx">03</span><h2>조립</h2></div>
  {fig("exploded.png",
       "분해도. 아래부터 트레이 · 보드 · 셀 · 커버, 그리고 커버 오른쪽 끝에 붙는 안테나.",
       "exploded view of the enclosure, board, cell and antenna")}
  <div class="gate">
    <h3>먼저 확인할 것</h3>
    <p>이 설계에서 세 치수는 PCB 소스에 없어 부품 도면에서 가져왔다 — XIAO 기판 높이,
    USB-C 셸 높이, 토글 레버 높이. 쿠폰을 먼저 뽑아 이 세 가지를 실물로 맞춰본 뒤
    본체를 출력한다.</p>
  </div>
  <ol class="steps">
    {steps}
  </ol>
</section>

<section>
  <div class="sec-head"><span class="idx">04</span><h2>분해와 배터리 교체</h2></div>
  <p>옆면 창에 보이는 후크를 손톱이나 작은 드라이버로 안쪽으로 밀면서 그쪽 모서리를 든다.
  대각선으로 두 개만 풀어도 뚜껑이 뜬다. 배터리 교체는 이 과정이 전부다.</p>
  {fig("cover.png",
       "커버 안쪽. 옆벽 창 4개, 저지붕의 토글 슬롯과 LED 창, 왼쪽 USB-C 도어웨이, 오른쪽 끝 RP-SMA 구멍.",
       "inside of the cover showing snap windows and openings")}
  <div class="gate">
    <h3>충전 중에는 스위치를 ON에 둔다</h3>
    <p>OFF에서는 충전 전류가 Q1의 바디다이오드를 거쳐 충전기가 셀 전압을 실제보다 높게
    읽는다. 완전 충전이 보장되지 않는다. ON이면 MOSFET 채널로 양방향 정상 충전된다.</p>
  </div>
</section>

<section>
  <div class="sec-head"><span class="idx">05</span><h2>설치</h2></div>
  {fig("tray.png",
       "트레이. 양옆 레일과 리테이닝 프레임이 보드를 잡고, 바닥 양 끝의 키홀로 벽에 건다.",
       "tray interior showing rails, retaining frame and keyholes")}
  <ul class="plain">
    <li><b>벽 · 천장</b> — 바닥 양 끝의 키홀 2개. 간격 {S.KEYHOLE_POSITIONS[1][0] - S.KEYHOLE_POSITIONS[0][0]:.0f} mm,
    나사 머리 통과 ø{S.KEYHOLE_HEAD_DIA_MM:.0f} mm, 슬롯 폭 {S.KEYHOLE_SLOT_WIDTH_MM:.1f} mm. 키홀은 보드가 없는
    양 끝 챔버에 있어 나사 머리가 기판에 닿지 않는다.</li>
    <li><b>책상</b> — 바깥 바닥의 ø{S.FOOT_PAD_DIA_MM:.0f} mm × {S.FOOT_PAD_DEPTH_MM:.1f} mm 자리 4곳에 고무발을 붙인다.</li>
    <li>안테나가 보드면에서 수직으로 서므로, 눕혀 쓸 때 편파가 맞는다.</li>
  </ul>
</section>

<footer>
  형상은 <code>CsiNodeEnclosure</code> Fusion 스크립트가 <code>enclosure_spec.py</code>에서
  생성하고, <code>verify_stl.py</code>가 내보낸 STL을 광선 투사로 재검사한다.
  이 문서의 그림도 같은 STL에서 렌더링했다.
</footer>
</div>
"""
    OUT.write_text(html)
    print(f"{OUT}  {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
