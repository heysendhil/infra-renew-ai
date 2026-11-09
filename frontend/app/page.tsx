// Dashboard (Task 19.1). Shows: Total Assets, Upcoming Renewals,
// Renewals <30 Days, Renewals <90 Days, High Risk, Estimated Renewal
// Spend - every headline figure sourced from GET /dashboard/summary
// (backend/app/api/dashboard.py), never computed or invented here.
//
// The supporting panels (renewal pipeline, next renewals, spend by
// vendor, portfolio composition) are plain counts/sums over the real
// /renewals/upcoming, /assets and /contracts responses - aggregation
// of returned records only, no estimates and no risk scoring (risk
// remains an LLM-only judgment, shown as unavailable).

import Link from "next/link";
import type { ReactNode } from "react";

import { getDashboardSummary, listAssets, listContracts, listUpcomingRenewals } from "@/lib/api";
import { formatDate, formatMoney, formatMoneyByCurrency, humanize } from "@/lib/format";
import type { UpcomingRenewal } from "@/lib/types";
import { RenewalWindowBadge } from "./components/badges";
import { Nav } from "./components/nav";
import { StatCard } from "./components/stat-card";

const WINDOWS: { key: string; label: string; bar: string; dot: string }[] = [
  { key: "<30 days", label: "Under 30 days", bar: "bg-red-500", dot: "bg-red-500" },
  { key: "31-60 days", label: "31–60 days", bar: "bg-orange-400", dot: "bg-orange-400" },
  { key: "61-120 days", label: "61–120 days", bar: "bg-amber-300", dot: "bg-amber-300" },
];

function countBy<T>(items: T[], key: (item: T) => string): [string, number][] {
  const counts = new Map<string, number>();
  for (const item of items) counts.set(key(item), (counts.get(key(item)) ?? 0) + 1);
  return [...counts.entries()].sort((a, b) => b[1] - a[1]);
}

function Panel({
  title,
  subtitle,
  action,
  children,
  className = "",
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 ${className}`}
    >
      <header className="flex items-start justify-between gap-4 border-b border-slate-100 px-5 py-4 dark:border-slate-800">
        <div>
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">{subtitle}</p>}
        </div>
        {action}
      </header>
      <div className="p-5">{children}</div>
    </section>
  );
}

function BarList({ rows, total, barClass }: { rows: [string, string, number][]; total: number; barClass: string }) {
  if (rows.length === 0) return <p className="text-sm text-slate-500 dark:text-slate-400">No data on file.</p>;
  return (
    <ul className="space-y-3">
      {rows.map(([label, display, value]) => (
        <li key={label}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="truncate text-slate-700 dark:text-slate-300">{label}</span>
            <span className="shrink-0 font-medium tabular-nums text-slate-900 dark:text-white">{display}</span>
          </div>
          <div className="mt-1.5 h-1.5 rounded-full bg-slate-100 dark:bg-slate-800">
            <div className={`h-1.5 rounded-full ${barClass}`} style={{ width: `${total > 0 ? Math.max((value / total) * 100, 2) : 0}%` }} />
          </div>
        </li>
      ))}
    </ul>
  );
}

function RenewalPipeline({ upcoming }: { upcoming: UpcomingRenewal[] }) {
  const counts = WINDOWS.map((w) => ({ ...w, count: upcoming.filter((r) => r.renewal_window === w.key).length }));
  const total = counts.reduce((sum, w) => sum + w.count, 0);
  return (
    <div>
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
        {counts.map((w) =>
          w.count > 0 ? (
            <div key={w.key} className={w.bar} style={{ width: `${(w.count / total) * 100}%` }} title={`${w.label}: ${w.count}`} />
          ) : null,
        )}
      </div>
      <div className="mt-4 grid grid-cols-3 gap-4">
        {counts.map((w) => (
          <div key={w.key}>
            <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <span className={`h-2 w-2 rounded-full ${w.dot}`} />
              {w.label}
            </div>
            <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900 dark:text-white">{w.count}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

export default async function DashboardPage() {
  const [summary, upcoming, assets, contracts] = await Promise.all([
    getDashboardSummary(),
    listUpcomingRenewals(),
    listAssets(),
    listContracts(),
  ]);

  const assetsById = new Map(assets.map((asset) => [asset.id, asset]));
  const contractsById = new Map(contracts.map((contract) => [contract.id, contract]));
  const nextRenewals = [...upcoming].sort((a, b) => a.days_to_expiry - b.days_to_expiry).slice(0, 6);

  // Upcoming spend by vendor: the same contracts and recurring_cost the
  // headline "Estimated Renewal Spend" sums, grouped by vendor.
  const spendByVendor = new Map<string, { amount: number; currency: string | null }>();
  for (const renewal of upcoming) {
    const contract = contractsById.get(renewal.contract_id);
    if (contract?.recurring_cost == null) continue;
    const key = `${renewal.vendor_name}|${contract.currency ?? ""}`;
    const current = spendByVendor.get(key) ?? { amount: 0, currency: contract.currency };
    spendByVendor.set(key, { amount: current.amount + contract.recurring_cost, currency: contract.currency });
  }
  const vendorRows = [...spendByVendor.entries()]
    .sort((a, b) => b[1].amount - a[1].amount)
    .slice(0, 6)
    .map(([key, { amount, currency }]): [string, string, number] => [key.split("|")[0], formatMoney(amount, currency), amount]);
  const vendorMax = vendorRows.length ? vendorRows[0][2] : 0;

  const categoryRows = countBy(assets, (a) => a.category).map(([k, n]): [string, string, number] => [humanize(k), String(n), n]);
  const lifecycleRows = countBy(assets, (a) => a.lifecycle_status).map(([k, n]): [string, string, number] => [humanize(k), String(n), n]);
  const productionCount = assets.filter((a) => a.environment === "production").length;
  const asOf = new Date().toISOString().slice(0, 10);

  return (
    <>
      <Nav />
      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
              Infrastructure lifecycle
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 dark:text-white">Renewal Overview</h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Portfolio position as of {asOf} · renewal window of 120 days
            </p>
          </div>
          <Link
            href="/renewals"
            className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-500"
          >
            Review renewals
          </Link>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <StatCard
            label="Total Assets"
            value={summary.total_assets.toLocaleString()}
            hint={`${productionCount} in production`}
          />
          <StatCard
            label="Upcoming Renewals"
            value={summary.upcoming_renewals_count.toLocaleString()}
            hint="Within 120 days"
            tone="accent"
          />
          <StatCard
            label="Renewals < 30 Days"
            value={summary.renewals_within_30_days.toLocaleString()}
            hint="Immediate attention"
            tone="critical"
          />
          <StatCard
            label="Renewals < 90 Days"
            value={summary.renewals_within_90_days.toLocaleString()}
            hint="Plan this quarter"
            tone="warning"
          />
          <StatCard
            label="High Risk"
            value={summary.high_risk_evidence_available ? String(summary.high_risk_count) : "Not available"}
            unavailableReason={
              summary.high_risk_evidence_available ? undefined : "Requires live LLM risk assessment."
            }
          />
          <StatCard
            label="Est. Renewal Spend"
            value={
              summary.estimated_renewal_spend_evidence_available
                ? formatMoneyByCurrency(summary.estimated_renewal_spend, true)
                : "No cost data"
            }
            hint={
              summary.estimated_renewal_spend_evidence_available
                ? formatMoneyByCurrency(summary.estimated_renewal_spend)
                : undefined
            }
          />
        </div>

        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <Panel title="Renewal pipeline" subtitle="Contracts expiring in the next 120 days, by urgency">
              <RenewalPipeline upcoming={upcoming} />
            </Panel>

            <Panel
              title="Next renewals"
              subtitle="Soonest contract expiries"
              action={
                <Link href="/renewals" className="text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400">
                  View all →
                </Link>
              }
              className="overflow-hidden"
            >
              <div className="-m-5 overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 text-left text-xs font-medium uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:text-slate-400">
                      <th className="px-5 py-2.5">Asset</th>
                      <th className="px-5 py-2.5">Vendor</th>
                      <th className="px-5 py-2.5">Expiry</th>
                      <th className="px-5 py-2.5 text-right">Days</th>
                      <th className="px-5 py-2.5 text-right">Annual cost</th>
                      <th className="px-5 py-2.5">Window</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {nextRenewals.map((renewal) => {
                      const asset = assetsById.get(renewal.asset_id);
                      const contract = contractsById.get(renewal.contract_id);
                      return (
                        <tr key={renewal.contract_id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                          <td className="max-w-[16rem] px-5 py-3">
                            <Link
                              href={`/assets/${renewal.asset_id}`}
                              className="block truncate font-medium text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400"
                            >
                              {asset?.name ?? renewal.asset_id}
                            </Link>
                            {asset && <span className="text-xs text-slate-500 dark:text-slate-400">{humanize(asset.environment)}</span>}
                          </td>
                          <td className="px-5 py-3 text-slate-700 dark:text-slate-300">{renewal.vendor_name}</td>
                          <td className="px-5 py-3 tabular-nums text-slate-700 dark:text-slate-300">{formatDate(renewal.end_date)}</td>
                          <td className="px-5 py-3 text-right font-medium tabular-nums text-slate-900 dark:text-white">
                            {renewal.days_to_expiry}
                          </td>
                          <td className="px-5 py-3 text-right tabular-nums text-slate-700 dark:text-slate-300">
                            {contract?.recurring_cost != null ? formatMoney(contract.recurring_cost, contract.currency) : "—"}
                          </td>
                          <td className="px-5 py-3">
                            <RenewalWindowBadge window={renewal.renewal_window} />
                          </td>
                        </tr>
                      );
                    })}
                    {nextRenewals.length === 0 && (
                      <tr>
                        <td colSpan={6} className="px-5 py-8 text-center text-slate-500 dark:text-slate-400">
                          No contracts expire within the renewal window.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </Panel>
          </div>

          <div className="space-y-6">
            <Panel title="Upcoming spend by vendor" subtitle="Annual cost of contracts in the renewal window">
              <BarList rows={vendorRows} total={vendorMax} barClass="bg-indigo-500" />
            </Panel>

            <Panel title="Governance">
              <ul className="space-y-3 text-sm">
                <li className="flex gap-3">
                  <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-amber-500" />
                  <span className="text-slate-700 dark:text-slate-300">
                    <span className="font-medium text-slate-900 dark:text-white">Human approval required</span> for every
                    renewal, purchase or vendor communication. The AI only recommends.
                  </span>
                </li>
                <li className="flex gap-3">
                  <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-slate-400" />
                  <span className="text-slate-700 dark:text-slate-300">
                    <span className="font-medium text-slate-900 dark:text-white">Risk scoring unavailable</span> until a
                    live LLM is configured; investigations use deterministic evidence.
                  </span>
                </li>
                <li className="flex gap-3">
                  <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-indigo-500" />
                  <span className="text-slate-700 dark:text-slate-300">
                    <span className="font-medium text-slate-900 dark:text-white">Simulated data.</span> No production
                    systems or credentials are connected.
                  </span>
                </li>
              </ul>
            </Panel>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
          <Panel title="Portfolio by category" subtitle={`${assets.length} assets`}>
            <BarList rows={categoryRows} total={assets.length} barClass="bg-slate-400 dark:bg-slate-500" />
          </Panel>
          <Panel title="Lifecycle status" subtitle="Current support and lifecycle position">
            <BarList rows={lifecycleRows} total={assets.length} barClass="bg-teal-500" />
          </Panel>
        </div>
      </main>
    </>
  );
}
