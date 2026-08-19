import React, { useEffect, useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { API } from "../services/api";
import { Empty, ProgressBar, WhyPanel } from "../components/UI";
import { cn, formatINR, ratingColor } from "../utils/format";

const COMPONENT_DESCRIPTIONS: Record<string, string> = {
  "Cash Flow Stability":
    "Volatility of monthly net cash flow (CV). Lower CV ⇒ stronger stability.",
  "Savings Rate":
    "Share of income kept as savings. Target ≥ 20%.",
  "Expense Control":
    "Month-over-month trend of expenses. Stable or declining ⇒ strong control.",
  "Debt Burden":
    "Share of expenses going to loan/credit repayments. Lower is better.",
  "Liquidity":
    "Months of expenses covered by liquid balance. Target 3–6 months.",
  "Income Stability":
    "Volatility of monthly income. Lower CV ⇒ stronger stability.",
};

export default function Risk() {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const d = await API.health(6);
      setData(d);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return <div className="grid place-items-center h-48"><Loader2 className="animate-spin text-brand-600" size={32} /></div>;
  }
  if (!data) return null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Financial Health & Risk</h1>
          <p className="text-sm text-ink-500 max-w-2xl">
            A transparent 0–100 score with six explainable components. Every number is derived
            from your actual transactions — no opaque heuristics.
          </p>
        </div>
      </header>

      <div className="card-padded">
        <div className="flex flex-wrap items-center gap-4">
          <ScoreRing score={data.overall_score} rating={data.rating} />
          <div className="flex-1 min-w-[240px]">
            <h2 className="text-xl font-semibold">Your score: {data.overall_score.toFixed(0)}/100</h2>
            <p className={cn("text-sm font-medium", ratingColor(data.rating))}>{data.rating}</p>
            <p className="text-sm mt-2">{data.explanation}</p>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {Object.entries(data.components).map(([name, comp]: any) => (
          <div key={name} className="card-padded">
            <div className="flex items-start justify-between mb-2">
              <h3 className="font-semibold text-sm">{name}</h3>
              <Badge weight={comp.weight} />
            </div>
            <div className="flex items-end gap-2 mb-2">
              <span className="text-2xl font-semibold">{comp.score.toFixed(0)}</span>
              <span className="text-sm text-ink-500">/100 · weight {(comp.weight * 100).toFixed(0)}%</span>
            </div>
            <ProgressBar value={comp.score} max={100} />
            <p className="mt-3 text-sm text-ink-600 dark:text-ink-300">{comp.explanation}</p>
            <WhyPanel>
              {COMPONENT_DESCRIPTIONS[name] ?? "Component-level methodology."}
            </WhyPanel>
          </div>
        ))}
      </div>

      <div className="card-padded">
        <h3 className="font-semibold text-sm mb-3 flex items-center gap-2">
          <Sparkles size={14} className="text-brand-600" /> Plain-language factors
        </h3>
        <ul className="space-y-2 text-sm">
          {data.factors.map((f: string, idx: number) => (
            <li key={idx} className="flex gap-2 items-start">
              <span className="mt-1.5 inline-block w-1.5 h-1.5 rounded-full bg-brand-500" />
              {f}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function ScoreRing({ score, rating }: { score: number; rating: string }) {
  const pct = Math.max(0, Math.min(100, score));
  const r = 56;
  const c = 2 * Math.PI * r;
  const offset = c - (pct / 100) * c;
  const color = pct >= 80 ? "#10b981" : pct >= 65 ? "#22c55e" : pct >= 50 ? "#f59e0b" : "#ef4444";
  return (
    <div className="relative w-36 h-36">
      <svg viewBox="0 0 140 140" className="w-full h-full">
        <circle cx="70" cy="70" r={r} fill="none" stroke="#e2e8f0" strokeWidth="12" />
        <circle
          cx="70"
          cy="70"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="12"
          strokeDasharray={c}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 70 70)"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold tabular-nums">{Math.round(score)}</span>
        <span className="text-xs text-ink-500 uppercase tracking-wide">{rating}</span>
      </div>
    </div>
  );
}

function Badge({ weight }: { weight: number }) {
  return <span className="badge bg-ink-100 dark:bg-ink-800 text-ink-700 dark:text-ink-300">w {(weight * 100).toFixed(0)}%</span>;
}