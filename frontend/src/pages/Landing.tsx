import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Brain,
  Check,
  FileText,
  LineChart,
  Lock,
  Sparkles,
  Target,
  Wand2,
  Wallet,
  Zap,
} from "lucide-react";
import { API_BASE } from "../config";

const features = [
  {
    icon: Activity,
    title: "Financial Health Score",
    body: "A transparent 0–100 score with six explainable components — savings rate, expense control, liquidity, debt burden, cash flow stability and income stability.",
  },
  {
    icon: AlertTriangle,
    title: "Unusual Activity Detection",
    body: "Z-score, IQR, duplicate and category-spike heuristics flag suspicious transactions. We call them unusual — not fraud — with evidence.",
  },
  {
    icon: LineChart,
    title: "Cash-Flow Forecasting",
    body: "30 / 60 / 90-day projections with uncertainty bands. Built from your actual history, not opaque magic.",
  },
  {
    icon: Brain,
    title: "AI Financial Assistant",
    body: "Ask in plain English. The assistant pulls real numbers from your database — never invents them — and explains with optional LLM polish.",
  },
  {
    icon: Wand2,
    title: "What-If Simulator",
    body: "Tweak income, expenses, rent or savings and watch your projected balance, runway and savings rate update in real time.",
  },
  {
    icon: FileText,
    title: "AI-Generated Reports",
    body: "Executive summary, health breakdown, anomaly review, forecast and recommendations — exported to PDF in one click.",
  },
];

const tech = [
  "React 18 + TypeScript",
  "Tailwind CSS",
  "Recharts",
  "FastAPI + Pydantic",
  "PostgreSQL / SQLite",
  "SQLAlchemy",
  "scikit-learn",
  "Provider-agnostic LLM",
  "Docker",
];

const faqs = [
  {
    q: "Is this giving me regulated financial advice?",
    a: "No. Outputs are analytical insights and decision-support information. We never claim to provide investment, tax or regulated advice.",
  },
  {
    q: "Does the AI assistant invent numbers?",
    a: "No. It runs structured SQL aggregations against your real transactions, then optionally calls an LLM to write the explanation around the verified numbers.",
  },
  {
    q: "What if no LLM provider is configured?",
    a: "The assistant still works — it returns the structured, data-grounded answer in plain English using deterministic templates.",
  },
  {
    q: "Can I use it without uploading data?",
    a: "Yes. Use the \"Load demo data\" action to explore the dashboard with a synthetic dataset built around four personas.",
  },
  {
    q: "How accurate are forecasts?",
    a: "Forecasts are model estimates, not guarantees. The methodology text describes exactly how the number was produced and uncertainty bands widen with horizon.",
  },
];

const stats = [
  { label: "Transparent", value: "All numbers traceable to source data" },
  { label: "Provider-agnostic", value: "Bring your own LLM or none at all" },
  { label: "Privacy-first", value: "User-level data isolation, audit logs" },
  { label: "Explainable", value: "Every score has a documented methodology" },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-white via-ink-50 to-white dark:from-ink-950 dark:via-ink-900 dark:to-ink-950 text-ink-900 dark:text-ink-100">
      <header className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-lg bg-brand-600 text-white grid place-items-center font-semibold">
            AF
          </div>
          <div className="leading-tight">
            <div className="text-sm font-semibold">AI Finance</div>
            <div className="text-[10px] text-ink-500 uppercase tracking-wide">Intelligence</div>
          </div>
        </Link>
        <div className="flex items-center gap-2">
          <Link to="/login" className="btn-ghost">Sign in</Link>
          <Link to="/register" className="btn-primary">Get started</Link>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6">
        {/* Hero */}
        <section className="pt-14 pb-20 grid lg:grid-cols-2 gap-10 items-center">
          <div>
            <span className="badge bg-brand-50 text-brand-700">AI + ML + Financial Engineering</span>
            <h1 className="mt-4 text-4xl lg:text-6xl font-bold leading-tight tracking-tight">
              Turn Financial Data Into <span className="text-brand-600">Financial Intelligence.</span>
            </h1>
            <p className="mt-5 text-lg text-ink-600 dark:text-ink-300 max-w-xl">
              Analyze your money, understand your financial health, forecast your future cash
              flow, detect unusual activity and make data-driven financial decisions — all in
              one transparent, explainable platform.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary text-base px-5 py-3">
                Get Started
              </Link>
              <Link to="/login" className="btn-secondary text-base px-5 py-3">
                Explore Demo
              </Link>
            </div>
            <div className="mt-8 grid grid-cols-2 gap-3 max-w-md">
              {stats.map((s) => (
                <div key={s.label} className="card p-3">
                  <div className="text-sm font-semibold">{s.label}</div>
                  <div className="text-xs text-ink-500">{s.value}</div>
                </div>
              ))}
            </div>
          </div>
          <HeroMockup />
        </section>

        {/* Features */}
        <section id="features" className="py-16">
          <SectionTitle eyebrow="What you get" title="Six interlocking intelligence layers" />
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5 mt-10">
            {features.map((f) => (
              <motion.div
                key={f.title}
                whileHover={{ y: -4 }}
                transition={{ type: "spring", stiffness: 250, damping: 25 }}
                className="card-padded"
              >
                <f.icon className="text-brand-600" />
                <h3 className="mt-3 text-lg font-semibold">{f.title}</h3>
                <p className="text-sm text-ink-500 mt-1">{f.body}</p>
              </motion.div>
            ))}
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="py-16">
          <SectionTitle eyebrow="How it works" title="From raw transactions to insights" />
          <div className="grid md:grid-cols-5 gap-3 mt-10 text-center">
            {[
              { icon: Wallet, label: "Import data" },
              { icon: Target, label: "Auto-categorize" },
              { icon: BarChart3, label: "Score & forecast" },
              { icon: Sparkles, label: "Explain & recommend" },
              { icon: FileText, label: "Generate reports" },
            ].map((step, idx) => (
              <div key={step.label} className="card-padded flex flex-col items-center">
                <step.icon className="text-brand-600 mb-2" />
                <div className="text-sm font-medium">{step.label}</div>
                <div className="text-xs text-ink-400 mt-1">Step {idx + 1}</div>
              </div>
            ))}
          </div>
        </section>

        {/* AI section */}
        <section className="py-16">
          <div className="grid lg:grid-cols-2 gap-10 items-center">
            <div>
              <SectionTitle eyebrow="AI layer" title="Numbers come from your database. The language comes from the LLM." />
              <p className="mt-4 text-ink-600 dark:text-ink-300">
                Our assistant never hallucinates. A structured finance query layer pulls real
                aggregations from your transactions. The LLM, when configured, simply narrates
                the verified answer. Without an LLM, the same structured answer is returned in
                clear English.
              </p>
              <ul className="mt-6 space-y-3 text-sm">
                {[
                  "Provider-agnostic — bring your own OpenAI, Anthropic or local model",
                  "RAG over canonical financial concepts (liquidity, runway, burn rate)",
                  "Conversation history isolated per user, with audit logs",
                ].map((line) => (
                  <li key={line} className="flex gap-2 items-start">
                    <Check size={18} className="text-emerald-500 mt-0.5" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>
            <AssistantMockup />
          </div>
        </section>

        {/* Tech */}
        <section className="py-16">
          <SectionTitle eyebrow="Tech" title="Production-quality stack" />
          <div className="mt-8 grid grid-cols-3 md:grid-cols-5 gap-3 text-center">
            {tech.map((t) => (
              <div key={t} className="card p-3 text-xs font-medium text-ink-600 dark:text-ink-300">{t}</div>
            ))}
          </div>
        </section>

        {/* Security */}
        <section className="py-16 grid md:grid-cols-2 gap-8 items-center">
          <div>
            <SectionTitle eyebrow="Security" title="Your data is isolated and auditable" />
            <ul className="mt-6 space-y-3 text-sm">
              {[
                "JWT auth with bcrypt-hashed passwords (no third-party auth provider required)",
                "User-level data isolation on every query",
                "Audit log table for sensitive operations",
                "Server-side validation and input sanitisation",
                "No API keys, secrets or credentials ever committed",
                "CORS-allowlist and rate-limit friendly",
              ].map((line) => (
                <li key={line} className="flex gap-2 items-start">
                  <Lock size={16} className="text-brand-600 mt-0.5" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="card-padded">
            <h4 className="text-sm font-semibold mb-3 flex items-center gap-2">
              <Zap size={14} className="text-brand-600" /> What we do NOT do
            </h4>
            <ul className="text-sm space-y-2 text-ink-600 dark:text-ink-300">
              <li>❌ Claim "100% accurate financial predictions"</li>
              <li>❌ Use hard-coded dashboard statistics</li>
              <li>❌ Mix one user's financial data with another's</li>
              <li>❌ Pretend ML models exist that don't</li>
              <li>❌ Expose API keys in the frontend</li>
              <li>❌ Provide regulated investment, tax or financial advice</li>
            </ul>
          </div>
        </section>

        {/* FAQ */}
        <section className="py-16">
          <SectionTitle eyebrow="FAQ" title="Common questions" />
          <div className="grid md:grid-cols-2 gap-4 mt-8">
            {faqs.map((item) => (
              <details key={item.q} className="card-padded group">
                <summary className="cursor-pointer font-medium flex items-center justify-between">
                  {item.q}
                  <span className="text-brand-600 group-open:rotate-180 transition">▾</span>
                </summary>
                <p className="mt-3 text-sm text-ink-600 dark:text-ink-300">{item.a}</p>
              </details>
            ))}
          </div>
        </section>

        <section className="py-16 text-center">
          <h2 className="text-3xl font-bold">Ready to make sense of your money?</h2>
          <p className="mt-3 text-ink-500">Free to explore. Demo data included.</p>
          <Link to="/register" className="mt-6 inline-block btn-primary px-6 py-3">Create your account</Link>
        </section>
      </main>

      <footer className="border-t border-ink-100 dark:border-ink-800 py-8 text-center text-xs text-ink-500">
        API base: <code>{API_BASE}</code> · Built for demonstration purposes — outputs are analytical insights, not financial advice.
      </footer>
    </div>
  );
}

function SectionTitle({ eyebrow, title }: { eyebrow: string; title: string }) {
  return (
    <div className="text-center">
      <span className="badge bg-brand-50 text-brand-700">{eyebrow}</span>
      <h2 className="mt-3 text-3xl font-bold">{title}</h2>
    </div>
  );
}

function HeroMockup() {
  return (
    <div className="card-padded relative overflow-hidden">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-red-400" />
          <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" />
        </div>
        <div className="text-xs text-ink-400">afi / dashboard</div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <KPI label="Health score" value="78" tone="good" />
        <KPI label="Savings rate" value="22%" tone="good" />
        <KPI label="90-day savings" value="₹62,400" tone="neutral" />
        <KPI label="Unusual" value="3" tone="alert" />
      </div>
      <div className="mt-5 h-32 rounded-lg bg-gradient-to-tr from-brand-100 to-brand-50 relative overflow-hidden">
        <svg viewBox="0 0 300 120" className="absolute inset-0 w-full h-full">
          <path d="M0,90 Q60,40 120,60 T300,30" stroke="#1d62e6" strokeWidth="2" fill="none" />
          <path d="M0,90 Q60,40 120,60 T300,30 L300,120 L0,120 Z" fill="#1d62e6" fillOpacity="0.12" />
        </svg>
      </div>
      <div className="mt-4 grid grid-cols-3 gap-2 text-xs text-ink-500">
        <div className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-brand-600" /> Cash flow</div>
        <div className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-emerald-500" /> Income</div>
        <div className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-rose-500" /> Expenses</div>
      </div>
    </div>
  );
}

function AssistantMockup() {
  return (
    <div className="card-padded">
      <div className="text-xs text-ink-500 mb-2">Conversation</div>
      <div className="space-y-3 text-sm">
        <div className="bg-ink-100 dark:bg-ink-800 rounded-lg p-3 max-w-xs ml-auto">
          Why did my expenses increase this month?
        </div>
        <div className="bg-brand-50 dark:bg-brand-900/30 rounded-lg p-3 max-w-md">
          <p>
            Between <b>May 21</b> and <b>Aug 18</b> your expenses were <b>₹40,693</b> (+₹5,232,
            +14.8% vs the prior period). Top drivers: Food &amp; Dining +₹2,140, Travel +₹1,540,
            Shopping +₹960.
          </p>
          <div className="mt-2 text-xs text-ink-500">
            Cited: 12 transactions · intent: expense_change · latency: 110 ms
          </div>
        </div>
      </div>
    </div>
  );
}

function KPI({ label, value, tone }: { label: string; value: string; tone: "good" | "alert" | "neutral" }) {
  const colour = {
    good: "text-emerald-600",
    alert: "text-rose-500",
    neutral: "text-ink-900 dark:text-ink-100",
  }[tone];
  return (
    <div className="rounded-lg border border-ink-100 dark:border-ink-800 p-3">
      <div className="label">{label}</div>
      <div className={`text-xl font-semibold ${colour}`}>{value}</div>
    </div>
  );
}