export function StatCard({
  label,
  value,
  unavailableReason,
}: {
  label: string;
  value: string;
  unavailableReason?: string;
}) {
  return (
    <div className="rounded-lg border border-gray-200 p-5 dark:border-gray-800">
      <p className="text-sm text-gray-500 dark:text-gray-400">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight">{value}</p>
      {unavailableReason && <p className="mt-2 text-xs text-gray-400">{unavailableReason}</p>}
    </div>
  );
}
