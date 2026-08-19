import React, { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Check, ChevronLeft, ChevronRight, FileUp, Loader2, Sparkles, X } from "lucide-react";
import { API } from "../services/api";
import { useAuth } from "../services/auth";
import { Empty } from "../components/UI";

interface PreviewResponse {
  columns: string[];
  sample_rows: Record<string, string>[];
  total_rows: number;
  suggested_mapping: Record<string, string | null | undefined>;
}

const REQUIRED_FIELDS = [
  { key: "date", label: "Date" },
  { key: "description", label: "Description" },
];

const OPTIONAL_FIELDS = [
  { key: "amount", label: "Amount (single column)" },
  { key: "transaction_type", label: "Transaction type (Cr/Dr)" },
  { key: "withdrawal_column", label: "Withdrawal / Debit" },
  { key: "deposit_column", label: "Deposit / Credit" },
  { key: "category", label: "Category" },
  { key: "subcategory", label: "Subcategory" },
  { key: "merchant", label: "Merchant" },
];

export default function ImportPage() {
  const { refresh } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [mapping, setMapping] = useState<Record<string, string | null>>({});
  const [typeStrategy, setTypeStrategy] = useState<"single_column" | "split_withdrawal_deposit">(
    "single_column"
  );
  const [accountName, setAccountName] = useState("Imported");
  const [importing, setImporting] = useState(false);
  const [result, setResult] = useState<any | null>(null);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (preview) {
      setMapping(preview.suggested_mapping as any);
      setTypeStrategy(
        (preview.suggested_mapping.type_strategy as any) || "single_column"
      );
    }
  }, [preview]);

  async function loadPreview(f: File) {
    setFile(f);
    setError(null);
    setResult(null);
    try {
      const p = await API.previewCsv(f);
      const typed: PreviewResponse = {
        columns: p.columns,
        sample_rows: p.sample_rows,
        total_rows: p.total_rows,
        suggested_mapping: Object.fromEntries(
          Object.entries(p.suggested_mapping ?? {}).map(([k, v]) => [k, v == null ? null : String(v)])
        ) as Record<string, string | null | undefined>,
      };
      setPreview(typed);
      setStep(1);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Could not preview the file.");
    }
  }

  async function doImport() {
    if (!file) return;
    setImporting(true);
    setError(null);
    try {
      const r = await API.importCsv(file, { ...mapping, type_strategy: typeStrategy }, accountName);
      setResult(r);
      await refresh();
      setStep(2);
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? "Import failed.");
    } finally {
      setImporting(false);
    }
  }

  const valid = useMemo(() => {
    if (!preview) return false;
    if (!mapping.date || !mapping.description) return false;
    if (typeStrategy === "single_column" && !mapping.amount) return false;
    if (typeStrategy === "split_withdrawal_deposit" && !mapping.withdrawal_column && !mapping.deposit_column) return false;
    return true;
  }, [preview, mapping, typeStrategy]);

  return (
    <div className="space-y-6 max-w-4xl">
      <header>
        <h1 className="text-2xl font-bold">Import transactions</h1>
        <p className="text-sm text-ink-500">
          Upload a CSV from your bank or accounting software. We'll auto-detect columns.
        </p>
      </header>

      <Stepper step={step} />

      {step === 0 && (
        <div className="card-padded">
          <FileInput onFile={loadPreview} />
          {error && <div className="text-sm text-red-600 mt-3">{error}</div>}
        </div>
      )}

      {step === 1 && preview && (
        <div className="card-padded space-y-4">
          <div>
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold">Map your columns</h3>
                <p className="text-sm text-ink-500">
                  {preview.total_rows} rows detected. Pick which column holds each field.
                </p>
              </div>
              <button className="btn-ghost" onClick={() => setStep(0)}>
                <ChevronLeft size={14} /> Pick another file
              </button>
            </div>
          </div>

          <div>
            <label className="label">Amount strategy</label>
            <div className="flex gap-2 mt-1">
              {[
                { v: "single_column", l: "Single amount column" },
                { v: "split_withdrawal_deposit", l: "Split withdrawal / deposit" },
              ].map((opt) => (
                <button
                  key={opt.v}
                  className={`btn-secondary ${typeStrategy === opt.v ? "bg-brand-50 text-brand-700 dark:bg-brand-900/40 dark:text-brand-200" : ""}`}
                  onClick={() => setTypeStrategy(opt.v as any)}
                >
                  {opt.l}
                </button>
              ))}
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-ink-500 uppercase tracking-wide">Required</h4>
              {REQUIRED_FIELDS.map((f) => (
                <ColumnPicker
                  key={f.key}
                  label={f.label}
                  value={mapping[f.key]}
                  columns={preview.columns}
                  onChange={(v) => setMapping({ ...mapping, [f.key]: v })}
                  required
                />
              ))}
              <h4 className="text-sm font-semibold text-ink-500 uppercase tracking-wide mt-4">Amount</h4>
              {typeStrategy === "single_column" ? (
                <ColumnPicker
                  label={OPTIONAL_FIELDS.find((f) => f.key === "amount")!.label}
                  value={mapping.amount}
                  columns={preview.columns}
                  onChange={(v) => setMapping({ ...mapping, amount: v })}
                  required
                />
              ) : (
                <>
                  <ColumnPicker
                    label="Withdrawal column"
                    value={mapping.withdrawal_column}
                    columns={preview.columns}
                    onChange={(v) => setMapping({ ...mapping, withdrawal_column: v })}
                  />
                  <ColumnPicker
                    label="Deposit column"
                    value={mapping.deposit_column}
                    columns={preview.columns}
                    onChange={(v) => setMapping({ ...mapping, deposit_column: v })}
                  />
                </>
              )}
              <ColumnPicker
                label="Transaction type column (optional)"
                value={mapping.transaction_type}
                columns={preview.columns}
                onChange={(v) => setMapping({ ...mapping, transaction_type: v })}
              />
            </div>

            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-ink-500 uppercase tracking-wide">Optional</h4>
              {OPTIONAL_FIELDS.filter((f) => !["amount", "transaction_type", "withdrawal_column", "deposit_column"].includes(f.key)).map((f) => (
                <ColumnPicker
                  key={f.key}
                  label={f.label}
                  value={mapping[f.key]}
                  columns={preview.columns}
                  onChange={(v) => setMapping({ ...mapping, [f.key]: v })}
                />
              ))}
              <div>
                <label className="label">Account name</label>
                <input className="input" value={accountName} onChange={(e) => setAccountName(e.target.value)} />
              </div>
            </div>
          </div>

          <div className="bg-ink-50 dark:bg-ink-800/40 rounded-lg p-3">
            <div className="text-sm font-medium mb-2">Sample preview</div>
            <div className="overflow-x-auto">
              <table className="text-xs w-full">
                <thead>
                  <tr>
                    {preview.columns.map((c) => (
                      <th key={c} className="p-2 text-left text-ink-500">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.sample_rows.slice(0, 3).map((r, i) => (
                    <tr key={i} className="border-t border-ink-100 dark:border-ink-800">
                      {preview.columns.map((c) => (
                        <td key={c} className="p-2 max-w-[160px] truncate">{r[c]}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {error && <div className="text-sm text-red-600">{error}</div>}

          <div className="flex justify-end gap-2">
            <button className="btn-ghost" onClick={() => setStep(0)}>Back</button>
            <button className="btn-primary" disabled={!valid || importing} onClick={doImport}>
              {importing ? <Loader2 className="animate-spin" size={14} /> : <FileUp size={14} />}
              Import {preview.total_rows} rows
            </button>
          </div>
        </div>
      )}

      {step === 2 && result && (
        <div className="card-padded space-y-3">
          <div className="flex items-center gap-2 text-emerald-600">
            <Check size={18} />
            <h3 className="font-semibold text-lg">Import complete</h3>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <SummaryStat label="Imported" value={result.imported} />
            <SummaryStat label="Total rows" value={result.total_rows} />
            <SummaryStat label="Income" value={`₹${result.income_total.toLocaleString()}`} />
            <SummaryStat label="Expenses" value={`₹${result.expense_total.toLocaleString()}`} />
            <SummaryStat label="Net flow" value={`₹${result.net_flow.toLocaleString()}`} />
            <SummaryStat label="Duplicates" value={result.duplicates} />
            <SummaryStat label="Invalid" value={result.invalid} />
          </div>
          {result.errors?.length > 0 && (
            <div className="bg-amber-50 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300 p-3 rounded-lg text-xs">
              <div className="font-medium mb-1">Validation messages:</div>
              <ul className="space-y-0.5">
                {result.errors.slice(0, 10).map((e: string, i: number) => (
                  <li key={i}>• {e}</li>
                ))}
              </ul>
            </div>
          )}
          <div className="flex justify-end gap-2">
            <button className="btn-ghost" onClick={() => setStep(0)}>
              <FileUp size={14} /> Import another
            </button>
            <Link to="/dashboard" className="btn-primary">
              Go to dashboard <ChevronRight size={14} />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

function ColumnPicker({
  label,
  value,
  columns,
  onChange,
  required,
}: {
  label: string;
  value: string | null | undefined;
  columns: string[];
  onChange: (v: string | null) => void;
  required?: boolean;
}) {
  return (
    <div>
      <label className="label">{required ? `${label} *` : label}</label>
      <select className="input" value={value ?? ""} onChange={(e) => onChange(e.target.value || null)}>
        <option value="">— None —</option>
        {columns.map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </select>
    </div>
  );
}

function FileInput({ onFile }: { onFile: (f: File) => void }) {
  const [drag, setDrag] = useState(false);
  return (
    <div
      className={`border-2 border-dashed rounded-xl p-10 text-center transition ${drag ? "border-brand-500 bg-brand-50/50 dark:bg-brand-900/20" : "border-ink-200 dark:border-ink-800"}`}
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        const f = e.dataTransfer.files?.[0];
        if (f) onFile(f);
      }}
    >
      <Sparkles className="mx-auto text-brand-600" size={32} />
      <h3 className="font-semibold mt-2">Drop your CSV here</h3>
      <p className="text-sm text-ink-500">or click to browse. We'll auto-detect the columns.</p>
      <label className="mt-4 inline-flex btn-primary cursor-pointer">
        <input
          type="file"
          accept=".csv"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) onFile(f);
            e.target.value = "";
          }}
        />
        Choose file
      </label>
    </div>
  );
}

function Stepper({ step }: { step: number }) {
  const items = ["Upload", "Map columns", "Done"];
  return (
    <ol className="flex items-center gap-2 text-sm">
      {items.map((label, idx) => (
        <li key={label} className="flex items-center gap-2 flex-1">
          <div
            className={`w-7 h-7 rounded-full grid place-items-center text-xs font-semibold border ${
              idx <= step ? "bg-brand-600 text-white border-brand-600" : "border-ink-200 text-ink-400"
            }`}
          >
            {idx + 1}
          </div>
          <span className={idx === step ? "font-medium" : "text-ink-500"}>{label}</span>
          {idx < items.length - 1 && <div className="flex-1 h-px bg-ink-200 dark:bg-ink-700" />}
        </li>
      ))}
    </ol>
  );
}

function SummaryStat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="bg-ink-50 dark:bg-ink-800/40 p-3 rounded-lg">
      <div className="label">{label}</div>
      <div className="text-lg font-semibold">{value}</div>
    </div>
  );
}