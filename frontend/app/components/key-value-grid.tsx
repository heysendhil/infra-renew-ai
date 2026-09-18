function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "None";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

// Generic real-data renderer for the Investigation page's analysis
// sections (Task 19.4) - every key/value pair here comes directly
// from the backend's real InfraRenewFlow result, never invented or
// reformatted into a different meaning.
export function KeyValueGrid({ data }: { data: Record<string, unknown> | null | undefined }) {
  if (!data || Object.keys(data).length === 0) {
    return <p className="text-sm text-gray-500 dark:text-gray-400">No data available.</p>;
  }
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
      {Object.entries(data).map(([key, value]) => (
        <div key={key}>
          <dt className="text-xs uppercase tracking-wide text-gray-400">{key.replaceAll("_", " ")}</dt>
          <dd className="mt-0.5">{formatValue(value)}</dd>
        </div>
      ))}
    </dl>
  );
}
