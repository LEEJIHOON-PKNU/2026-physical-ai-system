/* GroundingSense 웹 설정 도구: 화면 + Web Bluetooth 연결
 * 전부 웹에서 동작한다(설치·로컬 서버 없음). 브라우저는 랩탑의 블루투스만 빌려 쓴다.
 * 노트북(랩탑) 크롬/엣지 전용. 모바일 브라우저는 Web Bluetooth 가 없어서 아이폰은 GroundingCare 앱을 쓴다.
 * (프로토콜 구현은 gsprov.js)
 */
'use strict';

const SVC = '021a9004-0382-4aea-bff4-6b3f1c5adfb4'; // 허브 펌웨어 hub_prov.cpp 의 서비스 UUID
const POP = 'grounding';                            // 기기 비밀문구 (허브와 동일)
const NEEDED = ['prov-session', 'prov-scan', 'prov-config'];

const $ = (id) => document.getElementById(id);
let gDevice = null, gSession = null, gChosen = null, gBusy = false;

// ---------- BLE 전송: 특성의 0x2901 설명자(엔드포인트 이름)로 매핑, 쓰고-읽기 ----------
async function bleConnect(onStep) {
  onStep('블루투스 창에서 <b>PROV_GroundingSense</b> 를 고르세요…');
  gDevice = await navigator.bluetooth.requestDevice({
    filters: [{ namePrefix: 'PROV_' }],
    optionalServices: [SVC],
  });
  gDevice.addEventListener('gattserverdisconnected', onDisconnected);
  onStep('허브에 연결하는 중…');
  const server = await gDevice.gatt.connect();
  const svc = await server.getPrimaryService(SVC);
  const chars = await svc.getCharacteristics();
  const eps = {};
  for (const c of chars) {
    try {
      const d = await c.getDescriptor(0x2901);        // Characteristic User Description = 엔드포인트 이름
      const name = new TextDecoder().decode(await d.readValue()).toLowerCase().replace(/\0+$/, '');
      eps[name] = c;
    } catch (e) { /* 이름 없는 특성은 무시 */ }
  }
  for (const n of NEEDED) if (!eps[n]) throw new Error('허브에서 ' + n + ' 통로를 못 찾았어요. 허브 전원을 뽑았다 다시 꽂고 재시도해 주세요.');

  // GATT 는 한 번에 한 작업만 한다. 순서 보장 큐
  let q = Promise.resolve();
  const send = (ep, bytes) => {
    q = q.then(async () => {
      const c = eps[ep];
      await c.writeValueWithResponse(bytes);
      const v = await c.readValue();
      return new Uint8Array(v.buffer, v.byteOffset, v.byteLength);
    });
    return q;
  };
  return send;
}

function onDisconnected() {
  // Wi-Fi 연결이 끝나면 허브가 스스로 블루투스를 끈다 → 성공 화면이 이미 떠 있으면 정상
  if ($('done').style.display === 'block') return;
  if (gBusy) return; // 진행 중 끊김은 각 단계의 catch 가 처리
  setStep(1);
  toast('허브와의 블루투스가 끊겼어요. 다시 [1. 허브 찾기]를 눌러 주세요.');
}

// ---------- 화면 ----------
function setStep(n) {
  for (let i = 1; i <= 3; i++) {
    $('card' + i).classList.toggle('active', i === n);
    $('card' + i).classList.toggle('done-card', i < n);
  }
}
function toast(msg, ok) {
  const t = $('toast');
  t.innerHTML = msg;
  t.className = 'toast show' + (ok ? ' ok' : '');
  clearTimeout(t._h);
  t._h = setTimeout(() => { t.className = 'toast'; }, 6000);
}
function busy(id, on, labelWhenOff) {
  const b = $(id);
  b.disabled = on;
  if (on) { b.dataset.label = b.textContent; b.innerHTML = '<span class="spin"></span> 진행 중…'; }
  else b.textContent = labelWhenOff || b.dataset.label || b.textContent;
}
function bars(rssi) { // 신호 세기를 눈으로
  const n = rssi >= -55 ? 4 : rssi >= -67 ? 3 : rssi >= -75 ? 2 : 1;
  return '<span class="bars">' + [1, 2, 3, 4].map(i =>
    `<i style="height:${3 + i * 3}px" class="${i <= n ? 'on' : ''}"></i>`).join('') + '</span>';
}

// 1단계: 허브 찾기 + 목록
async function findHub() {
  if (!navigator.bluetooth) { toast('이 브라우저에는 블루투스 기능이 없어요. <b>Chrome</b> 또는 <b>Edge</b>로 열어 주세요.'); return; }
  gBusy = true; busy('btnFind', true);
  try {
    const send = await bleConnect((m) => toast(m, true));
    gSession = new GSProv.Session(send, POP);
    toast('허브 확인 중…', true);
    await gSession.version();          // 없어도 무방. 살아 있는지 확인용
    await gSession.handshake();        // 암호 세션 (PoP 'grounding')
    setStep(2);
    await refreshList();
  } catch (e) {
    if (e.name === 'NotFoundError') toast('창을 닫으셨어요. 목록에 허브가 안 보이면: 허브 전원을 꽂고 1분 기다린 뒤 다시 눌러 주세요.');
    else toast('연결 실패: ' + e.message + '<br>허브 전원을 뽑았다 꽂고 다시 시도해 주세요.');
    try { gDevice?.gatt?.disconnect(); } catch (_) {}
  } finally { gBusy = false; busy('btnFind', false); }
}

async function refreshList() {
  gBusy = true; busy('btnRescan', true);
  $('aplist').innerHTML = '<div class="hint">허브가 주변 Wi-Fi를 살펴보는 중… (약 5초)</div>';
  try {
    const aps = await gSession.scanWifi();
    if (!aps.length) { $('aplist').innerHTML = '<div class="hint">아무것도 못 찾았어요. 공유기가 켜져 있는지 확인하고 [다시 찾기]를 눌러 주세요.<br>※ 허브는 <b>2.4 GHz</b> Wi-Fi만 보여요.</div>'; return; }
    $('aplist').innerHTML = '';
    for (const ap of aps) {
      const row = document.createElement('button');
      row.className = 'ap';
      row.innerHTML = `${bars(ap.rssi)} <span class="ssid"></span> <span class="lock">${ap.open ? '' : '🔒'}</span>`;
      row.querySelector('.ssid').textContent = ap.ssid;   // SSID는 텍스트로만 (스크립트 삽입 방지)
      row.onclick = () => chooseAp(ap);
      $('aplist').appendChild(row);
    }
  } catch (e) {
    $('aplist').innerHTML = '';
    toast('Wi-Fi 목록을 못 받았어요: ' + e.message);
  } finally { gBusy = false; busy('btnRescan', false); }
}

// 2단계 → 3단계: 선택 + 비밀번호
function chooseAp(ap) {
  gChosen = ap;
  $('chosenName').textContent = ap.ssid;
  $('pwWrap').style.display = ap.open ? 'none' : 'block';
  $('pw').value = '';
  setStep(3);
  if (!ap.open) $('pw').focus();
}

async function connectWifi() {
  const pass = gChosen.open ? '' : $('pw').value;
  if (!gChosen.open && pass.length < 8) { toast('Wi-Fi 비밀번호는 8자 이상이에요.'); return; }
  gBusy = true; busy('btnGo', true);
  $('progress').style.display = 'block';
  $('progressText').textContent = '허브에 Wi-Fi 정보를 보내는 중…';
  try {
    await gSession.setWifi(gChosen.ssid, pass);
    $('progressText').textContent = '허브가 "' + gChosen.ssid + '" 에 연결하는 중… (최대 30초)';
    let last = { state: 'connecting' };
    for (let i = 0; i < 15; i++) {
      await new Promise(r => setTimeout(r, 2000));
      try { last = await gSession.wifiStatus(); }
      catch (e) { // 성공 직후 허브가 블루투스를 끄면서 끊길 수 있다
        if (!gDevice?.gatt?.connected) { last = { state: 'maybe' }; break; }
        throw e;
      }
      if (last.state === 'connected' || last.state === 'failed') break;
    }
    if (last.state === 'connected') return success(last.ip);
    if (last.state === 'maybe') return success(null);
    if (last.state === 'failed') {
      $('progress').style.display = 'none';
      toast('연결 실패: ' + last.reason + '<br>비밀번호를 다시 확인하고 시도해 주세요.');
      return;
    }
    $('progress').style.display = 'none';
    toast('시간이 걸리네요. 공유기가 2.4 GHz인지 확인 후 다시 시도해 주세요.');
  } catch (e) {
    $('progress').style.display = 'none';
    toast('실패: ' + e.message);
  } finally { gBusy = false; busy('btnGo', false); }
}

function success(ip) {
  $('progress').style.display = 'none';
  for (let i = 1; i <= 3; i++) $('card' + i).style.display = 'none';
  $('done').style.display = 'block';
  $('openHelp').style.display = 'block';
  if (ip) {
    localStorage.setItem('gs_hub_ip', ip);
    $('hubLink').href = 'http://' + ip;
    $('hubLink').textContent = 'http://' + ip + ' 허브 화면 열기';
    $('doneIp').innerHTML = '허브 주소: <b>http://' + ip + '</b> <span class="hint">(이 노트북도 같은 Wi-Fi에 있어야 열려요)</span>';
  } else {
    // 허브가 Wi-Fi 에 붙자마자 블루투스를 끊으면 주소를 못 받는다.  전에 쓴 주소가 있으면
    // 그걸 먼저 권하고, 없으면 mDNS 이름을 준다.  둘 다 안 되면 아래 '화면이 안 열려요'.
    var prev = localStorage.getItem('gs_hub_ip');
    if (prev) {
      $('hubLink').href = 'http://' + prev;
      $('hubLink').textContent = 'http://' + prev + ' 허브 화면 열기';
      $('doneIp').innerHTML = '허브가 연결을 마치고 블루투스를 껐어요. 전에 쓰던 주소 <b>' + prev + '</b> 로 열어 봅니다. 주소가 바뀌었으면 아래 "화면이 안 열려요"를 펼치세요.';
    } else {
      $('hubLink').href = 'http://groundingsense.local';
      $('hubLink').textContent = '허브 화면 열기 (groundingsense.local)';
      $('doneIp').innerHTML = '허브가 연결을 마치고 블루투스를 껐어요. 같은 Wi-Fi의 노트북에서 아래 주소로 열립니다. 안 열리면 아래 "화면이 안 열려요"를 펼치세요.';
    }
  }
  try { gDevice?.gatt?.disconnect(); } catch (_) {}
}

function resetAll() {
  try { gDevice?.gatt?.disconnect(); } catch (_) {}
  gDevice = gSession = gChosen = null;
  $('done').style.display = 'none';
  for (let i = 1; i <= 3; i++) $('card' + i).style.display = 'block';
  $('aplist').innerHTML = '';
  setStep(1);
}

// 시작
window.addEventListener('DOMContentLoaded', () => {
  $('btnFind').onclick = findHub;
  $('btnRescan').onclick = refreshList;
  $('btnGo').onclick = connectWifi;
  $('btnAgain').onclick = resetAll;
  $('btnBack').onclick = () => setStep(2);
  $('btnManual').onclick = () => {
    const v = ($('manualIp').value || '').trim().replace(/^https?:\/\//, '').replace(/\/+$/, '');
    if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(v)) { toast('주소를 192.168.0.42 처럼 숫자 네 마디로 넣어 주세요.'); return; }
    localStorage.setItem('gs_hub_ip', v);
    $('hubLink').href = 'http://' + v;
    $('hubLink').textContent = 'http://' + v + ' 허브 화면 열기';
    toast('주소를 저장했어요. 위의 [허브 화면 열기]를 눌러 보세요.', true);
    window.open('http://' + v, '_blank');
  };
  $('pw').addEventListener('keydown', (e) => { if (e.key === 'Enter') connectWifi(); });
  $('pwShow').onclick = () => { $('pw').type = $('pw').type === 'password' ? 'text' : 'password'; };
  setStep(1);

  const lastIp = localStorage.getItem('gs_hub_ip');
  if (lastIp) {
    $('lastHub').style.display = 'block';
    $('lastHubLink').href = 'http://' + lastIp;
    $('lastHubLink').textContent = 'http://' + lastIp;
  }
  const mobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
  if (mobile) {
    $('noBt').style.display = 'block';
    $('noBt').innerHTML = '이 페이지는 <b>노트북(랩탑) 전용</b>이에요. 휴대폰 브라우저에는 블루투스 기능이 없어요.<br>아이폰에서는 <b>GroundingCare 앱</b>으로 똑같이 할 수 있어요.';
  } else if (!navigator.bluetooth) {
    $('noBt').style.display = 'block';
  } else if (!isSecureContext) {
    $('noBt').style.display = 'block';
    $('noBt').innerHTML = '주소가 <b>https</b>(또는 localhost)여야 블루투스를 쓸 수 있어요. 팀 링크로 다시 열어 주세요.';
  }
});
