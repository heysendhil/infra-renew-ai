// Server-side fetch helpers calling the FastAPI backend (Phase 18).
//
// Every call here runs on the Next.js server only (imported from
// Server Components) - the browser never talks to FastAPI directly,
// per docs/architecture.md's "Next.js -> FastAPI -> CrewAI Flow"
// boundary. There is no direct database or CrewAI access from this
// file or anywhere in the frontend.

import type {
  Asset,
  Contract,
  DashboardSummary,
  InvestigationStatusResponse,
  UpcomingRenewal,
  VendorSummary,
} from "./types";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

class BackendError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "BackendError";
  }
}

async function getJson<T>(path: string, searchParams?: Record<string, string | number | undefined>): Promise<T> {
  const url = new URL(path, BACKEND_URL);
  if (searchParams) {
    for (const [key, value] of Object.entries(searchParams)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new BackendError(response.status, `${path} returned ${response.status}`);
  }
  return response.json() as Promise<T>;
}

async function getJsonOrNull<T>(path: string): Promise<T | null> {
  try {
    return await getJson<T>(path);
  } catch (error) {
    if (error instanceof BackendError && error.status === 404) return null;
    throw error;
  }
}

export function listAssets(limit = 200): Promise<Asset[]> {
  return getJson<Asset[]>("/assets", { limit });
}

export function getAsset(assetId: string): Promise<Asset | null> {
  return getJsonOrNull<Asset>(`/assets/${assetId}`);
}

export function listContracts(limit = 200): Promise<Contract[]> {
  return getJson<Contract[]>("/contracts", { limit });
}

export function listVendors(limit = 200): Promise<VendorSummary[]> {
  return getJson<VendorSummary[]>("/vendors", { limit });
}

export function listUpcomingRenewals(withinDays?: number, limit = 200): Promise<UpcomingRenewal[]> {
  return getJson<UpcomingRenewal[]>("/renewals/upcoming", { within_days: withinDays, limit });
}

export function getDashboardSummary(): Promise<DashboardSummary> {
  return getJson<DashboardSummary>("/dashboard/summary");
}

export function getInvestigation(jobId: string): Promise<InvestigationStatusResponse | null> {
  return getJsonOrNull<InvestigationStatusResponse>(`/investigations/${jobId}`);
}

export function listInvestigationsForAsset(assetId: string): Promise<InvestigationStatusResponse[]> {
  return getJson<InvestigationStatusResponse[]>("/investigations", { asset_id: assetId });
}

export { BACKEND_URL, BackendError };
