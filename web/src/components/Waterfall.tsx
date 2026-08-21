"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/hub";

type Latest = Record<string, { t0: number; t1: number; bins: number; frames: number; amps: number[][] }>;

/** CSI amplitude waterfall: x = subcarrier bin, y = time (newest at bottom). */
export function Waterfall({ link, seconds = 4 }: { link?: string; seconds?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [linkKeys, setLinkKeys] = useState<string[]>([]);
  const [sel, setSel] = useState<string | undefined>(link);
  const rows = useRef<number[][]>([]);

  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const d = await api<Latest>(`/api/csi/latest?seconds=0.6&max_bins=96${sel ? `&link=${encodeURIComponent(sel)}` : ""}`);
        const keys = Object.keys(d);
        if (alive) setLinkKeys((k) => (k.length === keys.length && k.every((x) => keys.includes(x)) ? k : keys));
        const k = sel && d[sel] ? sel : keys[0];
        if (k && d[k]) {
          const a = d[k].amps;
          rows.current = [...rows.current, ...a].slice(-160);
          draw();
        }
      } catch { /* hub down */ }
    };
    const draw = () => {
      const c = ref.current; if (!c) return;
      const ctx = c.getContext("2d"); if (!ctx) return;
      const R = rows.current; if (!R.length) return;
      const W = c.width, H = c.height; const bins = R[0].length;
      let max = 1; for (const r of R) for (const v of r) if (v > max) max = v;
      const img = ctx.createImageData(W, H);
      for (let y = 0; y < H; y++) {
        const r = R[Math.floor((y / H) * R.length)];
        for (let x = 0; x < W; x++) {
          const v = r[Math.floor((x / W) * bins)] / max;      // 0..1
          const i = (y * W + x) * 4;
          // viridis-ish
          img.data[i] = Math.round(255 * Math.min(1, Math.max(0, 1.5 * v - 0.3)));
          img.data[i + 1] = Math.round(255 * Math.min(1, v * 1.2));
          img.data[i + 2] = Math.round(255 * Math.min(1, 0.9 - v * 0.7));
          img.data[i + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
    };
    const id = setInterval(tick, 500);
    return () => { alive = false; clearInterval(id); };
  }, [sel, seconds]);

  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">CSI waterfall <span className="text-slate-500">|H| per subcarrier, 최근 {Math.round(160 / 50)} s</span></h3>
        <select className="rounded bg-slate-800 px-2 py-1 text-xs" value={sel ?? ""} onChange={(e) => { rows.current = []; setSel(e.target.value || undefined); }}>
          <option value="">auto</option>
          {linkKeys.map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
      </div>
      <canvas ref={ref} width={384} height={160} className="mt-2 h-40 w-full rounded bg-black" style={{ imageRendering: "pixelated" }} />
    </div>
  );
}
