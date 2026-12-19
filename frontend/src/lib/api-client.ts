/** Shared fetch utilities — timeouts, safe error parsing */

export const API_TIMEOUT_MS = 30_000;
export const AUTH_TIMEOUT_MS = 95_000;
export const HEALTH_TIMEOUT_MS = 95_000;
export const STREAM_TIMEOUT_MS = 120_000;

export function createAbortSignal(timeoutMs: number = API_TIMEOUT_MS): AbortSignal {
  return AbortSignal.timeout(timeoutMs);
}

export function isTimeoutError(err: unknown): boolean {
  if (!(err instanceof Error)) return false;
  return (
    err.name === "TimeoutError" ||
    err.name === "AbortError" ||
    /timed?\s*out|aborted/i.test(err.message)
  );
}

export function isNetworkError(err: unknown): boolean {
  if (!(err instanceof Error)) return false;
  return (
    err.name === "TypeError" ||
    /fetch|network|failed to fetch/i.test(err.message)
  );
}

export function isWakeableStatus(status: number): boolean {
  return status === 502 || status === 503 || status === 504;
}

export function formatAuthError(
  err: unknown,
  status: number | null,
  fallback: string,
): string {
  if (status === 429) {
    return "Too many attempts. Please wait a minute and try again.";
  }
  if (status !== null && isWakeableStatus(status)) {
    return "Server is waking up. Please wait a moment and try again.";
  }
  if (status !== null && err instanceof Error) {
    return err.message;
  }
  if (isTimeoutError(err)) {
    return "Server is taking longer than usual to wake up. Please try again in a moment.";
  }
  if (isNetworkError(err)) {
    return "Cannot reach the server yet. It may still be starting up—please try again.";
  }
  return fallback;
}

export async function parseApiError(res: Response): Promise<string> {
  try {
    const err = await res.json();
    if (typeof err.detail === "string") return err.detail;
    if (Array.isArray(err.detail)) return "Invalid request";
    return JSON.stringify(err.detail);
  } catch {
    return res.statusText || "Request failed";
  }
}
