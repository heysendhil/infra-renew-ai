export function formatDate(value: string | null): string {
  if (!value) return "—";
  return value.slice(0, 10);
}

export function formatCurrencyAmounts(amounts: Record<string, number>): string {
  const entries = Object.entries(amounts);
  if (entries.length === 0) return "No cost data on file";
  return entries.map(([currency, total]) => `${total.toLocaleString()} ${currency}`).join(", ");
}

export function formatMoney(amount: number, currency: string | null, compact = false): string {
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: currency ?? "USD",
      notation: compact ? "compact" : "standard",
      maximumFractionDigits: compact ? 1 : 0,
    }).format(amount);
  } catch {
    // Not an ISO 4217 code (e.g. the backend's "UNKNOWN") - show it verbatim.
    return `${Math.round(amount).toLocaleString()} ${currency ?? ""}`.trim();
  }
}

export function formatMoneyByCurrency(amounts: Record<string, number>, compact = false): string {
  const entries = Object.entries(amounts);
  if (entries.length === 0) return "No cost data on file";
  return entries.map(([currency, total]) => formatMoney(total, currency, compact)).join(" + ");
}

const ACRONYMS = new Set(["san", "nas"]);

export function humanize(value: string): string {
  return value
    .split("_")
    .map((word) => (ACRONYMS.has(word) ? word.toUpperCase() : word.charAt(0).toUpperCase() + word.slice(1)))
    .join(" ");
}

export function formatNullable(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}
