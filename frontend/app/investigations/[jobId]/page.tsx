// Investigation page (Task 19.4) + Human approval UI (Task 19.5).
//
// Shows: Asset Analysis, Contract Analysis, Renewal Analysis,
// Capacity Analysis, Vendor Analysis, RAG Analysis, Risk Analysis,
// Cost Analysis, Recommendation - all sourced from one completed
// InfraRenewFlow result (GET /investigations/{job_id}), never
// recomputed or invented on the frontend.
//
// Buttons: Approve Recommendation, Reject Recommendation, Request
// Re-analysis, Add Comment (a comment field attached to the approve/
// reject decision - Task 18.1 never defined a standalone comment-
// storage endpoint, so this page does not invent one). Always
// displays AI GENERATED and HUMAN APPROVAL REQUIRED.

import { notFound } from "next/navigation";
import type { ReactNode } from "react";

import { getInvestigation } from "@/lib/api";
import { AiGeneratedBadge, DraftBadge, HumanApprovalRequiredBadge } from "../../components/badges";
import { KeyValueGrid } from "../../components/key-value-grid";
import { Nav } from "../../components/nav";
import { PipelineVisualization } from "../../components/pipeline-visualization";
import { approveAndRedirect, rejectAndRedirect, requestReanalysisAndRedirect } from "./actions";
import { InvestigationPoller } from "./investigation-poller";

export default async function InvestigationPage({
  params,
  searchParams,
}: {
  params: Promise<{ jobId: string }>;
  searchParams: Promise<{ decided?: string; decisionError?: string }>;
}) {
  const { jobId } = await params;
  const { decided, decisionError } = await searchParams;

  const investigation = await getInvestigation(jobId);
  if (!investigation) notFound();

  const result = investigation.result;
  const recommendation = result?.recommendation ?? null;
  const draft = result?.communication_draft ?? null;

  const boundApprove = approveAndRedirect.bind(null, jobId);
  const boundReject = rejectAndRedirect.bind(null, jobId);
  const boundReanalyze = investigation.asset_id
    ? requestReanalysisAndRedirect.bind(null, investigation.asset_id)
    : undefined;

  return (
    <>
      <Nav />
      <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-10">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-semibold tracking-tight">Investigation</h1>
          <div className="flex gap-2">
            <AiGeneratedBadge />
            <HumanApprovalRequiredBadge />
          </div>
        </div>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Job {investigation.job_id} · Status: {investigation.status}
        </p>

        <InvestigationPoller jobId={jobId} initialStatus={investigation.status} />

        <div className="mt-6">
          <h2 className="text-lg font-semibold">Execution Pipeline</h2>
          <div className="mt-3">
            <PipelineVisualization investigationStatus={investigation.status} result={result} />
          </div>
        </div>

        {decided && (
          <p className="mt-4 rounded-md bg-green-50 px-4 py-2 text-sm text-green-700 dark:bg-green-900/30 dark:text-green-300">
            Recommendation {decided}. No real commercial transaction was executed - this only recorded the human
            decision.
          </p>
        )}
        {decisionError && (
          <p className="mt-4 rounded-md bg-red-50 px-4 py-2 text-sm text-red-700 dark:bg-red-900/30 dark:text-red-300">
            {decisionError}
          </p>
        )}

        {investigation.status === "failed" && (
          <p className="mt-6 rounded-md bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-900/30 dark:text-red-300">
            Investigation failed: {investigation.error ?? "unknown error"}
          </p>
        )}

        {result?.stopped_at && (
          <p className="mt-6 rounded-md bg-amber-50 px-4 py-3 text-sm text-amber-800 dark:bg-amber-900/30 dark:text-amber-200">
            Investigation stopped at &quot;{result.stopped_at}&quot;: {result.validation_error ?? result.load_error}
          </p>
        )}

        {result?.crew_execution_failed && (
          <p className="mt-6 rounded-md bg-gray-50 px-4 py-3 text-xs text-gray-600 dark:bg-gray-900/40 dark:text-gray-400">
            The live multi-agent Crew could not run ({result.crew_error}). The analysis below was produced by
            InfraRenewFlow&apos;s deterministic fallback path instead.
          </p>
        )}

        {recommendation && (
          <>
            <Section title="Asset Analysis">
              <KeyValueGrid data={recommendation.current_state} />
            </Section>
            <Section title="Contract Analysis">
              <KeyValueGrid data={recommendation.contract_state} />
            </Section>
            <Section title="Renewal Analysis">
              <KeyValueGrid data={recommendation.risk.renewal_timing} />
            </Section>
            <Section title="Capacity Analysis">
              <KeyValueGrid data={recommendation.risk.capacity} />
            </Section>
            <Section title="Vendor Analysis">
              <KeyValueGrid data={recommendation.risk.vendor_state} />
            </Section>
            <Section title="RAG Analysis">
              <KeyValueGrid data={recommendation.risk.policy} />
              {recommendation.evidence.conflicting_evidence_detected && (
                <p className="mt-2 text-sm text-amber-700 dark:text-amber-300">
                  Conflicting policy documents were retrieved - not silently resolved.
                </p>
              )}
            </Section>
            <Section title="Risk Analysis">
              <KeyValueGrid data={recommendation.risk.business_criticality} />
              <div className="mt-3">
                <KeyValueGrid data={recommendation.risk.lifecycle} />
              </div>
              {recommendation.evidence.risk_missing_evidence_factors.length > 0 && (
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                  Missing evidence: {recommendation.evidence.risk_missing_evidence_factors.join(", ")}
                </p>
              )}
            </Section>
            <Section title="Cost Analysis">
              <div className="space-y-3">
                {Object.entries(recommendation.cost_analysis).map(([option, details]) => (
                  <div key={option} className="rounded-md border border-gray-200 p-3 text-sm dark:border-gray-800">
                    <p className="font-medium">{option.replaceAll("_", " ")}</p>
                    <p className="mt-1 text-gray-600 dark:text-gray-300">
                      {details.evidence_available
                        ? `Total cost: ${details.total_cost?.toLocaleString()}`
                        : "Not computable - required assumptions were not supplied."}
                    </p>
                    {details.assumptions.length > 0 && (
                      <p className="mt-1 text-xs text-gray-400">Assumptions: {details.assumptions.join("; ")}</p>
                    )}
                  </div>
                ))}
              </div>
            </Section>

            <Section title="Recommendation">
              <p className="text-sm">
                {recommendation.recommended_next_action ?? "No next action was proposed - evidence was insufficient."}
              </p>
              {draft && (
                <div className="mt-4 rounded-md border border-gray-200 p-4 text-sm dark:border-gray-800">
                  <div className="mb-2 flex items-center justify-between">
                    <p className="font-medium">Draft vendor communication</p>
                    <DraftBadge>{draft.status}</DraftBadge>
                  </div>
                  <p className="text-xs text-gray-400">{draft.subject}</p>
                  <p className="mt-2 whitespace-pre-wrap text-gray-600 dark:text-gray-300">{draft.body}</p>
                </div>
              )}

              <form className="mt-6 space-y-3" action={boundApprove}>
                <div>
                  <label htmlFor="actor" className="block text-xs font-medium text-gray-500 dark:text-gray-400">
                    Your name
                  </label>
                  <input
                    id="actor"
                    name="actor"
                    type="text"
                    required
                    className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm dark:border-gray-700 dark:bg-gray-900"
                  />
                </div>
                <div>
                  <label htmlFor="comment" className="block text-xs font-medium text-gray-500 dark:text-gray-400">
                    Add Comment
                  </label>
                  <textarea
                    id="comment"
                    name="comment"
                    rows={3}
                    className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm dark:border-gray-700 dark:bg-gray-900"
                    placeholder="Recorded alongside your approval or rejection."
                  />
                </div>
                <div className="flex flex-wrap gap-3">
                  <button
                    type="submit"
                    formAction={boundApprove}
                    className="rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-500"
                  >
                    Approve Recommendation
                  </button>
                  <button
                    type="submit"
                    formAction={boundReject}
                    className="rounded-md bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-500"
                  >
                    Reject Recommendation
                  </button>
                </div>
              </form>

              {boundReanalyze && (
                <form action={boundReanalyze} className="mt-3">
                  <button
                    type="submit"
                    className="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium hover:bg-gray-50 dark:border-gray-700 dark:hover:bg-gray-900"
                  >
                    Request Re-analysis
                  </button>
                </form>
              )}

              <p className="mt-4 text-xs text-gray-400">
                Approving or rejecting only records a human decision - it never executes a real commercial
                transaction.
              </p>
            </Section>
          </>
        )}
      </main>
    </>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8">
      <h2 className="text-lg font-semibold">{title}</h2>
      <div className="mt-3">{children}</div>
    </section>
  );
}
