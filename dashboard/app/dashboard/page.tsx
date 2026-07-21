import { Activity, DollarSign, Timer, Zap } from "lucide-react";
import { StatCard } from "@/components/stat-card";
import { ProviderBars } from "@/components/provider-bars";
import { getDashboardData, formatUsd, formatCompact } from "@/lib/api";

// Server component: analytics are fetched on the server from the gateway admin
// API (falling back to demo data when no gateway is attached).
export const dynamic = "force-dynamic";

export default async function DashboardPage() {
  const { summary, byProvider, live } = await getDashboardData(24);

  return (
    <section className="py-12">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Observability</h1>
          <p className="mt-1 text-sm text-slate-500">Last 24 hours across all providers</p>
        </div>
        <span className={`badge ${live ? "text-prism-emerald" : "text-prism-amber"}`}>
          <span
            className={`h-2 w-2 rounded-full ${live ? "bg-prism-emerald" : "bg-prism-amber"}`}
          />
          {live ? "Live gateway" : "Demo data"}
        </span>
      </div>

      <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Requests"
          value={formatCompact(summary.requests)}
          sub="proxied completions"
          Icon={Activity}
          accent="text-prism-indigo"
        />
        <StatCard
          label="Spend"
          value={formatUsd(summary.cost_usd)}
          sub={`${formatCompact(summary.tokens)} tokens`}
          Icon={DollarSign}
          accent="text-prism-emerald"
        />
        <StatCard
          label="Cache hit rate"
          value={`${Math.round(summary.cache_hit_rate * 100)}%`}
          sub="duplicate spend avoided"
          Icon={Zap}
          accent="text-prism-cyan"
        />
        <StatCard
          label="Avg latency"
          value={`${Math.round(summary.avg_latency_ms)} ms`}
          sub="end-to-end p50"
          Icon={Timer}
          accent="text-prism-amber"
        />
      </div>

      <div className="mt-6 grid gap-5 lg:grid-cols-3">
        <div className="card lg:col-span-2">
          <h2 className="text-lg font-semibold">Spend by provider</h2>
          <p className="mb-6 text-sm text-slate-500">Where your budget actually goes</p>
          <ProviderBars rows={byProvider} />
        </div>

        <div className="card">
          <h2 className="text-lg font-semibold">Insights</h2>
          <ul className="mt-4 space-y-3 text-sm text-slate-600 dark:text-slate-300">
            <li>
              💡 A{" "}
              <span className="font-semibold text-prism-emerald">
                {Math.round(summary.cache_hit_rate * 100)}%
              </span>{" "}
              cache hit rate is saving real money on duplicate calls.
            </li>
            <li>
              🔀 Fallback routing kept requests flowing across{" "}
              <span className="font-semibold">{byProvider.length}</span> providers.
            </li>
            <li>
              🧾 Every row here is backed by an immutable request-ledger entry you can export.
            </li>
          </ul>
        </div>
      </div>

      {!live && (
        <p className="mt-6 text-center text-xs text-slate-400">
          Showing representative demo data. Set <code>PRISM_GATEWAY_URL</code> and{" "}
          <code>PRISM_ADMIN_KEY</code> to connect a live gateway.
        </p>
      )}
    </section>
  );
}
