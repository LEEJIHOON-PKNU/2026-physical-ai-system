#!/usr/bin/env python3
"""docs/HARDWARE_GUIDE.md 의 내용을 팀원용 HTML 페이지(아티팩트)로 만든다. 그림은 data URI 로 내장."""
import base64, os
ROOT = os.path.dirname(os.path.abspath(__file__))
def img(name):
    b = base64.b64encode(open(os.path.join(ROOT, name), "rb").read()).decode()
    return f"data:image/png;base64,{b}"

F_WIRING = img("node_wiring.png")
F_EXPLODED = img("node_exploded.png")
F_BAYS = img("node_bays.png")
F_SECTION = img("node_section.png")
F_OUTSIDE = img("node_outside.png")
F_V4 = img("pcb_v4_assembly.png")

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

W = [(1,"var(--w1)","빨강","VCC","5V","전원 +"),(2,"var(--w2)","검정","GND","GND","접지"),
     (3,"var(--w3)","초록","TX","D7","레이더 → XIAO 데이터"),(4,"var(--w4)","노랑","RX","D6","XIAO → 레이더 명령"),
     (5,"var(--w5)","보라","OUT","D5","\"사람 있음\" 신호")]
wire_rows = "".join(f'<tr><td>{num(n,c)}</td><td>{chip(n,c,col)}</td><td><span class="pin">{x}</span></td><td><span class="pin">{r}</span></td><td>{d}</td></tr>' for n,c,col,r,x,d in W)

HTML = f"""<title>노드 하드웨어 만들기</title>
{CSS}
<div class="wrap">
<header class="hero">
  <div class="eyebrow">GroundingSense · 하드웨어 가이드</div>
  <h1>노드 하드웨어 만들기</h1>
  <p class="lede">이 페이지 하나만 따라 하면 됩니다. 전자공학을 몰라도 되고, 모르는 말은 맨 아래 <a href="#gl">용어 5개</a>에 있습니다. 결정은 이미 내려져 있으니 고를 것도 없습니다.</p>
  <nav class="toc"><a href="#plan">결론</a><a href="#p1">PART 1 · 오늘 만드는 노드</a><a href="#p2">PART 2 · 완성형 기판(나중)</a><a href="#p3">PART 3 · 배터리는 안 씀</a><a href="#p4">PART 4 · 기판 도착 후</a><a href="#gl">용어·실수</a></nav>
</header>

<h2 id="plan">무엇을 언제 만드나</h2>
<div class="plan">
  <div class="card"><h4>지금 바로</h4><p class="big">USB 전원 노드 4대</p><p>XIAO와 레이더를 <b>점퍼선 5가닥</b>으로 직접 잇는다. 인두도 납도 쓰지 않는다. 노드당 10분. 허브 1 + 센서 3. 시연·영상·데이터 수집 전부 가능.</p></div>
  <div class="card"><h4>나중 (발표 뒤)</h4><p class="big">완성형 기판 v4.0</p><p>JLCPCB가 부품 30개를 붙여서 보낸다. 도착하면 XIAO·레이더만 꽂으면 된다. 노드당 10분.</p></div>
</div>
<div class="why"><b>만능기판도 PCB도 쓰지 않는다.</b> XIAO는 핀 14개가, 레이더는 핀 5개가 이미 아래로 나와 있다. 판에 심고 뒷면을 납땜하는 대신 핀에 점퍼선을 바로 꽂는다. 판이 없어지니 케이스가 작아지고(58 × 32 × 29 mm), 납땜 실수로 부품이 죽을 일도 없다.<br><b>배터리도 쓰지 않는다.</b> 배터리를 넣으려면 XIAO 뒷면 패드에 직접 납땜해야 하는데, 극성을 반대로 대면 XIAO가 그 자리에서 죽는다. 선 없이 세워 두는 이점보다 위험이 커서 <b>전원은 USB만</b> 쓴다.</div>

<h2 id="p1"><span class="tag">PART 1</span>오늘 만드는 노드 (점퍼선 직결, 노드당 10분)</h2>
<h3>1-0. 준비물 (노드 1개, 전부 지금 있음)</h3>
<div class="tblwrap"><table><tr><th>것</th><th>개수</th><th>어디 있나</th></tr>
<tr><td><strong>XIAO ESP32-C6</strong> (핀 14개가 아래로 나와 있는 것)</td><td>1</td><td>디바이스마트</td></tr>
<tr><td><strong>레이더 LD2410C-P</strong> (핀 5개 달린 작은 초록 모듈)</td><td>1</td><td>쿠팡</td></tr>
<tr><td><strong>점퍼선 암-암(F-F) 10 cm</strong></td><td>5가닥</td><td>팀 센서 키트</td></tr>
<tr><td>안테나 (막대 안테나 + 얇은 케이블)</td><td>1세트</td><td>협신전자</td></tr>
<tr><td>케이스 3개 (트레이 · 뚜껑 · 스탠드)</td><td>1세트</td><td>직접 출력</td></tr>
<tr><td>USB-C 케이블 + 휴대폰 충전기(또는 보조배터리)</td><td>1</td><td>아무거나</td></tr></table></div>
<div class="check">공구는 없어도 된다. 있으면 좋은 것은 멀티미터 하나뿐이다.</div>

<h3>1-1. 점퍼선 5가닥을 꽂는다 (5분)</h3>
<figure><img src="{F_WIRING}" alt="점퍼선 5가닥 연결도. 왼쪽 XIAO 핀 이름과 오른쪽 레이더 핀 이름이 색 선으로 하나씩 이어져 있다."><figcaption>왼쪽이 XIAO, 오른쪽이 레이더다. 보드에 인쇄된 글자만 보고 같은 줄끼리 꽂으면 된다.</figcaption></figure>
<div class="tblwrap"><table><tr><th>번호</th><th>색</th><th>XIAO 쪽</th><th>레이더 쪽</th><th>뜻</th></tr>{wire_rows}</table></div>
<ul>
<li>XIAO의 핀 이름은 보드 윗면에 인쇄돼 있다. 한 줄이 <span class="pin">D0 D1 D2 D3 D4 D5 D6</span>, 반대 줄이 <span class="pin">5V GND 3V3 D10 D9 D8 D7</span>.</li>
<li>레이더의 핀 이름은 안테나(금색 네모 무늬) <b>반대쪽 면</b>에 인쇄돼 있다. <span class="pin">TX RX OUT GND VCC</span> 다섯 개다.</li>
<li>커넥터는 <b>끝까지 눌러</b> 꽂는다. 덜 들어가면 나중에 보드가 케이스 자리에 안 앉는다. 그게 신호다.</li>
</ul>
<div class="danger"><b>①②만 조심한다.</b> 빨강을 GND에, 검정을 VCC에 꽂으면 레이더가 죽는다. ③④를 서로 바꿔 꽂는 것은 고장이 아니고 데이터만 안 온다 → 두 가닥을 맞바꾼다.</div>
<div class="check">점퍼선이 없고 하네스 케이블만 있다면 같은 5개 연결을 핀에 직접 납땜해도 된다. 케이스는 둘 다 그대로 들어가고, 다 만들고 나면 어느 쪽으로 만들었는지 겉에서 알 수 없다.</div>

<h3>1-2. 안테나를 연결한다 (1분)</h3>
<p>안테나 케이블의 <b>작은 동그란 플러그(IPEX)</b>를 XIAO 윗면의 작은 소켓에 수직으로 눌러 "딸깍" 소리가 나게 한다. 비스듬히 누르면 소켓이 망가진다. 펌웨어가 알아서 외장 안테나로 바꿔 쓴다.</p>

<h3>1-3. 케이스에 넣는다 (3분)</h3>
<figure><img src="{F_EXPLODED}" alt="케이스 조립 분해도. 위에서부터 뚜껑, XIAO와 레이더와 점퍼선, 트레이, 그리고 옆에 안테나 막대."><figcaption>위에서부터 뚜껑, 두 부품과 점퍼선, 트레이. 오른쪽 끝으로 안테나가 나온다.</figcaption></figure>
<ol class="steps">
<li>안테나 커넥터를 <b>케이스 안쪽에서 오른쪽 끝 구멍으로 밀어 넣고</b>, 바깥에서 너트를 손으로 조인다.
커넥터의 넓은 턱은 지름 11 mm라 바깥에서는 들어가지 않는다. 구멍 둘레가 살짝 파여 있는 쪽이 너트 자리다.
막대 안테나는 너트를 조인 다음 바깥에서 돌려 끼운다.</li>
<li><b>XIAO</b>를 왼쪽 자리에 얹는다. <b>USB-C가 왼쪽 벽을 보게</b> 놓으면 자리에 딱 맞는다.</li>
<li><b>레이더</b>를 오른쪽 자리에 얹는다. <b>글자가 인쇄된 면이 아래, 안테나 무늬 면이 위</b>로 오게 한다.</li>
<li>점퍼선의 남는 길이와 안테나 케이블을 <b>아래 빈 공간</b>으로 밀어 넣는다. 헐렁하게 감아 두면 된다. 케이스가 이 길이를 삼키도록 만들어져 있어서 자르지 않아도 된다.</li>
<li>뚜껑을 덮고 네 귀퉁이를 눌러 "딸깍" 닫는다. 다시 열 때는 옆면 가운데의 <b>손톱 홈</b>에 손톱을 넣고 들어 올린다.</li>
</ol>
<figure><img src="{F_BAYS}" alt="트레이에 두 부품이 자리 잡은 모습."><figcaption>어느 부품이 어느 자리에 들어가는지. 왼쪽이 XIAO, 오른쪽이 레이더다.</figcaption></figure>
<figure><img src="{F_SECTION}" alt="케이스를 가로로 자른 단면. 보드가 위에 얹히고 그 아래로 커넥터와 남는 선이 들어가 있다."><figcaption>보드는 얹기만 한다. 점퍼선 커넥터와 남는 선은 전부 아래 빈 공간에 들어간다.</figcaption></figure>

<h3>1-4. 켜 본다 (1분)</h3>
<ol class="steps">
<li>케이스 왼쪽 구멍에 USB-C 케이블을 꽂고 충전기에 연결한다.</li>
<li>컴퓨터에 꽂았다면 시리얼 모니터(115200)에 <span class="pin">[radar] ok</span>가 뜬다. 허브 페이지 <span class="pin">http://groundingsense.local</span>에 노드가 나타난다.</li>
<li>책상에 쓸 때는 스탠드에 세워 꽂는다. 뚜껑(레이더)이 방을 보고 안테나가 위를 향한다.
<b>안테나는 곧게 세워 둔다.</b> 막대를 옆으로 꺾으면 무게 중심이 그쪽으로 8 mm 끌려가고, 넘어지기까지 견디는 기울기가 21도에서 15도로 줄어든다.
벽에 붙일 때는 케이스 바닥의 납작한 면에 폼 양면테이프를 붙인다. 테이프 자리가 두 군데 파여 있다.
<b>책상에 그냥 눕혀 두지는 않는다.</b> 눕히면 안테나 무게가 무게 중심을 끝에서 9 mm 앞까지 밀어내서 살짝 건드려도 안테나 쪽으로 넘어가고, 레이더가 천장만 보게 된다.</li>
</ol>
<div class="check"><b>여기까지 하면 시연용 노드 완성.</b> 나머지 3대도 같은 방법으로, 모두 4대.</div>

<h3>1-5. 왜 이렇게 생겼나</h3>
<figure><img src="{F_OUTSIDE}" alt="닫힌 케이스를 비스듬히 본 모습. 왼쪽 끝에 USB 구멍, 오른쪽 끝에 안테나만 있다."><figcaption>겉으로 뚫린 곳은 USB-C와 안테나 둘뿐이다.</figcaption></figure>
<p>스냅 걸쇠는 벽 안쪽에서 걸려서 밖으로 창이 나 있지 않고, 레이더 창은 지붕을 <b>안쪽에서만</b> 얇게 깎아서 바깥 면은 매끈한 한 장이다. 벽걸이 나사 구멍도 없다. 나사 구멍은 곧 배선이 들여다보이는 구멍이기 때문이다. 그래서 완성품은 선 한 가닥, 나사 하나, 납땜 자국 하나 보이지 않는다. 꽂아서 만들었는지 납땜해서 만들었는지 겉에서는 구분되지 않는다.</p>

<h2 id="p2"><span class="tag">PART 2</span>(발표 뒤) 완성형 기판 v4.0</h2>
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
<li>부품 목록 화면: 21종 전부 매칭된다(확인됨). 홀더 BT1만 'Standard Only'로 체크가 꺼져 있는데 <b>그대로 둔다</b>(우리가 붙임). 이 단계까지는 이미 끝내서 <b>장바구니에 넣어 두었다</b>. 실제로는 jlcpcb.com → 장바구니 → 결제만 하면 된다.</li>
<li><b>부품 배치 미리보기</b> 화면: 그냥 <b>Next</b>. 방향이 이상하면 JLCPCB가 메일로 묻는다. 그 메일도 Claude에게 보여 주면 답을 써 준다.</li>
<li><b>Save to Cart</b> → 체크아웃 → 배송 <b>DHL Express</b> → 결제. 주소에 <b>개인통관고유부호</b> 입력.</li>
</ol>
<div class="why"><b>돈.</b> JLCPCB 견적 <b>$44.10(약 6만 원)</b> + 배송 DHL 약 2~3만 원(5장 기준 실제 견적). 도착은 주문 후 약 1주.</div>

<h2 id="p3"><span class="tag">PART 3</span>배터리는 쓰지 않는다</h2>
<p>선 없이 세워 두려면 배터리를 넣어야 하는데, 그러려면 <b>XIAO 뒷면의 작은 패드 2곳에 직접 납땜</b>해야 한다. 이 한 곳만은 극성을 반대로 대면 XIAO가 그 자리에서 죽고, 되돌릴 방법이 없다.</p>
<div class="danger"><b>그래서 이번에는 배터리를 넣지 않기로 했다.</b> 얻는 것(선 하나 없애기)보다 잃을 위험이 크다. 전원은 노드마다 USB 충전기나 보조배터리 하나면 된다.</div>


<h2 id="p4"><span class="tag">PART 4</span>v4.0 기판이 오면 (9월 초, 노드당 10분)</h2>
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
<dt>핀 헤더</dt><dd>부품에서 아래로 삐죽 나온 금속 다리 줄. 간격이 2.54 mm로 정해져 있어서 점퍼선이 그대로 맞는다.</dd>
<dt>점퍼선 (암-암)</dt><dd>양 끝이 검은 플라스틱 구멍인 전선. 핀에 눌러 꽂기만 하면 연결된다. 10 / 20 / 30 cm로 팔고, 우리는 10 cm를 쓴다.</dd>
<dt>IPEX (U.FL)</dt><dd>안테나 케이블 끝의 아주 작은 동그란 플러그. 수직으로 눌러 끼운다.</dd>
<dt>브릿지</dt><dd>떨어져 있는 패드 두 개를 납으로 일부러 이어 버리는 것.</dd>
<dt>연속성(삐-) 모드</dt><dd>멀티미터에서 두 점이 연결돼 있으면 소리가 나는 모드. "붙으면 안 되는 곳이 붙었나" 검사용.</dd>
</dl>
<h2>자주 하는 실수</h2>
<ul>
<li>레이더 VCC/GND 반대 → 레이더 사망. <b>VCC 끝을 먼저 찾고 시작.</b></li>
<li>XIAO USB-C 방향 반대 → 케이스에 안 들어감. 꽂기 전에 확인.</li>
<li>커넥터가 덜 들어갔다 → 보드가 케이스 자리에 안 앉고 뚜껑이 안 닫힌다. 억지로 누르지 말고 커넥터부터 다시 꽂는다.</li>
<li>납을 너무 많이 → 옆 핀과 붙음. "삐-" 검사로 잡는다.</li>
<li>배터리 패드 극성 반대 → XIAO 사망. 그래서 이번에는 배터리를 아예 쓰지 않는다.</li>
</ul>
<footer>원본: <code>docs/HARDWARE_GUIDE.md</code> · 케이스: <code>enclosure/README.md</code> · 기판 설계(발표 뒤): <code>pcb/v4/README.md</code></footer>
</div>
"""
out = os.path.join(os.path.dirname(ROOT), "hardware_guide.html")
open(out, "w", encoding="utf-8").write(HTML)
print(out, len(HTML)//1024, "KB")
