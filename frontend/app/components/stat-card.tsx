type Tone = "neutral" | "critical" | "warning" | "accent";

const TONE_BAR: Record<Tone, string> = {
  neutral: "bg-slate-300 dark:bg-slate-600",
  critical: "bg-red-500",
  warning: "bg-amber-500",
  accent: "bg-indigo-500",
};

export function StatCard({
  label,
  value,
  hint,
  unavailableReason,
  tone = "neutral",
}: {
  label: string;
  value: string;
  hint?: string;
  unavailableReason?: string;
  tone?: Tone;
}) {
  const unavailable = Boolean(unavailableReason);
  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <span className={`absolute inset-x-0 top-0 h-0.5 ${TONE_BAR[tone]}`} />
      <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">{label}</p>
      <p
        className={`mt-3 font-semibold tracking-tight ${
          unavailable ? "text-lg text-slate-400 dark:text-slate-500" : "text-3xl text-slate-900 dark:text-white"
        }`}
      >
        {value}
      </p>
      {hint && !unavailable && <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">{hint}</p>}
      {unavailableReason && <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{unavailableReason}</p>}
    </div>
  );
}
