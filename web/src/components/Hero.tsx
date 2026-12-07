import type { Kpis, Overview } from "../types";
import { categoryColor, tint } from "../palette";
import { fmt } from "../format";
import { Card, Panel } from "./Layout";
import { IconBadge } from "./Icon";

const QUICK_ACTIONS = [
  { href: "#themes-list", label: "Browse themes", icon: "bars", color: "#f47230" },
  { href: "#ask", label: "Ask a question", icon: "chat", color: "#1f6fd1" },
  { href: "#upload", label: "Try your own data", icon: "upload", color: "#00b894" },
];

export function Hero({ data }: { data: Overview }) {
  const { kpis } = data;
  return (
    <section className="grid items-end gap-6 pb-6 pt-8 lg:grid-cols-[minmax(0,1fr)_360px]">
      <div>
      <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-medium text-ink-2 shadow-sm">
        <span className="h-1.5 w-1.5 rounded-full bg-[#00b894]" />
        Voice-of-customer analysis · built with Claude
      </span>
      <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-[44px]">
        What are CRED customers <span className="text-[#f47230]">actually</span> saying?
      </h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Sift read {fmt(kpis.reviews)} public Google Play reviews ({kpis.date_range}), split them into{" "}
        {fmt(kpis.units)} single-issue feedback points and grouped them into {kpis.themes} themes a product team can act on.
      </p>
      <Panel title="Quick actions" className="mt-6">
        <div className="flex flex-wrap gap-2">
          {QUICK_ACTIONS.map((a) => (
            <a key={a.label} href={a.href}
              {...(a.href.startsWith("http") ? { target: "_blank", rel: "noreferrer" } : {})}
              className="inline-flex items-center gap-2.5 rounded-full bg-white py-1.5 pl-1.5 pr-4 text-sm font-medium shadow-sm transition-shadow hover:shadow-md">
              <IconBadge name={a.icon} color={a.color} size={30} />
              {a.label}
            </a>
          ))}
        </div>
      </Panel>
      </div>
      <CategoryMix data={data} />
    </section>
  );
}

/** Share of feedback per category: colored bars on tinted tracks, labelled so color never carries it alone. */
function CategoryMix({ data }: { data: Overview }) {
  const totals = new Map<string, number>();
  for (const t of data.themes) totals.set(t.parent, (totals.get(t.parent) ?? 0) + t.mentions);
  const all = [...totals.values()].reduce((a, b) => a + b, 0);
  return (
    <Card className="p-5">
      <div className="flex items-baseline justify-between">
        <h2 className="text-[15px] font-semibold tracking-tight">Feedback by category</h2>
        <span className="text-xs font-medium text-accent">{fmt(all)} points</span>
      </div>
      <ul className="mt-4 space-y-3">
        {data.categories.map((c) => {
          const share = Math.round((100 * (totals.get(c) ?? 0)) / all);
          const color = categoryColor(data.categories, c);
          return (
            <li key={c}>
              <div className="flex justify-between text-xs">
                <span className="text-ink-2">{c}</span>
                <span className="font-semibold tabular-nums">{share}%</span>
              </div>
              <div className="mt-1.5 h-2 rounded-full" style={{ background: tint(color) }}>
                <div className="h-full rounded-full" style={{ width: `${share}%`, background: color }} />
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

export function KpiRow({ kpis, categories }: { kpis: Kpis; categories: number }) {
  const perReview = kpis.units / kpis.reviews;
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      <Kpi icon="users" color="#1f6fd1" label="Reviews analysed" value={fmt(kpis.reviews)} note={kpis.date_range} />
      <Kpi icon="quote" color="#00b894" label="Feedback points" value={fmt(kpis.units)}
        note={`${perReview.toFixed(1)} issues per review on average`} />
      <Kpi icon="layers" color="#6a4ce2" label="Themes" value={String(kpis.themes)} note={`across ${categories} categories`} />
      <Kpi icon="frown" color="#ec4647" label="Negative" value={`${kpis.pct_negative}%`} note="of all feedback points"
        bar={kpis.pct_negative} />
    </div>
  );
}

function Kpi({ icon, color, label, value, note, bar }: {
  icon: string; color: string; label: string; value: string; note: string; bar?: number;
}) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-2 text-sm text-ink-2">
        <IconBadge name={icon} color={color} size={28} /> {label}
      </div>
      <div className="mt-3 text-3xl font-semibold tabular-nums tracking-tight">{value}</div>
      {bar !== undefined ? (
        <div className="mt-3 h-1.5 rounded-full" style={{ background: color + "29" }}>
          <div className="h-full rounded-full" style={{ width: `${bar}%`, background: color }} />
        </div>
      ) : (
        <div className="mt-3 h-1.5" />
      )}
      <div className="mt-2 text-xs text-ink-3">{note}</div>
    </Card>
  );
}
