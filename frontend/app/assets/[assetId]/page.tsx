// Asset detail (Task 19.3). Shows: asset, contract, capacity,
// lifecycle, renewal, risk and cost.
//
// Risk and cost are only available through a completed investigation
// (Phase 17/18) - there is no standalone per-asset risk/cost GET
// endpoint (Task 18.1 never named one). This page shows the most
// recent completed investigation's risk/cost when one exists, and
// otherwise offers to start one (Task 19.4's investigation flow),
// rather than fabricating a value.

import Link from "next/link";
import { notFound } from "next/navigation";

import { getAsset, listContracts, listInvestigationsForAsset } from "@/lib/api";
import { formatDate, formatNullable } from "@/lib/format";
import { Nav } from "../../components/nav";
import { startInvestigationAndRedirect } from "./actions";

export default async function AssetDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ assetId: string }>;
  searchParams: Promise<{ investigationError?: string }>;
}) {
  const { assetId } = await params;
  const { investigationError } = await searchParams;

  const [asset, allContracts, investigations] = await Promise.all([
    getAsset(assetId),
    listContracts(),
    listInvestigationsForAsset(assetId),
  ]);

  if (!asset) notFound();

  const contracts = allContracts.filter((contract) => contract.asset_id === assetId);
  const latestCompleted = investigations.find((investigation) => investigation.status === "completed");
  const recommendation = latestCompleted?.result?.recommendation ?? null;

  const boundStartInvestigation = startInvestigationAndRedirect.bind(null, assetId);

  return (
    <>
      <Nav />
      <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-10">
        <h1 className="text-2xl font-semibold tracking-tight">{asset.name}</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          {asset.category} · {asset.vendor} · {asset.environment}
        </p>

        {investigationError && (
          <p className="mt-4 rounded-md bg-red-50 px-4 py-2 text-sm text-red-700 dark:bg-red-900/30 dark:text-red-300">
            {investigationError}
          </p>
        )}

        <section className="mt-8">
          <h2 className="text-lg font-semibold">Asset</h2>
          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
            <Field label="Model" value={formatNullable(asset.model)} />
            <Field label="Serial Number" value={formatNullable(asset.serial_number)} />
            <Field label="Business Owner" value={formatNullable(asset.business_owner)} />
            <Field label="Purchase Cost" value={formatNullable(asset.purchase_cost)} />
            <Field label="Currency" value={formatNullable(asset.currency)} />
          </dl>
        </section>

        <section className="mt-8">
          <h2 className="text-lg font-semibold">Lifecycle</h2>
          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
            <Field label="Lifecycle Status" value={asset.lifecycle_status} />
            <Field label="Support End Date" value={formatDate(asset.support_end_date)} />
            <Field label="Installation Date" value={formatDate(asset.installation_date)} />
          </dl>
        </section>

        <section className="mt-8">
          <h2 className="text-lg font-semibold">Capacity</h2>
          {asset.capacity_total != null ? (
            <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
              <Field label="Total" value={`${asset.capacity_total} ${asset.capacity_unit ?? ""}`} />
              <Field label="Usable" value={formatNullable(asset.capacity_usable)} />
              <Field label="Utilized" value={formatNullable(asset.capacity_utilized)} />
            </dl>
          ) : (
            <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">No capacity data on file.</p>
          )}
        </section>

        <section className="mt-8">
          <h2 className="text-lg font-semibold">Contract &amp; Renewal</h2>
          {contracts.length === 0 ? (
            <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">No contract on file for this asset.</p>
          ) : (
            <ul className="mt-3 space-y-3">
              {contracts.map((contract) => (
                <li key={contract.id} className="rounded-lg border border-gray-200 p-4 text-sm dark:border-gray-800">
                  <p className="font-medium">{contract.name}</p>
                  <dl className="mt-2 grid grid-cols-2 gap-x-6 gap-y-1 sm:grid-cols-3">
                    <Field label="Contract Number" value={formatNullable(contract.contract_number)} />
                    <Field label="Status" value={contract.status} />
                    <Field label="Expiry" value={formatDate(contract.end_date)} />
                    <Field label="Auto Renewal" value={contract.auto_renewal ? "Yes" : "No"} />
                    <Field
                      label="Recurring Cost"
                      value={
                        contract.recurring_cost != null
                          ? `${contract.recurring_cost.toLocaleString()} ${contract.currency ?? ""}`
                          : "—"
                      }
                    />
                  </dl>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="mt-8">
          <h2 className="text-lg font-semibold">Risk &amp; Cost</h2>
          {recommendation ? (
            <div className="mt-3 space-y-2 text-sm">
              <p>
                Latest investigation:{" "}
                <Link href={`/investigations/${latestCompleted!.job_id}`} className="text-blue-600 hover:underline dark:text-blue-400">
                  view full analysis →
                </Link>
              </p>
              <p className="text-gray-500 dark:text-gray-400">
                {recommendation.evidence.risk_missing_evidence_factors.length > 0
                  ? `Missing evidence: ${recommendation.evidence.risk_missing_evidence_factors.join(", ")}`
                  : "All risk evidence available."}
              </p>
            </div>
          ) : (
            <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
              No investigation has been run for this asset yet. Risk and cost analysis require running an
              investigation.
            </p>
          )}
          <form action={boundStartInvestigation} className="mt-4">
            <button
              type="submit"
              className="rounded-md bg-gray-900 px-4 py-2 text-sm font-medium text-white hover:bg-gray-700 dark:bg-white dark:text-gray-900 dark:hover:bg-gray-200"
            >
              {recommendation ? "Run New Investigation" : "Run Investigation"}
            </button>
          </form>
        </section>

        {investigations.length > 0 && (
          <section className="mt-8">
            <h2 className="text-lg font-semibold">Investigation History</h2>
            <ul className="mt-3 space-y-1 text-sm">
              {investigations.map((investigation) => (
                <li key={investigation.job_id}>
                  <Link href={`/investigations/${investigation.job_id}`} className="text-blue-600 hover:underline dark:text-blue-400">
                    {formatDate(investigation.created_at)} — {investigation.status}
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
    </>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-gray-400">{label}</dt>
      <dd className="mt-0.5">{value}</dd>
    </div>
  );
}
