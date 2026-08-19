import React, { useEffect, useState } from "react";
import { AlertTriangle, Check, Loader2, Play, RefreshCw, ShieldCheck } from "lucide-react";
import { API, AnomalyDetail } from "../services/api";
import { Badge, Empty, WhyPanel } from "../components/UI";
import { cn, formatDate, formatINR, severityColor } from "../utils/format";

export default function Anomalies() {
  const [items, setItems] = useState<AnomalyDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  async function load() {
    setLoading(true);
    try {
      const res = await API.anomalies(false, 50);
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }

  async function runDetection() {
    setRunning(true);
    try {
      const res = await API.anomalies(true, 100);
      setItems(res.items);
    } finally {
      setRunning(false);
    }
  }

  async function markReviewed(id: number) {
    await API.reviewAnomaly(id);
    await load();
  }

  useEffect(() => {
    load();
  }, []);

  function toggleExpand(id: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Anomalies & Unusual Activity</h1>
          <p className="text-sm text-ink-500 max-w-2xl">
            We use Z-score, IQR, duplicate detection and category-spike heuristics to surface
            transactions that look unusual. We deliberately avoid the word{" "}
            <b>fraud</b> unless there is sufficient evidence — these are analytical flags, not
            accusations.
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary" onClick={load}>
            <RefreshCw size={14} /> Refresh
          </button>
          <button className="btn-primary" onClick={runDetection} disabled={running}>
            {running ? <Loader2 className="animate-spin" size={14} /> : <Play size={14} />}
            Run detection
          </button>
        </div>
      </header>

      {loading ? (
        <div className="grid place-items-center h-48">
          <Loader2 className="animate-spin text-brand-600" size={32} />
        </div>
      ) : items.length === 0 ? (
        <Empty
          icon={<ShieldCheck size={36} />}
          title="No anomalies detected"
          subtitle="Run detection to scan your recent transactions for unusual activity."
          cta={
            <button className="btn-primary" onClick={runDetection}>
              <Play size={14} /> Run detection
            </button>
          }
        />
      ) : (
        <div className="space-y-3">
          {items.map((a) => {
            const tx = a.transaction;
            const open = expanded.has(a.id);
            return (
              <div
                key={a.id}
                className={cn(
                  "card p-4",
                  a.severity === "high" && "border-l-4 border-l-rose-500",
                  a.severity === "medium" && "border-l-4 border-l-amber-500",
                  a.severity === "low" && "border-l-4 border-l-sky-500",
                  a.is_reviewed ? "opacity-70" : undefined
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex gap-3">
                    <div className="w-10 h-10 rounded-lg bg-rose-50 dark:bg-rose-900/30 grid place-items-center text-rose-500">
                      <AlertTriangle size={18} />
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge className={severityColor(a.severity)}>{a.severity.toUpperCase()}</Badge>
                        <Badge className="bg-ink-100 dark:bg-ink-800 text-ink-700 dark:text-ink-300">{a.method}</Badge>
                        <span className="text-xs text-ink-500">score {a.anomaly_score.toFixed(2)}</span>
                      </div>
                      <h3 className="mt-1 text-sm font-medium">{a.reason}</h3>
                      {tx && (
                        <div className="text-xs text-ink-500 mt-1">
                          {tx.merchant || tx.description} · {tx.category} · {formatDate(tx.transaction_date)}
                        </div>
                      )}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-semibold">{formatINR(a.actual_value ?? 0)}</div>
                    {a.expected_value !== null && a.expected_value !== undefined && (
                      <div className="text-xs text-ink-500">expected ~{formatINR(a.expected_value)}</div>
                    )}
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 mt-3 items-center justify-between">
                  <button className="btn-ghost !py-1 text-xs" onClick={() => toggleExpand(a.id)}>
                    {open ? "Hide" : "Why?"}
                  </button>
                  {!a.is_reviewed ? (
                    <button className="btn-secondary !py-1 text-xs" onClick={() => markReviewed(a.id)}>
                      <Check size={12} /> Mark reviewed
                    </button>
                  ) : (
                    <Badge className="bg-emerald-100 text-emerald-700">Reviewed</Badge>
                  )}
                </div>
                {open && (
                  <div className="mt-3 grid sm:grid-cols-3 gap-3 text-xs">
                    <Detail label="Method" value={a.method} />
                    <Detail label="Deviation factor" value={a.deviation_factor ? `${a.deviation_factor}×` : "—"} />
                    <Detail label="Detected at" value={formatDate(a.detected_at)} />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function Detail({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="bg-ink-50 dark:bg-ink-800/40 p-2 rounded-lg">
      <div className="label">{label}</div>
      <div className="text-sm font-medium mt-1">{value}</div>
    </div>
  );
}