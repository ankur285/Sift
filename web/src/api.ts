// Thin fetch wrappers for api/main.py. In dev, Vite proxies /api to localhost:8000.
import { useEffect, useState } from "react";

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
