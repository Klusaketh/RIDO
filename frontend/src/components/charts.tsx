/**
 * Small dependency-free SVG charts. Specs follow the dataviz reference:
 * 2px lines, ~10% area wash, <=24px bars with 4px rounded data-ends, hairline grid,
 * hover/focus tooltips (values lead), text in text tokens, never in series colour.
 */
import { motion } from "framer-motion";
import { ReactNode, useId, useLayoutEffect, useMemo, useRef, useState } from "react";
import { EASE } from "./ui";

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [w, setW] = useState(600);
  useLayoutEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(Math.max(240, Math.floor(e.contentRect.width))));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

/** Clean tick values: 0, step, 2*step… with step from {1,2,2.5,5}×10^k. */
function niceTicks(max: number, count = 4): number[] {
  if (max <= 0) return [0, 1];
  const raw = max / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? 10 * mag;
  const ticks: number[] = [];
  for (let v = 0; v <= max + step * 0.001; v += step) ticks.push(v);
  if (ticks[ticks.length - 1] < max) ticks.push(ticks[ticks.length - 1] + step);
  return ticks;
}

/** Path for a vertical bar with a 4px rounded top, square at the baseline. */
function columnPath(x: number, y: number, w: number, h: number, r = 4) {
  const rr = Math.min(r, w / 2, h);
  return `M${x},${y + h}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + h}Z`;
}
/** Horizontal bar, rounded at the right (data) end. */
function barPath(x: number, y: number, w: number, h: number, r = 4) {
  const rr = Math.min(r, h / 2, w);
  return `M${x},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y + h - rr}Q${x + w},${y + h} ${x + w - rr},${y + h}H${x}Z`;
}

function Tooltip({ x, y, children, containerW }: { x: number; y: number; children: ReactNode; containerW: number }) {
  const flip = x > containerW - 170;
  return (
    <div className="viz-tip" style={{ left: flip ? undefined : x + 12, right: flip ? containerW - x + 12 : undefined, top: y }}>
      {children}
    </div>
  );
}

// ------------------------------------------------------------- area/line
export function AreaChart<T>({ data, x, y, xLabel, yFormat, tipLabel, tipValue, height = 240, series = 1 }: {
  data: T[]; x: (d: T) => string; y: (d: T) => number;
  xLabel: (d: T) => string; yFormat: (n: number) => string;
  tipLabel: (d: T) => string; tipValue: (d: T) => ReactNode;
  height?: number; series?: number;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const gid = useId();
  const m = { t: 12, r: 16, b: 28, l: 56 };
  const iw = width - m.l - m.r, ih = height - m.t - m.b;
  const ticks = useMemo(() => niceTicks(Math.max(0, ...data.map(y))), [data, y]);
  const top = ticks[ticks.length - 1] || 1;
  const px = (i: number) => m.l + (data.length <= 1 ? iw / 2 : (i * iw) / (data.length - 1));
  const py = (v: number) => m.t + ih - (v / top) * ih;
  const line = data.map((d, i) => `${i ? "L" : "M"}${px(i)},${py(y(d))}`).join("");
  const area = data.length ? `${line}L${px(data.length - 1)},${m.t + ih}L${px(0)},${m.t + ih}Z` : "";
  const every = Math.ceil(data.length / Math.max(2, Math.floor(iw / 56)));

  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    const rel = e.clientX - r.left - m.l;
    const i = Math.round((rel / iw) * (data.length - 1));
    setHover(Math.max(0, Math.min(data.length - 1, i)));
  };
  const last = data.length - 1;
  const color = `var(--series-${series})`;

  return (
    <div ref={ref} className="viz" style={{ height }}>
      <svg width={width} height={height} onPointerMove={onMove} onPointerLeave={() => setHover(null)}
        tabIndex={0} role="img" aria-label="Trend chart; use arrow keys to inspect values"
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") setHover((h) => Math.min(last, (h ?? -1) + 1));
          if (e.key === "ArrowLeft") setHover((h) => Math.max(0, (h ?? last + 1) - 1));
        }}
        onBlur={() => setHover(null)}>
        {ticks.map((t) => (
          <g key={t}>
            <line x1={m.l} x2={width - m.r} y1={py(t)} y2={py(t)} className={t === 0 ? "viz-base" : "viz-grid"} />
            <text x={m.l - 8} y={py(t)} dy="0.32em" textAnchor="end" className="viz-tick">{yFormat(t)}</text>
          </g>
        ))}
        {data.map((d, i) => (i % every === 0 || i === last) && (
          <text key={x(d)} x={px(i)} y={height - 8} textAnchor="middle" className="viz-tick">{xLabel(d)}</text>
        ))}
        <defs><linearGradient id={gid} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={color} stopOpacity={0.24} /><stop offset="1" stopColor={color} stopOpacity={0.02} /></linearGradient></defs>
        <motion.path d={area} fill={`url(#${gid})`} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.6, delay: 0.35 }} />
        <motion.path d={line} fill="none" stroke={color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round"
          initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 0.9, ease: EASE }} />
        {last >= 0 && <circle cx={px(last)} cy={py(y(data[last]))} r={4} fill={color} stroke="var(--surface)" strokeWidth={2} />}
        {hover != null && data[hover] && (
          <g pointerEvents="none">
            <line x1={px(hover)} x2={px(hover)} y1={m.t} y2={m.t + ih} className="viz-cross" />
            <circle cx={px(hover)} cy={py(y(data[hover]))} r={5} fill={color} stroke="var(--surface)" strokeWidth={2} />
          </g>
        )}
      </svg>
      {hover != null && data[hover] && (
        <Tooltip x={px(hover)} y={Math.max(0, py(y(data[hover])) - 30)} containerW={width}>
          <div className="viz-tip-value">{tipValue(data[hover])}</div>
          <div className="viz-tip-label">{tipLabel(data[hover])}</div>
        </Tooltip>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ columns
export function ColumnChart<T>({ data, x, y, xLabel, yFormat, tipLabel, tipValue, height = 220, series = 1 }: {
  data: T[]; x: (d: T) => string; y: (d: T) => number;
  xLabel: (d: T) => string; yFormat: (n: number) => string;
  tipLabel: (d: T) => string; tipValue: (d: T) => ReactNode; height?: number; series?: number;
}) {
  const [ref, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const m = { t: 12, r: 8, b: 28, l: 56 };
  const iw = width - m.l - m.r, ih = height - m.t - m.b;
  const ticks = useMemo(() => niceTicks(Math.max(0, ...data.map(y))), [data, y]);
  const top = ticks[ticks.length - 1] || 1;
  const band = iw / Math.max(1, data.length);
  const bw = Math.min(24, band - 2);
  const py = (v: number) => m.t + ih - (v / top) * ih;
  const every = Math.ceil(data.length / Math.max(2, Math.floor(iw / 48)));

  return (
    <div ref={ref} className="viz" style={{ height }}>
      <svg width={width} height={height} role="img" aria-label="Column chart">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={m.l} x2={width - m.r} y1={py(t)} y2={py(t)} className={t === 0 ? "viz-base" : "viz-grid"} />
            <text x={m.l - 8} y={py(t)} dy="0.32em" textAnchor="end" className="viz-tick">{yFormat(t)}</text>
          </g>
        ))}
        {data.map((d, i) => {
          const cx = m.l + band * i + band / 2;
          const v = y(d), h = Math.max(0, m.t + ih - py(v));
          return (
            <g key={x(d)} tabIndex={0} onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)}
              onFocus={() => setHover(i)} onBlur={() => setHover(null)} className="viz-mark">
              <rect x={m.l + band * i} y={m.t} width={band} height={ih} fill="transparent" />
              {h > 0 && <motion.path d={columnPath(cx - bw / 2, py(v), bw, h)} fill={`var(--series-${series})`}
                style={{ transformBox: "fill-box", transformOrigin: "50% 100%" }} initial={{ scaleY: 0 }}
                animate={{ scaleY: 1, opacity: hover == null || hover === i ? 1 : 0.55 }}
                transition={{ duration: 0.5, ease: EASE, delay: i * 0.02, opacity: { duration: 0.12 } }} />}
              {(i % every === 0 || i === data.length - 1) &&
                <text x={cx} y={height - 8} textAnchor="middle" className="viz-tick">{xLabel(d)}</text>}
            </g>
          );
        })}
      </svg>
      {hover != null && data[hover] && (
        <Tooltip x={m.l + band * hover + band / 2} y={Math.max(0, py(y(data[hover])) - 30)} containerW={width}>
          <div className="viz-tip-value">{tipValue(data[hover])}</div>
          <div className="viz-tip-label">{tipLabel(data[hover])}</div>
        </Tooltip>
      )}
    </div>
  );
}

// ----------------------------------------------------------- horizontal bars
/** Ranked list with inline bars. Label + value are text; the bar only shows magnitude. */
export function BarList<T>({ data, label, value, format, sub, series = 1, max: fixedMax }: {
  data: T[]; label: (d: T) => ReactNode; value: (d: T) => number; format: (n: number) => string;
  sub?: (d: T) => ReactNode; series?: number;
  /** Fixed scale (e.g. 100 for percentages) instead of scaling to the largest value. */
  max?: number;
}) {
  const max = fixedMax ?? Math.max(1, ...data.map(value));
  return (
    <ul className="barlist">
      {data.map((d, i) => {
        const w = (value(d) / max) * 100;
        return (
          <li key={i} tabIndex={0} title={`${format(value(d))}`}>
            <div className="barlist-row">
              <span className="barlist-label">{label(d)}</span>
              <span className="barlist-value">{format(value(d))}</span>
            </div>
            <svg className="barlist-track" width="100%" height="8" preserveAspectRatio="none" viewBox="0 0 100 8" aria-hidden>
              {w > 0 && <motion.path d={barPath(0, 0, Math.max(1, w), 8, 1.5)} fill={`var(--series-${series})`} style={{ transformBox: "fill-box", transformOrigin: "0% 50%" }}
                initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ duration: 0.6, ease: EASE, delay: i * 0.03 }} />}
            </svg>
            {sub && <div className="barlist-sub">{sub(d)}</div>}
          </li>
        );
      })}
    </ul>
  );
}

/** Proportional split (e.g. payment methods): a segmented bar with a 2px surface gap + legend. */
export function SegmentBar<T>({ data, label, value, format }: {
  data: T[]; label: (d: T) => string; value: (d: T) => number; format: (n: number) => string;
}) {
  const total = data.reduce((s, d) => s + value(d), 0) || 1;
  const [hover, setHover] = useState<number | null>(null);
  return (
    <div className="segbar">
      <div className="segbar-track" role="img" aria-label="Share by category">
        {data.map((d, i) => (
          <div key={label(d)} className="segbar-seg" tabIndex={0}
            style={{ flexGrow: value(d) / total, background: `var(--series-${i + 1})`, opacity: hover == null || hover === i ? 1 : 0.55 }}
            onPointerEnter={() => setHover(i)} onPointerLeave={() => setHover(null)}
            onFocus={() => setHover(i)} onBlur={() => setHover(null)}
            title={`${label(d)}: ${format(value(d))} (${((value(d) / total) * 100).toFixed(1)}%)`} />
        ))}
      </div>
      <ul className="legend">
        {data.map((d, i) => (
          <li key={label(d)} className={hover === i ? "legend-on" : ""}>
            <span className="legend-swatch" style={{ background: `var(--series-${i + 1})` }} />
            <span className="legend-name">{label(d)}</span>
            <span className="legend-val">{format(value(d))}</span>
            <span className="muted">{((value(d) / total) * 100).toFixed(0)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A tiny 0-100 meter (match scores, utilisation). */
export function Meter({ value, max = 100, label }: { value: number; max?: number; label?: string }) {
  const p = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className="meter" role="meter" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max} aria-label={label}>
      <motion.div className="meter-fill" initial={{ scaleX: 0 }} animate={{ scaleX: p / 100 }} transition={{ duration: 0.7, ease: EASE, delay: 0.1 }} />
    </div>
  );
}
