/** Thin fetch wrapper around the FastAPI backend. Every error comes back as {error: {code, message, details}}. */

import type { Role, TokenResponse } from "./types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "";
const TOKEN_KEY = "rido.token";
const EMAIL_KEY = "rido.email";
const EXPIRES_KEY = "rido.expires";
const ROLE_KEY = "rido.role";
const NAME_KEY = "rido.name";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public details: Record<string, unknown> = {}) {
    super(message);
  }
}

export const session = {
  get token() {
    const t = localStorage.getItem(TOKEN_KEY);
    const exp = Number(localStorage.getItem(EXPIRES_KEY) || 0);
    if (t && exp && Date.now() > exp) {
      session.clear();
      return null;
    }
    return t;
  },
  get email() {
    return localStorage.getItem(EMAIL_KEY);
  },
  /** Only decides which screens to show. The server checks the role inside the signed token on every request. */
  get role(): Role {
    return localStorage.getItem(ROLE_KEY) === "customer" ? "customer" : "admin";
  },
  get name() {
    return localStorage.getItem(NAME_KEY);
  },
  save(t: TokenResponse) {
    cache.clear();                     // never show one account's data to the next
    localStorage.setItem(TOKEN_KEY, t.access_token);
    localStorage.setItem(EMAIL_KEY, t.email);
    localStorage.setItem(EXPIRES_KEY, String(Date.now() + t.expires_in * 1000));
    localStorage.setItem(ROLE_KEY, t.role);
    localStorage.setItem(NAME_KEY, t.name ?? "");
  },
  clear() {
    cache.clear();
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(EMAIL_KEY);
    localStorage.removeItem(EXPIRES_KEY);
    localStorage.removeItem(ROLE_KEY);
    localStorage.removeItem(NAME_KEY);
  },
};

let onUnauthorized: () => void = () => {};
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn;
}

/** Last answer per GET url, for this session only. Pages show it at once and refresh it in the background. */
const cache = new Map<string, unknown>();
export type Cached<T> = Promise<T> & { cached?: T };

type Query = Record<string, string | number | boolean | null | undefined>;

function url(path: string, query?: Query) {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(query ?? {})) {
    if (v !== undefined && v !== null && v !== "") qs.set(k, String(v));
  }
  const s = qs.toString();
  return `${BASE}/api${path}${s ? `?${s}` : ""}`;
}

async function request<T>(method: string, path: string, opts: { query?: Query; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = session.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(url(path, opts.query), {
      method,
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new ApiError(0, "network", "Cannot reach the server. Is the backend running?");
  }

  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    if (res.status === 401 && path !== "/auth/login") onUnauthorized();
    throw new ApiError(res.status, err?.code ?? "http_error", err?.message ?? `Request failed (${res.status})`, err?.details ?? {});
  }
  return data as T;
}

export const api = {
  get<T>(path: string, query?: Query): Cached<T> {
    const key = url(path, query);
    const token = session.token;
    const p: Cached<T> = request<T>("GET", path, { query }).then((d) => {
      if (session.token === token) cache.set(key, d);
      return d;
    });
    p.cached = cache.get(key) as T | undefined;
    return p;
  },
  post: <T>(path: string, body?: unknown, query?: Query) => request<T>("POST", path, { body, query }),
  patch: <T>(path: string, body: unknown) => request<T>("PATCH", path, { body }),
  del: (path: string) => request<void>("DELETE", path),

  /** CSV export needs the bearer header, so it can't be a plain <a href>. */
  async download(path: string, query: Query, fallbackName: string) {
    const res = await fetch(url(path, query), { headers: { Authorization: `Bearer ${session.token ?? ""}` } });
    if (!res.ok) {
      const data = await res.json().catch(() => null);
      if (res.status === 401) onUnauthorized();
      throw new ApiError(res.status, data?.error?.code ?? "http_error", data?.error?.message ?? "Download failed");
    }
    const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") ?? "")?.[1] ?? fallbackName;
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  },
};

/** 422 validation_error -> {field: message} so forms can show errors next to inputs. */
export function fieldErrors(e: unknown): Record<string, string> {
  if (!(e instanceof ApiError)) return {};
  const errs = (e.details?.errors as { field: string; message: string }[] | undefined) ?? [];
  const out: Record<string, string> = {};
  for (const x of errs) {
    const key = x.field.split(".").pop() || "_";
    out[key] = x.message.replace(/^Value error, /, "");
  }
  return out;
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  if (e instanceof Error) return e.message;
  return "Something went wrong";
}
