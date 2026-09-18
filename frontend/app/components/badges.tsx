// Hard-coded, unconditional labels per Task 19.5: "Clearly display:
// AI GENERATED, HUMAN APPROVAL REQUIRED." These render on every
// recommendation view regardless of its content - never conditional
// on data, since the requirement is that they are always visible.

export function AiGeneratedBadge() {
  return (
    <span className="inline-flex items-center rounded-full bg-purple-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-purple-800 dark:bg-purple-900/40 dark:text-purple-200">
      AI Generated
    </span>
  );
}

export function HumanApprovalRequiredBadge() {
  return (
    <span className="inline-flex items-center rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-amber-800 dark:bg-amber-900/40 dark:text-amber-200">
      Human Approval Required
    </span>
  );
}

export function DraftBadge({ children }: { children: string }) {
  return (
    <span className="inline-flex items-center rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-blue-800 dark:bg-blue-900/40 dark:text-blue-200">
      {children}
    </span>
  );
}

// Agent Visualization (Task 20.1): the 4 named statuses.
export function PipelineStatusBadge({ status }: { status: "pending" | "running" | "completed" | "failed" }) {
  const styles: Record<string, string> = {
    pending: "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-300",
    running: "bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-200",
    completed: "bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200",
    failed: "bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200",
  };
  const labels: Record<string, string> = {
    pending: "Pending",
    running: "Running",
    completed: "Completed",
    failed: "Failed",
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${styles[status]}`}>
      {labels[status]}
    </span>
  );
}

export function RenewalWindowBadge({ window }: { window: string }) {
  const styles: Record<string, string> = {
    "<30 days": "bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-200",
    "31-60 days": "bg-orange-100 text-orange-800 dark:bg-orange-900/40 dark:text-orange-200",
    "61-120 days": "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/40 dark:text-yellow-200",
    ">120 days": "bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200",
    expired: "bg-gray-200 text-gray-800 dark:bg-gray-800 dark:text-gray-200",
  };
  const style = styles[window] ?? "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-200";
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${style}`}>{window}</span>;
}
