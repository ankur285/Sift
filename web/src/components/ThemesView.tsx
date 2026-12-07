import type { Overview, ThemeDetail, ThemeRow } from "../types";
import { fmt, longDate } from "../format";
import { categoryColor, tint } from "../palette";
import { Card, Panel } from "./Layout";
import { SentimentBar } from "./SentimentBar";
import { TrendChart } from "./TrendChart";

/** Ranked theme list on the left, sticky detail panel for the selected theme on the right. */
export function ThemesView({ data, detail, detailError, subtitle, selected, onSelect }: {
  data: Overview;
  detail: ThemeDetail | undefined; // the selected theme's detail, once loaded
  detailError?: string | null;
  subtitle: string;
  selected: number | undefined;
  onSelect: (id: number) => void;
}) {
  const max = Math.max(...data.themes.map((t) => t.mentions));
  const current = detail && detail.id === selected ? detail : undefined;
  const colorOf = (parent: string) => categoryColor(data.categories, parent);

  return (
    <Panel title="Themes, ranked by volume" subtitle={subtitle}>
      <div className="grid items-start gap-3 lg:grid-cols-[minmax(0,1fr)_420px]">
        <Card className="overflow-hidden">
          <div className="grid grid-cols-[minmax(0,1fr)_120px_130px] gap-4 border-b border-line px-4 py-2.5 text-[11px] font-medium uppercase tracking-wide text-ink-3">
            <span>Theme</span><span>Mentions</span><span>Sentiment · % neg</span>
          </div>
          <ul>
            {data.themes.map((t) => (
              <ThemeListRow key={t.id} theme={t} max={max} color={colorOf(t.parent)}
                active={t.id === selected} onSelect={() => onSelect(t.id)} />
            ))}
          </ul>
        </Card>
        <div className="lg:sticky lg:top-20">
          {current ? (
            <ThemePanel theme={current} color={colorOf(current.parent)} />
          ) : (
            <Card className="p-5 text-sm text-ink-3">{detailError ?? "Loading theme…"}</Card>
          )}
        </div>
      </div>
    </Panel>
  );
}

function ThemeListRow({ theme, max, color, active, onSelect }: {
  theme: ThemeRow; max: number; color: string; active: boolean; onSelect: () => void;
}) {
  return (
    <li>
      <button onClick={onSelect}
        className={`grid w-full grid-cols-[minmax(0,1fr)_120px_130px] items-center gap-4 border-b border-line px-4 py-3 text-left transition-colors last:border-b-0 ${
          active ? "bg-plane" : "hover:bg-plane/70"
        }`}
        style={active ? { boxShadow: `inset 3px 0 0 ${color}` } : undefined}>
        <span className="min-w-0">
          <span className="block truncate text-sm font-medium">{theme.name}</span>
          <span className="mt-0.5 flex items-center gap-1.5 truncate text-xs text-ink-3">
            <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: color }} />{theme.parent}
          </span>
        </span>
        <span className="flex items-center gap-2">
          <span className="h-2 flex-1 rounded-full" style={{ background: tint(color) }}>
            <span className="block h-full rounded-full" style={{ width: `${(100 * theme.mentions) / max}%`, background: color }} />
          </span>
          <span className="w-9 text-right text-xs font-medium tabular-nums">{fmt(theme.mentions)}</span>
        </span>
        <span className="flex items-center gap-2">
          <span className="flex-1"><SentimentBar counts={theme.sentiment} height="h-2" /></span>
          <span className="w-9 text-right text-xs tabular-nums text-ink-2" title="Share negative">{theme.pct_negative}%</span>
        </span>
      </button>
    </li>
  );
}

function ThemePanel({ theme, color }: { theme: ThemeDetail; color: string }) {
  return (
    <Card className="p-5">
      <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium"
        style={{ background: tint(color, 0.14), color: "#191919" }}>
        <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />{theme.parent}
      </span>
      <h3 className="mt-2 text-lg font-semibold leading-snug tracking-tight">{theme.name}</h3>
      <p className="mt-1 text-sm text-ink-2">{theme.description}</p>

      <div className="mt-5 flex items-baseline justify-between text-sm">
        <span className="font-medium">Sentiment</span><span className="text-xs text-ink-3">{fmt(theme.mentions)} mentions</span>
      </div>
      <div className="mt-2"><SentimentBar counts={theme.sentiment} legend height="h-2.5" /></div>

      <div className="mt-5 text-sm font-medium">Mentions over time</div>
      <div className="mt-1"><TrendChart points={theme.trend} color={color} /></div>

      <div className="mt-4 text-sm font-medium">What customers said</div>
      <ul className="mt-2 max-h-72 space-y-2 overflow-y-auto pr-1">
        {theme.quotes.map((q, i) => (
          <li key={i} className="rounded-xl bg-plane px-3 py-2">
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
