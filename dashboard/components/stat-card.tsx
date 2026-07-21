import { type LucideIcon } from "lucide-react";

export function StatCard({
  label,
  value,
  sub,
  Icon,
  accent = "text-prism-violet",
}: {
  label: string;
  value: string;
  sub?: string;
  Icon: LucideIcon;
  accent?: string;
}) {
  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</span>
        <Icon className={`h-5 w-5 ${accent}`} />
      </div>
      <div className="mt-3 text-3xl font-semibold tracking-tight">{value}</div>
      {sub ? <div className="mt-1 text-xs text-slate-500">{sub}</div> : null}
    </div>
  );
}
