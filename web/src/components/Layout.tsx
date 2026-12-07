import type { ReactNode } from "react";

export type View = "themes" | "ask" | "upload";

const TABS: { id: View; label: string }[] = [
  { id: "themes", label: "Themes" },
  { id: "ask", label: "Ask" },
  { id: "upload", label: "Try your data" },
];

export function Nav({ view }: { view: View }) {
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-white/85 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-8 px-6">
        <a href="#themes" className="flex items-center gap-2 font-semibold tracking-tight">
          <Logo /> Sift
        </a>
        <nav className="flex gap-1 text-sm">
          {TABS.map((t) => (
            <a key={t.id} href={`#${t.id}`}
              className={`rounded-md px-3 py-1.5 transition-colors ${
                view === t.id ? "bg-ink text-white" : "text-ink-2 hover:bg-plane hover:text-ink"
              }`}>
              {t.label}
            </a>
          ))}
        </nav>
        <a href="https://github.com/ankur285/Sift" target="_blank" rel="noreferrer"
          className="ml-auto text-sm text-ink-2 hover:text-ink">GitHub ↗</a>
      </div>
    </header>
  );
}

function Logo() {
  // Three bars narrowing: many reviews in, a few themes out.
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden>
      <rect x="2" y="3" width="16" height="3" rx="1.5" fill="#191919" />
      <rect x="5" y="8.5" width="10" height="3" rx="1.5" fill="#191919" />
      <rect x="8" y="14" width="4" height="3" rx="1.5" fill="#1f6fd1" />
    </svg>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-xl border border-line bg-white ${className}`}>{children}</div>;
}

export function SectionTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-4">
      <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
      {subtitle && <p className="mt-0.5 text-sm text-ink-2">{subtitle}</p>}
    </div>
  );
}
