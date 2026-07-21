import { type ProviderRow, formatUsd, formatCompact } from "@/lib/api";

const COLORS: Record<string, string> = {
  openai: "bg-prism-emerald",
  anthropic: "bg-prism-violet",
  gemini: "bg-prism-cyan",
  ollama: "bg-prism-amber",
};

// A dependency-free horizontal bar chart. Costs are normalised to the max so the
// widest bar always fills the track — readable in both themes, no chart library.
export function ProviderBars({ rows }: { rows: ProviderRow[] }) {
  const max = Math.max(1, ...rows.map((r) => r.cost_usd));
  return (
    <div className="space-y-4">
      {rows.map((r) => (
        <div key={r.provider}>
          <div className="mb-1 flex items-center justify-between text-sm">
            <span className="font-medium capitalize">{r.provider}</span>
            <span className="text-slate-500">
              {formatUsd(r.cost_usd)} · {formatCompact(r.requests)} reqs
            </span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
            <div
              className={`h-full rounded-full ${COLORS[r.provider] ?? "bg-prism-indigo"}`}
              style={{ width: `${Math.max(3, (r.cost_usd / max) * 100)}%` }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
