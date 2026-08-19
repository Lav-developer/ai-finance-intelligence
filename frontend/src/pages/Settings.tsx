import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  Database,
  Download,
  FileUp,
  Loader2,
  Plug,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";
import { API } from "../services/api";
import { useAuth } from "../services/auth";
import { Empty } from "../components/UI";

export default function Settings() {
  const { user, profile, refresh, logout } = useAuth();
  const [aiStatus, setAiStatus] = useState<any | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [importResult, setImportResult] = useState<any | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const navigate = useNavigate();

  async function refreshStatus() {
    const s = await API.aiStatus();
    setAiStatus(s);
  }

  useEffect(() => {
    refreshStatus();
  }, []);

  async function loadDemo() {
    setBusy("demo");
    try {
      await API.loadDemoData();
      await refresh();
    } finally {
      setBusy(null);
    }
  }

  async function clearData() {
    if (!confirm("This will delete all your transactions, accounts, anomalies, forecasts and scenarios. Continue?")) return;
    setBusy("clear");
    try {
      await API.clearData();
      await refresh();
    } finally {
      setBusy(null);
    }
  }

  async function resetAll() {
    if (!confirm("This drops ALL tables and recreates them, then loads demo data. Continue?")) return;
    setBusy("reset");
    try {
      await API.resetAll();
      await refresh();
    } finally {
      setBusy(null);
    }
  }

  async function importFile(file: File) {
    setBusy("import");
    setImportError(null);
    setImportResult(null);
    try {
      const preview = await API.previewCsv(file);
      const mapping = preview.suggested_mapping;
      const r = await API.importCsv(file, mapping);
      setImportResult(r);
      await refresh();
    } catch (err: any) {
      setImportError(err?.response?.data?.detail ?? "Import failed.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <header>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-sm text-ink-500">Manage your account, data and integrations.</p>
      </header>

      <div className="card-padded">
        <h2 className="text-lg font-semibold mb-2">Account</h2>
        <div className="grid sm:grid-cols-2 gap-3 text-sm">
          <Field label="Email" value={user?.email} />
          <Field label="Name" value={user?.full_name || "—"} />
          <Field label="Currency" value={profile?.currency_code} />
          <Field label="User type" value={profile?.user_type} />
          <Field label="Income target" value={profile?.monthly_income_target ? `₹${profile.monthly_income_target}` : "—"} />
          <Field label="Savings target" value={profile?.monthly_savings_target ? `₹${profile.monthly_savings_target}` : "—"} />
          <Field label="Risk tolerance" value={profile?.risk_tolerance} />
          <Field label="Financial goal" value={profile?.financial_goal} />
        </div>
        <div className="mt-3 flex gap-2">
          <button className="btn-secondary" onClick={() => navigate("/onboarding")}>
            Edit profile
          </button>
          <button className="btn-ghost" onClick={logout}>
            Sign out
          </button>
        </div>
      </div>

      <div className="card-padded">
        <h2 className="text-lg font-semibold mb-2 flex items-center gap-2">
          <FileUp size={16} className="text-brand-600" /> Import transactions
        </h2>
        <p className="text-sm text-ink-500">
          Upload a CSV from your bank. We'll auto-detect column names and let the categoriser handle the rest.
        </p>
        <label className="mt-3 inline-flex items-center gap-2 btn-secondary cursor-pointer">
          <Upload size={14} />
          <span>Choose CSV</span>
          <input
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) importFile(f);
              e.target.value = "";
            }}
          />
        </label>
        {busy === "import" && <div className="text-sm mt-2 flex items-center gap-2"><Loader2 className="animate-spin" size={14} /> Importing…</div>}
        {importError && <div className="text-sm text-red-600 mt-2">{importError}</div>}
        {importResult && (
          <div className="text-sm mt-3 bg-emerald-50 dark:bg-emerald-900/30 text-emerald-800 dark:text-emerald-200 p-3 rounded-lg">
            <div className="font-medium">Import complete</div>
            <ul className="mt-1 text-xs space-y-0.5">
              <li>{importResult.imported} of {importResult.total_rows} imported</li>
              <li>Income: ₹{importResult.income_total.toLocaleString()}</li>
              <li>Expenses: ₹{importResult.expense_total.toLocaleString()}</li>
              <li>Net flow: ₹{importResult.net_flow.toLocaleString()}</li>
              <li>Duplicates: {importResult.duplicates}</li>
              <li>Invalid rows: {importResult.invalid}</li>
            </ul>
          </div>
        )}
      </div>

      <div className="card-padded">
        <h2 className="text-lg font-semibold mb-2 flex items-center gap-2">
          <Database size={16} className="text-brand-600" /> Demo & data management
        </h2>
        <p className="text-sm text-ink-500">
          Useful for exploring the platform. Synthetic data is generated based on the
          {profile ? ` ${profile.user_type}` : ""} persona.
        </p>
        <div className="mt-3 grid sm:grid-cols-3 gap-2">
          <button className="btn-primary" onClick={loadDemo} disabled={busy === "demo"}>
            {busy === "demo" ? <Loader2 className="animate-spin" size={14} /> : <RefreshCw size={14} />} Load demo
          </button>
          <button className="btn-secondary" onClick={clearData} disabled={busy === "clear"}>
            {busy === "clear" ? <Loader2 className="animate-spin" size={14} /> : <Trash2 size={14} />} Clear my data
          </button>
          <button className="btn-danger" onClick={resetAll} disabled={busy === "reset"}>
            {busy === "reset" ? <Loader2 className="animate-spin" size={14} /> : <AlertTriangle size={14} />} Reset all
          </button>
        </div>
      </div>

      <div className="card-padded">
        <h2 className="text-lg font-semibold mb-2 flex items-center gap-2">
          <Plug size={16} className="text-brand-600" /> AI Provider
        </h2>
        {aiStatus ? (
          <div className="text-sm space-y-1">
            <Field label="Provider" value={aiStatus.provider} />
            <Field label="Model" value={aiStatus.model || "—"} />
            <Field label="Available" value={aiStatus.available ? "Yes" : "No"} />
            <p className="text-ink-500 mt-2 text-xs">{aiStatus.message}</p>
          </div>
        ) : (
          <div className="text-sm text-ink-500">Loading…</div>
        )}
      </div>
    </div>
  );
}

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="font-medium">{value ?? "—"}</div>
    </div>
  );
}