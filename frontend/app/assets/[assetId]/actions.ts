"use server";

import { redirect } from "next/navigation";

import { startInvestigation } from "@/lib/actions";

export async function startInvestigationAndRedirect(assetId: string): Promise<void> {
  const result = await startInvestigation(assetId);
  if (result.ok && result.jobId) {
    redirect(`/investigations/${result.jobId}`);
  }
  redirect(`/assets/${assetId}?investigationError=${encodeURIComponent(result.error ?? "Investigation failed to start")}`);
}
