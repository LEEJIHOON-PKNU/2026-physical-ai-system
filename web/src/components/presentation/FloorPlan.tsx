"use client";

import { useEffect, useRef, useState } from "react";
import styles from "./review.module.css";

// 국민임대 전용 46 m² 를 본뜬 모식도다. 실제 특정 단지 도면이 아니라
// "거실 + 안방 + 작은방 + 주방 + 욕실" 이라는 흔한 구성을 7.7 x 6.0 m 에 옮긴 것이다.
// 대각선이 9.8 m 라 레이더 도달 5 m 안에 방 한가운데가 들어온다.
const M = 78;                       // 1 m 를 몇 px 로 그릴지
const W = 7.7;
const H = 6.0;
const PAD = 26;
const RADAR_M = 5;                  // LD2410C-P 규격 6 m 에서 한 칸 낮춰 잡은 값

const x = (m: number) => PAD + m * M;
const y = (m: number) => PAD + m * M;

const rooms = [
  { name: "거실", x: 3.3, y: 0, w: 4.4, h: 3.6 },
  { name: "안방", x: 0, y: 0, w: 3.3, h: 3.0 },
  { name: "작은방", x: 0, y: 3.0, w: 3.3, h: 3.0 },
  { name: "주방", x: 3.3, y: 3.6, w: 2.6, h: 2.4 },
  { name: "욕실", x: 5.9, y: 3.6, w: 1.8, h: 2.4 },
];

const nodes = [
  { x: 0.3, y: 0.3 }, { x: W - 0.3, y: 0.3 },
  { x: 0.3, y: H - 0.3 }, { x: W - 0.3, y: H - 0.3 },
];
const links: [number, number][] = [[0, 1], [2, 3], [0, 2], [1, 3], [0, 3], [1, 2]];

// 집 안을 도는 하루. t 는 초.
const PATH = [
  { t: 0.0, x: 5.5, y: 1.8 },   // 거실에 앉아 있다
  { t: 2.2, x: 5.5, y: 1.8 },
  { t: 5.0, x: 4.6, y: 4.8 },   // 주방으로
  { t: 7.0, x: 4.6, y: 4.8 },
  { t: 8.8, x: 6.8, y: 4.8 },   // 욕실
  { t: 10.6, x: 6.8, y: 4.8 },
  { t: 13.6, x: 1.65, y: 4.5 }, // 작은방에 눕는다
  { t: 16.4, x: 1.65, y: 4.5 },
  { t: 19.0, x: 5.5, y: 1.8 },  // 다시 거실
];
const LOOP = 21.0;
// 발표에서는 한 바퀴가 금방 보여야 한다. 걷는 속도를 올린다.
const SPEED = 1.9;

const ease = (v: number) => v * v * (3 - 2 * v);

function sample(time: number) {
  const t = time % LOOP;
  let a = PATH[0];
  let b = PATH[PATH.length - 1];
  for (let i = 0; i < PATH.length - 1; i += 1) {
    if (t >= PATH[i].t && t <= PATH[i + 1].t) { a = PATH[i]; b = PATH[i + 1]; break; }
  }
  const k = ease(Math.min(Math.max((t - a.t) / Math.max(b.t - a.t, 1e-3), 0), 1));
  return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k };
}

/** 점에서 선분까지의 거리. 링크가 사람에게 얼마나 반응할지 정한다. */
function distToSegment(px: number, py: number, ax: number, ay: number, bx: number, by: number) {
  const dx = bx - ax;
  const dy = by - ay;
  const len = dx * dx + dy * dy;
  const t = len === 0 ? 0 : Math.min(Math.max(((px - ax) * dx + (py - ay) * dy) / len, 0), 1);
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}

/** state 0 꽂아만 둔 상태, 1 빈 방 기준을 재는 중, 2 사람을 보고 있는 상태 */
export function FloorPlan({ state = 2 }: { state?: 0 | 1 | 2 }) {
  const person = useRef<SVGGElement>(null);
  const linkRefs = useRef<(SVGLineElement | null)[]>([]);
  const ripples = useRef<(SVGCircleElement | null)[]>([]);
  const [moving, setMoving] = useState(false);

  useEffect(() => {
    if (state < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let raf = 0;
    const start = performance.now();
    let prev = sample(0);
    let last = false;

    const tick = (now: number) => {
      const t = (now - start) / 1000;
      const p = sample(t * SPEED);
      const speed = Math.hypot(p.x - prev.x, p.y - prev.y);
      prev = p;

      person.current?.setAttribute("transform", `translate(${x(p.x)} ${y(p.y)})`);

      links.forEach(([i, j], k) => {
        const line = linkRefs.current[k];
        if (!line) return;
        const d = distToSegment(p.x, p.y, nodes[i].x, nodes[i].y, nodes[j].x, nodes[j].y);
        const near = Math.max(0, 1 - d / 2.2);
        line.setAttribute("stroke-width", String(1.2 + near * 4.2));
        line.setAttribute("opacity", String(0.14 + near * 0.62));
      });

      ripples.current.forEach((c, i) => {
        if (!c) return;
        const phase = (t * 1.4 + i * 0.33) % 1;
        c.setAttribute("r", String(14 + phase * 74));
        c.setAttribute("opacity", String((1 - phase) * 0.42 * Math.min(speed * 90, 1)));
      });

      const isMoving = speed > 0.0016;
      if (isMoving !== last) { last = isMoving; setMoving(isMoving); }

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [state]);

  return (
    <div className={styles.planWrap}>
      <svg
        className={styles.plan}
        viewBox={`0 0 ${W * M + PAD * 2} ${H * M + PAD * 2 + 34}`}
        role="img"
        aria-label="전용 46제곱미터 국민임대 평면에서 노드 4대가 사람의 움직임을 따라가는 모습"
      >
        <defs>
          <clipPath id="unit">
            <rect x={x(0)} y={y(0)} width={W * M} height={H * M} rx="6" />
          </clipPath>
        </defs>

        {state > 0 && (
          <g clipPath="url(#unit)">
            {nodes.map((n, i) => (
              <circle key={i} cx={x(n.x)} cy={y(n.y)} r={RADAR_M * M} className={styles.planReach} />
            ))}
          </g>
        )}

        {rooms.map((r) => (
          <g key={r.name}>
            <rect x={x(r.x)} y={y(r.y)} width={r.w * M} height={r.h * M} className={styles.planRoom} />
            <text x={x(r.x + r.w / 2)} y={y(r.y + r.h / 2)} className={styles.planLabel}>{r.name}</text>
          </g>
        ))}

        <g clipPath="url(#unit)">
          {links.map(([i, j], k) => (
            <line
              key={`${i}-${j}`}
              ref={(el) => { linkRefs.current[k] = el; }}
              x1={x(nodes[i].x)} y1={y(nodes[i].y)} x2={x(nodes[j].x)} y2={y(nodes[j].y)}
              className={styles.planLink}
            />
          ))}

          {state === 2 && (
            <g ref={person} transform={`translate(${x(5.5)} ${y(1.8)})`}>
              {[0, 1, 2].map((i) => (
                <circle key={i} ref={(el) => { ripples.current[i] = el; }} r="14" className={styles.planRipple} />
              ))}
              <circle r="9" className={styles.planPerson} />
            </g>
          )}
        </g>

        <rect x={x(0)} y={y(0)} width={W * M} height={H * M} rx="6" className={styles.planOuter} />

        {nodes.map((n, i) => (
          <g key={i} transform={`translate(${x(n.x)} ${y(n.y)})`}>
            <circle r="14" className={styles.planNodeHalo} style={{ animationDelay: `${i * 0.42}s` }} />
            <circle r="7.5" className={styles.planNode} style={{ animationDelay: `${i * 0.18}s` }} />
            {i === 3 && <text x="-30" y="-14" className={styles.planLead}>대표</text>}
          </g>
        ))}

        <g className={styles.planDim}>
          <line x1={x(0)} y1={y(H) + 20} x2={x(W)} y2={y(H) + 20} />
          <text x={x(W / 2)} y={y(H) + 40}>7.7 m</text>
        </g>
      </svg>

      {state === 1 && (
        <span className={styles.planStatus} data-calib="true">
          <i />빈 방 기준 잡는 중
        </span>
      )}
      {state === 2 && (
        <span className={styles.planStatus} data-moving={moving}>
          <i />{moving ? "움직임 감지" : "재실 · 정지"}
        </span>
      )}
    </div>
  );
}
