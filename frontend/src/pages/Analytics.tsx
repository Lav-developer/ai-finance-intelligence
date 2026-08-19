import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as RTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Loader2 } from "lucide-react";
import { API } from "../services/api";
import { Stat, Empty } from "../components/UI";
import { formatINR, formatNumber, formatPercent } from "../utils/format";

const PERIODS = [
  { value: "30d", label: "30D" },
  { value: "90d", label: "90D" },
  { value: "6m", label: "6M" },
  { value: "1y", label: "1Y" },
];

const COLORS = ["#2c7ef9", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6", "#14b8a6", "#f472b6", "#94a3b8"];

export default function Analytics() {
  const [period, setPeriod] = useState("90d");
  const [categoryData, setCategoryData] = useState<{ items: any[]; total: number } | null>(null);
  const [monthly, setMonthly] = useState<any[]>([]);
  const [merchants, setMerchants] = useState<any[]>([]);
  const [largest, setLargest] = useState<any[]>([]);
  const [comparison, setComparison] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    try {
      const [cb, mt, ms, lg, cmp] = await Promise.all([
        API.categoryBreakdown({ period }),
        API.monthlyTrends({ period }),
        API.topMerchants({ period, limit: 8 }),
        API.largest({ period, limit: 8 }),
        API.comparison({ period }),
      ]);
      setCategoryData({ items: cb.items, total: cb.total });
      setMonthly(mt.items);
      setMerchants(ms.items);
      setLargest(lg.items);
      setComparison(cmp);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period]);

  if (loading && !categoryData) {
    return <div className="grid place-items-center h-48"><Loader2 className="animate-spin text-brand-600" size={32} /></div>;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Advanced Analytics</h1>
          <p className="text-sm text-ink-500">Deep dive into your income, expenses, categories, merchants and trends.</p>
        </div>
        <div className="flex bg-ink-100 dark:bg-ink-800 p-1 rounded-lg">
          {PERIODS.map((p) => (
            <button
              key={p.value}
              onClick={() => setPeriod(p.value)}
              className={`px-3 py-1 rounded-md text-xs ${period === p.value ? "bg-white dark:bg-ink-900 text-ink-900 dark:text-ink-100 shadow-sm" : "text-ink-500"}`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </header>

      {comparison && (
        <div className="grid md:grid-cols-3 gap-3">
          <Stat
            label="Income change vs prior period"
            value={formatINR(comparison.income_diff)}
            trend={{ delta: comparison.income_diff_pct, suffix: "%" }}
          />
          <Stat
            label="Expense change vs prior period"
            value={formatINR(comparison.expenses_diff)}
            trend={{ delta: comparison.expenses_diff_pct, suffix: "%" }}
          />
          <Stat
            label="Savings change"
            value={formatINR(comparison.savings_diff)}
          />
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-4">
        <Card title="Monthly trend">
          <div className="h-64">
            <ResponsiveContainer>
              <LineChart data={monthly}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <RTooltip content={<SimpleTooltip money />} />
                <Legend />
                <Line dataKey="income" stroke="#10b981" strokeWidth={2} dot={false} />
                <Line dataKey="expenses" stroke="#ef4444" strokeWidth={2} dot={false} />
                <Line dataKey="net" stroke="#2c7ef9" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Category breakdown">
          <div className="h-64">
            <ResponsiveContainer>
              <BarChart data={(categoryData?.items ?? []).slice(0, 10)}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={10} interval={0} angle={-20} textAnchor="end" height={50} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <RTooltip content={<SimpleTooltip money />} />
                <Bar dataKey="total" fill="#2c7ef9" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <Card title="Top merchants">
          {merchants.length === 0 ? (
            <Empty title="No merchant data" />
          ) : (
            <div className="space-y-2 text-sm">
              {merchants.map((m, idx) => (
                <div key={m.merchant} className="flex items-center gap-3">
                  <div className="w-7 h-7 rounded-md bg-brand-100 dark:bg-brand-900/40 grid place-items-center text-xs font-medium text-brand-700">
                    {idx + 1}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="truncate">{m.merchant}</div>
                    <div className="text-xs text-ink-500">{m.tx_count} txns · avg {formatINR(m.avg_per_tx)}</div>
                  </div>
                  <div className="tabular-nums font-medium">{formatINR(m.total)}</div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card title="Largest transactions">
          {largest.length === 0 ? (
            <Empty title="No transactions" />
          ) : (
            <div className="space-y-2 text-sm">
              {largest.map((t) => (
                <div key={t.id} className="flex items-center gap-3 border-b last:border-0 border-ink-100 dark:border-ink-800 pb-2">
                  <div className="flex-1 min-w-0">
                    <div className="truncate">{t.merchant || t.description}</div>
                    <div className="text-xs text-ink-500">{t.category} · {t.transaction_date}</div>
                  </div>
                  <div className="tabular-nums font-medium text-rose-500">−{formatINR(t.amount)}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {comparison && (
        <Card title="Top category changes">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-ink-50 dark:bg-ink-800/60 text-left">
                <tr>
                  <th className="p-3">Category</th>
                  <th className="p-3 text-right">Current</th>
                  <th className="p-3 text-right">Previous</th>
                  <th className="p-3 text-right">Δ</th>
                  <th className="p-3 text-right">Δ%</th>
                </tr>
              </thead>
              <tbody>
                {comparison.top_changes.map((c: any) => (
                  <tr key={c.category} className="border-t border-ink-100 dark:border-ink-800">
                    <td className="p-3">{c.category}</td>
                    <td className="p-3 text-right tabular-nums">{formatINR(c.current_total)}</td>
                    <td className="p-3 text-right tabular-nums">{formatINR(c.previous_total)}</td>
                    <td className={`p-3 text-right tabular-nums ${c.delta > 0 ? "text-rose-500" : "text-emerald-600"}`}>
                      {c.delta > 0 ? "+" : ""}
                      {formatINR(c.delta)}
                    </td>
                    <td className="p-3 text-right tabular-nums">
                      {c.delta_pct > 0 ? "+" : ""}
                      {c.delta_pct.toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="card-padded">
      <h3 className="font-semibold text-sm mb-3">{title}</h3>
      {children}
    </div>
  );
}

function SimpleTooltip({ money, active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="card p-2 text-xs">
      <div className="font-medium mb-1">{label}</div>
      {payload.map((p: any) => (
        <div key={p.dataKey} className="flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded" style={{ background: p.color }} />
          <span className="text-ink-500">{p.name}:</span>
          <span className="tabular-nums">{money ? formatINR(p.value) : formatNumber(p.value)}</span>
        </div>
      ))}
    </div>
  );
}