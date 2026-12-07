import { useState } from "react";
import type { Overview, ThemeDetail, ThemeRow } from "../types";
import { fmt, longDate } from "../format";
import { Card, SectionTitle } from "./Layout";
import { SentimentBar } from "./SentimentBar";
import { TrendChart } from "./TrendChart";

/** Ranked theme list on the left, sticky detail panel for the selected theme on the right. */
export function ThemesView({ data, detail, subtitle }: {
  data: Overview;
  detail: (id: number) => ThemeDetail | undefined;
  subtitle: string;
}) {
  const [selected, setSelected] = useState(data.themes[0]?.id);
  const max = Math.max(...data.themes.map((t) => t.mentions));
  const current = selected === undefined ? undefined : detail(selected);

  return (
    <section>
      <SectionTitle title="Themes, ranked by volume" subtitle={subtitle} />
      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_420px]">
        <Card className="overflow-hidden">
          <div className="grid grid-cols-[minmax(0,1fr)_130px_150px] gap-4 border-b border-line px-4 py-2 text-xs font-medium uppercase tracking-wide text-ink-3">
            <span>Theme</span><span>Mentions</span><span>Sentiment · % neg</span>
          </div>
          <ul>
            {data.themes.map((t) => (
              <ThemeListRow key={t.id} theme={t} max={max} active={t.id === selected} onSelect={() => setSelected(t.id)} />
            ))}
          </ul>
        </Card>
        <div className="lg:sticky lg:top-20">{current && <ThemePanel theme={current} />}</div>
      </div>
    </section>
  );
}

function ThemeListRow({ theme, max, active, onSelect }: {
  theme: ThemeRow; max: number; active: boolean; onSelect: () => void;
}) {
  return (
    <li>
      <button onClick={onSelect}
        className={`grid w-full grid-cols-[minmax(0,1fr)_130px_150px] items-center gap-4 border-b border-line px-4 py-3 text-left transition-colors last:border-b-0 ${
          active ? "bg-plane shadow-[inset_3px_0_0_#191919]" : "hover:bg-plane"
        }`}>
        <span className="min-w-0">
          <span className="block truncate text-sm font-medium">{theme.name}</span>
          <span className="block truncate text-xs text-ink-3">{theme.parent}</span>
        </span>
        <span className="flex items-center gap-2">
          <span className="h-1.5 flex-1 rounded-full bg-line">
            <span className="block h-full rounded-full bg-volume" style={{ width: `${(100 * theme.mentions) / max}%` }} />
          </span>
          <span className="w-9 text-right text-xs tabular-nums text-ink-2">{fmt(theme.mentions)}</span>
        </span>
        <span className="flex items-center gap-2">
          <span className="flex-1"><SentimentBar counts={theme.sentiment} height="h-1.5" /></span>
          <span className="w-8 text-right text-xs tabular-nums text-ink-2" title="Share negative">{theme.pct_negative}%</span>
        </span>
      </button>
    </li>
  );
}

function ThemePanel({ theme }: { theme: ThemeDetail }) {
  return (
    <Card className="p-5">
      <div className="text-xs font-medium uppercase tracking-wide text-ink-3">{theme.parent}</div>
      <h3 className="mt-1 text-lg font-semibold leading-snug tracking-tight">{theme.name}</h3>
      <p className="mt-1 text-sm text-ink-2">{theme.description}</p>

      <div className="mt-5 text-sm font-medium">Sentiment <span className="font-normal text-ink-3">· {fmt(theme.mentions)} mentions</span></div>
      <div className="mt-2"><SentimentBar counts={theme.sentiment} legend height="h-2.5" /></div>

      <div className="mt-5 text-sm font-medium">Mentions over time</div>
      <div className="mt-1"><TrendChart points={theme.trend} /></div>

      <div className="mt-4 text-sm font-medium">What customers said</div>
      <ul className="mt-2 max-h-80 space-y-2 overflow-y-auto pr-1">
        {theme.quotes.map((q, i) => (
          <li key={i} className="rounded-lg bg-plane px-3 py-2">
            <p className="text-sm leading-relaxed">“{q.quote}”</p>
            <p className="mt-1 text-xs text-ink-3">
              {longDate(q.date)} · {q.rating === null ? "no rating" : "★".repeat(Math.round(q.rating))} · {q.type}
            </p>
          </li>
        ))}
      </ul>
    </Card>
  );
}
