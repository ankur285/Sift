import type { AppCard, Kpis, Overview } from "../types";
import { fmt } from "../format";
import { categoryColor, tint } from "../palette";
import { Card } from "./Layout";
import { IconBadge } from "./Icon";

const QUICK_ACTIONS = [
  { href: "#examples", label: "See examples", icon: "bars", color: "#f47230" },
  { href: "#ask", label: "Ask the reviews", icon: "chat", color: "#1f6fd1" },
  { href: "#upload", label: "Try your own data", icon: "upload", color: "#00b894" },
];

/** What Sift does, in one line, and the three ways in. */
export function Hero() {
  return (
    <section className="pb-8 pt-10">
      <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-medium text-ink-2 shadow-sm">
        <span className="h-1.5 w-1.5 rounded-full bg-[#00b894]" />
        Voice-of-customer analysis · built with Claude
      </span>
      <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-[44px]">
        Turn thousands of reviews into the <span className="text-[#f47230]">few themes</span> that matter.
      </h1>
      <p className="mt-3 max-w-2xl text-ink-2">
        Sift splits customer feedback into single issues, groups them into ranked themes, and answers your questions
        with citations to the exact reviews.
      </p>
      <div className="mt-6 flex flex-wrap gap-2">
        {QUICK_ACTIONS.map((a) => (
          <a key={a.label} href={a.href}
            className="inline-flex items-center gap-2.5 rounded-full bg-white py-1.5 pl-1.5 pr-4 text-sm font-medium shadow-sm transition-shadow hover:shadow-md">
            <IconBadge name={a.icon} color={a.color} size={30} />
            {a.label}
          </a>
        ))}
      </div>
    </section>
  );
}

/** One card per example app; the selected one drives the dashboard and Ask below. */
export function AppPicker({ apps, selected, onSelect }: {
  apps: AppCard[];
  selected: string | undefined;
  onSelect: (slug: string) => void;
}) {
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5" role="tablist" aria-label="Example apps">
      {apps.map((a) => {
        const active = a.slug === selected;
        return (
          <button key={a.slug} role="tab" aria-selected={active} onClick={() => onSelect(a.slug)}
            className={`flex flex-col rounded-2xl p-4 text-left transition-all ${
              active ? "bg-ink text-white shadow-md" : "bg-white hover:shadow-md"
            }`}>
            <span className="text-[15px] font-semibold">{a.name}</span>
            <span className={`text-xs ${active ? "text-white/65" : "text-ink-3"}`}>{a.category}</span>
            <span className="mt-3 flex items-baseline gap-3 text-xs">
              <span><b className="text-sm tabular-nums">{fmt(a.kpis.reviews)}</b> reviews</span>
              <span><b className="text-sm tabular-nums">{a.kpis.pct_negative}%</b> negative</span>
            </span>
            {a.top_complaint && (
              <span className={`mt-2 line-clamp-2 text-xs ${active ? "text-white/80" : "text-ink-2"}`}>
                Top complaint: {a.top_complaint}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}

/** Four headline numbers. `compact` keeps a 2x2 grid when the row shares space with another card. */
export function KpiRow({ kpis, categories, compact = false }: { kpis: Kpis; categories: number; compact?: boolean }) {
  const perReview = kpis.units / kpis.reviews;
  return (
    <div className={`grid grid-cols-2 gap-3 ${compact ? "" : "lg:grid-cols-4"}`}>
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

/** Share of feedback per category: colored bars on tinted tracks, labelled so color never carries it alone. */
export function CategoryMix({ data }: { data: Overview }) {
  const totals = new Map<string, number>();
  for (const t of data.themes) totals.set(t.parent, (totals.get(t.parent) ?? 0) + t.mentions);
  const all = [...totals.values()].reduce((a, b) => a + b, 0);
  return (
    <Card className="h-full p-5">
      <div className="flex items-baseline justify-between">
        <h3 className="text-[15px] font-semibold tracking-tight">Feedback by category</h3>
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
