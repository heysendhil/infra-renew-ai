"use server";

// Server Actions (React Server Functions) - the only way the browser
// ever triggers a backend mutation. Each function here runs on the
// Next.js server and calls FastAPI directly (server-to-server); the
// browser never talks to FastAPI, so no CORS configuration is needed
// on the backend at all.

import { revalidatePath } from "next/cache";

import { BACKEND_URL } from "./api";
import type { ApprovalActionResponse, InvestigationAccepted, InvestigationStatus } from "./types";

// Task 23.4, hardened: the backend's write/action endpoints now
// require a real, verified `Authorization: Bearer <token>` credential
// (backend/app/security/authorization.py) - the earlier, genuinely
// unverified `X-User-Role` header no longer authenticates anything.
// V1 has no login/session/role-selection UI (out of scope per
// CLAUDE.md - real RBAC/OIDC is V1.5), so this single-user demo app's
// server-initiated mutations authenticate as the one, highest-
// privilege role using a real, environment-configured shared secret -
// identical in spirit to what every pre-existing backend test does by
// default (tests/conftest.py's AUTHORIZED_ROLE_HEADERS), but now a
// genuine credential rather than a self-declared claim. `AUTH_TOKEN_
// APPROVER` is read only on this "use server" module (never bundled to
// the browser) and is never logged. If it is unset, no Authorization
// header is sent at all - the backend then correctly, honestly
// rejects the request with 401 rather than this file silently
// substituting an insecure placeholder credential.
const ACTION_HEADERS: Record<string, string> = {
  "Content-Type": "application/json",
  ...(process.env.AUTH_TOKEN_APPROVER
    ? { Authorization: `Bearer ${process.env.AUTH_TOKEN_APPROVER}` }
    : {}),
};

export interface StartInvestigationResult {
  ok: boolean;
  jobId?: string;
  error?: string;
}

export async function startInvestigation(assetId: string): Promise<StartInvestigationResult> {
  const response = await fetch(new URL("/renewals/investigate", BACKEND_URL), {
    method: "POST",
    headers: ACTION_HEADERS,
    body: JSON.stringify({ asset_id: assetId }),
    cache: "no-store",
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    return { ok: false, error: body.detail ?? `Investigation request failed (${response.status})` };
  }

  const accepted = (await response.json()) as InvestigationAccepted;
  revalidatePath(`/assets/${assetId}`);
  return { ok: true, jobId: accepted.job_id };
}

export interface ApprovalResult {
  ok: boolean;
  response?: ApprovalActionResponse;
  error?: string;
}

async function recordApprovalAction(
  recommendationId: string,
  action: "approve" | "reject",
  actor: string | null,
  comment: string | null,
): Promise<ApprovalResult> {
  const response = await fetch(new URL(`/recommendations/${recommendationId}/${action}`, BACKEND_URL), {
    method: "POST",
    headers: ACTION_HEADERS,
    body: JSON.stringify({ actor, comment }),
    cache: "no-store",
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    return { ok: false, error: body.detail ?? `Request failed (${response.status})` };
  }

  const result = (await response.json()) as ApprovalActionResponse;
  revalidatePath(`/investigations/${recommendationId}`);
  return { ok: true, response: result };
}

export async function approveRecommendation(
  recommendationId: string,
  actor: string | null,
  comment: string | null,
): Promise<ApprovalResult> {
  return recordApprovalAction(recommendationId, "approve", actor, comment);
}

export async function rejectRecommendation(
  recommendationId: string,
  actor: string | null,
  comment: string | null,
): Promise<ApprovalResult> {
  return recordApprovalAction(recommendationId, "reject", actor, comment);
}

// Called from a Client Component (the investigation status poller) -
// Client Components can only invoke Server Functions, never
// server-only modules like lib/api.ts directly, so this is a thin,
// pollable wrapper around GET /investigations/{job_id}.
export async function getInvestigationStatusAction(jobId: string): Promise<InvestigationStatus | null> {
  const response = await fetch(new URL(`/investigations/${jobId}`, BACKEND_URL), { cache: "no-store" });
  if (!response.ok) return null;
  const body = (await response.json()) as { status: InvestigationStatus };
  return body.status;
}
