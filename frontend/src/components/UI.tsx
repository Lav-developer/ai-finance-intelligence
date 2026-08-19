import React from "react";
import { cn } from "../utils/format";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse bg-ink-200 dark:bg-ink-800 rounded", className)} />;
}

export function Empty({
  title,
  subtitle,
  icon,
  cta,
}: {
  title: string;
  subtitle?: string;
  icon?: React.ReactNode;
  cta?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-10 px-4">
      {icon && <div className="mb-3 text-ink-400">{icon}</div>}
      <h3 className="text-lg font-medium text-ink-700 dark:text-ink-200">{title}</h3>
      {subtitle && (
        <p className="mt-1 text-sm text-ink-500 max-w-md">{subtitle}</p>
      )}
      {cta && <div className="mt-4">{cta}</div>}
    </div>
  );
}

export function Stat({
  label,
  value,
  hint,
  trend,
  className,
}: {
  label: string;
  value: React.ReactNode;
  hint?: React.ReactNode;
  trend?: { delta: number; suffix?: string };
  className?: string;
}) {
  const trendTone =
    !trend ? "" : trend.delta > 0 ? "text-emerald-600" : trend.delta < 0 ? "text-red-500" : "text-ink-500";
  return (
    <div className={cn("card-padded flex flex-col gap-1.5", className)}>
      <span className="label">{label}</span>
      <div className="kpi-value">{value}</div>
      {hint && <div className="text-xs text-ink-500">{hint}</div>}
      {trend && (
        <div className={cn("text-xs font-medium", trendTone)}>
          {trend.delta > 0 ? "▲" : trend.delta < 0 ? "▼" : "—"}{" "}
          {Math.abs(trend.delta).toFixed(1)}
          {trend.suffix ?? "%"}
        </div>
      )}
    </div>
  );
}

export function Badge({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <span className={cn("badge", className)}>{children}</span>;
}

export function Tooltip({ label }: { label: string }) {
  return <span className="tooltip">{label}</span>;
}

export function ProgressBar({ value, max, className }: { value: number; max: number; className?: string }) {
  const pct = max <= 0 ? 0 : Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className={cn("w-full h-2 rounded-full bg-ink-100 dark:bg-ink-800 overflow-hidden", className)}>
      <div style={{ width: `${pct}%` }} className="h-full bg-brand-500 rounded-full" />
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  children,
  size = "md",
}: {
  open: boolean;
  onClose: () => void;
  title?: string;
  children: React.ReactNode;
  size?: "md" | "lg";
}) {
  if (!open) return null;
  const sizes: Record<string, string> = {
    md: "max-w-lg",
    lg: "max-w-2xl",
  };
  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/40 px-4">
      <div className={cn("card-padded w-full", sizes[size])}>
        {title && <h3 className="text-lg font-semibold mb-3">{title}</h3>}
        {children}
        <div className="mt-4 text-right">
          <button className="btn-secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}

export function WhyPanel({ children, label = "Why?" }: { children: React.ReactNode; label?: string }) {
  const [open, setOpen] = React.useState(false);
  return (
    <div className="text-xs">
      <button className="text-brand-600 hover:underline" onClick={() => setOpen((v) => !v)}>
        {label}
      </button>
      {open && (
        <div className="mt-2 p-3 rounded-lg bg-ink-50 dark:bg-ink-800/60 text-ink-700 dark:text-ink-300">
          {children}
        </div>
      )}
    </div>
  );
}
