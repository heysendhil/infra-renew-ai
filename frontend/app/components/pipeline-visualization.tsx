// Agent Visualization (Phase 20, Task 20.1): "Visualize: Flow -> Crew
// -> Agents -> Tools -> Evidence. Statuses: Pending, Running,
// Completed, Failed." Every status here is computed in lib/pipeline.ts
// from the real InvestigationStatusResponse this page already has -
// no fake execution results, no simulation/demo mode.

import { AGENT_TOOL_PAIRS, computePipelineStages } from "@/lib/pipeline";
import type { InvestigationResult, InvestigationStatus } from "@/lib/types";
import { PipelineStatusBadge } from "./badges";

export function PipelineVisualization({
  investigationStatus,
  result,
}: {
  investigationStatus: InvestigationStatus;
  result: InvestigationResult | null;
}) {
  const stages = computePipelineStages(investigationStatus, result);
  const flow = stages[0];
  const crew = stages[1];
  const evidence = stages[stages.length - 1];
  const agentStages = stages.filter((s) => s.layer === "agent");
  const toolStages = stages.filter((s) => s.layer === "tool");

  return (
    <div className="rounded-lg border border-gray-200 p-5 dark:border-gray-800">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <PipelineNode label="Flow" status={flow.status} />
        <Arrow />
        <PipelineNode label="Crew" status={crew.status} />
        <Arrow />
        <PipelineNode label="Evidence" status={evidence.status} />
      </div>

      {crew.status === "failed" && (
        <p className="mt-3 text-xs text-gray-500 dark:text-gray-400">
          The live multi-agent Crew failed before any Agent could complete (no LLM API key configured in this
          environment). Evidence below reflects the deterministic fallback path, not a live Agent/Tool run.
        </p>
      )}

      <div className="mt-5 grid grid-cols-1 gap-2 sm:grid-cols-2">
        {AGENT_TOOL_PAIRS.map((pair, index) => (
          <div key={pair.agent} className="rounded-md border border-gray-100 p-3 text-xs dark:border-gray-800">
            <div className="flex items-center justify-between">
              <span className="font-medium">{pair.agent}</span>
              <PipelineStatusBadge status={agentStages[index].status} />
            </div>
            <div className="mt-1 flex items-center justify-between text-gray-500 dark:text-gray-400">
              <span>{pair.tool}</span>
              <PipelineStatusBadge status={toolStages[index].status} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function PipelineNode({ label, status }: { label: string; status: "pending" | "running" | "completed" | "failed" }) {
  return (
    <div className="flex items-center gap-2 rounded-md border border-gray-200 px-3 py-2 dark:border-gray-800">
      <span className="font-medium">{label}</span>
      <PipelineStatusBadge status={status} />
    </div>
  );
}

function Arrow() {
  return <span className="text-gray-300 dark:text-gray-700">→</span>;
}
