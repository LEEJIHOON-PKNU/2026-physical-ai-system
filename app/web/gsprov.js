/* GroundingSense 웹 설정 도구 — 허브 BLE 프로비저닝 프로토콜 (Espressif network_provisioning, Security1)
 *
 * 이 파일은 브라우저(Web Bluetooth)와 Node(검증 테스트) 양쪽에서 그대로 동작한다.
 * 전송(transport)은 바깥에서 주입한다: send(endpointName, Uint8Array) -> Promise<Uint8Array>
 *
 * 프로토콜 요약 (esp_prov 도구와 바이트 단위로 동일):
 *   proto-ver    : 평문 '---' -> JSON(기능 목록)
 *   prov-session : Security1 3-왕복 (X25519 키교환 + SHA256(PoP) XOR + AES-CTR 검증)
 *   prov-scan    : (암호화) 허브가 보는 Wi-Fi 목록
 *   prov-config  : (암호화) Wi-Fi 저장/적용/상태 확인
 */
(function (root, factory) {
  if (typeof module !== 'undefined' && module.exports) module.exports = factory();
  else root.GSProv = factory();
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  const subtle = (typeof crypto !== 'undefined' ? crypto : require('crypto').webcrypto).subtle;
  const rand = (n) => { const b = new Uint8Array(n); (typeof crypto !== 'undefined' ? crypto : require('crypto').webcrypto).getRandomValues(b); return b; };

  // ---------- 바이트 도우미 ----------
  const te = new TextEncoder(), td = new TextDecoder();
  function cat(...arrs) {
    let n = 0; for (const a of arrs) n += a.length;
    const out = new Uint8Array(n); let o = 0;
    for (const a of arrs) { out.set(a, o); o += a.length; }
    return out;
  }
  const utf8 = (s) => te.encode(s);
  const str = (b) => td.decode(b);
  const hex = (b) => Array.from(b, x => x.toString(16).padStart(2, '0')).join('');
  function eq(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a[i] ^ b[i]; return d === 0; }

  // ---------- protobuf (필요한 만큼만: varint + length-delimited) ----------
  function pbVarint(n) {
    let x = BigInt(n), out = [];
    if (x < 0n) x = BigInt.asUintN(64, x);              // 음수 int32/64 → 2의 보수 64비트
    do { const d = Number(x & 0x7fn); x >>= 7n; out.push(x ? d | 0x80 : d); } while (x);
    return Uint8Array.from(out);
  }
  const pbKey = (f, w) => pbVarint((f << 3) | w);
  const pbLd = (f, bytes) => cat(pbKey(f, 2), pbVarint(bytes.length), bytes);
  const pbUint = (f, n) => (Number(n) === 0 ? new Uint8Array(0) : cat(pbKey(f, 0), pbVarint(n))); // proto3: 0은 생략
  function readVarint(buf, i) {
    let x = 0n, s = 0n;
    for (;;) {
      if (i >= buf.length) throw new Error('protobuf: varint가 잘렸어요');
      const b = buf[i++]; x |= BigInt(b & 0x7f) << s; if (!(b & 0x80)) return [x, i]; s += 7n;
    }
  }
  // 필드 번호 -> 값 목록(map). wire0은 BigInt, wire2는 Uint8Array.
  function pbParse(buf) {
    const out = new Map(); let i = 0;
    const push = (f, v) => { if (!out.has(f)) out.set(f, []); out.get(f).push(v); };
    while (i < buf.length) {
      let tag; [tag, i] = readVarint(buf, i);
      const f = Number(tag >> 3n), w = Number(tag & 7n);
      if (w === 0) { let v; [v, i] = readVarint(buf, i); push(f, v); }
      else if (w === 2) { let len; [len, i] = readVarint(buf, i); const l = Number(len); if (i + l > buf.length) throw new Error('protobuf: 길이 초과'); push(f, buf.slice(i, i + l)); i += l; }
      else if (w === 5) { push(f, buf.slice(i, i + 4)); i += 4; }
      else if (w === 1) { push(f, buf.slice(i, i + 8)); i += 8; }
      else throw new Error('protobuf: 모르는 wire type ' + w);
    }
    return out;
  }
  const mGet = (m, f) => (m.has(f) ? m.get(f)[0] : null);
  const mUint = (m, f) => Number(mGet(m, f) ?? 0n);
  const mInt32 = (m, f) => Number(BigInt.asIntN(64, mGet(m, f) ?? 0n));
  const mBytes = (m, f) => mGet(m, f) || new Uint8Array(0);

  // ---------- X25519 (TweetNaCl scalarmult — 퍼블릭 도메인 구현) ----------
  function gf(init) { const r = new Float64Array(16); if (init) for (let i = 0; i < init.length; i++) r[i] = init[i]; return r; }
  const _121665 = gf([0xdb41, 1]);
  function car25519(o) { let c = 1; for (let i = 0; i < 16; i++) { const v = o[i] + c + 65535; c = Math.floor(v / 65536); o[i] = v - c * 65536; } o[0] += c - 1 + 37 * (c - 1); }
  function sel25519(p, q, b) { const c = ~(b - 1); for (let i = 0; i < 16; i++) { const t = c & (p[i] ^ q[i]); p[i] ^= t; q[i] ^= t; } }
  function pack25519(o, n) {
    const m = gf(), t = gf();
    for (let i = 0; i < 16; i++) t[i] = n[i];
    car25519(t); car25519(t); car25519(t);
    for (let j = 0; j < 2; j++) {
      m[0] = t[0] - 0xffed;
      for (let i = 1; i < 15; i++) { m[i] = t[i] - 0xffff - ((m[i - 1] >> 16) & 1); m[i - 1] &= 0xffff; }
      m[15] = t[15] - 0x7fff - ((m[14] >> 16) & 1);
      const b = (m[15] >> 16) & 1; m[14] &= 0xffff; sel25519(t, m, 1 - b);
    }
    for (let i = 0; i < 16; i++) { o[2 * i] = t[i] & 0xff; o[2 * i + 1] = t[i] >> 8; }
  }
  function unpack25519(o, n) { for (let i = 0; i < 16; i++) o[i] = n[2 * i] + (n[2 * i + 1] << 8); o[15] &= 0x7fff; }
  function A(o, a, b) { for (let i = 0; i < 16; i++) o[i] = a[i] + b[i]; }
  function Z(o, a, b) { for (let i = 0; i < 16; i++) o[i] = a[i] - b[i]; }
  function M(o, a, b) {
    const t = new Float64Array(31);
    for (let i = 0; i < 16; i++) for (let j = 0; j < 16; j++) t[i + j] += a[i] * b[j];
    for (let i = 0; i < 15; i++) t[i] += 38 * t[i + 16];
    for (let i = 0; i < 16; i++) o[i] = t[i];
    car25519(o); car25519(o);
  }
  function S(o, a) { M(o, a, a); }
  function inv25519(o, i0) {
    const c = gf();
    for (let a = 0; a < 16; a++) c[a] = i0[a];
    for (let a = 253; a >= 0; a--) { S(c, c); if (a !== 2 && a !== 4) M(c, c, i0); }
    for (let a = 0; a < 16; a++) o[a] = c[a];
  }
  function scalarMult(n, p) {
    const z = new Uint8Array(32), x = new Float64Array(80), q = new Uint8Array(32);
    const a = gf(), b = gf(), c = gf(), d = gf(), e = gf(), f = gf();
    for (let i = 0; i < 31; i++) z[i] = n[i];
    z[31] = (n[31] & 127) | 64; z[0] &= 248;
    unpack25519(x, p);
    for (let i = 0; i < 16; i++) { b[i] = x[i]; d[i] = a[i] = c[i] = 0; }
    a[0] = d[0] = 1;
    for (let i = 254; i >= 0; --i) {
      const r = (z[i >>> 3] >>> (i & 7)) & 1;
      sel25519(a, b, r); sel25519(c, d, r);
      A(e, a, c); Z(a, a, c); A(c, b, d); Z(b, b, d);
      S(d, e); S(f, a); M(a, c, a); M(c, b, e);
      A(e, a, c); Z(a, a, c); S(b, a); Z(c, d, f);
      M(a, c, _121665); A(a, a, d); M(c, c, a);
      M(a, d, f); M(d, b, x); S(b, e);
      sel25519(a, b, r); sel25519(c, d, r);
    }
    for (let i = 0; i < 16; i++) { x[i + 16] = a[i]; x[i + 32] = c[i]; x[i + 48] = b[i]; x[i + 64] = d[i]; }
    const x32 = x.subarray(32), x16 = x.subarray(16);
    inv25519(x32, x32); M(x16, x16, x32); pack25519(q, x16);
    return q;
  }
  const BASE = (() => { const b = new Uint8Array(32); b[0] = 9; return b; })();
  const scalarMultBase = (n) => scalarMult(n, BASE);

  // ---------- AES-CTR 연속 스트림 (세션 내내 keystream이 이어진다 — 요청/응답 공용) ----------
  class CtrStream {
    constructor() { this.key = null; this.counter = null; this.cache = new Uint8Array(0); this.cacheOff = 0; }
    async init(keyBytes, iv16) {
      this.key = await subtle.importKey('raw', keyBytes, { name: 'AES-CTR' }, false, ['encrypt']);
      this.counter = new Uint8Array(iv16);
    }
    _bump(blocks) { // counter += blocks (128비트 big-endian)
      let carry = blocks;
      for (let i = 15; i >= 0 && carry > 0; i--) { const v = this.counter[i] + (carry & 0xff); this.counter[i] = v & 0xff; carry = (carry >>> 8) + (v >>> 8); }
    }
    async process(data) {
      const out = new Uint8Array(data.length); let o = 0;
      while (o < data.length) {
        if (this.cacheOff < this.cache.length) { out[o] = data[o] ^ this.cache[this.cacheOff++]; o++; continue; }
        const need = data.length - o, blocks = Math.ceil(need / 16);
        const ks = new Uint8Array(await subtle.encrypt({ name: 'AES-CTR', counter: this.counter, length: 128 }, this.key, new Uint8Array(blocks * 16)));
        const whole = Math.floor(need / 16);
        this._bump(whole);
        for (let i = 0; i < whole * 16; i++) { out[o] = data[o] ^ ks[i]; o++; }
        if (need % 16) { this.cache = ks.slice(whole * 16); this.cacheOff = 0; this._bump(1); }
      }
      return out;
    }
  }

  // ---------- Security1 세션 + Wi-Fi 명령 ----------
  // 필드 번호 근거: esp-idf protocomm(session/sec1) + network_provisioning(network_scan/network_config) .proto
  const Status = ['Success', 'InvalidSecScheme', 'InvalidProto', 'TooManySessions', 'InvalidArgument', 'InternalError', 'CryptoError', 'InvalidSession'];
  const AUTH = ['열림(비밀번호 없음)', 'WEP', 'WPA', 'WPA2', 'WPA/WPA2', 'WPA2-기업용', 'WPA3', 'WPA2/WPA3'];

  class Session {
    // send: (endpointName, Uint8Array) => Promise<Uint8Array>
    constructor(send, pop) { this.send = send; this.pop = pop; this.ctr = new CtrStream(); }

    async version() { // 실패해도 치명적이지 않다 — JSON 또는 null
      try { const r = str(await this.send('proto-ver', utf8('---'))); return JSON.parse(r); }
      catch (e) { return null; }
    }

    async handshake() {
      const priv = rand(32), pub = scalarMultBase(priv);
      // SessionCmd0 { client_pubkey } / SessionData { sec_ver=1(f2), sec1(f11) { sc0(f20) } }
      const cmd0 = cat(pbUint(2, 1), pbLd(11, pbLd(20, pbLd(1, pub))));
      const r0 = pbParse(mBytes(pbParse(mBytes(pbParse(await this.send('prov-session', cmd0)), 11)), 21));
      const st0 = mUint(r0, 1);
      if (st0 !== 0) throw new Error('세션 시작 거절: ' + (Status[st0] || st0));
      const devPub = mBytes(r0, 2), devRand = mBytes(r0, 3);
      if (devPub.length !== 32 || devRand.length !== 16) throw new Error('허브 응답 형식이 이상해요 (pubkey ' + devPub.length + 'B, random ' + devRand.length + 'B)');

      let shared = scalarMult(priv, devPub);
      if (this.pop && this.pop.length) {
        const d = new Uint8Array(await subtle.digest('SHA-256', utf8(this.pop)));
        shared = shared.map((v, i) => v ^ d[i]);
      }
      await this.ctr.init(shared, devRand);

      // SessionCmd1 { client_verify_data = AES(device_pubkey) } — 서로의 공개키를 암호화해 주고받아 검증
      const cv = await this.ctr.process(devPub);
      const cmd1 = cat(pbUint(2, 1), pbLd(11, cat(pbUint(1, 2), pbLd(22, pbLd(2, cv)))));
      const r1 = pbParse(mBytes(pbParse(mBytes(pbParse(await this.send('prov-session', cmd1)), 11)), 23));
      const st1 = mUint(r1, 1);
      if (st1 !== 0) throw new Error('PoP 검증 실패: ' + (Status[st1] || st1));
      const dv = await this.ctr.process(mBytes(r1, 3));
      if (!eq(dv, pub)) throw new Error('허브 검증 실패 — PoP(기기 비밀문구)가 다른 것 같아요');
      return true;
    }

    async _req(ep, plain) {
      const resp = await this.send(ep, await this.ctr.process(plain));
      return pbParse(await this.ctr.process(resp));
    }

    // 허브가 주변에서 보는 Wi-Fi 목록. [{ssid, rssi, channel, auth, authName, open}] 신호 세기순.
    async scanWifi(onProgress) {
      if (onProgress) onProgress('허브가 주변 Wi-Fi를 살펴보는 중… (약 5초)');
      // CmdScanWifiStart{blocking=true} (msg=0 생략) -> 블로킹이라 스캔이 끝난 뒤 응답이 온다
      let m = await this._req('prov-scan', pbLd(10, pbUint(1, 1)));
      let st = mUint(m, 2); if (st !== 0) throw new Error('스캔 시작 실패: ' + (Status[st] || st));
      // CmdScanWifiStatus{} (msg=2)
      m = await this._req('prov-scan', cat(pbUint(1, 2), pbLd(12, new Uint8Array(0))));
      st = mUint(m, 2); if (st !== 0) throw new Error('스캔 상태 실패: ' + (Status[st] || st));
      const rs = pbParse(mBytes(m, 13));
      let count = mUint(rs, 2), index = 0;
      const out = [];
      while (count > 0) {
        const take = Math.min(count, 4);          // BLE 특성 값 256B 제한 → 4개씩
        // CmdScanWifiResult{start_index, count} (msg=4)
        m = await this._req('prov-scan', cat(pbUint(1, 4), pbLd(14, cat(pbUint(1, index), pbUint(2, take)))));
        st = mUint(m, 2); if (st !== 0) throw new Error('스캔 결과 실패: ' + (Status[st] || st));
        const entries = pbParse(mBytes(m, 15)).get(1) || [];
        for (const e of entries) {
          const em = pbParse(e);
          const auth = mUint(em, 5);
          out.push({ ssid: str(mBytes(em, 1)), channel: mUint(em, 2), rssi: mInt32(em, 3), bssid: hex(mBytes(em, 4)), auth, authName: AUTH[auth] || ('auth' + auth), open: auth === 0 });
        }
        index += take; count -= take;
      }
      // 같은 이름은 신호 제일 좋은 것 하나만
      const best = new Map();
      for (const ap of out) if (ap.ssid && (!best.has(ap.ssid) || best.get(ap.ssid).rssi < ap.rssi)) best.set(ap.ssid, ap);
      return [...best.values()].sort((a, b) => b.rssi - a.rssi);
    }

    async setWifi(ssid, pass) {
      // CmdSetWifiConfig{ssid, passphrase} (msg=2)
      let m = await this._req('prov-config', cat(pbUint(1, 2), pbLd(12, cat(pbLd(1, utf8(ssid)), pbLd(2, utf8(pass))))));
      let st = mUint(pbParse(mBytes(m, 13)), 1);
      if (st !== 0) throw new Error('Wi-Fi 저장 실패: ' + (Status[st] || st));
      // CmdApplyWifiConfig{} (msg=4)
      m = await this._req('prov-config', cat(pbUint(1, 4), pbLd(14, new Uint8Array(0))));
      st = mUint(pbParse(mBytes(m, 15)), 1);
      if (st !== 0) throw new Error('Wi-Fi 적용 실패: ' + (Status[st] || st));
      return true;
    }

    // {state:'connecting'|'connected'|'failed'|'disconnected', ip?, reason?}
    async wifiStatus() {
      const m = await this._req('prov-config', pbLd(10, new Uint8Array(0))); // CmdGetWifiStatus (msg=0 생략)
      const r = pbParse(mBytes(m, 11));
      const st = mUint(r, 1); if (st !== 0) throw new Error('상태 확인 실패: ' + (Status[st] || st));
      const sta = mUint(r, 2); // 0 Connected 1 Connecting 2 Disconnected 3 ConnectionFailed
      if (sta === 0) { const c = pbParse(mBytes(r, 11)); return { state: 'connected', ip: str(mBytes(c, 1)), channel: mUint(c, 5) }; }
      if (sta === 1) return { state: 'connecting' };
      if (sta === 3) {
        const reason = mUint(r, 10); // 0 AuthError 1 NetworkNotFound
        return { state: 'failed', reason: reason === 0 ? '비밀번호가 틀렸어요' : '그 이름의 Wi-Fi를 못 찾았어요 (2.4 GHz인지 확인)' };
      }
      return { state: 'disconnected' };
    }
  }

  return { Session, scalarMult, scalarMultBase, CtrStream, cat, utf8, str, hex, pbParse, pbLd, pbUint, mBytes, mUint };
}));
