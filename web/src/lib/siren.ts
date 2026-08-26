"use client";
// 사이트에서 나는 경보음. 낙상 상태가 되면 화면을 보고 있지 않아도 알아채게 한다.
// 파일을 받지 않고 그 자리에서 소리를 만든다(오디오 파일 로딩 실패가 없다).
let ctx: AudioContext | null = null;
let timer: ReturnType<typeof setInterval> | null = null;
let vib: ReturnType<typeof setInterval> | null = null;

function beep(at: number, freq: number, dur: number) {
  if (!ctx) return;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = "square";
  osc.frequency.setValueAtTime(freq, at);
  gain.gain.setValueAtTime(0, at);
  gain.gain.linearRampToValueAtTime(0.28, at + 0.02);
  gain.gain.setValueAtTime(0.28, at + dur - 0.04);
  gain.gain.linearRampToValueAtTime(0, at + dur);
  osc.connect(gain).connect(ctx.destination);
  osc.start(at);
  osc.stop(at + dur + 0.02);
}

export function sirenPlaying(): boolean {
  return timer !== null;
}

export function startSiren() {
  if (timer) return;
  try {
    ctx = ctx ?? new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)();
    void ctx.resume();
  } catch { return; }
  const cycle = () => {
    if (!ctx) return;
    const t0 = ctx.currentTime + 0.02;
    beep(t0, 880, 0.32);
    beep(t0 + 0.36, 660, 0.32);
  };
  cycle();
  timer = setInterval(cycle, 800);
  if (typeof navigator !== "undefined" && navigator.vibrate) {
    navigator.vibrate([400, 200, 400, 200, 400]);
    vib = setInterval(() => navigator.vibrate([400, 200, 400, 200, 400]), 2000);
  }
}

export function stopSiren() {
  if (timer) { clearInterval(timer); timer = null; }
  if (vib) { clearInterval(vib); vib = null; }
  if (typeof navigator !== "undefined" && navigator.vibrate) navigator.vibrate(0);
}

/** 사용자가 화면을 한 번 눌러야 브라우저가 소리를 허용한다. 로그인 직후 미리 열어 둔다. */
export function primeAudio() {
  try {
    ctx = ctx ?? new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)();
    void ctx.resume();
  } catch { /* 소리를 못 내도 화면 경보와 푸시는 그대로 간다 */ }
}
