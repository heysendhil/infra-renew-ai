"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { getInvestigationStatusAction } from "@/lib/actions";
import type { InvestigationStatus } from "@/lib/types";

const POLL_INTERVAL_MS = 2000;

// Investigations run as a FastAPI BackgroundTask (Phase 18) and may
// genuinely still be "pending"/"running" when this page first loads -
// this polls GET /investigations/{job_id} (via a Server Action, so no
// direct browser-to-FastAPI call is ever made) and refreshes the page
// once the real status changes, rather than requiring a manual reload.
// `initialStatus` is re-derived from the server on every
// `router.refresh()`, so this component re-renders with the real,
// current status instead of tracking its own client-side copy.
export function InvestigationPoller({ jobId, initialStatus }: { jobId: string; initialStatus: InvestigationStatus }) {
  const router = useRouter();
  const isSettled = initialStatus === "completed" || initialStatus === "failed";

  useEffect(() => {
    if (isSettled) return;

    const interval = setInterval(async () => {
      const status = await getInvestigationStatusAction(jobId);
      if (status && status !== initialStatus) {
        router.refresh();
      }
    }, POLL_INTERVAL_MS);

    return () => clearInterval(interval);
  }, [jobId, initialStatus, isSettled, router]);

  if (isSettled) return null;

  return (
    <p className="mt-2 text-sm text-gray-500 dark:text-gray-400" role="status">
      Investigation is {initialStatus} - this page will refresh automatically.
    </p>
  );
}
