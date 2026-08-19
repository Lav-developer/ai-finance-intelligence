import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip as RTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Loader2, TrendingUp } from "lucide-react";
import { API, ForecastResponse } from "../services/api";
import { Stat, WhyPanel } from "../components/UI";
import { formatINR, formatNumber } from "../utils/format";

export default function Forecast() {
  const [horizon, setHorizon] = useState(90);
  const [data, setData] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState(true);

  async function load(h: number) {
    setLoading(true);
    try {
      const d = await API.forecast(h);
      setData(d);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load(horizon);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [horizon]);

  if (loading && !data) {
    return <div className="grid place-items-center h-48"><Loader2 className="animate-spin text-brand-600" size={32} /></div>;
  }
  if (!data) return null;

  const series = data.points.map((p) => ({
    date: p.date,
    balance: p.predicted_balance,
    lower: p.lower_bound ?? p.predicted_balance,
    upper: p.upper_bound ?? p.predicted_balance,
    income: p.predicted_income,
    expense: p.predicted_expense,
  }));

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Cash-flow Forecast</h1>
          <p className="text-sm text-ink-500">
            Projected balances built from your actual transaction history.{" "}
            <span className="text-amber-600 dark:text-amber-400">
              Forecasts are model estimates, not guarantees.
            </span>
          </p>
        </div>
        <div className="flex bg-ink-100 dark:bg-ink-800 p-1 rounded-lg">
          {[30, 60, 90].map((h) => (
            <button
              key={h}
              onClick={() => setHorizon(h)}
              className={`px-3 py-1 rounded-md text-xs ${horizon === h ? "bg-white dark:bg-ink-900 text-ink-900 dark:text-ink-100 shadow-sm" : "text-ink-500"}`}
            >
              {h}D
            </button>
          ))}
        </div>
      </header>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <Stat label="Starting balance" value={formatINR(data.starting_balance)} />
        <Stat label="Expected income" value={formatINR(data.expected_income)} />
        <Stat label="Expected expenses" value={formatINR(data.expected_expenses)} />
        <Stat label="Expected savings" value={formatINR(data.expected_savings)} />
        <Stat label="Projected end balance" value={formatINR(data.ending_balance_predicted)} />
      </div>

      <Card
        title={`Projected balance — next ${horizon} days`}
        extra={
          <WhyPanel>
            Day-of-week averages of your recent transactions, projected forward with a mild
            monthly seasonality. Uncertainty bands widen with horizon.
          </WhyPanel>
        }
      >
        <div className="h-80">
          <ResponsiveContainer>
            <AreaChart data={series}>
              <defs>
                <linearGradient id="balG" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2c7ef9" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="#2c7ef9" stopOpacity={0.05} />
                </linearGradient>
                <linearGradient id="band" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#94a3b8" stopOpacity={0.25} />
                  <stop offset="100%" stopColor="#94a3b8" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={10} tickFormatter={(v) => v.slice(5)} minTickGap={24} />
              <YAxis stroke="#94a3b8" fontSize={11} />
              <RTooltip content={<Tool />} />
              <Legend />
              <ReferenceLine y={0} stroke="#ef4444" strokeDasharray="3 3" />
              <Area type="monotone" dataKey="upper" stroke="transparent" fill="url(#band)" name="Upper bound" />
              <Area type="monotone" dataKey="lower" stroke="transparent" fill="url(#band)" name="Lower bound" />
              <Area type="monotone" dataKey="balance" stroke="#2c7ef9" fill="url(#balG)" strokeWidth={2} name="Projected balance" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card title="Daily predicted income & expenses">
        <div className="h-64">
          <ResponsiveContainer>
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={10} tickFormatter={(v) => v.slice(5)} minTickGap={24} />
              <YAxis stroke="#94a3b8" fontSize={11} />
              <RTooltip content={<Tool />} />
              <Legend />
              <Line dataKey="income" stroke="#10b981" strokeWidth={2} dot={false} />
              <Line dataKey="expense" stroke="#ef4444" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="card-padded">
        <h3 className="font-semibold text-sm mb-2 flex items-center gap-2">
          <TrendingUp size={14} className="text-brand-600" /> Methodology
        </h3>
        <p className="text-sm text-ink-600 dark:text-ink-300">{data.methodology}</p>
        {data.notes.length > 0 && (
          <ul className="mt-3 list-disc list-inside text-xs text-ink-500 space-y-1">
            {data.notes.map((n, idx) => (
              <li key={idx}>{n}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

function Card({ title, extra, children }: { title: string; extra?: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="card-padded">
      <div className="flex items-start justify-between mb-2">
        <h3 className="font-semibold text-sm">{title}</h3>
        {extra}
      </div>
      {children}
    </div>
  );
}

function Tool({ active, payload, label }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="card p-2 text-xs">
      <div className="font-medium mb-1">{label}</div>
      {payload.map((p: any) => (
        <div key={p.dataKey} className="flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded" style={{ background: p.color }} />
          <span className="text-ink-500">{p.name}:</span>
          <span className="tabular-nums">{formatNumber(p.value)}</span>
        </div>
      ))}
    </div>
  );
}