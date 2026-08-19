import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { API } from "../services/api";
import { useAuth } from "../services/auth";
import { CheckCircle2, Loader2, Sparkles } from "lucide-react";

const USER_TYPES = [
  { value: "student", label: "Student", desc: "Track tuition, food, social spend, and tiny savings." },
  { value: "salaried", label: "Salaried Employee", desc: "Balanced budget, salary inflow, EMI, investments." },
  { value: "freelancer", label: "Freelancer", desc: "Variable income, project-based cash flow." },
  { value: "small_business", label: "Small Business", desc: "Revenue, salaries, operating costs, taxes." },
];

const STEPS = [
  { id: "user_type", label: "Account type" },
  { id: "goals", label: "Goals" },
  { id: "data", label: "Bring your data" },
];

export default function Onboarding() {
  const { refresh } = useAuth();
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    user_type: "salaried",
    currency_code: "INR",
    monthly_income_target: 60000,
    monthly_savings_target: 12000,
    financial_goal: "Build a 6-month emergency fund",
    risk_tolerance: "moderate",
  });
  const [demoLoaded, setDemoLoaded] = useState(false);

  async function saveProfile() {
    setBusy(true);
    try {
      await API.upsertProfile(form as any);
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function loadDemo() {
    setBusy(true);
    try {
      await saveProfile();
      await API.loadDemoData();
      setDemoLoaded(true);
      setTimeout(() => navigate("/dashboard"), 800);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-ink-50 dark:bg-ink-950 py-10 px-4">
      <div className="max-w-3xl mx-auto">
        <div className="mb-6 flex items-center gap-2 text-brand-600">
          <Sparkles size={18} />
          <span className="text-sm font-medium">Welcome to AI Finance Intelligence</span>
        </div>
        <Stepper current={step} />
        <div className="card-padded mt-6">
          {step === 0 && (
            <div className="space-y-4">
              <h2 className="text-xl font-semibold">What kind of user are you?</h2>
              <p className="text-sm text-ink-500">
                We tune recommendations and default charts to your account type. You can change this later.
              </p>
              <div className="grid sm:grid-cols-2 gap-3">
                {USER_TYPES.map((t) => (
                  <button
                    key={t.value}
                    type="button"
                    onClick={() => setForm({ ...form, user_type: t.value })}
                    className={`text-left card-padded border-2 transition ${
                      form.user_type === t.value
                        ? "border-brand-500"
                        : "border-transparent hover:border-ink-200"
                    }`}
                  >
                    <div className="font-medium">{t.label}</div>
                    <div className="text-xs text-ink-500 mt-1">{t.desc}</div>
                  </button>
                ))}
              </div>
              <div className="flex justify-end">
                <button className="btn-primary" onClick={() => setStep(1)}>
                  Continue
                </button>
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-4">
              <h2 className="text-xl font-semibold">Set your financial goals</h2>
              <p className="text-sm text-ink-500">
                These numbers help us compute your savings-rate target and runway recommendations.
              </p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="label">Currency</label>
                  <select
                    className="input"
                    value={form.currency_code}
                    onChange={(e) => setForm({ ...form, currency_code: e.target.value })}
                  >
                    <option value="INR">INR</option>
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                  </select>
                </div>
                <div>
                  <label className="label">Risk tolerance</label>
                  <select
                    className="input"
                    value={form.risk_tolerance}
                    onChange={(e) => setForm({ ...form, risk_tolerance: e.target.value })}
                  >
                    <option value="conservative">Conservative</option>
                    <option value="moderate">Moderate</option>
                    <option value="aggressive">Aggressive</option>
                  </select>
                </div>
                <div>
                  <label className="label">Monthly income target</label>
                  <input
                    type="number"
                    className="input"
                    value={form.monthly_income_target ?? 0}
                    onChange={(e) => setForm({ ...form, monthly_income_target: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <label className="label">Monthly savings target</label>
                  <input
                    type="number"
                    className="input"
                    value={form.monthly_savings_target ?? 0}
                    onChange={(e) => setForm({ ...form, monthly_savings_target: Number(e.target.value) })}
                  />
                </div>
                <div className="col-span-2">
                  <label className="label">Primary financial goal</label>
                  <input
                    className="input"
                    value={form.financial_goal}
                    onChange={(e) => setForm({ ...form, financial_goal: e.target.value })}
                  />
                </div>
              </div>
              <div className="flex justify-between">
                <button className="btn-ghost" onClick={() => setStep(0)}>Back</button>
                <button
                  className="btn-primary"
                  disabled={busy}
                  onClick={async () => {
                    await saveProfile();
                    setStep(2);
                  }}
                >
                  {busy ? <Loader2 className="animate-spin" size={16} /> : "Save and continue"}
                </button>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <h2 className="text-xl font-semibold">Bring your financial data</h2>
              <p className="text-sm text-ink-500">
                You can always come back to this from <b>Settings</b>. The fastest way to explore
                the dashboard is to load a synthetic dataset built around the <i>{form.user_type}</i> persona.
              </p>
              <div className="grid sm:grid-cols-2 gap-3">
                <button
                  className="card-padded text-left hover:bg-brand-50 dark:hover:bg-brand-900/20"
                  onClick={loadDemo}
                  disabled={busy}
                >
                  <div className="font-semibold">✨ Load demo data</div>
                  <div className="text-xs text-ink-500 mt-1">
                    ~365 days of synthetic transactions for the {form.user_type} persona.
                  </div>
                </button>
                <button
                  className="card-padded text-left hover:bg-brand-50 dark:hover:bg-brand-900/20"
                  onClick={() => navigate("/settings")}
                >
                  <div className="font-semibold">📤 Import your CSV</div>
                  <div className="text-xs text-ink-500 mt-1">
                    Map your bank's columns and let the categoriser do the rest.
                  </div>
                </button>
              </div>
              {demoLoaded && (
                <div className="card-padded bg-emerald-50 dark:bg-emerald-900/30 text-emerald-800 dark:text-emerald-200">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 size={16} /> Demo data loaded. Sending you to the dashboard…
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Stepper({ current }: { current: number }) {
  return (
    <ol className="flex items-center gap-3">
      {STEPS.map((s, idx) => (
        <li key={s.id} className="flex items-center gap-2 flex-1">
          <div
            className={`w-7 h-7 rounded-full grid place-items-center text-xs font-semibold border ${
              idx <= current
                ? "bg-brand-600 text-white border-brand-600"
                : "border-ink-200 text-ink-400"
            }`}
          >
            {idx + 1}
          </div>
          <div className={`text-sm ${idx === current ? "font-medium" : "text-ink-500"}`}>{s.label}</div>
          {idx < STEPS.length - 1 && <div className="flex-1 h-px bg-ink-200 dark:bg-ink-700" />}
        </li>
      ))}
    </ol>
  );
}