"use client";
// 앱이 꺼져 있어도 잠금화면에 경보가 뜨게 하는 부분.
// 서비스 워커(public/sw.js)를 등록하고 웹 푸시 구독을 서버에 올린다.
//
// 아이폰은 사파리에서 "홈 화면에 추가" 로 설치한 뒤에만 푸시를 받을 수 있다(iOS 16.4+).
// 안드로이드 크롬과 데스크톱은 설치하지 않아도 받는다.
import { apiJson } from "./care";

export type PushState = "unsupported" | "need-install" | "default" | "granted" | "denied" | "error";

export function isStandalone(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia("(display-mode: standalone)").matches
    || (window.navigator as unknown as { standalone?: boolean }).standalone === true;
}

export function isIOS(): boolean {
  if (typeof navigator === "undefined") return false;
  return /iPad|iPhone|iPod/.test(navigator.userAgent)
    || (navigator.platform === "MacIntel" && (navigator as unknown as { maxTouchPoints: number }).maxTouchPoints > 1);
}

export function pushState(): PushState {
  if (typeof window === "undefined") return "unsupported";
  if (!("serviceWorker" in navigator)) return "unsupported";
  if (!("PushManager" in window) || !("Notification" in window)) {
    return isIOS() && !isStandalone() ? "need-install" : "unsupported";
  }
  return Notification.permission as PushState;
}

export async function registerServiceWorker(): Promise<ServiceWorkerRegistration | null> {
  if (!("serviceWorker" in navigator)) return null;
  try { return await navigator.serviceWorker.register("/sw.js", { scope: "/" }); } catch { return null; }
}

function urlBase64ToUint8Array(base64: string): Uint8Array {
  const padding = "=".repeat((4 - (base64.length % 4)) % 4);
  const raw = atob((base64 + padding).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i);
  return out;
}

/** 알림 권한을 받고 구독을 서버에 등록한다. 이미 되어 있으면 그대로 둔다. */
export async function enablePush(): Promise<{ ok: boolean; state: PushState; message?: string }> {
  const s = pushState();
  if (s === "unsupported") return { ok: false, state: s, message: "이 브라우저는 잠금화면 알림을 지원하지 않습니다." };
  if (s === "need-install") return { ok: false, state: s, message: "아이폰은 공유 버튼 → 홈 화면에 추가로 설치한 뒤 알림을 켤 수 있습니다." };
  if (s === "denied") return { ok: false, state: s, message: "알림이 차단되어 있습니다. 브라우저 설정에서 이 사이트의 알림을 허용해 주세요." };

  const perm = Notification.permission === "granted" ? "granted" : await Notification.requestPermission();
  if (perm !== "granted") return { ok: false, state: perm as PushState, message: "알림을 허용해야 경보를 받을 수 있습니다." };

  const reg = (await navigator.serviceWorker.getRegistration("/")) ?? (await registerServiceWorker());
  if (!reg) return { ok: false, state: "error", message: "서비스 워커를 등록하지 못했습니다." };
  await navigator.serviceWorker.ready;

  const { key } = await apiJson<{ key: string }>("/api/push/key");
  if (!key) return { ok: false, state: "error", message: "서버에 푸시 키가 없습니다." };

  let sub = await reg.pushManager.getSubscription();
  if (sub && sub.options.applicationServerKey) {
    const current = btoa(String.fromCharCode(...new Uint8Array(sub.options.applicationServerKey)))
      .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    if (current !== key) { await sub.unsubscribe(); sub = null; }
  }
  if (!sub) {
    sub = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(key) as BufferSource,
    });
  }
  await apiJson("/api/push/subscribe", { method: "POST", body: JSON.stringify(sub.toJSON()) });
  return { ok: true, state: "granted" };
}

export async function disablePush(): Promise<void> {
  const reg = await navigator.serviceWorker?.getRegistration("/");
  const sub = await reg?.pushManager.getSubscription();
  if (sub) {
    await apiJson("/api/push/subscribe", { method: "DELETE", body: JSON.stringify({ endpoint: sub.endpoint }) }).catch(() => {});
    await sub.unsubscribe();
  }
}

export async function hasSubscription(): Promise<boolean> {
  if (!("serviceWorker" in navigator)) return false;
  const reg = await navigator.serviceWorker.getRegistration("/");
  return !!(await reg?.pushManager.getSubscription());
}
