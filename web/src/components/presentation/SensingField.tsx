"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./review.module.css";

// 방 네 귀퉁이의 노드. 뷰박스 700 x 460 기준.
const NODES = [
  { x: 96, y: 104 },
  { x: 604, y: 104 },
  { x: 96, y: 356 },
  { x: 604, y: 356 },
];

// 노드끼리 잇는 6개 선. 사람이 가까이 가면 굵어진다.
const LINKS: [number, number][] = [[0, 1], [2, 3], [0, 2], [1, 3], [0, 3], [1, 2]];

// 걷다가 멈추고, 나갔다가 돌아온다. t 는 초.
const PATH = [
  { t: 0.0, x: 178, y: 296, here: 1 },
  { t: 1.3, x: 178, y: 296, here: 1 },
  { t: 4.7, x: 352, y: 224, here: 1 },
  { t: 6.6, x: 352, y: 224, here: 1 },
  { t: 9.8, x: 522, y: 302, here: 1 },
  { t: 11.2, x: 522, y: 302, here: 1 },
  { t: 12.0, x: 522, y: 302, here: 0 },
  { t: 13.4, x: 178, y: 296, here: 0 },
  { t: 14.2, x: 178, y: 296, here: 1 },
];
const LOOP = 15.4;

const ease = (x: number) => x * x * (3 - 2 * x);

function sample(t: number) {
  const time = t % LOOP;
  let a = PATH[0];
  let b = PATH[PATH.length - 1];
  for (let i = 0; i < PATH.length - 1; i += 1) {
    if (time >= PATH[i].t && time <= PATH[i + 1].t) { a = PATH[i]; b = PATH[i + 1]; break; }
  }
  const span = Math.max(b.t - a.t, 1e-3);
  const k = ease(Math.min(Math.max((time - a.t) / span, 0), 1));
  return {
    x: a.x + (b.x - a.x) * k,
    y: a.y + (b.y - a.y) * k,
    here: a.here + (b.here - a.here) * k,
  };
}

/** 점에서 선분까지의 거리. 링크가 사람에게 얼마나 반응할지 정한다. */
function distToSegment(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const dx = bx - ax;
  const dy = by - ay;
  const len = dx * dx + dy * dy;
  const t = len === 0 ? 0 : Math.min(Math.max(((px - ax) * dx + (py - ay) * dy) / len, 0), 1);
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}

type Status = { label: string; tone: "move" | "still" | "empty" };

export function SensingField() {
  const linkRefs = useRef<(SVGLineElement | null)[]>([]);
  const personRef = useRef<SVGGElement>(null);
  const rippleRefs = useRef<(SVGCircleElement | null)[]>([]);
  const [status, setStatus] = useState<Status>({ label: "정지", tone: "still" });

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf = 0;
    const start = performance.now();
    let previous = sample(0);
    let shown: Status["tone"] = "still";

    const tick = (now: number) => {
      const t = (now - start) / 1000;
      const p = sample(t);
      const speed = Math.hypot(p.x - previous.x, p.y - previous.y);
      previous = p;

      const person = personRef.current;
      if (person) {
        person.setAttribute("transform", `translate(${p.x} ${p.y})`);
        person.style.opacity = String(p.here);
      }

      LINKS.forEach(([i, j], index) => {
        const line = linkRefs.current[index];
        if (!line) return;
        const d = distToSegment(p.x, p.y, NODES[i].x, NODES[i].y, NODES[j].x, NODES[j].y);
        const near = Math.max(0, 1 - d / 190) * p.here;
        line.setAttribute("stroke-width", String(2 + near * 5.4));
        line.setAttribute("opacity", String(0.26 + near * 0.7));
      });

      rippleRefs.current.forEach((circle, index) => {
        if (!circle) return;
        const phase = ((t * 0.85 + index * 0.34) % 1);
        circle.setAttribute("r", String(26 + phase * 96));
        circle.setAttribute("opacity", String((1 - phase) * 0.4 * p.here * Math.min(speed * 8, 1)));
      });

      const tone: Status["tone"] = p.here < 0.5 ? "empty" : speed > 0.22 ? "move" : "still";
      if (tone !== shown) {
        shown = tone;
        setStatus(tone === "move" ? { label: "움직임 감지됨", tone }
          : tone === "still" ? { label: "재실 · 정지", tone }
          : { label: "빈 방", tone });
      }

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <div className={styles.sensing}>
      <svg viewBox="0 0 700 460" className={styles.sensingSvg} aria-label="노드 네 대가 사람의 움직임을 감지하는 원리">
        <rect x="46" y="54" width="608" height="352" rx="20" className={styles.sensingRoom} />

        {LINKS.map(([i, j], index) => (
          <line
            key={`${i}-${j}`}
            ref={(el) => { linkRefs.current[index] = el; }}
            x1={NODES[i].x} y1={NODES[i].y} x2={NODES[j].x} y2={NODES[j].y}
            className={styles.sensingLink}
          />
        ))}

        <g ref={personRef} transform="translate(178 296)">
          {[0, 1, 2].map((i) => (
            <circle key={i} ref={(el) => { rippleRefs.current[i] = el; }} r="26" className={styles.sensingRipple} />
          ))}
          <circle cy="-24" r="11" className={styles.sensingBody} />
          <ellipse cy="8" rx="15" ry="25" className={styles.sensingBody} />
        </g>

        {NODES.map((node, i) => (
          <g key={i} transform={`translate(${node.x} ${node.y})`}>
            <rect x="-19" y="-19" width="38" height="38" rx="11" className={styles.sensingNode} />
            <path d="M-7 5 V-5 M-2.5 8 V-8 M2 6 V-6 M6.5 3 V-3" className={styles.sensingNodeMark} />
          </g>
        ))}
      </svg>

      <div className={`${styles.sensingStatus} ${styles[`tone_${status.tone}`]}`} role="status">
        <span className={styles.sensingDot} aria-hidden="true" />
        {status.label}
      </div>
    </div>
  );
}
