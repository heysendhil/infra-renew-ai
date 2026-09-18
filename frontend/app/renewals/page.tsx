// Renewal table (Task 19.2). Columns: Asset, Vendor, Contract,
// Expiry, Days Remaining, Risk, Annual Cost, Status.
//
// "Risk" is not available per-row without running a live-LLM
// investigation for every asset (Phase 12's overall_risk_level is a
// deliberate LLM-only judgment, never a hard-coded formula) - shown
// as "Investigate to assess" rather than a fabricated value, linking
// to the per-asset investigation flow (Task 19.4).

import Link from "next/link";

import { listAssets, listContracts, listUpcomingRenewals } from "@/lib/api";
import { formatDate } from "@/lib/format";
import { Nav } from "../components/nav";
import { RenewalWindowBadge } from "../components/badges";

export default async function RenewalsPage() {
  const [upcoming, assets, contracts] = await Promise.all([
    listUpcomingRenewals(),
    listAssets(),
    listContracts(),
  ]);

  const assetsById = new Map(assets.map((asset) => [asset.id, asset]));
  const contractsById = new Map(contracts.map((contract) => [contract.id, contract]));

  return (
    <>
      <Nav />
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-10">
        <h1 className="text-2xl font-semibold tracking-tight">Upcoming Renewals</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          {upcoming.length} contract{upcoming.length === 1 ? "" : "s"} within the renewal window.
        </p>

        <div className="mt-6 overflow-x-auto rounded-lg border border-gray-200 dark:border-gray-800">
          <table className="min-w-full divide-y divide-gray-200 text-sm dark:divide-gray-800">
            <thead className="bg-gray-50 dark:bg-gray-900/40">
              <tr className="text-left text-xs font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
                <th className="px-4 py-3">Asset</th>
                <th className="px-4 py-3">Vendor</th>
                <th className="px-4 py-3">Contract</th>
                <th className="px-4 py-3">Expiry</th>
                <th className="px-4 py-3">Days Remaining</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Annual Cost</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-800">
              {upcoming.map((renewal) => {
                const asset = assetsById.get(renewal.asset_id);
                const contract = contractsById.get(renewal.contract_id);
                return (
                  <tr key={renewal.contract_id}>
                    <td className="px-4 py-3">
                      <Link href={`/assets/${renewal.asset_id}`} className="font-medium text-blue-600 hover:underline dark:text-blue-400">
                        {asset?.name ?? renewal.asset_id}
                      </Link>
                    </td>
                    <td className="px-4 py-3">{renewal.vendor_name}</td>
                    <td className="px-4 py-3">{contract?.contract_number ?? contract?.name ?? "—"}</td>
                    <td className="px-4 py-3">{formatDate(renewal.end_date)}</td>
                    <td className="px-4 py-3">{renewal.days_to_expiry}</td>
                    <td className="px-4 py-3">
                      <Link href={`/assets/${renewal.asset_id}`} className="text-xs text-gray-500 hover:underline dark:text-gray-400">
                        Investigate to assess
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      {contract?.recurring_cost != null
                        ? `${contract.recurring_cost.toLocaleString()} ${contract.currency ?? ""}`.trim()
                        : "—"}
                    </td>
                    <td className="px-4 py-3">
                      <RenewalWindowBadge window={renewal.renewal_window} />
                    </td>
                  </tr>
                );
              })}
              {upcoming.length === 0 && (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-gray-500 dark:text-gray-400">
                    No upcoming renewals within the current window.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </main>
    </>
  );
}
