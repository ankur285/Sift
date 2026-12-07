import type { Kpis } from "../types";
import { fmt } from "../format";
import { Card } from "./Layout";

const ENTRY_POINTS = [
  { href: "#themes", title: "Browse the themes", body: "20 ranked themes, each with a trend, sentiment and real quotes." },
  { href: "#ask", title: "Ask a question", body: "Plain-English answers built only from reviews, with citations." },
  { href: "#upload", title: "Try your own data", body: "Upload a CSV of feedback and get themes in about a minute." },
];

export function Hero({ kpis }: { kpis: Kpis }) {
  return (
    <section className="pb-8 pt-12">
      <p className="text-sm font-medium text-accent">Voice-of-customer analysis, built with Claude</p>
      <h1 className="mt-2 max-w-3xl text-4xl font-semibold leading-tight tracking-tight">
        What are CRED customers actually saying?
      </h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Sift read {fmt(kpis.reviews)} public Google Play reviews, split them into {fmt(kpis.units)} single-issue
        feedback points and grouped them into {kpis.themes} themes a product team can act on.
      </p>
      <div className="mt-6 grid gap-3 sm:grid-cols-3">
        {ENTRY_POINTS.map((e) => (
          <a key={e.href} href={e.href} className="group">
            <Card className="h-full p-4 transition-shadow group-hover:shadow-md">
              <div className="flex items-center justify-between text-sm font-semibold">
                {e.title}
                <span className="text-ink-3 transition-transform group-hover:translate-x-0.5">→</span>
              </div>
              <p className="mt-1 text-sm text-ink-2">{e.body}</p>
            </Card>
          </a>
        ))}
      </div>
    </section>
  );
}

export function KpiRow({ kpis }: { kpis: Kpis }) {
  const items = [
    { label: "Reviews analysed", value: fmt(kpis.reviews) },
    { label: "Feedback points", value: fmt(kpis.units) },
    { label: "Themes", value: String(kpis.themes) },
    { label: "Negative", value: `${kpis.pct_negative}%` },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {items.map((i) => (
        <Card key={i.label} className="px-4 py-3">
          <div className="text-xs font-medium uppercase tracking-wide text-ink-3">{i.label}</div>
          <div className="mt-1 text-2xl font-semibold tabular-nums">{i.value}</div>
        </Card>
      ))}
    </div>
  );
}
