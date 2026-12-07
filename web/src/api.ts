// Data access. Dashboards are static JSON shipped with the site (scripts/export_static.py);
// Ask and uploads call the API server (api/main.py). In dev, Vite proxies /api to localhost:8000.
import { useEffect, useState } from "react";

/** API server origin, set at build time when the API lives on another domain (VITE_API_URL).
 *  Accepts a bare hostname (what Render provides) or a full URL. Empty = same origin. */
const rawApi = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");
const API_ORIGIN = rawApi && !/^https?:\/\//.test(rawApi) ? `https://${rawApi}` : rawApi;
export const apiUrl = (path: string) => API_ORIGIN + path;

/** A file from web/public/, respecting the site's base path. */
export const assetUrl = (path: string) => import.meta.env.BASE_URL + path;
export const dataUrl = (path: string) => assetUrl(`data/${path}`);

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** fetch + JSON, turning the API's {"detail": "..."} errors into readable messages. */
export async function api<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, init);
  } catch {
    throw new ApiError(0, "Can't reach the Sift server. Check your connection and try again.");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${res.status}).`;
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const postJson = <T,>(url: string, body: unknown) =>
  api<T>(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

/** Load `url` (skipped while null). Re-fetches when the url changes; stale responses are ignored. */
export function useApi<T>(url: string | null): { data: T | undefined; error: string | null; loading: boolean } {
  const [state, setState] = useState<{ url: string | null; data?: T; error: string | null }>({ url: null, error: null });
  useEffect(() => {
    if (!url) return;
    let live = true;
    api<T>(url).then(
      (data) => live && setState({ url, data, error: null }),
      (e: Error) => live && setState({ url, error: e.message }),
    );
    return () => {
      live = false;
    };
  }, [url]);
  const current = state.url === url;
  return {
    data: current ? state.data : undefined,
    error: current ? state.error : null,
    loading: !!url && !current,
  };
}
