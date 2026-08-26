// 웹 푸시(VAPID). 브라우저·홈화면에 설치한 앱이 꺼져 있어도 잠금화면에 경보가 뜬다.
//
// 키는 환경변수 VAPID_PUBLIC_KEY / VAPID_PRIVATE_KEY 가 있으면 그것을 쓰고,
// 없으면 한 번 만들어 DB(kv)에 넣어 둔다. 배포본에서는 환경변수로 고정해야
// 서버를 다시 띄워도 이미 등록된 구독이 살아 있다.
import webpush from "web-push";
import { all, kvGet, kvSet, now, run, Sub } from "./db";

export type PushBody = {
  type: "fall" | "emergency" | "status" | "test" | "offline";
  title: string;
  body: string;
  alert?: string;
  checkin?: string;          // 잠금화면에서 바로 "괜찮아요" 를 누를 수 있게
  status?: string;
  url?: string;
  siren?: boolean;
  t: number;
};

let ready = false;

export function vapidPublicKey(): string {
  ensure();
  return process.env.VAPID_PUBLIC_KEY || kvGet("vapid_public") || "";
}

function ensure() {
  if (ready) return;
  let pub = process.env.VAPID_PUBLIC_KEY || "";
  let priv = process.env.VAPID_PRIVATE_KEY || "";
  if (!pub || !priv) {
    pub = kvGet("vapid_public") || "";
    priv = kvGet("vapid_private") || "";
  }
  if (!pub || !priv) {
    const keys = webpush.generateVAPIDKeys();
    pub = keys.publicKey; priv = keys.privateKey;
    kvSet("vapid_public", pub); kvSet("vapid_private", priv);
  }
  webpush.setVapidDetails(process.env.VAPID_SUBJECT || "mailto:grounding@pknu.ac.kr", pub, priv);
  ready = true;
}

export function saveSubscription(member: string, sub: { endpoint: string; keys: { p256dh: string; auth: string } }, ua = "") {
  run(`INSERT INTO subs(id,member,endpoint,p256dh,auth,ua,created,last_ok,fails)
       VALUES(?,?,?,?,?,?,?,0,0)
       ON CONFLICT(endpoint) DO UPDATE SET member=excluded.member, p256dh=excluded.p256dh,
         auth=excluded.auth, ua=excluded.ua, fails=0`,
      "s_" + Math.random().toString(36).slice(2, 11), member, sub.endpoint, sub.keys.p256dh, sub.keys.auth, ua.slice(0, 200), now());
}

export function dropSubscription(endpoint: string) {
  run("DELETE FROM subs WHERE endpoint=?", endpoint);
}

/** 회원의 모든 기기로 보낸다. severity 가 critical 이면 즉시 전달(urgency high). */
export async function pushToMember(member: string, body: PushBody, critical = false): Promise<{ sent: number; gone: number }> {
  ensure();
  const subs = all<Sub>("SELECT * FROM subs WHERE member=?", member);
  const payload = JSON.stringify(body);
  let sent = 0, gone = 0;
  await Promise.all(subs.map(async (s) => {
    try {
      await webpush.sendNotification(
        { endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } },
        payload,
        { TTL: critical ? 300 : 3600, urgency: critical ? "high" : "normal" },
      );
      run("UPDATE subs SET last_ok=?, fails=0 WHERE endpoint=?", now(), s.endpoint);
      sent++;
    } catch (e) {
      const code = (e as { statusCode?: number }).statusCode ?? 0;
      if (code === 404 || code === 410) { dropSubscription(s.endpoint); gone++; }
      else run("UPDATE subs SET fails=fails+1 WHERE endpoint=?", s.endpoint);
    }
  }));
  return { sent, gone };
}

/** ntfy 는 보조 경로다. 웹 푸시가 막힌 기기(구형 iOS, 알림 거부)에서도 소리가 나게 한다. */
export async function pushNtfy(topic: string, title: string, message: string, critical: boolean) {
  if (!topic) return false;
  try {
    const r = await fetch("https://ntfy.sh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic, title, message,
        priority: critical ? 5 : 3,
        tags: [critical ? "rotating_light" : "information_source"],
      }),
    });
    return r.ok;
  } catch { return false; }
}
