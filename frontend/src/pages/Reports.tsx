import React, { useEffect, useState } from "react";
import { FileDown, Loader2, RefreshCw, Sparkles } from "lucide-react";
import { API } from "../services/api";
import type { Report } from "../services/api";
import { Badge, Empty } from "../components/UI";
import { formatDate, formatINR } from "../utils/format";
import { API_BASE } from "../config";

const REPORT_TYPES = [
  { value: "monthly", label: "Monthly" },
  { value: "quarterly", label: "Quarterly" },
  { value: "annual", label: "Annual" },
];

export default function Reports() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [open, setOpen] = useState<Report | null>(null);
  const [type, setType] = useState("monthly");

  async function load() {
    setLoading(true);
    try {
      const list = await API.listReports();
      setReports(list);
    } finally {
      setLoading(false);
    }
  }

  async function generate() {
    setGenerating(true);
    try {
      const r = await API.generateReport({ report_type: type });
      setReports([r, ...reports]);
      setOpen(r);
    } finally {
      setGenerating(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  function pdfUrl(id: number) {
    const tok = localStorage.getItem("afi.token");
    return `${API_BASE}/reports/${id}/pdf`;
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Financial Reports</h1>
          <p className="text-sm text-ink-500">
            AI-generated summaries of your financial state. Download as PDF for sharing or archiving.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
            {REPORT_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
          <button className="btn-primary" onClick={generate} disabled={generating}>
            {generating ? <Loader2 className="animate-spin" size={14} /> : <Sparkles size={14} />}
            Generate
          </button>
          <button className="btn-secondary" onClick={load}>
            <RefreshCw size={14} />
          </button>
        </div>
      </header>

      {loading ? (
        <div className="grid place-items-center h-48">
          <Loader2 className="animate-spin text-brand-600" size={32} />
        </div>
      ) : reports.length === 0 ? (
        <Empty
          icon={<Sparkles size={32} />}
          title="No reports yet"
          subtitle="Click Generate to produce your first one."
          cta={<button className="btn-primary" onClick={generate} disabled={generating}><Sparkles size={14} /> Generate</button>}
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-3">
          {reports.map((r) => (
            <div key={r.id} className="card-padded cursor-pointer hover:shadow-cardHover" onClick={() => setOpen(r)}>
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-semibold">{r.title}</h3>
                  <div className="text-xs text-ink-500">{r.period_start} → {r.period_end}</div>
                </div>
                <Badge className="bg-ink-100 dark:bg-ink-800 text-ink-700 dark:text-ink-300">{r.report_type}</Badge>
              </div>
              <div className="text-xs text-ink-500 mt-2">{r.sections.length} sections · {formatDate(r.created_at)}</div>
              {r.pdf_path && (
                <a
                  className="mt-3 inline-flex items-center gap-1 text-sm text-brand-600 hover:underline"
                  href={pdfUrl(r.id)}
                  target="_blank"
                  rel="noreferrer"
                  onClick={(e) => e.stopPropagation()}
                >
                  <FileDown size={14} /> Download PDF
                </a>
              )}
            </div>
          ))}
        </div>
      )}

      {open && (
        <ReportViewer report={open} onClose={() => setOpen(null)} />
      )}
    </div>
  );
}

function ReportViewer({ report, onClose }: { report: Report; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-30 grid place-items-center bg-black/40 px-4">
      <div className="card-padded w-full max-w-3xl max-h-[85vh] overflow-y-auto">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-xl font-bold">{report.title}</h2>
            <div className="text-xs text-ink-500">{report.period_start} → {report.period_end} · {formatDate(report.created_at)}</div>
          </div>
          <button className="btn-ghost" onClick={onClose}>Close</button>
        </div>
        <div className="mt-4 space-y-4">
          {report.sections.map((s, idx) => (
            <section key={idx} className="border-l-4 border-brand-200 dark:border-brand-800 pl-3">
              <div className="flex items-center gap-2 mb-1">
                <h3 className="font-semibold text-base">{s.heading}</h3>
                <Badge className="bg-ink-100 dark:bg-ink-800 text-ink-700 dark:text-ink-300">{s.source}</Badge>
              </div>
              <pre className="text-sm whitespace-pre-wrap font-sans text-ink-700 dark:text-ink-300">{s.content}</pre>
            </section>
          ))}
        </div>
        {report.pdf_path && (
          <div className="mt-4 text-right">
            <a className="btn-primary" href={`${API_BASE}/reports/${report.id}/pdf`} target="_blank" rel="noreferrer">
              <FileDown size={14} /> Download PDF
            </a>
          </div>
        )}
      </div>
    </div>
  );
}