# -*- coding: utf-8 -*-
import sys, pathlib
import base64, os
ROOT = os.path.dirname(os.path.abspath(__file__))
FIG = {n: "data:%s;base64,%s" % ("image/svg+xml" if n.endswith(".svg") else "image/png",
       base64.b64encode(open(os.path.join(ROOT, n), "rb").read()).decode())
       for n in ["architecture.svg","firmware_topology.png","perfboard_node.png","power_path.svg",
                 "roles_and_ids.svg","enclosure_exploded.png","print_layout_plate1.png","print_layout_plate2.png"]}

HEAD = """<title>방을 읽는 법</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hahmlet:wght@500;700&family=Gothic+A1:wght@400;500;700&family=JetBrains+Mono:wght@500;700&display=swap">
<style>
:root{
  --ground:#EDEFF4; --plate:#FFFFFF; --sunk:#E3E7EF;
  --ink:#141726; --ink2:#4A5064; --ink3:#7C8398;
  --rule:#D3D8E4; --rule2:#BFC6D6;
  --s1:#3B3FA8; --s2:#1F6FB2; --s3:#0E9F9F; --s4:#7FAE4B; --s5:#E8A33D;
  --warn:#C0392B; --warn-bg:#FBEAE7;
  --w1:#D32F2F; --w2:#26282F; --w3:#2E7D32; --w4:#C99200; --w5:#6A1B9A;
  --shadow:0 1px 1px rgba(20,23,38,.05), 0 10px 30px rgba(20,23,38,.07);
}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){
  --ground:#12141D; --plate:#1B1E2A; --sunk:#171A24;
  --ink:#EDEFF6; --ink2:#B3BACB; --ink3:#848CA1;
  --rule:#2A2E3D; --rule2:#3A3F52;
  --s1:#8A8DF0; --s2:#63A6E8; --s3:#3FCBC3; --s4:#A6CC6E; --s5:#F0BC63;
  --warn:#FF8478; --warn-bg:#3A1E1B;
  --w2:#D8DBE4; --w4:#E8B93F;
  --shadow:0 1px 1px rgba(0,0,0,.5), 0 10px 30px rgba(0,0,0,.4);
}}
:root[data-theme="dark"]{
  --ground:#12141D; --plate:#1B1E2A; --sunk:#171A24;
  --ink:#EDEFF6; --ink2:#B3BACB; --ink3:#848CA1;
  --rule:#2A2E3D; --rule2:#3A3F52;
  --s1:#8A8DF0; --s2:#63A6E8; --s3:#3FCBC3; --s4:#A6CC6E; --s5:#F0BC63;
  --warn:#FF8478; --warn-bg:#3A1E1B;
  --w2:#D8DBE4; --w4:#E8B93F;
  --shadow:0 1px 1px rgba(0,0,0,.5), 0 10px 30px rgba(0,0,0,.4);
}
*{box-sizing:border-box}
body{
  margin:0; background:var(--ground); color:var(--ink);
  font-family:"Gothic A1","Apple SD Gothic Neo",system-ui,sans-serif;
  font-size:16.5px; line-height:1.75; -webkit-font-smoothing:antialiased;
}
.wrap{max-width:1080px; margin:0 auto; padding:0 28px 96px}
.col{max-width:66ch}

/* ---- hero: the waterfall is the thesis ---- */
header.hero{position:relative; margin:0 -28px 0; padding:0}
#wf{display:block; width:100%; height:230px; background:var(--sunk)}
.hero-band{
  border-top:1px solid var(--rule); border-bottom:1px solid var(--rule);
  background:var(--sunk);
}
.hero-txt{max-width:1080px; margin:0 auto; padding:34px 28px 30px}
h1{
  font-family:Hahmlet,"Apple SD Gothic Neo",serif; font-weight:700;
  font-size:clamp(34px,5.4vw,58px); line-height:1.12; letter-spacing:-.02em;
  margin:0 0 14px; text-wrap:balance;
}
.lede{max-width:60ch; color:var(--ink2); font-size:17.5px; margin:0}
.meta{
  display:flex; flex-wrap:wrap; gap:8px; margin-top:22px;
  font-family:"JetBrains Mono",ui-monospace,monospace; font-size:12px; font-weight:500;
}
.meta span{
  border:1px solid var(--rule2); border-radius:2px; padding:4px 9px;
  color:var(--ink2); background:var(--plate); font-variant-numeric:tabular-nums;
}

/* ---- sections ---- */
section{padding-top:56px}
.tick{
  display:flex; align-items:baseline; gap:12px; margin-bottom:6px;
  font-family:"JetBrains Mono",ui-monospace,monospace; font-size:11.5px; font-weight:700;
  letter-spacing:.14em; text-transform:uppercase; color:var(--ink3);
}
.tick i{flex:1; height:1px; background:var(--rule); font-style:normal}
h2{
  font-family:Hahmlet,"Apple SD Gothic Neo",serif; font-weight:700;
  font-size:clamp(23px,2.9vw,31px); line-height:1.28; letter-spacing:-.015em;
  margin:0 0 14px; text-wrap:balance;
}
h3{font-size:17px; font-weight:700; margin:30px 0 8px; letter-spacing:-.005em}
p{margin:0 0 14px}
a{color:var(--s2); text-underline-offset:2px}
a:focus-visible,summary:focus-visible{outline:2px solid var(--s3); outline-offset:3px; border-radius:2px}

/* ---- figure plate ---- */
figure{
  margin:22px 0 6px; background:var(--plate); border:1px solid var(--rule);
  border-radius:3px; box-shadow:var(--shadow); overflow:hidden;
}
figure img{display:block; width:100%; height:auto; background:#fff}
figcaption{
  border-top:1px solid var(--rule); padding:11px 15px;
  font-family:"JetBrains Mono",ui-monospace,monospace; font-size:12px; line-height:1.6;
  color:var(--ink3); background:var(--plate);
}
.two{display:grid; grid-template-columns:1fr 1fr; gap:16px}
@media(max-width:720px){.two{grid-template-columns:1fr}}

/* ---- wire legend: the five real harness wires ---- */
.wires{list-style:none; margin:18px 0; padding:0; display:grid; gap:1px; background:var(--rule); border:1px solid var(--rule); border-radius:3px; overflow:hidden}
.wires li{display:grid; grid-template-columns:38px 1fr auto; align-items:center; gap:12px; background:var(--plate); padding:11px 14px}
.disc{
  width:26px; height:26px; border-radius:50%; display:grid; place-items:center;
  color:#fff; font-family:"JetBrains Mono",monospace; font-size:12px; font-weight:700;
}
.wires b{font-weight:700}
.wires code{font-family:"JetBrains Mono",monospace; font-size:12.5px; color:var(--ink2); white-space:nowrap}

/* ---- steps: a real sequence, so it is numbered ---- */
ol.steps{list-style:none; counter-reset:s; margin:18px 0; padding:0}
ol.steps>li{counter-increment:s; position:relative; padding:0 0 20px 46px}
ol.steps>li::before{
  content:counter(s,decimal-leading-zero); position:absolute; left:0; top:1px;
  width:30px; height:30px; border-radius:2px; display:grid; place-items:center;
  font-family:"JetBrains Mono",monospace; font-size:12px; font-weight:700; color:#fff;
}
ol.steps>li:nth-child(1)::before{background:var(--s1)}
ol.steps>li:nth-child(2)::before{background:var(--s2)}
ol.steps>li:nth-child(3)::before{background:var(--s3)}
ol.steps>li:nth-child(4)::before{background:var(--s4)}
ol.steps>li:nth-child(5)::before{background:var(--s5)}
ol.steps>li::after{
  content:""; position:absolute; left:15px; top:36px; bottom:4px; width:1px; background:var(--rule);
}
ol.steps>li:last-child::after{display:none}
ol.steps b{font-weight:700}

.note{border-left:2px solid var(--s3); background:var(--plate); padding:12px 16px; margin:18px 0; border-radius:0 3px 3px 0}
.stop{border-left:2px solid var(--warn); background:var(--warn-bg); padding:12px 16px; margin:18px 0; border-radius:0 3px 3px 0}
.stop b{color:var(--warn)}
code{font-family:"JetBrains Mono",ui-monospace,monospace; font-size:.9em; background:var(--sunk); padding:1px 5px; border-radius:2px}

table{border-collapse:collapse; width:100%; font-size:14.5px; margin:18px 0; background:var(--plate); border:1px solid var(--rule)}
th,td{text-align:left; padding:9px 13px; border-bottom:1px solid var(--rule); vertical-align:top}
th{font-size:11.5px; letter-spacing:.1em; text-transform:uppercase; color:var(--ink3); font-family:"JetBrains Mono",monospace; font-weight:700}
tr:last-child td{border-bottom:none}
td.num{font-family:"JetBrains Mono",monospace; font-variant-numeric:tabular-nums; white-space:nowrap}
.scroll{overflow-x:auto}

details{border-top:1px solid var(--rule); padding:12px 0}
summary{cursor:pointer; font-weight:700; list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"+ "; font-family:"JetBrains Mono",monospace; color:var(--s3)}
details[open] summary::before{content:"− "}

footer{margin-top:64px; padding-top:20px; border-top:1px solid var(--rule); color:var(--ink3); font-size:14px}
@media (prefers-reduced-motion:reduce){*{animation:none!important; transition:none!important}}
</style>"""

BODY = """
<header class="hero">
  <div class="hero-band"><canvas id="wf" aria-label="Wi-Fi 부반송파가 시간에 따라 흔들리는 모습을 나타낸 워터폴 그림. 사람이 지나갈 때 띠가 넓게 번진다." role="img"></canvas></div>
  <div class="hero-txt">
    <h1>방을 읽는 법</h1>
    <p class="lede">카메라도 없고 몸에 붙이는 것도 없다. 방 안에 놓인 보드 4대가 서로에게 전파를 쏘고, 그 전파가 사람 때문에 흔들린 정도를 읽어 지금 방에 무슨 일이 있는지 알아낸다. 이 문서는 그걸 전자공학을 모르는 사람이 직접 만들 수 있게 쓴 것이다.</p>
    <div class="meta">
      <span>보드 4대</span><span>방향성 링크 12</span><span>사운딩 50 Hz</span><span>펌웨어 v0.7</span><span>케이스 95 × 49 × 24.1 mm</span>
    </div>
  </div>
</header>

<div class="wrap">
<section id="what">
  <div class="col">
    <div class="tick">01 원리<i></i></div>
    <h2>흔들린 전파를 읽는다</h2>
    <p>Wi-Fi 전파는 방을 가로지르며 벽과 가구와 사람에 부딪혀 흩어진다. 받는 쪽에서는 주파수마다 신호가 얼마나 세고 얼마나 어긋났는지를 수백 개 숫자로 기록할 수 있는데, 이걸 <b>CSI</b>라고 부른다.</p>
    <p>사람이 움직이면 이 숫자들이 흔들린다. 위 그림이 바로 그 흔들림이다. 가만히 있으면 잔잔하고, 누가 지나가면 띠가 넓게 번진다. 우리는 이 흔들림의 크기와 급격함만 뽑아 쓴다.</p>
    <p>다만 CSI 혼자서는 <b>가만히 앉아 있는 사람</b>을 놓치기 쉽다. 그래서 보드마다 24 GHz 레이더를 하나씩 붙였다. 레이더는 숨 쉴 때의 미세한 움직임과 거리를 알려 준다. 둘을 합치면 "있다 / 없다"가 훨씬 정확해진다.</p>
  </div>
  <figure>
    <img src="{architecture.svg}" alt="집 안에 보드 4대가 놓이고 서로 전파를 주고받아 링크 12개를 만드는 구조도">
    <figcaption>청록색 선이 우리가 재는 CSI 링크다. 보드 4대가 모두 보내고 모두 받으므로 방향이 있는 링크가 12개 생긴다. 사람은 그 사이에 서 있다.</figcaption>
  </figure>
</section>

<section id="roles">
  <div class="col">
    <div class="tick">02 역할<i></i></div>
    <h2>4대 중 1대만 대장이다</h2>
    <p>보드는 겉모습이 전부 같지만 안에 넣는 프로그램은 두 가지다. <b>허브</b> 1대가 공유기에 붙어 대장 노릇을 하고, <b>센서</b> 3대는 아무 설정 없이 허브를 찾아 붙는다. 센서 3대에 넣는 파일은 바이트까지 똑같다.</p>
    <p>누가 허브가 될지는 프로그램을 넣는 순간 정해진다. 골라 뽑는 절차 같은 건 없다. 센서는 켜지면 허브를 찾아가 번호(2, 3, 4)를 받아 오고, 그 번호는 보드 안에 저장돼 전원을 껐다 켜도 그대로다.</p>
  </div>
  <figure>
    <img src="{firmware_topology.png}" alt="허브 1대와 센서 3대, 그리고 노트북 서버가 각각 무엇을 맡는지 보여 주는 그림">
    <figcaption>허브만 공유기에 붙는다. 센서는 Wi-Fi 비밀번호를 아예 모른다. 노트북(서버)은 허브가 스스로 찾아간다.</figcaption>
  </figure>
  <div class="col">
    <div class="scroll"><table>
      <tr><th>넣는 파일</th><th>몇 대</th><th>크기</th><th>사람이 할 일</th></tr>
      <tr><td><code>hub.bin</code></td><td class="num">1</td><td class="num">1,797,392 B</td><td>전원 꽂기, 처음 한 번 Wi-Fi 넣기</td></tr>
      <tr><td><code>sensor.bin</code></td><td class="num">3</td><td class="num">1,062,864 B</td><td>전원 꽂기. 끝.</td></tr>
    </table></div>
  </div>
</section>

<section id="build">
  <div class="col">
    <div class="tick">03 조립<i></i></div>
    <h2>노드 한 대는 30분이면 만든다</h2>
    <p>기판을 주문해 기다릴 필요가 없다. <b>만능기판</b>(구멍이 뚫린 갈색 판) 한 장에 XIAO 보드와 레이더를 직접 꽂고 선 다섯 가닥만 이으면 노드 한 대가 된다. 판은 가로 28구멍 × 세로 12구멍(약 71 × 30 mm)으로 자른다.</p>
  </div>
  <figure>
    <img src="{perfboard_node.png}" alt="만능기판 배치도. 왼쪽에 XIAO, 오른쪽에 레이더, 다섯 개의 번호 붙은 색 원판이 선이 붙는 자리를 가리킨다.">
    <figcaption>부품이 꽂힌 면에서 본 그림. 왼쪽 파란 고리 14개가 XIAO 자리, 오른쪽 13열이 레이더 5핀이다. 색 원판의 번호가 곧 선 번호다.</figcaption>
  </figure>
  <div class="col">
    <ol class="steps">
      <li><b>XIAO를 꽂는다.</b> USB-C 구멍이 왼쪽 바깥을 보게 해서 핀 14개를 <code>C줄·I줄 2~8열</code>에 끼우고, 뒤집어 납땜한다.</li>
      <li><b>레이더를 꽂는다.</b> 뒷면 글자로 VCC가 어느 끝인지 먼저 확인한다. 안테나 면이 위로 오게 <code>13열 D~H줄</code>에 세로로 끼운다.</li>
      <li><b>선 다섯 가닥을 잇는다.</b> 뒤집은 면에서 핀 끝끼리 잇는다. 아래 표의 색과 번호대로만 하면 된다.</li>
      <li><b>단락을 확인한다.</b> 멀티미터를 "삐" 소리 모드에 놓고 5V와 GND를 대 본다. <b>소리가 나면 안 된다.</b></li>
      <li><b>켜 본다.</b> 안테나를 딸깍 끼우고 USB를 꽂는다. 시리얼 화면에 <code>[radar] ok</code>가 뜨면 성공이다.</li>
    </ol>
    <ul class="wires">
      <li><span class="disc" style="background:var(--w1)">1</span><span><b>빨강</b> 전원 플러스</span><code>VCC(H13) → 5V(I2)</code></li>
      <li><span class="disc" style="background:var(--w2)">2</span><span><b>검정</b> 전원 마이너스</span><code>GND(G13) → GND(I3)</code></li>
      <li><span class="disc" style="background:var(--w3)">3</span><span><b>초록</b> 레이더가 말하는 선</span><code>TX(D13) → D7(I8)</code></li>
      <li><span class="disc" style="background:var(--w4)">4</span><span><b>노랑</b> 레이더가 듣는 선</span><code>RX(E13) → D6(C8)</code></li>
      <li><span class="disc" style="background:var(--w5)">5</span><span><b>보라</b> 사람 있음 신호</span><code>OUT(F13) → D5(C7)</code></li>
    </ul>
    <div class="stop"><b>여기만 조심.</b> 1번과 2번을 바꿔 꽂으면 레이더가 죽는다. 3번과 4번을 바꾸는 건 고장이 아니라 데이터만 안 오는 것이니 두 선을 맞바꾸면 된다.</div>
  </div>
</section>

<section id="power">
  <div class="col">
    <div class="tick">04 전원<i></i></div>
    <h2>USB만 쓴다</h2>
    <p>노드마다 USB 충전기나 보조배터리 하나면 된다. USB가 꽂혀 있을 때 XIAO의 <code>5V</code> 핀에 5 V가 나오고, 레이더는 거기서 받아 쓴다. 정격 그대로라 승압 모듈 같은 게 필요 없다.</p>
    <p>배터리는 넣지 않기로 했다. 배터리를 쓰려면 XIAO 뒷면의 아주 작은 패드 두 곳에 직접 납땜해야 하는데, 극성을 반대로 대면 보드가 그 자리에서 죽고 되돌릴 방법이 없다. 선 하나 없애는 이득보다 잃을 위험이 크다.</p>
  </div>
  <figure>
    <img src="{power_path.svg}" alt="USB 충전기에서 XIAO의 5V 핀을 거쳐 레이더로 가는 전원 경로와 신호선 세 가닥">
    <figcaption>전기는 왼쪽에서 오른쪽으로 한 줄로 흐른다. 아래 세 선은 전원이 아니라 XIAO와 레이더가 주고받는 말이다.</figcaption>
  </figure>
</section>

<section id="wifi">
  <div class="col">
    <div class="tick">05 WI-FI<i></i></div>
    <h2>Wi-Fi는 블루투스로 넣는다</h2>
    <p>USB는 프로그램을 넣을 때만 쓴다. Wi-Fi 이름과 비밀번호는 USB로 넣지 않는다. 프로그램을 갓 받은 허브는 저장된 Wi-Fi가 없으므로, 켜지면서 스스로 블루투스로 "나 설정해 줘"라고 광고한다.</p>
    <p>그러면 노트북 크롬에서 <a href="https://pknu-leejihoon.github.io/groundingsense-setup/">설정 페이지</a>를 열고 [허브 찾기]를 누른 뒤, 목록에서 Wi-Fi를 고르고 비밀번호만 넣으면 된다. 깔 것도 없고 계정도 없다. 한 번 넣은 Wi-Fi는 보드 안에 남아서 프로그램을 다시 구워도 살아 있다.</p>
  </div>
  <figure>
    <img src="{roles_and_ids.svg}" alt="굽기, 허브 켜기, 블루투스로 Wi-Fi 넣기, 센서 켜서 번호 받기의 네 단계">
    <figcaption>이 네 단계가 전부다. 센서는 어느 단계에서도 아무것도 묻지 않는다.</figcaption>
  </figure>
  <div class="col">
    <div class="note">장소를 옮겨 Wi-Fi가 안 잡히면 허브가 1분쯤 뒤 <b>스스로 설정 모드로 돌아온다.</b> 그때 같은 페이지에서 새 Wi-Fi를 넣으면 된다. 발표장에서 쓸 수 있는 길이다.</div>
  </div>
</section>

<section id="case">
  <div class="col">
    <div class="tick">06 케이스<i></i></div>
    <h2>케이스는 두 판으로 찍는다</h2>
    <p>케이스는 만능기판 노드 전용으로 다시 설계했다. 겉치수 <b>95 × 49 × 24.1 mm</b>. 배터리도 스위치도 없으니 지붕이 한 장 평면이고, 레이더가 판 위에 눕기 때문에 뚜껑에는 전파가 지나갈 <b>얇은 창</b>(24 × 18 mm, 두께 1.0 mm)만 있다.</p>
  </div>
  <figure>
    <img src="{enclosure_exploded.png}" alt="케이스 분해도. 위에서부터 뚜껑, 만능기판 노드, 트레이, 그리고 옆에 안테나 막대.">
    <figcaption>뚜껑 가운데 네모가 전파가 지나가는 얇은 창이다. 옆면 구멍으로 안테나가 나온다.</figcaption>
  </figure>
  <div class="col">
    <p>출력 파일은 한 프로젝트에 플레이트 두 장으로 들어 있다. Bambu Studio에서 열고 1번, 2번 순서로 출력하면 된다. 부품이 베드 가장자리에서 <b>25 mm 이상</b> 떨어져 있는지 자동으로 검사한다.</p>
    <div class="two">
      <figure><img src="{print_layout_plate1.png}" alt="플레이트 1의 첫 층 배치. 트레이와 쿠폰이 베드 가운데에 놓여 있다."><figcaption>플레이트 1 · 트레이 + 쿠폰<br>1시간 16분 · 26.5 g · 서포트 없음</figcaption></figure>
      <figure><img src="{print_layout_plate2.png}" alt="플레이트 2의 첫 층 배치. 커버와 스탠드가 베드 가운데에 놓여 있다."><figcaption>플레이트 2 · 커버 + 스탠드<br>2시간 43분 · 61.8 g · 커버에만 서포트</figcaption></figure>
    </div>
    <div class="note">쿠폰은 치수만 확인하는 버리는 조각이다. <b>플레이트 1을 먼저 찍어</b> 보드가 잘 들어가는지 대 보고 나서 2를 거는 편이 안전하다.</div>
  </div>
</section>

<section id="collect">
  <div class="col">
    <div class="tick">07 데이터<i></i></div>
    <h2>카메라가 정답을 쓰고 Wi-Fi가 배운다</h2>
    <p>기계가 "지금 걷는 중"인지 알려면 정답이 있어야 한다. 그 정답을 사람이 일일이 적는 대신 <b>폰 카메라</b>가 쓴다. 카메라가 사람의 관절 위치를 읽어 자세를 알아내고, 같은 시각의 CSI·레이더 값 옆에 라벨로 붙여 준다.</p>
    <p>팀원이 할 일은 세 가지다. 노트북에서 수집 프로그램 켜기, 폰으로 QR 찍어 카메라 켜기, 화면이 시키는 대로 움직이기. 영상은 저장되지 않고 관절 좌표만 넘어간다.</p>
    <p>다 모으면 페이지의 <b>학습 시작</b> 버튼 하나로 모델이 만들어지고, 보드에 올릴 파일까지 같이 나온다. 자세한 순서는 <code>docs/COLLECT.md</code>에 있다.</p>
  </div>
</section>

<section id="stuck">
  <div class="col">
    <div class="tick">08 막혔을 때<i></i></div>
    <h2>대개 이 넷 중 하나다</h2>
    <details><summary>보드가 컴퓨터에 안 보여요</summary><p>충전 전용 케이블일 수 있다. 데이터가 통하는 USB-C 케이블로 바꾸고, 그래도 안 되면 보드의 작은 BOOT 버튼을 누른 채 다시 꽂는다.</p></details>
    <details><summary>설정 페이지 목록에 허브가 안 떠요</summary><p>이미 Wi-Fi에 붙은 허브는 설정 모드가 아니라서 목록에 나오지 않는다. 전원을 뽑았다 꽂고 1분 기다린 뒤 다시 찾는다. 맥은 시스템 설정에서 크롬의 블루투스 권한도 확인한다.</p></details>
    <details><summary>레이더가 응답이 없어요 <code>[radar] NOT responding</code></summary><p>3번과 4번 선이 서로 바뀐 경우가 대부분이다. 레이더 TX는 XIAO D7로, RX는 D6으로 가야 한다. 두 선을 맞바꾸면 된다.</p></details>
    <details><summary>센서가 번호를 못 받아요</summary><p>허브가 먼저 켜져 있어야 한다. 허브를 켜고 20초쯤 기다린 뒤 센서 전원을 다시 넣는다.</p></details>
  </div>
  <footer>
    부경대 피지컬 AI 시스템 개발 프로젝트 · Team Grounding<br>
    더 자세한 것은 저장소의 <code>docs/HARDWARE_GUIDE.md</code>(조립), <code>docs/FIRMWARE_GUIDE.md</code>(프로그램 넣기), <code>docs/PERFBOARD_NODE.md</code>(만능기판 배치)를 본다.
  </footer>
</section>
</div>

<script>
(function(){
  var c = document.getElementById('wf'); if(!c) return;
  var x = c.getContext('2d'), BINS = 96, dpr = Math.min(window.devicePixelRatio||1, 2);
  function css(v){ return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
  var stops = [];
  function palette(){ stops = ['--sunk','--s1','--s2','--s3','--s4','--s5'].map(css); }
  function size(){ c.width = c.clientWidth*dpr; c.height = c.clientHeight*dpr; }
  palette(); size();
  addEventListener('resize', function(){ size(); });
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)');
    (mq.addEventListener ? mq.addEventListener.bind(mq,'change') : mq.addListener.bind(mq))(palette);
  }
  function mix(a,b,t){
    function h(s){ s=s.replace('#',''); if(s.length===3) s=s[0]+s[0]+s[1]+s[1]+s[2]+s[2];
      return [parseInt(s.slice(0,2),16),parseInt(s.slice(2,4),16),parseInt(s.slice(4,6),16)]; }
    var A=h(a), B=h(b);
    return 'rgb('+Math.round(A[0]+(B[0]-A[0])*t)+','+Math.round(A[1]+(B[1]-A[1])*t)+','+Math.round(A[2]+(B[2]-A[2])*t)+')';
  }
  function ramp(v){
    v = Math.max(0, Math.min(1, v));
    var n = stops.length-1, i = Math.min(n-1, Math.floor(v*n));
    return mix(stops[i], stops[i+1], v*n-i);
  }
  // slow-moving disturbance: quiet room, then someone walks through
  var t = 0, ev = -999, phase = Math.random()*6.3;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function row(){
    var w = c.width, h = c.height, bw = w/BINS, rh = Math.max(2, Math.round(2*dpr));
    x.drawImage(c, 0, rh);                       // scroll down one row
    t += 1;
    if (t - ev > 150 + Math.random()*160) { ev = t; phase = Math.random()*6.3; }
    var age = t - ev, active = age < 46 ? Math.sin(Math.PI*age/46) : 0;
    var centre = BINS*(0.34 + 0.32*Math.sin(phase + age*0.05));
    for (var i=0;i<BINS;i++){
      var base = 0.10 + 0.05*Math.sin(i*0.21 + t*0.012) + 0.04*Math.random();
      var d = Math.abs(i-centre)/(BINS*0.22);
      var body = active * Math.exp(-d*d) * (0.72 + 0.28*Math.sin(t*0.5 + i*0.3));
      var breath = 0.05*Math.exp(-Math.pow((i-BINS*0.62)/(BINS*0.10),2))*(0.5+0.5*Math.sin(t*0.09));
      x.fillStyle = ramp(base + body + breath);
      x.fillRect(Math.floor(i*bw), 0, Math.ceil(bw)+1, rh);
    }
  }
  if (reduce) { for (var k=0;k<140;k++) row(); }
  else { (function loop(){ row(); setTimeout(function(){ requestAnimationFrame(loop); }, 55); })(); }
})();
</script>
"""

body = BODY
for k, v in FIG.items():
    body = body.replace("{" + k + "}", v)
pathlib.Path(os.path.join(os.path.dirname(ROOT), "start_here.html")).write_text(HEAD + body, encoding="utf-8")
print("eli5.html", pathlib.Path(os.path.join(os.path.dirname(ROOT), "start_here.html")).stat().st_size//1024, "KB")
