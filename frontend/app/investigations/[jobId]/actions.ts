"use server";

import { redirect } from "next/navigation";

import { approveRecommendation, rejectRecommendation, startInvestigation } from "@/lib/actions";

function buildRedirect(jobId: string, params: Record<string, string>): string {
  const search = new URLSearchParams(params).toString();
  return `/investigations/${jobId}${search ? `?${search}` : ""}`;
}

export async function approveAndRedirect(jobId: string, formData: FormData): Promise<void> {
  const actor = (formData.get("actor") as string | null)?.trim() || null;
  const comment = (formData.get("comment") as string | null)?.trim() || null;

  const result = await approveRecommendation(jobId, actor, comment);
  redirect(
    buildRedirect(jobId, result.ok ? { decided: "approved" } : { decisionError: result.error ?? "Approval failed" }),
  );
}

export async function rejectAndRedirect(jobId: string, formData: FormData): Promise<void> {
  const actor = (formData.get("actor") as string | null)?.trim() || null;
  const comment = (formData.get("comment") as string | null)?.trim() || null;

  const result = await rejectRecommendation(jobId, actor, comment);
  redirect(
    buildRedirect(jobId, result.ok ? { decided: "rejected" } : { decisionError: result.error ?? "Rejection failed" }),
  );
}

export async function requestReanalysisAndRedirect(assetId: string): Promise<void> {
  const result = await startInvestigation(assetId);
  if (result.ok && result.jobId) {
    redirect(`/investigations/${result.jobId}`);
  }
  redirect(`/assets/${assetId}?investigationError=${encodeURIComponent(result.error ?? "Re-analysis failed to start")}`);
}
