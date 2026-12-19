"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { HEALTH_TIMEOUT_MS } from "@/lib/api-client";

export type BackendStatus = "checking" | "waking" | "ready";

/** Pings /health on mount to wake a sleeping free-tier backend early. */
export function useBackendWarmup(): BackendStatus {
  const [status, setStatus] = useState<BackendStatus>("checking");

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    const slowTimer = setTimeout(() => {
      if (active) setStatus("waking");
    }, 3_000);

    const timeoutTimer = setTimeout(() => {
      controller.abort();
    }, HEALTH_TIMEOUT_MS);

    api
      .health(controller.signal)
      .then(() => {
        if (active) setStatus("ready");
      })
      .catch(() => {
        // Keep silent; submit handler surfaces actionable errors if still down.
        if (active) setStatus("ready");
      })
      .finally(() => {
        clearTimeout(slowTimer);
        clearTimeout(timeoutTimer);
      });

    return () => {
      active = false;
      clearTimeout(slowTimer);
      clearTimeout(timeoutTimer);
      controller.abort();
    };
  }, []);

  return status;
}
