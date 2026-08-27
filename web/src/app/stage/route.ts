// 발표 화면으로 장면을 보내는 곳.
//
//   ?room=cam    아이패드에서 열어 방 안을 보낸다 (카메라)
//   ?room=phone  둘째 자리. 노트북에서 열면 창 하나를 골라 보낼 수 있다
//
// 맥을 거치지 않는다. 아이폰을 에어플레이로 맥에 걸면 맥 화면이 통째로 넘어가
// 창 하나만 고를 수가 없다. 그래서 아이패드는 아이패드대로 방 안을 보내고,
// 보호자 폰 화면은 발표 화면이 서비스에서 직접 읽어 그린다.
//
// 이 주소만은 리액트를 태우지 않는다. 화면 하나에 스크립트 한 장(/stage.js)이
// 전부다. 리액트가 붙는 순간 사파리에서 화면을 다시 그리며 단추에 걸어 둔
// 동작까지 지워 버렸고, 그래서 아이패드에서는 눌러도 아무 일이 없었다.
// 발표 자리에서 이 화면이 죽으면 시연이 통째로 죽는다.
const HTML = `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0b1524">
<title>지금 방 안 보내기</title>
<style>
  html,body{margin:0;background:#0b1524;color:#fff;
    font:500 17px/1.5 -apple-system,BlinkMacSystemFont,system-ui,"Apple SD Gothic Neo",sans-serif;
    -webkit-text-size-adjust:100%}
  main{min-height:100vh;min-height:100dvh;display:flex;flex-direction:column;align-items:center;
    gap:16px;padding:26px 18px 34px;box-sizing:border-box}
  h1{margin:0;font-size:26px;font-weight:800;letter-spacing:-.03em}
  #gsSay{margin:0;opacity:.75;text-align:center;min-height:26px}
  video{width:100%;max-width:620px;aspect-ratio:16/10;border-radius:16px;background:#04101f;object-fit:contain}
  .row{display:flex;flex-wrap:wrap;gap:12px;justify-content:center}
  button{padding:16px 30px;border:0;border-radius:999px;color:#fff;font-size:19px;font-weight:750;
    font-family:inherit;cursor:pointer;-webkit-appearance:none}
  #gsCam{background:#4897db}
  #gsScreen{background:#2f7d55;display:none}
  #gsStop{background:#d8543f;display:none}
  #gsStat{margin:0;opacity:.55;font-size:15px;text-align:center}
  #gsErr{margin:0;display:none;max-width:560px;text-align:center;color:#ffb4a6;background:#3a1a15;
    border-radius:12px;padding:12px 16px;font-size:15px}
  #gsHint{margin:0;max-width:560px;opacity:.45;font-size:14px;line-height:1.6;text-align:center}
</style>
</head>
<body>
<main>
  <h1>발표 화면으로 보내기</h1>
  <p id="gsSay">아래 카메라 켜기를 눌러 주세요.</p>

  <video id="gsVideo" playsinline muted autoplay></video>
  <canvas id="gsCanvas" style="display:none"></canvas>

  <div class="row">
    <button id="gsCam" type="button">카메라 켜기</button>
    <button id="gsScreen" type="button">화면 보내기</button>
    <button id="gsStop" type="button">멈추기</button>
  </div>

  <p id="gsStat"></p>
  <p id="gsErr"></p>

  <p id="gsHint">
    아이패드에서는 <b>카메라 켜기</b> 를 누르면 됩니다. 사파리에서 열어야 카메라가 열립니다.
    보호자 폰 화면은 따로 보내지 않아도 됩니다. 발표 화면이 서비스에서 바로 읽어 그립니다.
    아이폰은 손에 들고 실제로 울리는 알림을 보여 주세요.
  </p>
</main>
<script src="/stage.js?v=2"></script>
</body>
</html>`;

export const dynamic = "force-static";

export function GET() {
  return new Response(HTML, {
    headers: {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "no-store",   // 발표 직전에 고쳐도 바로 반영되게
    },
  });
}
