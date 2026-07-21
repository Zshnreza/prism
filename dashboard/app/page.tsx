import Link from "next/link";
import {
  ArrowRight,
  Boxes,
  DollarSign,
  Gauge,
  GitFork,
  ShieldCheck,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    Icon: Boxes,
    title: "One API, every provider",
    body: "Drop-in OpenAI-compatible endpoint in front of OpenAI, Anthropic, Gemini and Ollama. Swap the base URL, keep your SDK.",
  },
  {
    Icon: DollarSign,
    title: "Real cost accounting",
    body: "Every request is priced per-token and logged. Know exactly what each project, key and model costs — no spreadsheets.",
  },
  {
    Icon: Zap,
    title: "Response caching",
    body: "Exact-match caching (Redis or in-process) eliminates duplicate spend in agentic and retrieval workloads.",
  },
  {
    Icon: GitFork,
    title: "Automatic fallback",
    body: "When a provider errors or rate-limits, Prism fails over to a comparable model from another provider — transparently.",
  },
  {
    Icon: Gauge,
    title: "Rate limiting",
    body: "Per-key request budgets enforced across replicas via Redis, protecting your upstream quota and your bill.",
  },
  {
    Icon: ShieldCheck,
    title: "Virtual keys",
    body: "Issue rotatable per-project keys instead of sharing real provider secrets. Throttle, budget and observe each one.",
  },
];

const COMPARISON = [
  ["OpenAI-compatible drop-in", true, true, true],
  ["Self-hostable (Apache-2.0)", true, false, true],
  ["Built-in cost dashboard", true, true, false],
  ["Automatic cross-provider fallback", true, true, true],
  ["Zero-dependency dev mode", true, false, false],
  ["Free & open source", true, false, true],
] as const;

export default function Home() {
  return (
    <>
      {/* Hero */}
      <section className="relative py-20 text-center">
        <div className="glow pointer-events-none absolute inset-0 -z-10" />
        <span className="badge mx-auto">v1.0 · Apache-2.0 · self-hostable</span>
        <h1 className="mx-auto mt-6 max-w-3xl text-5xl font-bold tracking-tight sm:text-6xl">
          The open-source{" "}
          <span className="bg-prism-gradient bg-clip-text text-transparent">LLM gateway</span> &
          observability plane
        </h1>
        <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600 dark:text-slate-300">
          One OpenAI-compatible API in front of every provider — with cost tracking, caching, rate
          limiting and automatic fallback. Self-host the whole stack in one command.
        </p>
        <div className="mt-8 flex items-center justify-center gap-3">
          <a
            href="https://github.com/Zshnreza/prism"
            className="inline-flex items-center gap-2 rounded-xl bg-prism-gradient px-5 py-3 font-medium text-white shadow-lg transition hover:opacity-90"
          >
            Star on GitHub <ArrowRight className="h-4 w-4" />
          </a>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-5 py-3 font-medium transition hover:border-prism-violet dark:border-slate-700"
          >
            View live dashboard
          </Link>
        </div>

        {/* Quickstart */}
        <div className="mx-auto mt-12 max-w-2xl text-left">
          <div className="card font-mono text-sm">
            <pre className="overflow-x-auto text-slate-700 dark:text-slate-200">
              <code>{`# 1. Run the whole stack
docker compose up

# 2. Point any OpenAI SDK at Prism
from openai import OpenAI
client = OpenAI(base_url="http://localhost:8000/v1",
                api_key="sk-prism-...")

client.chat.completions.create(
    model="claude-3-5-sonnet",   # any provider, one API
    messages=[{"role": "user", "content": "hi"}])`}</code>
            </pre>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-12">
        <h2 className="text-center text-3xl font-semibold tracking-tight">
          Everything you were bolting on by hand
        </h2>
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ Icon, title, body }) => (
            <div key={title} className="card">
              <Icon className="h-6 w-6 text-prism-violet" />
              <h3 className="mt-4 text-lg font-semibold">{title}</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Comparison */}
      <section className="py-12">
        <h2 className="text-center text-3xl font-semibold tracking-tight">Why Prism</h2>
        <div className="card mt-8 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500">
                <th className="py-2 pr-4 font-medium">Capability</th>
                <th className="px-3 font-semibold text-prism-violet">Prism</th>
                <th className="px-3 font-medium">Hosted SaaS</th>
                <th className="px-3 font-medium">DIY proxy</th>
              </tr>
            </thead>
            <tbody>
              {COMPARISON.map(([label, a, b, c]) => (
                <tr key={label as string} className="border-t border-slate-100 dark:border-slate-800">
                  <td className="py-2 pr-4">{label}</td>
                  <td className="px-3">{a ? "✅" : "—"}</td>
                  <td className="px-3">{b ? "✅" : "—"}</td>
                  <td className="px-3">{c ? "✅" : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
