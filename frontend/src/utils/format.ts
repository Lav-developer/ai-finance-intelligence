export function formatINR(amount: number, currency: string = "INR"): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "—";
  const formatter = new Intl.NumberFormat("en-IN", {
    style: currency.toUpperCase() === "INR" ? "currency" : "decimal",
    currency: currency.toUpperCase(),
    maximumFractionDigits: 0,
  });
  return formatter.format(amount);
}

export function formatINRSignSymbol(amount: number): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "—";
  const sign = amount < 0 ? "-" : amount > 0 ? "+" : "";
  const abs = Math.abs(amount);
  return `${sign}₹${new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(abs)}`;
}

export function formatNumber(n: number, decimals = 0): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return new Intl.NumberFormat("en-IN", { maximumFractionDigits: decimals, minimumFractionDigits: decimals }).format(n);
}

export function formatPercent(p: number | null | undefined, decimals = 1): string {
  if (p === null || p === undefined || Number.isNaN(p)) return "—";
  return `${p.toFixed(decimals)}%`;
}

export function formatDate(iso: string | Date | null | undefined): string {
  if (!iso) return "—";
  const d = typeof iso === "string" ? new Date(iso) : iso;
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

export function daysAgo(iso: string | Date | null | undefined): string {
  if (!iso) return "—";
  const d = typeof iso === "string" ? new Date(iso) : iso;
  const diff = Date.now() - d.getTime();
  const days = Math.floor(diff / (24 * 60 * 60 * 1000));
  if (days < 1) return "today";
  if (days === 1) return "yesterday";
  if (days < 30) return `${days}d ago`;
  if (days < 365) return `${Math.floor(days / 30)}mo ago`;
  return `${Math.floor(days / 365)}y ago`;
}

export function cn(...args: Array<string | false | null | undefined>): string {
  return args.filter(Boolean).join(" ");
}

export function confidenceLabel(score: number | null | undefined): {
  label: string;
  color: string;
} {
  if (score === null || score === undefined) return { label: "unknown", color: "bg-ink-200 text-ink-700" };
  if (score >= 0.85) return { label: "high", color: "bg-emerald-100 text-emerald-700" };
  if (score >= 0.6) return { label: "medium", color: "bg-amber-100 text-amber-700" };
  return { label: "low", color: "bg-red-100 text-red-700" };
}

export function ratingColor(rating: string | undefined | null): string {
  switch ((rating || "").toLowerCase()) {
    case "excellent":
      return "text-emerald-600";
    case "good":
      return "text-emerald-500";
    case "fair":
      return "text-amber-500";
    case "poor":
      return "text-red-500";
    default:
      return "text-ink-500";
  }
}

export function severityColor(severity: string): string {
  switch ((severity || "").toLowerCase()) {
    case "high":
      return "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300";
    case "medium":
      return "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300";
    case "low":
      return "bg-sky-100 text-sky-700 dark:bg-sky-900/30 dark:text-sky-300";
    default:
      return "bg-ink-100 text-ink-700 dark:bg-ink-800 dark:text-ink-300";
  }
}
