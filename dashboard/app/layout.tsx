import type { Metadata } from "next";
import "./globals.css";
import { ThemeToggle } from "@/components/theme-toggle";
import { PrismLogo } from "@/components/prism-logo";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Prism — LLM Gateway & Observability",
  description:
    "One OpenAI-compatible API in front of OpenAI, Anthropic, Gemini & Ollama — with cost tracking, caching, rate limiting and automatic fallback.",
  metadataBase: new URL("https://example.com"),
  openGraph: {
    title: "Prism — the open-source LLM gateway & observability plane",
    description:
      "Drop-in OpenAI-compatible proxy with cost tracking, caching, rate limiting and fallback routing.",
    type: "website",
  },
};

// Set the theme class before paint to avoid a flash of the wrong theme.
const themeScript = `
  try {
    const t = localStorage.getItem('theme');
    if (t === 'dark' || (!t && matchMedia('(prefers-color-scheme: dark)').matches)) {
      document.documentElement.classList.add('dark');
    }
  } catch (_) {}
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>
        <header className="sticky top-0 z-40 border-b border-slate-200/60 bg-white/70 backdrop-blur dark:border-slate-800/60 dark:bg-slate-950/70">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3">
            <Link href="/" className="flex items-center gap-2 font-semibold">
              <PrismLogo className="h-7 w-7" />
              <span>Prism</span>
            </Link>
            <nav className="flex items-center gap-6 text-sm">
              <Link href="/dashboard" className="hover:text-prism-violet">
                Dashboard
              </Link>
              <a
                href="https://github.com/Zshnreza/prism"
                className="hover:text-prism-violet"
              >
                GitHub
              </a>
              <ThemeToggle />
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-6">{children}</main>
        <footer className="mx-auto mt-20 max-w-6xl px-6 py-10 text-sm text-slate-500">
          Prism is open source under the Apache-2.0 license.
        </footer>
      </body>
    </html>
  );
}
