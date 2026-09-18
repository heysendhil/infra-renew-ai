// Dashboard (Task 19.1). Shows: Total Assets, Upcoming Renewals,
// Renewals <30 Days, Renewals <90 Days, High Risk, Estimated Renewal
// Spend - every figure sourced from GET /dashboard/summary
// (backend/app/api/dashboard.py), never computed or invented here.

import Link from "next/link";

import { getDashboardSummary } from "@/lib/api";
import { formatCurrencyAmounts } from "@/lib/format";
import { Nav } from "./components/nav";
import { StatCard } from "./components/stat-card";

export default async function DashboardPage() {
  const summary = await getDashboardSummary();

  return (
    <>
      <Nav />
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-10">
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Infrastructure renewal overview, sourced live from the InfraRenew AI backend.
        </p>

        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <StatCard label="Total Assets" value={summary.total_assets.toLocaleString()} />
          <StatCard label="Upcoming Renewals" value={summary.upcoming_renewals_count.toLocaleString()} />
          <StatCard label="Renewals < 30 Days" value={summary.renewals_within_30_days.toLocaleString()} />
          <StatCard label="Renewals < 90 Days" value={summary.renewals_within_90_days.toLocaleString()} />
          <StatCard
            label="High Risk"
            value={summary.high_risk_evidence_available ? String(summary.high_risk_count) : "Not available"}
            unavailableReason={
              summary.high_risk_evidence_available
                ? undefined
                : "Requires live LLM risk assessment (Phase 12) - not available in this environment."
            }
          />
          <StatCard
            label="Estimated Renewal Spend"
            value={
              summary.estimated_renewal_spend_evidence_available
                ? formatCurrencyAmounts(summary.estimated_renewal_spend)
                : "No cost data available"
            }
          />
        </div>

        <div className="mt-8">
          <Link href="/renewals" className="text-sm font-medium text-blue-600 hover:underline dark:text-blue-400">
            View the full renewal table →
          </Link>
        </div>
      </main>
    </>
  );
}
