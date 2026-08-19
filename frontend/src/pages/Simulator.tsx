import React, { useEffect, useState } from "react";
import { Loader2, Play, RotateCcw, Save, Trash2, Wand2 } from "lucide-react";
import { API } from "../services/api";
import type { ScenarioPublic } from "../services/api";
import { Empty, Stat } from "../components/UI";
import { formatINR } from "../utils/format";

const INPUT_FIELDS = [
  { key: "monthly_income_pct", label: "Monthly income", suffix: "%", step: 1 },
  { key: "monthly_expense_pct", label: "Monthly expenses", suffix: "%", step: 1 },
  { key: "rent_delta", label: "Rent delta", prefix: "₹", step: 500 },
  { key: "food_pct", label: "Food delta", suffix: "%", step: 1 },
  { key: "extra_savings", label: "Extra monthly savings", prefix: "₹", step: 500 },
];

export default function Simulator() {
  const [inputs, setInputs] = useState({
    monthly_income_pct: 0,
    monthly_expense_pct: 0,
    rent_delta: 0,
    food_pct: 0,
    extra_savings: 0,
  });
  const [horizon, setHorizon] = useState(90);
  const [result, setResult] = useState<any | null>(null);
  const [running, setRunning] = useState(false);
  const [name, setName] = useState("My scenario");
  const [saved, setSaved] = useState<ScenarioPublic[]>([]);
  const [saving, setSaving] = useState(false);

  async function run() {
    setRunning(true);
    try {
      const r = await API.simulateScenario({
        name,
        inputs,
        horizon_days: horizon,
      });
      setResult(r);
    } finally {
      setRunning(false);
    }
  }

  async function save() {
    setSaving(true);
    try {
      const r = await API.saveScenario({ name, inputs, horizon_days: horizon });
      setSaved([r, ...saved]);
    } finally {
      setSaving(false);
    }
  }

  async function loadSaved() {
    const list = await API.listScenarios();
    setSaved(list);
  }

  useEffect(() => {
    loadSaved();
  }, []);

  useEffect(() => {
    // auto-run on mount and when inputs change
    const t = setTimeout(() => run(), 250);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify(inputs), horizon]);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">What-If Simulator</h1>
          <p className="text-sm text-ink-500 max-w-2xl">
            Tweak the variables below to see how your projected balance, savings rate and
            runway respond. Built directly from your actual baseline forecast.
          </p>
        </div>
        <button className="btn-secondary" onClick={loadSaved}>
          <RotateCcw size={14} /> Refresh saved
        </button>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="card-padded lg:col-span-1">
          <h3 className="font-semibold text-sm mb-3 flex items-center gap-2">
            <Wand2 size={14} className="text-brand-600" /> Variables
          </h3>
          <div className="space-y-3">
            {INPUT_FIELDS.map((f) => (
              <div key={f.key}>
                <label className="label">{f.label}</label>
                <div className="flex items-center gap-2">
                  {f.prefix && <span className="text-sm text-ink-500">{f.prefix}</span>}
                  <input
                    type="number"
                    step={f.step}
                    className="input"
                    value={(inputs as any)[f.key] ?? 0}
                    onChange={(e) =>
                      setInputs({ ...inputs, [f.key]: Number(e.target.value) })
                    }
                  />
                  {f.suffix && <span className="text-sm text-ink-500">{f.suffix}</span>}
                </div>
              </div>
            ))}
            <div>
              <label className="label">Horizon</label>
              <select
                className="input"
                value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value))}
              >
                <option value={30}>30 days</option>
                <option value={60}>60 days</option>
                <option value={90}>90 days</option>
                <option value={180}>180 days</option>
                <option value={365}>1 year</option>
              </select>
            </div>
            <div>
              <label className="label">Scenario name</label>
              <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="flex gap-2">
              <button className="btn-secondary flex-1" onClick={run} disabled={running}>
                {running ? <Loader2 className="animate-spin" size={14} /> : <Play size={14} />} Run
              </button>
              <button className="btn-primary flex-1" onClick={save} disabled={saving || !result}>
                {saving ? <Loader2 className="animate-spin" size={14} /> : <Save size={14} />} Save
              </button>
            </div>
          </div>
        </div>

        <div className="lg:col-span-2 space-y-3">
          {result ? (
            <>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <Stat
                  label="Projected balance"
                  value={formatINR(result.new_balance)}
                  hint={`base ${formatINR(result.base_balance)}`}
                  trend={{ delta: result.net_delta, suffix: "₹" }}
                />
                <Stat
                  label="Savings rate"
                  value={`${result.new_savings_rate.toFixed(1)}%`}
                  hint={`base ${result.base_savings_rate.toFixed(1)}%`}
                />
                <Stat
                  label="New monthly expense"
                  value={formatINR(result.new_monthly_expense)}
                  hint={`base ${formatINR(result.base_monthly_expense)}`}
                />
                <Stat
                  label="New monthly income"
                  value={formatINR(result.new_monthly_income)}
                  hint={`base ${formatINR(result.base_monthly_income)}`}
                />
              </div>
              <div className="card-padded">
                <h3 className="font-semibold text-sm mb-2">Explanation</h3>
                <p className="text-sm">{result.explanation}</p>
              </div>
              {result.warnings?.length > 0 && (
                <div className="card-padded border-l-4 border-l-amber-500">
                  <h3 className="font-semibold text-sm mb-2 text-amber-700 dark:text-amber-300">Warnings</h3>
                  <ul className="space-y-1 text-sm">
                    {result.warnings.map((w: string, idx: number) => (
                      <li key={idx}>⚠ {w}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          ) : (
            <Empty title="Run a scenario" subtitle="Move the sliders on the left." />
          )}
        </div>
      </div>

      <div>
        <h2 className="font-semibold mb-2">Saved scenarios</h2>
        {saved.length === 0 ? (
          <Empty title="No saved scenarios yet" subtitle="Hit Save to keep a scenario." />
        ) : (
          <div className="grid md:grid-cols-2 gap-3">
            {saved.map((s) => (
              <div key={s.id} className="card-padded">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="font-semibold">{s.name}</div>
                    <div className="text-xs text-ink-500">{s.horizon_days}d horizon · {new Date(s.created_at).toLocaleString()}</div>
                  </div>
                  <button
                    className="btn-ghost !p-1"
                    onClick={async () => {
                      await API.deleteScenario(s.id);
                      await loadSaved();
                    }}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
                <div className="mt-2 text-sm">
                  Base balance: <b>{formatINR(s.results.base_balance)}</b> → New: <b>{formatINR(s.results.new_balance)}</b>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}