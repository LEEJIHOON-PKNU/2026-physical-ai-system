// 발표 화면으로 방 안을 보내는 쪽. 아이패드(사파리)에서 열린다.
//
// 프레임워크 없이 이 파일 하나로 돈다. 아이패드 사파리가 최신이 아니어도
// 화면이 뜨고 단추가 눌린다. 무슨 일이 벌어지는지는 화면에 그대로 적는다
// (아이패드에는 개발자 창이 없다).
(function () {
  "use strict";

  var W = 800;              // 보내는 사진의 가로. 크면 아이패드 업로드가 못 따라간다
  var TARGET_KB = 55;       // 한 장이 이보다 크면 화질을 낮춘다
  var MIN_GAP = 130;        // 두 장 사이 최소 간격(ms)
  var MAX_FLIGHT = 3;       // 동시에 날아가는 장 수. 한 장씩 보내면 왕복 지연만큼만 나온다

  var el = function (id) { return document.getElementById(id); };
  var video, canvas, btnCam, btnScr, btnStop, sLine, eLine, dLine, hint;
  var stream = null, timer = null, flight = 0, stopped = true;
  var sent = 0, fails = 0, lastKb = 0, quality = 0.5, t0 = 0, wake = null;
  var room = "cam";

  function say(msg) { if (sLine) sLine.textContent = msg; }
  function err(msg) {
    if (!eLine) return;
    eLine.textContent = msg || "";
    eLine.style.display = msg ? "block" : "none";
  }
  function stats() {
    if (!dLine) return;
    var secs = t0 ? (Date.now() - t0) / 1000 : 0;
    var fps = secs > 1 ? (sent / secs).toFixed(1) : "-";
    dLine.textContent = "보내는 자리 " + room +
      (stopped ? "" : " · 보낸 장면 " + sent + " · 초당 " + fps + "장 · 한 장 " + lastKb + "KB" +
       (fails ? " · 실패 " + fails : ""));
  }

  function canScreen() {
    return !!(navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia);
  }

  function show(running) {
    stopped = !running;
    if (btnStop) btnStop.style.display = running ? "" : "none";
    if (btnCam) btnCam.style.display = running ? "none" : "";
    if (btnScr) btnScr.style.display = (running || !canScreen()) ? "none" : "";
    if (hint) hint.style.display = running ? "none" : "";
  }

  function stop() {
    if (timer) { clearTimeout(timer); timer = null; }
    flight = 0;
    if (stream) {
      var ts = stream.getTracks();
      for (var i = 0; i < ts.length; i++) { try { ts[i].stop(); } catch (e) {} }
      stream = null;
    }
    try { video.srcObject = null; } catch (e) {}
    if (wake) { try { wake.release(); } catch (e) {} wake = null; }
    show(false);
    say("멈췄습니다. 다시 켜려면 아래 단추를 누르세요.");
    stats();
  }

  // 화면이 꺼지면 사진이 끊긴다. 켜 두는 동안은 자지 않게 붙잡아 둔다.
  function keepAwake() {
    if (!navigator.wakeLock || !navigator.wakeLock.request) return;
    navigator.wakeLock.request("screen").then(function (w) { wake = w; }, function () {});
  }

  function send(dataUrl) {
    flight++;
    var xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/stage", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.timeout = 8000;
    xhr.onload = function () {
      flight--;
      if (xhr.status >= 200 && xhr.status < 300) { sent++; err(""); }
      else {
        fails++;
        err("보내지 못했습니다 (" + xhr.status + "). " + String(xhr.responseText).slice(0, 120));
      }
      stats();
    };
    xhr.onerror = function () {
      flight--; fails++;
      err("인터넷이 끊겼습니다. 와이파이를 확인해 주세요.");
      stats();
    };
    xhr.ontimeout = function () {
      flight--; fails++;
      err("보내는 데 너무 오래 걸립니다. 신호가 약한 곳일 수 있어요.");
      stats();
    };
    try {
      xhr.send(JSON.stringify({ room: room, data: dataUrl }));
    } catch (e) {
      flight--; fails++;
      err("보내지 못했습니다: " + (e && e.message ? e.message : e));
      stats();
    }
  }

  function tick() {
    timer = null;
    if (stopped) return;
    if (flight < MAX_FLIGHT && video.videoWidth) {
      var h = Math.round((video.videoHeight / video.videoWidth) * W) || 600;
      canvas.width = W; canvas.height = h;
      var ctx = canvas.getContext("2d");
      if (ctx) {
        try {
          ctx.drawImage(video, 0, 0, W, h);
          var url = canvas.toDataURL("image/jpeg", quality);
          lastKb = Math.round(url.length / 1024);
          // 무거우면 화질을 낮추고, 가벼우면 조금 올린다. 끊기지 않는 게 먼저다.
          if (lastKb > TARGET_KB && quality > 0.28) quality -= 0.05;
          else if (lastKb < TARGET_KB * 0.6 && quality < 0.62) quality += 0.03;
          send(url);
        } catch (e) {
          err("사진을 만들지 못했습니다: " + (e && e.message ? e.message : e));
        }
      }
    }
    timer = setTimeout(tick, MIN_GAP);
  }

  function run(get) {
    err("");
    say("카메라를 여는 중입니다. 물어보면 허용을 눌러 주세요.");
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      say("");
      err(location.protocol !== "https:"
        ? "https 로 시작하는 주소로 열어야 카메라를 쓸 수 있습니다."
        : "이 브라우저에서는 카메라를 열 수 없습니다. 사파리에서 열어 주세요 (카카오톡이나 메일 앱 안에서 열면 막힙니다).");
      return;
    }
    get().then(function (st) {
      stream = st;
      video.muted = true;
      video.setAttribute("playsinline", "");
      video.setAttribute("muted", "");
      try { video.srcObject = st; } catch (e) { try { video.src = URL.createObjectURL(st); } catch (e2) {} }

      var tracks = st.getVideoTracks();
      if (tracks[0] && tracks[0].addEventListener) tracks[0].addEventListener("ended", stop);

      var play = video.play();
      if (play && play.catch) play.catch(function () { /* 아래 기다리기에서 다시 잡는다 */ });

      show(true);
      sent = 0; fails = 0; t0 = Date.now();
      say("보내는 중입니다. 이 화면은 끄지 말고 그대로 두세요.");
      keepAwake();
      stats();

      // 사진 크기를 알 수 있을 때까지 기다렸다가 보내기 시작한다.
      var waited = 0;
      (function wait() {
        if (stopped) return;
        if (video.videoWidth) { tick(); return; }
        waited += 200;
        if (waited > 6000) err("카메라 화면이 뜨지 않습니다. 화면을 한 번 눌러 보세요.");
        setTimeout(wait, 200);
      })();
    }, function (e) {
      say("");
      var name = e && e.name ? e.name : "";
      if (name === "NotAllowedError" || name === "SecurityError") {
        err("카메라가 막혀 있습니다. 주소창 왼쪽 단추를 눌러 웹 사이트 설정에서 카메라를 허용으로 바꾸고 새로고침해 주세요.");
      } else if (name === "NotFoundError" || name === "OverconstrainedError") {
        err("쓸 수 있는 카메라를 찾지 못했습니다.");
      } else {
        err("카메라를 열지 못했습니다: " + (e && e.message ? e.message : (name || e)));
      }
    });
  }

  function startCam() {
    run(function () {
      return navigator.mediaDevices
        .getUserMedia({ video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 } }, audio: false })
        .catch(function () { return navigator.mediaDevices.getUserMedia({ video: true, audio: false }); });
    });
  }

  function startScreen() {
    run(function () { return navigator.mediaDevices.getDisplayMedia({ video: true, audio: false }); });
  }

  function boot() {
    video = el("gsVideo"); canvas = el("gsCanvas");
    btnCam = el("gsCam"); btnScr = el("gsScreen"); btnStop = el("gsStop");
    sLine = el("gsSay"); eLine = el("gsErr"); dLine = el("gsStat"); hint = el("gsHint");
    if (!video || !btnCam) return;

    try {
      var q = (location.search || "").match(/[?&]room=([^&]*)/);
      if (q && q[1]) room = decodeURIComponent(q[1]).replace(/\s+/g, "").slice(0, 40) || "cam";
    } catch (e) {}

    btnCam.onclick = startCam;
    if (btnScr) btnScr.onclick = startScreen;
    if (btnStop) btnStop.onclick = stop;

    show(false);
    say("아래 카메라 켜기를 눌러 주세요.");
    stats();

    // 다른 앱에 갔다 오면 사파리가 잠시 멈춰 세운다. 돌아오면 다시 이어 간다.
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden && !stopped) {
        flight = 0;
        if (!timer) timer = setTimeout(tick, 100);
        if (video.paused) { try { video.play(); } catch (e) {} }
        keepAwake();
      }
    });
    window.addEventListener("pagehide", stop);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
