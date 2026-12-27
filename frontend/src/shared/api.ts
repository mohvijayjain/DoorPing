import { useCallback, useEffect, useState } from "react";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function call<T>(method: string, url: string, body?: object): Promise<T> {
  const reply = await fetch("/api" + url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body && JSON.stringify(body),
  });
  if (reply.ok) return reply.json();
  const problem = await reply.json().catch(() => ({}));
  throw new ApiError(reply.status, typeof problem.detail === "string" ? problem.detail : "Something went wrong. Please try again.");
}

export const get = <T>(url: string) => call<T>("GET", url);
export const post = <T>(url: string, body: object = {}) => call<T>("POST", url, body);

// Read an address now, and again every few seconds, so the page stays live
export function useLive<T>(url: string, seconds: number) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [updatedAt, setUpdatedAt] = useState("");

  const reload = useCallback(async () => {
    try {
      setData(await get<T>(url));
      setError(null);
      setUpdatedAt(new Date().toISOString());
    } catch (problem) {
      setError(problem instanceof ApiError ? problem : new ApiError(0, "No connection. Trying again."));
    }
  }, [url]);

  useEffect(() => {
    let stopped = false;
    let timer = 0;
    // Wait for each answer before asking again, so slow calls never pile up
    const loop = async () => {
      if (!document.hidden) await reload();
      if (!stopped) timer = window.setTimeout(loop, seconds * 1000);
    };
    loop();
    // Coming back to this tab: update at once
    const onReturn = () => { if (!document.hidden) reload(); };
    document.addEventListener("visibilitychange", onReturn);
    return () => {
      stopped = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onReturn);
    };
  }, [reload, seconds]);

  return { data, error, setData, reload, updatedAt };
}
