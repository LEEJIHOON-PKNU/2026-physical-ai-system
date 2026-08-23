#!/usr/bin/env python3
"""docs/HARDWARE_GUIDE.md 의 내용을 팀원용 HTML 페이지(아티팩트)로 만든다. 그림은 data URI 로 내장."""
import base64, os
ROOT = "/Users/ijihun/grounding/docs/figures"
def img(name):
    b = base64.b64encode(open(os.path.join(ROOT, name), "rb").read()).decode()
    return f"data:image/png;base64,{b}"

F_TODAY = img("build_today.png"); F_ADAPTER = img("perfboard_radar_adapter.png")
F_MIN = img("v22_minimal_build.png"); F_V4 = img("pcb_v4_assembly.png")

CSS = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;700&family=IBM+Plex+Mono:wght@500;600&display=swap">
<style>
:root{
  --bg:#F3F6F4; --paper:#FFFFFF; --ink:#17221C; --ink-2:#4A5A52; --ink-3:#7B8A83;
  --line:#D6DED9; --green:#1F6B3A; --green-soft:#DDEBE2; --copper:#B8860B; --copper-soft:#F6EBCF;
  --danger:#B3261E; --danger-soft:#FBE5E3; --ok:#1F6B3A;
  --w1:#D32F2F; --w2:#212121; --w3:#2E7D32; --w4:#C99200; --w5:#6A1B9A;
  --radius:10px; --shadow:0 1px 2px rgba(23,34,28,.06),0 8px 24px rgba(23,34,28,.06);
}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){
  --bg:#121A15; --paper:#1A241E; --ink:#EEF3EF; --ink-2:#B9C6BE; --ink-3:#8A9790;
  --line:#2D3A32; --green:#7CC89A; --green-soft:#1F3327; --copper:#E0B64A; --copper-soft:#3A3118;
  --danger:#FF7B72; --danger-soft:#3A1F1D; --ok:#7CC89A; --w2:#E8E8E8; --w4:#F2C14E;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35); }}
:root[data-theme="dark"]{
  --bg:#121A15; --paper:#1A241E; --ink:#EEF3EF; --ink-2:#B9C6BE; --ink-3:#8A9790;
  --line:#2D3A32; --green:#7CC89A; --green-soft:#1F3327; --copper:#E0B64A; --copper-soft:#3A3118;
  --danger:#FF7B72; --danger-soft:#3A1F1D; --ok:#7CC89A; --w2:#E8E8E8; --w4:#F2C14E;
  --shadow:0 1px 2px rgba(0,0,0,.4),0 8px 24px rgba(0,0,0,.35); }
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans KR","Apple SD Gothic Neo","Noto Sans KR",sans-serif;font-size:16px;line-height:1.65;-webkit-font-smoothing:antialiased}
.wrap{max-width:880px;margin:0 auto;padding:32px 20px 80px}
header.hero{padding:20px 0 8px;border-bottom:2px solid var(--green);margin-bottom:28px}
.eyebrow{font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--green);font-weight:600}
h1{font-size:clamp(26px,4vw,36px);line-height:1.2;margin:6px 0 10px;font-weight:700;text-wrap:balance;letter-spacing:-.01em}
.lede{color:var(--ink-2);max-width:62ch;margin:0}
h2{font-size:22px;margin:44px 0 12px;padding-top:10px;font-weight:700;letter-spacing:-.01em;text-wrap:balance}
h2 .tag{display:inline-block;font-family:"IBM Plex Mono",monospace;font-size:12px;letter-spacing:.1em;background:var(--green);color:#fff;padding:3px 8px;border-radius:4px;vertical-align:middle;margin-right:8px}
h3{font-size:17px;margin:26px 0 8px;font-weight:700}
p{max-width:68ch;margin:8px 0}
.card{background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;font-size:15px;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.tblwrap{overflow-x:auto;margin:10px 0 6px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-3);font-weight:600;background:var(--bg)}
tr:last-child td{border-bottom:none}
td strong{color:var(--green)}
.pin{font-family:"IBM Plex Mono",monospace;font-weight:600;font-size:14px;background:var(--green-soft);color:var(--green);padding:1px 6px;border-radius:4px;white-space:nowrap}
.chip{display:inline-flex;align-items:center;gap:6px;font-weight:600;white-space:nowrap}
.chip i{display:inline-block;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 0 0 1px var(--line)}
.num{display:inline-flex;width:26px;height:26px;border-radius:50%;color:#fff;font-family:"IBM Plex Mono",monospace;font-weight:600;align-items:center;justify-content:center;font-size:13px}
.steps{counter-reset:s;list-style:none;padding:0;margin:10px 0}
.steps>li{position:relative;padding:12px 14px 12px 54px;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);margin:8px 0;box-shadow:var(--shadow)}
.steps>li::before{counter-increment:s;content:counter(s);position:absolute;left:14px;top:12px;width:28px;height:28px;border-radius:50%;background:var(--green);color:#fff;font-family:"IBM Plex Mono",monospace;font-weight:600;display:flex;align-items:center;justify-content:center;font-size:14px}
.check{border-left:4px solid var(--ok);background:var(--green-soft);padding:10px 14px;border-radius:0 8px 8px 0;margin:10px 0;max-width:none}
.check b{color:var(--green)}
.danger{border-left:4px solid var(--danger);background:var(--danger-soft);padding:10px 14px;border-radius:0 8px 8px 0;margin:10px 0;max-width:none}
.danger b{color:var(--danger)}
.why{border-left:4px solid var(--copper);background:var(--copper-soft);padding:10px 14px;border-radius:0 8px 8px 0;margin:10px 0;max-width:none;color:var(--ink-2)}
figure{margin:16px 0;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:8px;box-shadow:var(--shadow)}
figure img{max-width:100%;display:block;border-radius:6px}
figcaption{font-size:13.5px;color:var(--ink-2);padding:8px 6px 2px}
.plan{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:14px 0}
.plan .card h4{margin:0 0 6px;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--green);font-family:"IBM Plex Mono",monospace}
.plan .card .big{font-size:18px;font-weight:700;line-height:1.3;margin:0 0 6px}
.plan .card p{font-size:14px;color:var(--ink-2);margin:0}
.toc{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 0}
.toc a{font-size:14px;text-decoration:none;color:var(--green);border:1px solid var(--line);background:var(--paper);padding:6px 10px;border-radius:999px}
.toc a:focus-visible,a:focus-visible{outline:2px solid var(--copper);outline-offset:2px}
.glossary dt{font-weight:700;margin-top:8px}.glossary dd{margin:0 0 4px;color:var(--ink-2)}
.files code{font-family:"IBM Plex Mono",monospace;font-size:13.5px;background:var(--green-soft);padding:1px 6px;border-radius:4px}
footer{margin-top:48px;color:var(--ink-3);font-size:13px;border-top:1px solid var(--line);padding-top:14px}
@media (prefers-reduced-motion:no-preference){.steps>li{transition:transform .15s}.steps>li:hover{transform:translateX(2px)}}
</style>
"""

def chip(n, col, txt):
    return f'<span class="chip"><i style="background:{col}"></i>{txt}</span>'
def num(n, col):
    return f'<span class="num" style="background:{col}">{n}</span>'

W = [(1,"var(--w1)","빨강","VCC","5V","전원 +"),(2,"var(--w2)","검정","GND","GND","전원 −"),
     (3,"var(--w3)","초록","TX","D7","레이더 → XIAO 데이터"),(4,"var(--w4)","노랑","RX","D6","XIAO → 레이더 명령"),
     (5,"var(--w5)","보라(흰)","OUT","D5","\"사람 있음\" 신호")]
wire_rows = "".join(f'<tr><td>{num(n,c)}</td><td>{chip(n,c,col)}</td><td><span class="pin">{r}</span></td><td><span class="pin">{x}</span></td><td>{d}</td></tr>' for n,c,col,r,x,d in W)

HTML = f"""<title>노드 하드웨어 만들기</title>
{CSS}
<div class="wrap">
<header class="hero">
  <div class="eyebrow">GroundingSense · 하드웨어 가이드 · 2026-08-22</div>
  <h1>노드 하드웨어 만들기 — 딱 이렇게 하면 된다</h1>
  <p class="lede">이 페이지 하나만 따라 하면 됩니다. 전자공학을 몰라도 되고, 모르는 말은 맨 아래 <a href="#gl">용어 5개</a>에 있습니다. 결정은 이미 내려져 있으니 고를 것도 없습니다.</p>
  <nav class="toc"><a href="#plan">결론</a><a href="#p1">PART 1 · 오늘 만드는 노드</a><a href="#p2">PART 2 · 완성형 주문</a><a href="#p3">PART 3 · 배터리</a><a href="#p4">PART 4 · 새 기판 도착 후</a><a href="#gl">용어·실수</a></nav>
</header>

<h2 id="plan">결론 — 무엇을, 언제</h2>
<div class="plan">
  <div class="card"><h4>오늘 · 내일 (8/22~23)</h4><p class="big">USB 전원 노드 3대</p><p>지금 있는 초록 기판(v2.2)에 XIAO·레이더를 붙인다. 노드당 40분. 8/26 시연·영상·데이터 수집 전부 가능.</p></div>
  <div class="card"><h4>오늘 · 10분</h4><p class="big">완성형 기판 v4.0 주문</p><p>JLCPCB가 부품 30개를 붙여서 보낸다(장바구니에 넣어 둠, $44.10+배송). 8/29~9/1 도착. 우리는 XIAO·레이더·홀더만 붙인다.</p></div>
  <div class="card"><h4>시간 남으면</h4><p class="big">USB 노드에 배터리</p><p>노드당 25분. 선 없이 세워 두는 시연용. 한 곳만 조심하면 된다.</p></div>
  <div class="card"><h4>9월 초</h4><p class="big">새 기판에 2개 꽂기</p><p>노드당 10분. 최종 하드웨어.</p></div>
</div>
<div class="why"><b>왜 이렇게 하나.</b> JLCPCB에 시켜도 화·수요일엔 도착하지 못한다(제작 3~4일 + 배송 2~3일). 그래서 시연은 있는 것으로 만들고 완성형은 따로 주문한다. USB 전원으로 먼저 만드는 이유: 배터리 배선이 <b>유일하게 실수하면 부품이 죽는 작업</b>이라 그것만 뒤로 뺀다. USB 노드는 실수해도 고칠 수 있다.</div>

<h2 id="p1"><span class="tag">PART 1</span>오늘 만드는 노드 — USB 전원, 노드당 40분</h2>
<h3>1-0. 준비물 (노드 1개, 전부 지금 있음)</h3>
<div class="tblwrap"><table><tr><th>것</th><th>개수</th><th>어디 있나</th></tr>
<tr><td>초록 기판 <strong>CSI-NODE-PWR v2.2</strong></td><td>1</td><td>JLCPCB에서 온 5장 중</td></tr>
<tr><td><strong>XIAO ESP32-C6</strong> (핀 14개가 아래로 나와 있는 것)</td><td>1</td><td>디바이스마트</td></tr>
<tr><td><strong>레이더 LD2410C-P</strong> (핀 5개 달린 작은 초록 모듈)</td><td>1</td><td>쿠팡</td></tr>
<tr><td><strong>만능기판</strong> 조각 — 가로 11구멍 × 세로 8구멍</td><td>1</td><td>키트. 칼로 줄 긋고 꺾어서 자른다</td></tr>
<tr><td>가는 전선 (하네스 케이블)</td><td>5가닥 × 9 cm</td><td>디바이스마트 6가닥 케이블을 잘라 쓴다</td></tr>
<tr><td>안테나 (막대 안테나 + 얇은 케이블)</td><td>1세트</td><td>협신전자</td></tr>
<tr><td>USB-C 케이블 + 휴대폰 충전기(또는 보조배터리)</td><td>1</td><td>아무거나</td></tr>
<tr><td>인두 · 납 · 니퍼 · 핀셋 · 멀티미터</td><td></td><td>공구</td></tr></table></div>

<h3>1-1. 레이더를 만능기판에 꽂는다 (10분)</h3>
<figure><img src="{F_ADAPTER}" alt="만능기판 레이더 어댑터 배치도"><figcaption>부품면(모듈이 꽂힌 면)에서 본 그림. 핀 5개가 G줄 4~8번 구멍에 그대로 들어간다.</figcaption></figure>
<ol class="steps">
<li>레이더 모듈을 <b>글자(VCC 등)가 인쇄된 뒷면</b>이 보이게 들고, <b>VCC가 어느 끝 핀인지</b> 본다. 이것만 기억하면 된다: "VCC 끝".</li>
<li>모듈을 뒤집어 안테나(금색 네모 무늬) 면이 위로 오게 하고, 핀 5개를 만능기판 <b>G줄 4~8번 구멍</b>에 끼운다. 핀 간격이 구멍 간격과 같아서 그냥 들어간다. 그림처럼 핀 줄이 위(먼 쪽)에 오면 왼쪽부터 <span class="pin">TX RX OUT GND VCC</span>. 1번에서 본 VCC 끝이 오른쪽에 오면 맞다.</li>
<li>만능기판을 뒤집어 핀 5개를 납땜한다. 핀 하나에 납 한 방울, 2초.</li>
<li>전선 5가닥 끝을 3 mm 벗겨, <b>핀 5개의 납 봉우리에 하나씩</b> 납땜한다. 옆 핀과 닿지 않게 한 가닥씩. 색은 아래 표대로.</li>
</ol>
<div class="check"><b>확인.</b> 멀티미터를 "삐-" 모드(연속성)로 놓고 VCC 선과 GND 선을 대 본다. <b>소리가 나면 안 된다.</b> 나면 납이 옆 핀과 붙은 것 → 인두로 녹여 뗀다.</div>

<h3>1-2. XIAO를 기판에 꽂는다 (5분)</h3>
<ol class="steps">
<li>기판을 초록 면(글씨 있는 면)이 위로 오게 놓는다. 왼쪽 끝의 구멍 14개(2줄 × 7)가 XIAO 자리다.</li>
<li>XIAO의 USB-C 구멍이 <b>기판 왼쪽 끝(바깥)</b>을 향하게 해서 핀 14개를 구멍에 끼운다. 방향이 틀려도 들어가니 꼭 확인.</li>
<li>기판을 뒤집어 튀어나온 핀 14개를 납땜한다.</li>
<li>기판의 다른 빈자리(작은 네모 패드들)는 <b>전부 비워 둔다.</b> 부품이 없어도 된다.</li>
</ol>

<h3>1-3. 선 5가닥을 잇는다 (15분) — 번호만 맞추면 된다</h3>
<figure><img src="{F_TODAY}" alt="배선 지도: 기판 아랫면의 XIAO 핀 5개와 어댑터 핀 5개에 같은 번호"><figcaption>왼쪽: 기판을 뒤집어 본 XIAO 핀 끝. 오른쪽: 어댑터 납땜면. 같은 번호끼리 선 한 가닥.</figcaption></figure>
<div class="tblwrap"><table><tr><th>번호</th><th>색</th><th>레이더 쪽 (어댑터 핀)</th><th>기판 쪽 (XIAO 핀 끝)</th><th>뜻</th></tr>{wire_rows}</table></div>
<p>기판을 뒤집으면 XIAO 핀 끝 14개가 보인다. 핀 이름은 XIAO 윗면에 인쇄돼 있고(5V, GND, D7 …) 그림에도 써 두었다. 선 끝을 해당 핀의 <b>납 봉우리에 대고 납땜</b>한다.</p>
<div class="check"><b>확인.</b> "삐-" 모드로 기판의 <span class="pin">5V</span> 핀 끝 ↔ <span class="pin">GND</span> 핀 끝을 대 본다. 소리 나면 안 된다.</div>
<div class="danger"><b>③④를 바꿔 꽂으면</b> 고장은 아니고 레이더 데이터만 안 온다 → 두 선을 바꾼다. <b>①②를 바꾸면 레이더가 죽는다</b> → 색을 한 번 더 본다.</div>

<h3>1-4. 켜 본다 (5분)</h3>
<ol class="steps">
<li>안테나의 <b>작은 동그란 플러그(IPEX)</b>를 XIAO 윗면의 작은 소켓에 수직으로 눌러 "딸깍". 비스듬히 누르면 소켓이 망가진다.</li>
<li>XIAO의 USB-C에 케이블을 꽂고 충전기에 연결한다. XIAO의 작은 LED가 켜지고, 레이더의 LED도 켜진다.</li>
<li>컴퓨터에 꽂았다면 시리얼 모니터(115200)에 <span class="pin">[radar] ok</span>가 뜬다. 허브 페이지 <span class="pin">http://groundingsense.local</span>에 노드가 나타난다.</li>
<li>케이스(v2.5)에 넣는다: 기판은 트레이에, 레이더 어댑터는 뚜껑 안쪽 네모 홈에(모듈이 창을 향하게). 배터리 자리는 비워 둔다. USB 케이블은 왼쪽 끝 구멍으로 나온다.</li>
</ol>
<div class="check"><b>여기까지 하면 시연용 노드 완성.</b> 3대 반복.</div>

<h2 id="p2"><span class="tag">PART 2</span>완성형 기판 v4.0 주문 — 오늘, 10분</h2>
<p>이 기판은 JLCPCB 공장에서 <b>부품 30개를 붙여서</b> 온다. 우리는 XIAO·레이더를 꽂고, 배터리 홀더(쿠팡 것) 다리 2개를 붙이면 끝이다(선 0가닥, 배터리 배선 0). 홀더는 JLCPCB의 저가(Economic) 조립이 못 붙이는 부품이라 우리가 붙인다. 충전 단자·스위치·보호회로·레이더 자리·배터리 전압 측정까지 다 들어 있다.</p>
<figure><img src="{F_V4}" alt="v4.0 기판 조립 그림"><figcaption>흰 반투명 = JLCPCB가 실장해서 오는 부품. 우리가 붙이는 것은 ①XIAO ②레이더 + 배터리 홀더(다리 2개).</figcaption></figure>
<h3>주문 파일 (전부 <code>pcb/v4/out/</code>에 있음)</h3>
<div class="tblwrap"><table class="files"><tr><th>파일</th><th>용도</th></tr>
<tr><td><code>CSI-NODE-PWR-v4.0-JLCPCB-gerber.zip</code></td><td>기판 모양·배선 (Gerber)</td></tr>
<tr><td><code>CSI-NODE-PWR-JLCPCB-BOM.csv</code></td><td>붙일 부품 목록 (BOM)</td></tr>
<tr><td><code>CSI-NODE-PWR-CPL.csv</code></td><td>부품 위치 (CPL)</td></tr></table></div>
<h3>클릭 순서</h3>
<ol class="steps">
<li><b>jlcpcb.com</b> 접속 → 로그인 → 위쪽 <b>Order now</b>(또는 Instant Quote).</li>
<li><b>Add gerber file</b>에 <code>…gerber.zip</code>을 올린다. 잠시 후 <b>168 × 30 mm, 2 Layers</b>로 읽히면 정상.</li>
<li>PCB 옵션은 전부 기본값. 바꿀 것: <b>PCB Qty = 5</b>. Surface Finish는 HASL(기본), 색은 아무거나.</li>
<li>아래로 내려 <b>PCB Assembly</b> 스위치를 켠다 → <b>Economic</b> → Assembly Side <b>Top</b> → PCBA Qty <b>5</b> → <b>Confirm</b>.</li>
<li><b>Add BOM File</b>에 <code>…JLCPCB-BOM.csv</code>, <b>Add CPL File</b>에 <code>…CPL.csv</code> → <b>Process BOM &amp; CPL</b>.</li>
<li>부품 목록 화면: 21종 전부 매칭된다(8/22 확인). 홀더 BT1만 'Standard Only'로 체크가 꺼져 있는데 <b>그대로 둔다</b>(우리가 붙임). 이 단계까지는 이미 끝내서 <b>장바구니에 넣어 두었다</b> — 실제로는 jlcpcb.com → 장바구니 → 결제만 하면 된다.</li>
<li><b>부품 배치 미리보기</b> 화면: 그냥 <b>Next</b>. 방향이 이상하면 JLCPCB가 메일로 묻는다. 그 메일도 Claude에게 보여 주면 답을 써 준다.</li>
<li><b>Save to Cart</b> → 체크아웃 → 배송 <b>DHL Express</b> → 결제. 주소에 <b>개인통관고유부호</b> 입력.</li>
</ol>
<div class="why"><b>돈.</b> JLCPCB 견적 <b>$44.10(약 6만 원)</b> + 배송 DHL 약 2~3만 원(5장 기준, 8/22 실제 견적). 도착 8/29~9/1.</div>

<h2 id="p3"><span class="tag">PART 3</span>시간 남으면 — USB 노드에 배터리 붙이기, 노드당 25분</h2>
<p>이걸 하면 선 없이 세워 둘 수 있다. 대신 <b>한 곳(3-3)만은 틀리면 XIAO가 죽는다.</b> 급하지 않으면 안 해도 된다.</p>
<figure><img src="{F_MIN}" alt="배터리 추가: 브릿지 2곳과 XIAO 뒷면 패드"><figcaption>①전체 ②③브릿지 확대 ④선이 붙는 핀 ⑤XIAO 뒷면 배터리 패드.</figcaption></figure>
<h3>3-1. 빈 자리 두 곳을 납으로 잇는다 (브릿지)</h3>
<p>기판 위쪽 중간, 글씨 <span class="pin">F1</span> 자리의 <b>네모 패드 2개</b>(그림 ②): 사이가 2.7 mm. 저항 다리나 전선 심선 토막을 두 패드 위에 얹고 양쪽 끝을 납땜해 연결한다.<br>그 아래 <span class="pin">Q1</span> 자리의 <b>작은 패드 3개</b>(그림 ③): 납을 넉넉히 올려 <b>3개를 한 덩어리로</b> 잇는다.</p>
<div class="why"><b>왜.</b> 원래 여기엔 퓨즈와 전자 스위치가 들어가는데, 부품이 없으니 "항상 켜짐"으로 직결하는 것. 배터리에 자체 보호회로가 있어 괜찮다.</div>
<h3>3-2. 배터리 홀더를 붙인다</h3>
<p>홀더 양 끝에 납작한 금속 다리(러그)가 있다. 기판의 큰 노란 네모 2개 위에 얹어 납땜한다. <b><span class="pin">+</span> 글씨 쪽에 홀더의 ⊕ 쪽.</b> 패드가 커서 인두를 5초 이상 대고 납이 퍼질 때까지 기다린다.</p>
<div class="check"><b>확인.</b> "삐-" 모드로 홀더 ⊕ ↔ ⊖. 소리 나면 안 된다. <b>배터리 넣기 전에</b> 꼭.</div>
<h3>3-3. XIAO 뒷면 배터리 패드에 선 2가닥 — 여기만 조심</h3>
<div class="tblwrap"><table><tr><th>선</th><th>기판 구멍</th><th>XIAO 뒷면 패드</th></tr>
<tr><td>{chip(1,"var(--w1)","빨강")}</td><td><span class="pin">B+</span> 글씨 옆 구멍 (XIAO 밑)</td><td><b><span class="pin">D5</span> 글씨 쪽 패드 = BAT+</b></td></tr>
<tr><td>{chip(2,"var(--w2)","검정")}</td><td><span class="pin">B−</span> 글씨 옆 구멍</td><td><b><span class="pin">D8</span> 글씨 쪽 패드 = BAT−</b></td></tr></table></div>
<p>XIAO를 기판에 꽂기 <b>전에</b> 뒷면 패드에 4 cm 선 2가닥을 먼저 납땜하고, 선을 기판 <span class="pin">B+</span>/<span class="pin">B−</span> 구멍으로 내려보내며 XIAO를 꽂아 납땜하는 게 가장 쉽다. 이미 XIAO를 꽂았다면 XIAO와 기판 사이 틈(2.5 mm)으로 핀셋을 넣어 선을 패드까지 보낸다.</p>
<div class="danger"><b>반대로 연결하면 XIAO가 즉사한다.</b> 납땜 전에 글씨(D5 / D8)를 한 번 더 본다.</div>
<h3>3-4. 레이더 전원선(①빨강)을 옮긴다</h3>
<p>①빨강 선을 XIAO <span class="pin">5V</span> 핀에서 떼어 기판의 <span class="pin">B+</span> 구멍(3-3의 빨간 선과 같은 구멍)에 납땜한다. 배터리일 때는 5V 핀에 전기가 없기 때문이다. <b>둘 다에 연결하면 안 된다.</b></p>
<h3>3-5. 배터리를 넣고 켠다</h3>
<p>홀더에 배터리를 <span class="pin">+</span> 글씨 방향으로 넣는다. XIAO의 LED와 레이더 LED가 켜진다. <b>끄는 법 = 배터리를 뺀다.</b> (스위치 없음.) 충전: 키트의 TP4056 모듈로 만든 충전기(WIRING.md 5절), 또는 XIAO에 USB를 꽂아 두면 느리게(120 mA) 충전된다.</p>

<h2 id="p4"><span class="tag">PART 4</span>v4.0 기판이 오면 — 9월 초, 노드당 10분</h2>
<ol class="steps">
<li>배터리 홀더(쿠팡 것)의 금속 다리 2개를 기판 가운데 양 끝 큰 노란 패드에 얹고 납땜한다. <span class="pin">+</span> 글씨 쪽(왼쪽)이 홀더의 ⊕.</li>
<li>XIAO를 왼쪽 끝 구멍 14개에 꽂고(USB-C가 왼쪽 끝) 아랫면 납땜. <b>뒷면 배터리 패드는 건드리지 않는다.</b> 5V 핀으로 전기가 들어간다.</li>
<li>레이더를 오른쪽 끝 구멍 5개에 꽂고 아랫면 납땜. 기판에 <span class="pin">TX RX OUT GND VCC</span>가 아래→위 순서로 인쇄돼 있다. 모듈 뒷면 글자의 VCC가 <b>위쪽</b> 구멍에 오면 맞다. 몸체는 점선 네모 안(핀 줄의 오른쪽), 안테나 면 위.</li>
<li>안테나 IPEX를 XIAO 소켓에 "딸깍".</li>
<li>배터리를 <span class="pin">+</span> 방향(왼쪽이 +)으로 넣고 스위치를 민다 → <b>PWR LED(초록)</b>가 켜지면 끝.</li>
<li>충전은 기판 아래쪽 <b>CHG USB-C</b>에 휴대폰 충전기. 빨강 LED = 충전 중, 초록 = 완료.</li>
</ol>

<h2 id="gl">용어 5개</h2>
<dl class="glossary card">
<dt>납땜</dt><dd>금속 핀과 기판 구멍을 납(녹는 금속)으로 붙이는 것. 인두를 핀과 구멍 둘 다에 2초 대고 납을 살짝 밀어 넣는다.</dd>
<dt>만능기판</dt><dd>2.54 mm 간격으로 구멍이 뚫린 판. 부품 다리를 꽂고 뒷면에서 납땜한다.</dd>
<dt>핀 끝 / 납 봉우리</dt><dd>부품을 꽂고 납땜하면 기판 뒷면에 생기는 작은 금속 혹. 여기에 전선을 대고 납땜하면 연결된다.</dd>
<dt>브릿지</dt><dd>떨어져 있는 패드 두 개를 납으로 일부러 이어 버리는 것.</dd>
<dt>연속성(삐-) 모드</dt><dd>멀티미터에서 두 점이 연결돼 있으면 소리가 나는 모드. "붙으면 안 되는 곳이 붙었나" 검사용.</dd>
</dl>
<h2>자주 하는 실수</h2>
<ul>
<li>레이더 VCC/GND 반대 → 레이더 사망. <b>VCC 끝을 먼저 찾고 시작.</b></li>
<li>XIAO USB-C 방향 반대 → 케이스에 안 들어감. 꽂기 전에 확인.</li>
<li>선 끝을 핀이 아니라 기판 초록 면에 대고 납땜 → 안 붙는다. 금속(핀 끝)에만 붙는다.</li>
<li>납을 너무 많이 → 옆 핀과 붙음. "삐-" 검사로 잡는다.</li>
<li>배터리 패드 극성 반대 → XIAO 사망. PART 3은 급하면 건너뛴다.</li>
</ul>
<footer>원본: <code>docs/HARDWARE_GUIDE.md</code> · 상세(좌표 포함): <code>docs/MINIMAL_BUILD.md</code>, <code>docs/PERFBOARD.md</code> · 기판 설계: <code>pcb/v4/README.md</code></footer>
</div>
"""
out = os.path.join(os.path.dirname(ROOT), "hardware_guide.html")
open(out, "w", encoding="utf-8").write(HTML)
print(out, len(HTML)//1024, "KB")
