import { animate, AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  ArrowDownRight, ArrowUpRight, CarFront, Check, CircleAlert, Cpu, Info, type LucideIcon, RotateCw, Sparkles, TriangleAlert, X,
} from "lucide-react";
import { createContext, ReactNode, useCallback, useContext, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { type Cached, errorMessage } from "../api";
import { shortDate } from "../format";
import type { AIMode } from "../types";

export const EASE = [0.22, 1, 0.36, 1] as const;
/** Wrap conditionally rendered modals/drawers in this so they can animate out. */
export const Presence = AnimatePresence;

// ---------------------------------------------------------------- data hook
/** Loads data. Shows what was loaded before (if anything) at once, then swaps in the fresh answer without a layout jump. */
export function useAsync<T>(fn: () => Cached<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const seq = useRef(0);

  const run = useCallback(() => {
    const id = ++seq.current;
    setLoading(true);
    setError(null);
    const p = fn();
    if (p.cached !== undefined) setData(p.cached);
    p.then((d) => id === seq.current && setData(d))
      .catch((e) => id === seq.current && setError(errorMessage(e)))
      .finally(() => id === seq.current && setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(run, [run]);
  return { data, error, loading, reload: run, setData };
}

export function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

// ---------------------------------------------------------------- animation
/** Counts from the previous value to the new one. The value itself always comes from the API. */
export function Counter({ value, format }: { value: number; format: (n: number) => string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const prev = useRef(0);
  const reduce = useReducedMotion();
  const fmt = useRef(format);
  fmt.current = format;
  useEffect(() => {
    const from = prev.current;
    prev.current = value;
    const set = (n: number) => { if (ref.current) ref.current.textContent = fmt.current(n); };
    if (reduce || from === value) return set(value);
    const c = animate(from, value, { duration: from ? 0.45 : 0.9, ease: EASE, onUpdate: set, onComplete: () => set(value) });
    return () => { c.stop(); set(value); };
  }, [value, reduce]);
  return <span ref={ref}>{format(value)}</span>;
}

/** Staggered entrance for lists and grids. */
export function Reveal({ i = 0, children, className }: { i?: number; children: ReactNode; className?: string }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: EASE, delay: Math.min(i, 10) * 0.04 }}>
      {children}
    </motion.div>
  );
}

export function Accordion({ open, children }: { open: boolean; children: ReactNode }) {
  return (
    <AnimatePresence initial={false}>
      {open && (
        <motion.div className="accordion" initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }}
          exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.28, ease: EASE }}>
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// ------------------------------------------------------------------- toasts
type Toast = { id: number; kind: "success" | "error" | "info"; text: string };
const ToastCtx = createContext<(kind: Toast["kind"], text: string) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((kind: Toast["kind"], text: string) => {
    const id = Date.now() + Math.random();
    setToasts((t) => [...t.slice(-3), { id, kind, text }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), kind === "error" ? 6000 : 3500);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      {createPortal(
        <div className="toasts" role="status" aria-live="polite">
          <AnimatePresence>
            {toasts.map((t) => (
              <motion.div key={t.id} layout className={`toast toast-${t.kind}`}
                initial={{ opacity: 0, y: 24, scale: 0.96 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, x: 40 }}
                transition={{ duration: 0.3, ease: EASE }}>
                <span className="toast-icon" aria-hidden>
                  {t.kind === "success" ? <Check size={14} /> : t.kind === "error" ? <CircleAlert size={14} /> : <Info size={14} />}
                </span>
                {t.text}
              </motion.div>
            ))}
          </AnimatePresence>
        </div>, document.body)}
    </ToastCtx.Provider>
  );
}

// ------------------------------------------------------------ modal + drawer
/** Open dialogs, topmost last: only that one reacts to Escape and Tab. */
const stack: string[] = [];
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex="0"]';

export function Modal({ title, onClose, children, footer, wide, drawer }: {
  title: ReactNode; onClose: () => void; children: ReactNode; footer?: ReactNode; wide?: boolean;
  /** Slides in from the right, full height. */
  drawer?: boolean;
}) {
  const id = useId();
  const box = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);
  close.current = onClose;

  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    stack.push(id);
    document.body.style.overflow = "hidden";
    if (!box.current?.contains(document.activeElement)) box.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (stack[stack.length - 1] !== id) return;
      if (e.key === "Escape") close.current();
      if (e.key !== "Tab" || !box.current) return;
      const els = [...box.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter((x) => x.offsetParent !== null);
      if (!els.length) return;
      const first = els[0], last = els[els.length - 1], cur = document.activeElement;
      if (e.shiftKey && (cur === first || cur === box.current)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && cur === last) { e.preventDefault(); first.focus(); }
      else if (!box.current.contains(cur)) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("keydown", onKey);
      stack.splice(stack.indexOf(id), 1);
      if (!stack.length) document.body.style.overflow = "";
      if (opener?.isConnected) opener.focus();
    };
  }, [id]);

  const from = drawer ? { x: "100%" } : { opacity: 0, y: 22, scale: 0.97 };
  return createPortal(
    <motion.div className={`modal-backdrop ${drawer ? "is-drawer" : ""}`} onMouseDown={(e) => e.target === e.currentTarget && onClose()}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }}>
      <motion.div ref={box} tabIndex={-1} className={`modal ${wide ? "modal-wide" : ""} ${drawer ? "drawer" : ""}`}
        role="dialog" aria-modal="true" aria-labelledby={`${id}-t`}
        initial={from} animate={{ opacity: 1, x: 0, y: 0, scale: 1 }} exit={from} transition={{ duration: drawer ? 0.38 : 0.26, ease: EASE }}>
        <div className="modal-head">
          <h2 id={`${id}-t`}>{title}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button>
        </div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </motion.div>
    </motion.div>, document.body);
}

// ------------------------------------------------------------ confirm dialog
type ConfirmOpts = { title: string; message: ReactNode; confirmLabel?: string; danger?: boolean };
const ConfirmCtx = createContext<(o: ConfirmOpts) => Promise<boolean>>(async () => false);
export const useConfirm = () => useContext(ConfirmCtx);

export function ConfirmProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<(ConfirmOpts & { resolve: (v: boolean) => void }) | null>(null);
  const confirm = useCallback((o: ConfirmOpts) => new Promise<boolean>((resolve) => setState({ ...o, resolve })), []);
  const close = (v: boolean) => {
    state?.resolve(v);
    setState(null);
  };
  return (
    <ConfirmCtx.Provider value={confirm}>
      {children}
      <Presence>
        {state && (
          <Modal key="confirm" title={state.title} onClose={() => close(false)}
            footer={<>
              <button className="btn" onClick={() => close(false)}>{state.danger ? "Keep it" : "Not now"}</button>
              <button className={`btn ${state.danger ? "btn-danger" : "btn-primary"}`} onClick={() => close(true)} autoFocus>
                {state.confirmLabel ?? "Confirm"}
              </button>
            </>}>
            <div className="confirm-msg">{state.message}</div>
          </Modal>
        )}
      </Presence>
    </ConfirmCtx.Provider>
  );
}

// ------------------------------------------------------------------- pieces
export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-head">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}

/** Button label that swaps to a spinner while the request is running. */
export function Busy({ on, label, children }: { on: boolean; label: string; children: ReactNode }) {
  return on ? <><span className="spinner" aria-hidden /> {label}</> : <>{children}</>;
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return <div className="spinner-wrap" role="status"><span className="spinner" aria-hidden /> {label}</div>;
}

const Sk = ({ w = "100%", h = 14, r }: { w?: number | string; h?: number | string; r?: number }) =>
  <span className="sk" style={{ width: w, height: h, borderRadius: r }} />;

export function Skeleton({ kind, n = 6 }: { kind: "table" | "cards" | "stats" | "card"; n?: number }) {
  const items = Array.from({ length: n }, (_, i) => i);
  return (
    <div role="status" aria-label="Loading">
      {kind === "table" && (
        <div className="card card-flush">
          {items.map((i) => <div key={i} className="sk-row"><Sk w={64} h={44} /><Sk w="22%" /><Sk w="16%" /><Sk w="26%" /><Sk w="10%" h={22} r={99} /></div>)}
        </div>
      )}
      {kind === "cards" && <div className="vgrid">{items.map((i) => <div key={i} className="vcard"><Sk h={170} r={0} /><div className="vcard-body"><Sk w="60%" h={18} /><Sk w="85%" /><Sk w="40%" h={22} /></div></div>)}</div>}
      {kind === "stats" && <div className="stats">{items.map((i) => <div key={i} className="stat"><Sk w="55%" /><div className="mt-sm"><Sk w="70%" h={28} /></div></div>)}</div>}
      {kind === "card" && <div className="card"><Sk w="30%" h={18} /><div className="mt"><Sk h={n * 34} /></div></div>}
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="alert alert-error" role="alert">
      <TriangleAlert size={18} aria-hidden />
      <span><strong>Couldn't load this.</strong> {message}</span>
      {onRetry && <button className="btn btn-sm" onClick={onRetry}><RotateCw size={14} /> Retry</button>}
    </div>
  );
}

export function Empty({ children, icon: Icon = CarFront, action }: { children: ReactNode; icon?: LucideIcon; action?: ReactNode }) {
  return (
    <div className="empty">
      <span className="empty-art" aria-hidden><Icon size={30} strokeWidth={1.6} /></span>
      <div>{children}</div>
      {action}
    </div>
  );
}

const TONE: Record<string, string> = {
  Available: "good", Rented: "info", "Under Maintenance": "warn",
  reserved: "info", ongoing: "accent", completed: "good", cancelled: "neutral",
  paid: "good", pending: "warn", refunded: "neutral",
  scheduled: "info", in_progress: "warn",
  service: "neutral", repair: "warn", damage: "bad",
  high: "bad", medium: "warn", low: "neutral",
  positive: "good", neutral: "neutral", warning: "warn",
};

/** Keyed on its text, so a status change (Reserved → Ongoing) animates. */
export function Badge({ value, tone, children }: { value?: string; tone?: string; children?: ReactNode }) {
  const t = tone ?? (value ? TONE[value] : undefined) ?? "neutral";
  const text = value ? value.charAt(0).toUpperCase() + value.slice(1).replace(/_/g, " ") : null;
  return (
    <motion.span key={value} className={`badge badge-${t}`} initial={value ? { opacity: 0, scale: 0.85 } : false}
      animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.3, ease: EASE }}>
      {children ?? text}
    </motion.span>
  );
}

/** Always says where an answer came from: live Gemini, or the built-in rules. */
export function ModeBadge({ mode }: { mode: AIMode }) {
  return mode === "ai"
    ? <span className="badge badge-ai" title="Language by Gemini; every number is computed from your data"><Sparkles size={12} /> Gemini AI</span>
    : <span className="badge badge-neutral" title="Gemini is offline or not configured, so built-in rules produced this"><Cpu size={12} /> Rule-based</span>;
}

export function Field({ label, error, hint, children, span }: {
  label: string; error?: string; hint?: ReactNode; children: ReactNode; span?: boolean;
}) {
  return (
    <label className={`field ${span ? "field-span" : ""}`}>
      <span className="field-label">{label}</span>
      {children}
      {error ? <span className="field-error" role="alert">{error}</span> : hint ? <span className="field-hint">{hint}</span> : null}
    </label>
  );
}

export function Stat({ label, value, sub, tone, icon: Icon, i = 0 }: {
  label: string; value: ReactNode; sub?: ReactNode; tone?: "warn" | "bad" | "good"; icon?: LucideIcon; i?: number;
}) {
  return (
    <Reveal i={i} className="stat">
      <div className="stat-label">{Icon && <Icon size={16} aria-hidden />}{label}</div>
      <div className="stat-value">{value}</div>
      {sub && <div className={`stat-sub ${tone ? `tone-${tone}` : ""}`}>{sub}</div>}
    </Reveal>
  );
}

/** Direction only: a lower price isn't good or bad news by itself, so it has no status colour. */
export function Delta({ pct, suffix = "%" }: { pct: number; suffix?: string }) {
  const Icon = pct >= 0 ? ArrowUpRight : ArrowDownRight;
  return <span className="delta">{pct !== 0 && <Icon size={18} aria-hidden />}{pct > 0 ? "+" : ""}{pct}{suffix}</span>;
}

export function Tabs<T extends string>({ value, onChange, options }: {
  value: T; onChange: (v: T) => void; options: { value: T; label: ReactNode }[];
}) {
  const id = useId();
  return (
    <div className="tabs" role="tablist">
      {options.map((o) => (
        <button key={o.value} role="tab" aria-selected={value === o.value}
          className={`tab ${value === o.value ? "tab-active" : ""}`} onClick={() => onChange(o.value)}>
          {value === o.value && <motion.span layoutId={`tab${id}`} className="tab-pill" transition={{ duration: 0.3, ease: EASE }} />}
          <span>{o.label}</span>
        </button>
      ))}
    </div>
  );
}

/** Pick-up ┅┅ return. The lane marking is the app's recurring signature. */
export function Route({ from, to, label, small }: { from: string; to: string; label?: ReactNode; small?: boolean }) {
  if (small) return <span className="route route-sm"><span>{shortDate(from)}</span><span className="lane" role="img" aria-label="to" /><span>{shortDate(to)}</span></span>;
  return (
    <div className="route">
      <div className="route-end"><span>Pick-up</span><b>{shortDate(from)}</b></div>
      <div className="lane">{label && <em>{label}</em>}</div>
      <div className="route-end"><span>Return</span><b>{shortDate(to)}</b></div>
    </div>
  );
}

/** Drawn night-highway scene for the sign-in screen and the booking hero (pure CSS/SVG, no image to load). */
export function RoadScene() {
  return (
    <div className="road" aria-hidden>
      <div className="road-sun" />
      <svg className="road-hills" viewBox="0 0 1200 160" preserveAspectRatio="none">
        <path fill="#1d1418" d="M0 160V96c70-30 120-52 190-40s96 34 160 26 108-58 190-62 128 44 196 50 116-32 190-40 140 20 180 34 64 22 94 26v70z" />
        <path fill="#0d0e12" d="M0 160v-26c90-26 150-34 240-22s150 24 250 12 160-40 250-32 150 36 230 34 160-26 230-14v48z" />
      </svg>
      <div className="road-plane"><div className="road-deck"><div className="road-lane" /></div></div>
      <div className="road-fade" />
    </div>
  );
}

export function Logo({ size = 40 }: { size?: number }) {
  return (
    <svg className="brand-mark" style={{ width: size, height: size }} viewBox="0 0 40 40" aria-hidden>
      <rect width="40" height="40" rx="12" fill="#ff6b35" />
      <path d="M12 31V10h9.5a6.5 6.5 0 0 1 0 13H12" fill="none" stroke="#200c03" strokeWidth="4.2" strokeLinejoin="round" strokeLinecap="round" />
      <path d="M20.5 23 29 31" fill="none" stroke="#200c03" strokeWidth="4.2" strokeLinecap="round" strokeDasharray="4.4 6.4" />
    </svg>
  );
}
