import type { Sentiment, SentimentCounts } from "../types";
import { fmt, pct } from "../format";

const ORDER: Sentiment[] = ["negative", "neutral", "positive"];
const FILL: Record<Sentiment, string> = { negative: "bg-neg", neutral: "bg-neu", positive: "bg-pos" };
const LABEL: Record<Sentiment, string> = { negative: "Negative", neutral: "Neutral", positive: "Positive" };

/** Negative / neutral / positive split. Segments carry hover tooltips; `legend` adds visible labels. */
export function SentimentBar({ counts, legend = false, height = "h-2" }: {
  counts: SentimentCounts;
  legend?: boolean;
  height?: string;
}) {
  const total = ORDER.reduce((sum, s) => sum + counts[s], 0);
  return (
    <div>
      <div className={`flex w-full gap-[2px] ${height}`} role="img"
        aria-label={ORDER.map((s) => `${LABEL[s]} ${pct(counts[s], total)}%`).join(", ")}>
        {ORDER.filter((s) => counts[s] > 0).map((s) => (
          <div key={s} className={`group relative ${FILL[s]} rounded-[3px] first:rounded-l-full last:rounded-r-full`}
            style={{ width: `${(100 * counts[s]) / total}%`, minWidth: 4 }}>
            <span className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-2 hidden -translate-x-1/2 whitespace-nowrap rounded-md bg-ink px-2 py-1 text-xs text-white shadow group-hover:block">
              {LABEL[s]}: {fmt(counts[s])} ({pct(counts[s], total)}%)
            </span>
          </div>
        ))}
      </div>
      {legend && (
        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2">
          {ORDER.map((s) => (
            <span key={s} className="inline-flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${FILL[s]}`} />
              {LABEL[s]} <span className="font-medium text-ink">{pct(counts[s], total)}%</span>
              <span className="text-ink-3">({fmt(counts[s])})</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
