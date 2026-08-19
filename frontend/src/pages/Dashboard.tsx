import React, { useEffect, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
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
import {
  AlertTriangle,
  ArrowUpRight,
  ChevronDown,
  Info,
  Loader2,
  RefreshCw,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { API, DashboardResponse } from "../services/api";
import { Stat, Empty, WhyPanel, ProgressBar, Badge } from "../components/UI";
import {
  cn,
  formatINR,
  formatINRSignSymbol,
  formatNumber,
  formatPercent,
  ratingColor,
} from "../utils/format";

const PERIODS = [
  { value: "7d", label: "7D" },
  { value: "30d", label: "30D" },
  { value: "90d", label: "90D" },
  { value: "6m", label: "6M" },
  { value: "1y", label: "1Y" },
];

const COLORS = [
  "#2c7ef9",
  "#ef4444",
  "#10b981",
  "#f59e0b",
  "#8b5cf6",
  "#14b8a6",
  "#f472b6",
  "#94a3b8",
];

export default function Dashboard() {
  const [period, setPeriod] = useState("30d");
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const d = await API.dashboard({ period });
      setData(d);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Could not load dashboard.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period]);

  if (loading && !data) {
    return (
      <div className="grid place-items-center h-[60vh]">
        <Loader2 className="animate-spin text-brand-600" size={36} />
      </div>
    );
  }

  if (error) {
    return <Empty title="Unable to load dashboard" subtitle={error} />;
  }

  if (!data) return null;

  const k = data.kpi;
  const dashboardEmpty = k.tx_count === 0;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Financial Dashboard</h1>
          <p className="text-sm text-ink-500">
            {data.period_label} · {data.range_start} → {data.range_end}
          </p>
        </div>
        <div className="flex gap-2 items-center">
          <div className="flex bg-ink-100 dark:bg-ink-800 p-1 rounded-lg">
            {PERIODS.map((p) => (
              <button
                key={p.value}
                onClick={() => setPeriod(p.value)}
                className={cn(
                  "px-3 py-1 rounded-md text-xs",
                  period === p.value
                    ? "bg-white dark:bg-ink-900 text-ink-900 dark:text-ink-100 shadow-sm"
                    : "text-ink-500"
                )}
              >
                {p.label}
              </button>
            ))}
          </div>
          <button className="btn-secondary !p-2" onClick={load} title="Refresh">
            <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          </button>
        </div>
      </header>

      {dashboardEmpty ? (
        <div className="card-padded">
          <Empty
            icon={<Wallet size={36} />}
            title="No transactions yet"
            subtitle="Upload a CSV or load demo data to start exploring your financial picture."
          />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
            <Stat label="Total income" value={formatINR(k.total_income)} />
            <Stat label="Total expenses" value={formatINR(k.total_expenses)} />
            <Stat
              label="Net cash flow"
              value={formatINRSignSymbol(k.net_cash_flow)}
              className={
                k.net_cash_flow >= 0
                  ? "ring-1 ring-emerald-200 dark:ring-emerald-900"
                  : "ring-1 ring-rose-200 dark:ring-rose-900"
              }
            />
            <Stat
              label="Savings rate"
              value={formatPercent(k.savings_rate)}
              hint={`Target ≥ 20%`}
              trend={{ delta: k.savings_rate - 20, suffix: "% vs target" }}
            />
            <Stat
              label="Health score"
              value={
                <span className={cn(ratingColor(data.financial_health.rating))}>
                  {Math.round(data.financial_health.overall_score)}/100
                </span>
              }
              hint={data.financial_health.rating}
            />
            <Stat label="Avg monthly income" value={formatINR(k.avg_monthly_income)} />
            <Stat label="Avg monthly expenses" value={formatINR(k.avg_monthly_expenses)} />
            <Stat label="Current balance" value={formatINR(k.current_balance)} />
            <Stat label="Burn rate (₹/mo)" value={formatINR(k.burn_rate)} />
            <Stat
              label="Runway"
              value={
                k.runway_months !== null && k.runway_months !== undefined
                  ? `${k.runway_months.toFixed(1)} mo`
                  : "—"
              }
              hint="Months at current burn"
            />
          </div>

          <div className="grid lg:grid-cols-3 gap-4">
            <Card title="Income vs expenses" extra={
              <WhyPanel>
                Uses SQL aggregations grouped by month on your transactions. No hard-coded numbers.
              </WhyPanel>
            }>
              <div className="h-64">
                <ResponsiveContainer>
                  <BarChart data={data.income_vs_expense}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                    <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <RTooltip content={<ChartTooltip money />} />
                    <Legend />
                    <Bar dataKey="income" fill="#10b981" name="Income" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="expenses" fill="#ef4444" name="Expenses" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card title="Expense breakdown">
              <div className="h-64">
                <ResponsiveContainer>
                  <PieChart>
                    <Pie
                      data={data.expense_breakdown.slice(0, 8)}
                      dataKey="total"
                      nameKey="category"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                      innerRadius={50}
                      paddingAngle={2}
                    >
                      {data.expense_breakdown.slice(0, 8).map((_, idx) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <RTooltip content={<ChartTooltip money />} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-1 text-xs">
                {data.expense_breakdown.slice(0, 6).map((c, idx) => (
                  <div key={c.category} className="flex items-center gap-2">
                    <span
                      className="inline-block w-2.5 h-2.5 rounded"
                      style={{ background: COLORS[idx % COLORS.length] }}
                    />
                    <span className="truncate flex-1">{c.category}</span>
                    <span className="text-ink-500">{formatPercent(c.percentage)}</span>
                  </div>
                ))}
              </div>
            </Card>

            <Card
              title="Cash flow"
              extra={
                <WhyPanel>
                  Running balance = opening balance + cumulative net daily flow.
                </WhyPanel>
              }
            >
              <div className="h-64">
                <ResponsiveContainer>
                  <AreaChart data={data.cash_flow}>
                    <defs>
                      <linearGradient id="balanceGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#2c7ef9" stopOpacity={0.4} />
                        <stop offset="100%" stopColor="#2c7ef9" stopOpacity={0.05} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                    <XAxis dataKey="date" stroke="#94a3b8" fontSize={10} tickFormatter={(v) => v.slice(5)} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <RTooltip content={<ChartTooltip money />} />
                    <Area
                      dataKey="balance"
                      stroke="#2c7ef9"
                      strokeWidth={2}
                      fill="url(#balanceGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid lg:grid-cols-2 gap-4">
            <Card title="Monthly trends">
              <div className="h-64">
                <ResponsiveContainer>
                  <LineChart data={data.monthly_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                    <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <RTooltip content={<ChartTooltip money />} />
                    <Legend />
                    <Line dataKey="income" stroke="#10b981" strokeWidth={2} dot={false} />
                    <Line dataKey="expenses" stroke="#ef4444" strokeWidth={2} dot={false} />
                    <Line dataKey="savings" stroke="#2c7ef9" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card title="Category trends (top 6)">
              <div className="h-64">
                <ResponsiveContainer>
                  <LineChart data={flattenCategoryTrends(data.category_trends)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
                    <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <RTooltip content={<ChartTooltip money />} />
                    <Legend />
                    {data.category_trends.map((c, idx) => (
                      <Line
                        key={c.category}
                        dataKey={c.category}
                        stroke={COLORS[idx % COLORS.length]}
                        strokeWidth={2}
                        dot={false}
                      />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid lg:grid-cols-3 gap-4">
            <Card title="Financial health">
              <div className="text-3xl font-bold">
                <span className={ratingColor(data.financial_health.rating)}>
                  {Math.round(data.financial_health.overall_score)}/100
                </span>
              </div>
              <p className="text-sm text-ink-500">{data.financial_health.rating}</p>
              <p className="text-sm mt-2">{data.financial_health.explanation}</p>
              <ul className="mt-3 space-y-2 text-xs">
                {Object.entries(extractComponents(data)).slice(0, 4).map(([k, v]) => (
                  <li key={k}>
                    <div className="flex justify-between">
                      <span>{k}</span>
                      <span className="tabular-nums">{v.score.toFixed(0)}/100</span>
                    </div>
                    <ProgressBar value={v.score} max={100} />
                  </li>
                ))}
              </ul>
              <a href="/risk" className="mt-3 inline-flex items-center gap-1 text-sm text-brand-600 hover:underline">
                Full breakdown <ArrowUpRight size={12} />
              </a>
            </Card>

            <Card title="Forecast (90 days)">
              <Stat
                label="Expected savings"
                value={formatINR(data.forecast.expected_savings)}
              />
              <Stat
                label="Projected ending balance"
                value={formatINR(data.forecast.ending_balance_predicted)}
              />
              <a href="/forecast" className="text-sm text-brand-600 hover:underline inline-flex items-center gap-1">
                Open forecast <ArrowUpRight size={12} />
              </a>
            </Card>

            <Card title="Next steps">
              <ul className="space-y-2 text-sm">
                <li>
                  <a className="text-brand-600 hover:underline" href="/assistant">
                    Ask the assistant about your spending
                  </a>
                </li>
                <li>
                  <a className="text-brand-600 hover:underline" href="/simulator">
                    Run a what-if scenario
                  </a>
                </li>
                <li>
                  <a className="text-brand-600 hover:underline" href="/anomalies">
                    Detect unusual transactions
                  </a>
                </li>
                <li>
                  <a className="text-brand-600 hover:underline" href="/reports">
                    Generate a financial report
                  </a>
                </li>
              </ul>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

function flattenCategoryTrends(trends: DashboardResponse["category_trends"]) {
  const periods = new Set<string>();
  trends.forEach((t) => t.points.forEach((p) => periods.add(p.period)));
  const arr = Array.from(periods).sort();
  return arr.map((period) => {
    const row: Record<string, string | number> = { period };
    trends.forEach((t) => {
      const v = t.points.find((p) => p.period === period);
      row[t.category] = v ? v.value : 0;
    });
    return row;
  });
}

function extractComponents(d: DashboardResponse) {
  // Best-effort: components are not in dashboard payload, fall back to a simple derived object.
  // Real components live at /risk. We surface the overall score here.
  return {} as Record<string, { score: number; weight: number; explanation: string }>;
}

function Card({ title, extra, children, className }: { title: string; extra?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <div className={cn("card-padded", className)}>
      <div className="flex items-start justify-between mb-2">
        <h3 className="font-semibold text-sm">{title}</h3>
        {extra}
      </div>
      {children}
    </div>
  );
}

function ChartTooltip({ money, active, payload, label }: { money?: boolean; active?: boolean; payload?: any[]; label?: string }) {
  if (!active || !payload || !payload.length) return null;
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