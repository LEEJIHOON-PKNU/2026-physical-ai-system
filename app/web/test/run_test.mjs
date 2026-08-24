// gsprov.js 전체 절차 검증 — device_sim.py(공식 pb2 + cryptography = '진짜 허브' 역할)와 대조.
// 실행:  PROTOCOMM_PY=<esp-idf>/components/protocomm/python NETPROV_PY=<network_provisioning>/python \
//        node app/web/test/run_test.mjs
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const GS = createRequire(import.meta.url)(join(here, '..', 'gsprov.js'));

let passed = 0;
function ok(cond, name) {
  if (!cond) { console.error('❌ FAIL: ' + name); process.exit(1); }
  passed++; console.log('✅ ' + name);
}
const hex = GS.hex;

// ---------- 0. X25519 RFC 7748 공개 시험 벡터 ----------
{
  const h2b = (s) => Uint8Array.from(s.match(/../g).map(x => parseInt(x, 16)));
  const k = h2b('a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4');
  const u = h2b('e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c');
  ok(hex(GS.scalarMult(k, u)) === 'c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552',
     'X25519 RFC7748 벡터 1');
  const a = h2b('77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a');
  ok(hex(GS.scalarMultBase(a)) === '8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a',
     'X25519 RFC7748 공개키 유도');
}

// ---------- 가짜 허브 프로세스 ----------
const sim = spawn('python3', [join(here, 'device_sim.py')], {
  env: process.env, stdio: ['pipe', 'pipe', 'inherit'],
});
const lines = createInterface({ input: sim.stdout });
const pending = [];
lines.on('line', (l) => pending.shift()?.(l.trim()));
const send = (ep, bytes) => new Promise((resolve, reject) => {
  pending.push((l) => resolve(Uint8Array.from(Buffer.from(l, 'hex'))));
  sim.stdin.write(ep + ' ' + Buffer.from(bytes).toString('hex') + '\n', (e) => e && reject(e));
});
sim.on('exit', (c) => { if (c !== 0) { console.error('device_sim died'); process.exit(1); } });

// ---------- 1~4. 실제 사용 순서 그대로 ----------
const s = new GS.Session(send, 'grounding');

const ver = await s.version();
ok(ver && ver.prov && ver.prov.cap.includes('wifi_scan'), 'proto-ver JSON');

await s.handshake();
ok(true, 'Security1 핸드셰이크 (X25519+PoP+AES-CTR 양방향 검증 — 파이썬 cryptography와 대조)');

const aps = await s.scanWifi();
ok(aps.length === 5, '스캔: 6개 중 중복 1개 제거 → 5개 (실제 ' + aps.length + ')');
ok(aps[0].ssid === '우리집 공유기' && aps[0].rssi === -58, '스캔: 한글 SSID + 음수 RSSI 파싱, 신호순 정렬');
ok(aps.find(a => a.ssid === 'Cafe_Free')?.open === true, '스캔: 열린 네트워크 표시');
ok(aps.find(a => a.ssid === 'KT_GiGA_TEST')?.channel === 1, '스캔: 채널 파싱');
ok(aps.every((a, i) => i === 0 || aps[i - 1].rssi >= a.rssi), '스캔: RSSI 내림차순');

await s.setWifi('우리집 공유기', 'pw12345678');
ok(true, 'Wi-Fi 저장 + 적용 (UTF-8 SSID 왕복)');

let st = await s.wifiStatus();
ok(st.state === 'connecting', '상태 1회차: 연결 중');
st = await s.wifiStatus();
ok(st.state === 'connecting', '상태 2회차: 연결 중');
st = await s.wifiStatus();
ok(st.state === 'connected' && st.ip === '192.168.0.77', '상태 3회차: 연결됨 + IP 파싱 (' + st.ip + ')');

// ---------- 5. 비밀번호 틀림 경로 (새 세션으로 재핸드셰이크) ----------
const s2 = new GS.Session(send, 'grounding');
await s2.handshake();
ok(true, '재핸드셰이크 (허브가 설정 모드로 남아 재시도 허용)');
await s2.setWifi('우리집 공유기', 'wrong-password');
st = await s2.wifiStatus();
ok(st.state === 'failed' && st.reason.includes('비밀번호'), '틀린 비밀번호 → 실패 이유 파싱 (' + st.reason + ')');

console.log('\n🎉 전부 통과 (' + passed + '개) — gsprov.js 는 실제 허브 프로토콜과 바이트 호환');
sim.stdin.end();
process.exit(0);
