import type { Overview, SignalKind, ThemeRow } from "../types";
import { fmt } from "../format";
import { Card, Panel } from "./Layout";
import { IconBadge } from "./Icon";

// Signal colors reuse the sentiment meaning where it applies: red = negative, blue = positive.
const STYLE: Record<SignalKind, { label: string; icon: string; color: string; chip: string }> = {
  biggest: { label: "Biggest complaint", icon: "alert", color: "#ec4647", chip: "Top issue" },
  most_negative: { label: "Most negative", icon: "frown", color: "#191919", chip: "Critical" },
  rising: { label: "Rising complaint", icon: "trend", color: "#e8793f", chip: "Watch" }, // status "serious" family
  top_praise: { label: "Top praise", icon: "heart", color: "#257de0", chip: "Strength" },
};

const windowLabel = (days: number) => (days === 28 ? "4 weeks" : days === 1 ? "day" : `${days} days`);

function headline(kind: SignalKind, t: ThemeRow, windowDays: number): string {
  switch (kind) {
    case "biggest": return `${fmt(t.mentions)} mentions, ${t.pct_negative}% negative`;
    case "most_negative": return `${t.pct_negative}% negative across ${fmt(t.mentions)} mentions`;
    case "rising": return `Up ${t.change_pct}% in the last ${windowLabel(windowDays)}`;
    case "top_praise": return `${Math.round((100 * t.sentiment.positive) / t.mentions)}% positive, ${fmt(t.mentions)} mentions`;
  }
}

/** Headline cards picked in sift/views.py:signals. Clicking one opens that theme below. */
export function Signals({ data, onOpen }: { data: Overview; onOpen: (id: number) => void }) {
  const byId = new Map(data.themes.map((t) => [t.id, t]));
  return (
    <Panel title="Signals" subtitle="What a product team should look at first">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {data.signals.map(({ kind, theme_id }) => {
          const theme = byId.get(theme_id);
          if (!theme) return null;
          const s = STYLE[kind];
          return (
            <Card key={kind} className="flex flex-col p-4">
              <div className="flex items-center gap-2">
                <IconBadge name={s.icon} color={s.color} size={30} />
                <span className="text-sm font-medium">{s.label}</span>
              </div>
              <h3 className="mt-3 text-[15px] font-semibold leading-snug">{theme.name}</h3>
              <p className="mt-1 flex-1 text-xs text-ink-2">{headline(kind, theme, data.change_window_days)}</p>
              <div className="mt-4 flex items-center justify-between">
                <button onClick={() => onOpen(theme_id)} className="text-xs font-medium hover:underline" style={{ color: s.color }}>
                  View theme →
                </button>
                <span className="rounded-md px-2 py-0.5 text-[11px] font-medium text-white" style={{ background: s.color }}>
                  {s.chip}
                </span>
              </div>
            </Card>
          );
        })}
      </div>
    </Panel>
  );
}
