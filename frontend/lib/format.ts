export function formatDate(value: string | null): string {
  if (!value) return "—";
  return value.slice(0, 10);
}

export function formatCurrencyAmounts(amounts: Record<string, number>): string {
  const entries = Object.entries(amounts);
  if (entries.length === 0) return "No cost data on file";
  return entries.map(([currency, total]) => `${total.toLocaleString()} ${currency}`).join(", ");
}

export function formatNullable(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  return String(value);
}
