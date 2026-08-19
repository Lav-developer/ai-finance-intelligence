import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { API } from "../services/api";
import { useAuth } from "../services/auth";
import { Sparkles, Loader2 } from "lucide-react";

export function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();
  const { refresh } = useAuth();

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const data = await API.login(email, password);
      API.setToken(data.access_token);
      await refresh();
      navigate("/dashboard");
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Login failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthLayout title="Sign in" subtitle="Welcome back — let's crunch your numbers.">
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="label">Email</label>
          <input
            type="email"
            className="input"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
          />
        </div>
        <div>
          <label className="label">Password</label>
          <input
            type="password"
            className="input"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="current-password"
            minLength={8}
          />
        </div>
        {error && <div className="text-sm text-red-600">{error}</div>}
        <button className="btn-primary w-full" disabled={busy}>
          {busy ? <Loader2 className="animate-spin" size={16} /> : "Sign in"}
        </button>
      </form>
      <div className="text-sm text-center mt-4 text-ink-500">
        New here? <Link to="/register" className="text-brand-600 hover:underline">Create an account</Link>
      </div>
    </AuthLayout>
  );
}

export function Register() {
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();
  const { refresh } = useAuth();

  function update(field: keyof typeof form) {
    return (e: React.ChangeEvent<HTMLInputElement>) =>
      setForm({ ...form, [field]: e.target.value });
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const data = await API.register(form.email, form.password, form.full_name);
      API.setToken(data.access_token);
      await refresh();
      navigate("/onboarding");
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Registration failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthLayout title="Create your account" subtitle="It takes about 30 seconds.">
      <form onSubmit={submit} className="space-y-3">
        <div>
          <label className="label">Full name</label>
          <input className="input" value={form.full_name} onChange={update("full_name")} />
        </div>
        <div>
          <label className="label">Email</label>
          <input
            type="email"
            className="input"
            value={form.email}
            onChange={update("email")}
            required
            autoComplete="email"
          />
        </div>
        <div>
          <label className="label">Password</label>
          <input
            type="password"
            className="input"
            value={form.password}
            onChange={update("password")}
            required
            minLength={8}
            autoComplete="new-password"
          />
          <p className="text-xs text-ink-400 mt-1">Minimum 8 characters.</p>
        </div>
        {error && <div className="text-sm text-red-600">{error}</div>}
        <button className="btn-primary w-full" disabled={busy}>
          {busy ? <Loader2 className="animate-spin" size={16} /> : "Create account"}
        </button>
      </form>
      <div className="text-sm text-center mt-4 text-ink-500">
        Already have an account? <Link to="/login" className="text-brand-600 hover:underline">Sign in</Link>
      </div>
    </AuthLayout>
  );
}

function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-ink-50 dark:bg-ink-950">
      <div className="hidden lg:flex flex-col justify-between p-10 bg-gradient-to-br from-brand-600 to-brand-900 text-white">
        <Link to="/" className="flex items-center gap-2">
          <div className="w-9 h-9 rounded-lg bg-white text-brand-700 grid place-items-center font-semibold">AF</div>
          <div className="leading-tight">
            <div className="text-sm font-semibold">AI Finance</div>
            <div className="text-[10px] uppercase tracking-wide opacity-80">Intelligence</div>
          </div>
        </Link>
        <div className="max-w-md">
          <Sparkles className="mb-3" />
          <p className="text-2xl leading-relaxed">
            "I asked why my expenses went up this month and got a real breakdown by
            category, with evidence. Not advice — analysis."
          </p>
          <div className="mt-4 text-sm opacity-80">— Beta tester feedback</div>
        </div>
        <div className="text-xs opacity-70">All numbers traceable to your actual data.</div>
      </div>
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-md card-padded">
          <h1 className="text-2xl font-bold">{title}</h1>
          <p className="text-sm text-ink-500 mt-1">{subtitle}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
    </div>
  );
}