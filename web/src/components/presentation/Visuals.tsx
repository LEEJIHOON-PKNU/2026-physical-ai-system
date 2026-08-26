"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { animate } from "animejs";
import styles from "./deck.module.css";

export function ArrowIcon({ direction = "right" }: { direction?: "left" | "right" }) {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" style={{ transform: direction === "left" ? "rotate(180deg)" : undefined }}>
      <path d="M4 12h15M14 7l5 5-5 5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function EyeOffIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 4.3A10.8 10.8 0 0 1 12 4c5 0 8.5 4.3 9.5 6-.45.78-1.43 2.2-2.9 3.5M6.2 6.2C4.3 7.5 3.1 9.3 2.5 10.4 3.5 12.1 7 16.4 12 16.4c.7 0 1.4-.1 2-.25" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function CameraIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 7.5h3l1.2-2h7.6l1.2 2h3v11H4z" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <circle cx="12" cy="13" r="3.1" fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function FullscreenIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M8.5 4H4v4.5M15.5 4H20v4.5M8.5 20H4v-4.5M15.5 20H20v-4.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function NotesIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const links = [
  "M105 120 C260 82 440 82 595 120", "M105 120 C258 162 438 238 595 330", "M105 120 C92 192 92 260 105 330",
  "M595 120 C440 82 260 82 105 120", "M595 120 C438 162 258 238 105 330", "M595 120 C608 192 608 260 595 330",
  "M105 330 C260 370 440 370 595 330", "M105 330 C258 288 438 212 595 120", "M105 330 C92 258 92 190 105 120",
  "M595 330 C440 370 260 370 105 330", "M595 330 C438 288 258 212 105 120", "M595 330 C608 258 608 190 595 120",
];

export function SignalField({ compact = false }: { compact?: boolean }) {
  const root = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!root.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => {
      gsap.fromTo(
        ".gs-link",
        { strokeDashoffset: 180, opacity: 0.08 },
        { strokeDashoffset: 0, opacity: 0.55, duration: 2.6, stagger: 0.08, ease: "sine.inOut", repeat: -1, yoyo: true },
      );
      gsap.to(".gs-presence", { scale: 1.035, transformOrigin: "50% 50%", duration: 2.2, ease: "sine.inOut", repeat: -1, yoyo: true });
    }, root);
    return () => ctx.revert();
  }, []);

  return (
    <svg ref={root} className={compact ? styles.signalFieldCompact : styles.signalField} viewBox="0 0 700 450" role="img" aria-label="네 개의 센서와 열두 방향 링크가 공간의 변화를 감지하는 그림">
      <rect x="42" y="34" width="616" height="382" rx="22" fill="none" stroke="currentColor" strokeOpacity=".2" />
      <path d="M280 34v98M430 318v98M42 225h118M540 225h118" fill="none" stroke="currentColor" strokeOpacity=".12" />
      {links.map((d, index) => <path className="gs-link" key={`${d}-${index}`} d={d} fill="none" stroke="var(--lime)" strokeWidth="1.15" strokeDasharray="8 11" />)}
      <g className="gs-presence">
        {[86, 67, 50, 34].map((rx, i) => <ellipse key={rx} cx="350" cy="226" rx={rx} ry={rx * 1.25} fill="none" stroke="var(--lime)" strokeOpacity={0.13 + i * 0.06} strokeWidth="1" />)}
        <circle cx="350" cy="192" r="10" fill="none" stroke="currentColor" strokeOpacity=".8" />
        <path d="M350 205c-18 0-26 22-22 48 3 23 11 42 22 42s19-19 22-42c4-26-4-48-22-48Z" fill="none" stroke="currentColor" strokeOpacity=".8" />
      </g>
      {[[105, 120], [595, 120], [105, 330], [595, 330]].map(([x, y], i) => (
        <g key={`${x}-${y}`} transform={`translate(${x} ${y})`}>
          {i === 0 && <circle r="29" fill="none" stroke="var(--lime)" strokeOpacity=".45" />}
          <rect x="-18" y="-18" width="36" height="36" rx="8" fill="#FFFFFF" stroke="currentColor" strokeOpacity=".75" />
          {[-6, -2, 2, 6].map((dx, bar) => <line key={dx} x1={dx} y1={bar % 2 ? -5 : -9} x2={dx} y2={bar % 2 ? 7 : 10} stroke="var(--lime)" strokeWidth="2" />)}
        </g>
      ))}
    </svg>
  );
}

type PeerPair = { sender: RTCPeerConnection; receiver: RTCPeerConnection };

export function CameraExperience() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const localStreamRef = useRef<MediaStream | null>(null);
  const remoteStreamRef = useRef<MediaStream | null>(null);
  const peerRef = useRef<PeerPair | null>(null);
  const [active, setActive] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const stop = useCallback(() => {
    localStreamRef.current?.getTracks().forEach((track) => track.stop());
    remoteStreamRef.current?.getTracks().forEach((track) => track.stop());
    peerRef.current?.sender.close();
    peerRef.current?.receiver.close();
    localStreamRef.current = null;
    remoteStreamRef.current = null;
    peerRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setActive(false);
    const shutter = document.querySelector<HTMLElement>("[data-camera-shutter]");
    if (shutter) animate(shutter, { scaleX: [0, 1], duration: 520, ease: "out(4)" });
  }, []);

  useEffect(() => stop, [stop]);

  const start = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof RTCPeerConnection === "undefined") {
      setError("이 브라우저에서는 카메라 시연을 지원하지 않습니다.");
      return;
    }
    setStarting(true);
    setError(null);
    try {
      const local = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 1280 } }, audio: false });
      const sender = new RTCPeerConnection();
      const receiver = new RTCPeerConnection();
      const remote = new MediaStream();
      sender.onicecandidate = (event) => { if (event.candidate) void receiver.addIceCandidate(event.candidate); };
      receiver.onicecandidate = (event) => { if (event.candidate) void sender.addIceCandidate(event.candidate); };
      receiver.ontrack = (event) => event.streams[0].getTracks().forEach((track) => remote.addTrack(track));
      local.getTracks().forEach((track) => sender.addTrack(track, local));
      const offer = await sender.createOffer();
      await sender.setLocalDescription(offer);
      await receiver.setRemoteDescription(offer);
      const answer = await receiver.createAnswer();
      await receiver.setLocalDescription(answer);
      await sender.setRemoteDescription(answer);
      localStreamRef.current = local;
      remoteStreamRef.current = remote;
      peerRef.current = { sender, receiver };
      if (videoRef.current) {
        videoRef.current.srcObject = remote;
        await videoRef.current.play();
      }
      setActive(true);
      animate("[data-camera-shutter]", { scaleX: [1, 0], duration: 620, ease: "inOut(4)" });
    } catch {
      setError("카메라 권한이 필요합니다. 권한을 거절해도 발표는 계속됩니다.");
      stop();
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className={styles.cameraExperience}>
      <div className={styles.cameraViewport}>
        <video ref={videoRef} className={styles.cameraVideo} muted playsInline />
        <div data-camera-shutter className={styles.cameraShutter}>
          <EyeOffIcon />
          <span>렌즈가 닫혀 있습니다</span>
        </div>
        {active && <div className={styles.recIndicator}><span /> LIVE · WEBRTC</div>}
        <div className={styles.cameraPrivacy}>브라우저 안에서만 연결 · 저장/전송 없음</div>
      </div>
      <div className={styles.cameraActions}>
        <button type="button" className={styles.textAction} onClick={active ? stop : start} disabled={starting}>
          {active ? <EyeOffIcon /> : <CameraIcon />}
          {starting ? "카메라 연결 중" : active ? "영상 지우기" : "카메라 켜보기"}
        </button>
        {error && <p className={styles.cameraError} role="status">{error}</p>}
      </div>
    </div>
  );
}
