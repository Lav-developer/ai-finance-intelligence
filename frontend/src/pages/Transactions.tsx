import React, { useEffect, useState } from "react";
import { Edit2, Filter, Loader2, Save, Search, Tag, Trash2, X } from "lucide-react";
import { API } from "../services/api";
import type { Transaction, TransactionListResponse, Category } from "../services/api";
import {
  confidenceLabel,
  cn,
  formatDate,
  formatINR,
  severityColor,
} from "../utils/format";
import { Badge, Empty, Stat, WhyPanel } from "../components/UI";

export default function Transactions() {
  const [data, setData] = useState<TransactionListResponse | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    q: "",
    transaction_type: "" as "" | "income" | "expense",
    category: "",
    is_anomaly: "" as "" | "0" | "1",
    page: 1,
  });
  const [editing, setEditing] = useState<Transaction | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [bulkCat, setBulkCat] = useState("");
  const [savingBulk, setSavingBulk] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const params: Record<string, unknown> = {
        page: filters.page,
        page_size: 25,
      };
      if (filters.q) params.search = filters.q;
      if (filters.transaction_type) params.transaction_type = filters.transaction_type;
      if (filters.category) params.category = filters.category;
      if (filters.is_anomaly) params.is_anomaly = filters.is_anomaly;
      const res = await API.listTransactions(params);
      setData(res);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    API.listCategories().then(setCategories).catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  function toggleSelect(id: number) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function bulkRecategorise() {
    if (!bulkCat || selected.size === 0) return;
    setSavingBulk(true);
    try {
      await API.bulkUpdateTransactions(Array.from(selected), { category: bulkCat });
      setSelected(new Set());
      setBulkCat("");
      await load();
    } finally {
      setSavingBulk(false);
    }
  }

  return (
    <div className="space-y-4">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Transactions</h1>
          <p className="text-sm text-ink-500">
            Browse, search, filter, recategorise and review auto-detected anomalies.
          </p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <button
            className="btn-secondary"
            onClick={async () => {
              await API.anomalies(true, 50);
              await load();
            }}
          >
            Run anomaly detection
          </button>
        </div>
      </header>

      <div className="card-padded space-y-3">
        <div className="flex flex-wrap gap-2 items-end">
          <div className="flex-1 min-w-[200px]">
            <label className="label">Search</label>
            <div className="relative">
              <Search size={14} className="absolute left-3 top-3 text-ink-400" />
              <input
                className="input pl-8"
                placeholder="Description, merchant or category"
                value={filters.q}
                onChange={(e) => setFilters({ ...filters, q: e.target.value, page: 1 })}
              />
            </div>
          </div>
          <div>
            <label className="label">Type</label>
            <select
              className="input"
              value={filters.transaction_type}
              onChange={(e) => setFilters({ ...filters, transaction_type: e.target.value as any, page: 1 })}
            >
              <option value="">All</option>
              <option value="income">Income</option>
              <option value="expense">Expense</option>
            </select>
          </div>
          <div>
            <label className="label">Category</label>
            <select
              className="input"
              value={filters.category}
              onChange={(e) => setFilters({ ...filters, category: e.target.value, page: 1 })}
            >
              <option value="">All</option>
              {categories.map((c) => (
                <option key={c.id} value={c.name}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Anomaly</label>
            <select
              className="input"
              value={filters.is_anomaly}
              onChange={(e) => setFilters({ ...filters, is_anomaly: e.target.value as any, page: 1 })}
            >
              <option value="">All</option>
              <option value="1">Only anomalies</option>
              <option value="0">Only normal</option>
            </select>
          </div>
        </div>

        {selected.size > 0 && (
          <div className="flex items-center gap-2 bg-brand-50 dark:bg-brand-900/30 p-2 rounded-lg">
            <Tag size={14} className="text-brand-600" />
            <span className="text-sm">{selected.size} selected</span>
            <select
              className="input max-w-[220px]"
              value={bulkCat}
              onChange={(e) => setBulkCat(e.target.value)}
            >
              <option value="">Pick category…</option>
              {categories.map((c) => (
                <option key={c.id} value={c.name}>{c.name}</option>
              ))}
            </select>
            <button className="btn-primary !py-1.5" disabled={!bulkCat || savingBulk} onClick={bulkRecategorise}>
              {savingBulk ? <Loader2 className="animate-spin" size={14} /> : <Save size={14} />}
              Apply
            </button>
            <button
              className="btn-ghost !py-1.5"
              onClick={() => {
                setSelected(new Set());
                setBulkCat("");
              }}
            >
              <X size={14} /> Cancel
            </button>
          </div>
        )}
      </div>

      <div className="card overflow-hidden">
        {loading && !data ? (
          <div className="grid place-items-center h-48">
            <Loader2 className="animate-spin text-brand-600" size={28} />
          </div>
        ) : data && data.items.length === 0 ? (
          <Empty
            icon={<Filter size={32} />}
            title="No transactions match your filters"
            subtitle="Try widening the time range or clearing filters."
          />
        ) : data ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-ink-50 dark:bg-ink-800/60 text-left">
                <tr>
                  <th className="p-3 w-8"></th>
                  <th className="p-3">Date</th>
                  <th className="p-3">Description</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Merchant</th>
                  <th className="p-3 text-right">Amount</th>
                  <th className="p-3">Confidence</th>
                  <th className="p-3 w-8"></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((t) => {
                  const conf = confidenceLabel(t.confidence_score ?? null);
                  return (
                    <tr key={t.id} className="border-t border-ink-100 dark:border-ink-800">
                      <td className="p-3">
                        <input
                          type="checkbox"
                          checked={selected.has(t.id)}
                          onChange={() => toggleSelect(t.id)}
                          className="accent-brand-600"
                        />
                      </td>
                      <td className="p-3 whitespace-nowrap text-ink-500">{formatDate(t.transaction_date)}</td>
                      <td className="p-3 max-w-[280px] truncate" title={t.description}>
                        <div className="flex items-center gap-2">
                          {t.is_anomaly ? <Badge className={severityColor("low")}>!</Badge> : null}
                          {t.description}
                        </div>
                      </td>
                      <td className="p-3">
                        <span className="badge bg-ink-100 dark:bg-ink-800 text-ink-700 dark:text-ink-300">
                          {t.category || "Uncategorised"}
                        </span>
                      </td>
                      <td className="p-3 text-ink-500 truncate max-w-[140px]" title={t.merchant || ""}>
                        {t.merchant || "—"}
                      </td>
                      <td className={cn("p-3 text-right tabular-nums", t.transaction_type === "income" ? "text-emerald-600" : "text-rose-500")}>
                        {t.transaction_type === "income" ? "+" : "−"}
                        {formatINR(t.amount)}
                      </td>
                      <td className="p-3">
                        <span className={cn("badge", conf.color)}>{conf.label}</span>
                      </td>
                      <td className="p-3">
                        <button
                          className="btn-ghost !p-1"
                          onClick={() => setEditing(t)}
                          title="Edit"
                        >
                          <Edit2 size={14} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>

      {data && (
        <div className="flex items-center justify-between text-sm">
          <div className="text-ink-500">{data.total} transactions</div>
          <div className="flex gap-2 items-center">
            <button
              className="btn-secondary"
              disabled={filters.page <= 1}
              onClick={() => setFilters({ ...filters, page: filters.page - 1 })}
            >
              Prev
            </button>
            <span>Page {data.page}</span>
            <button
              className="btn-secondary"
              disabled={!data.has_more}
              onClick={() => setFilters({ ...filters, page: filters.page + 1 })}
            >
              Next
            </button>
          </div>
        </div>
      )}

      {editing && (
        <EditModal
          tx={editing}
          onClose={() => setEditing(null)}
          onSave={async (patch) => {
            await API.updateTransaction(editing.id, patch);
            setEditing(null);
            await load();
          }}
        />
      )}
    </div>
  );
}

function EditModal({
  tx,
  onClose,
  onSave,
}: {
  tx: Transaction;
  onClose: () => void;
  onSave: (patch: Partial<Transaction>) => Promise<void>;
}) {
  const [category, setCategory] = useState(tx.category || "");
  const [merchant, setMerchant] = useState(tx.merchant || "");
  const [notes, setNotes] = useState(tx.notes || "");
  const [busy, setBusy] = useState(false);
  const [categories, setCategories] = useState<Category[]>([]);

  React.useEffect(() => {
    API.listCategories().then(setCategories).catch(() => undefined);
  }, []);

  async function save() {
    setBusy(true);
    try {
      await onSave({ category, merchant, notes } as any);
    } finally {
      setBusy(false);
    }
  }

  async function del() {
    if (!confirm("Delete this transaction?")) return;
    setBusy(true);
    try {
      await API.deleteTransaction(tx.id);
      onClose();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-30 grid place-items-center bg-black/40 px-4">
      <div className="card-padded w-full max-w-lg">
        <div className="flex items-start justify-between">
          <div>
            <div className="text-xs text-ink-500">{formatDate(tx.transaction_date)}</div>
            <h3 className="text-lg font-semibold">{tx.description}</h3>
          </div>
          <button className="btn-ghost !p-1" onClick={onClose}><X size={14} /></button>
        </div>
        <div className="text-sm text-ink-500 mt-1">
          {tx.transaction_type === "income" ? "+" : "−"}
          {formatINR(tx.amount)} · {tx.classification_method ?? "user"}
        </div>
        <div className="mt-4 space-y-3">
          <div>
            <label className="label">Category</label>
            <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">— Uncategorised —</option>
              {categories.map((c) => (
                <option key={c.id} value={c.name}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Merchant</label>
            <input className="input" value={merchant} onChange={(e) => setMerchant(e.target.value)} />
          </div>
          <div>
            <label className="label">Notes</label>
            <textarea className="input" rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} />
          </div>
        </div>
        <div className="mt-4 flex justify-between">
          <button className="btn-danger" onClick={del} disabled={busy}>
            <Trash2 size={14} /> Delete
          </button>
          <div className="flex gap-2">
            <button className="btn-ghost" onClick={onClose}>Cancel</button>
            <button className="btn-primary" onClick={save} disabled={busy}>
              {busy ? <Loader2 className="animate-spin" size={14} /> : <Save size={14} />} Save
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}