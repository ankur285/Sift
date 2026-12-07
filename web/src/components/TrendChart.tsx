import { Bar, BarChart, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { longDate, shortDate } from "../format";
import { textOn } from "../palette";

/**
 * Mentions over time: one series, so no legend; the panel title names it.
 * Hatched bars in the theme's category color, with the peak period filled solid and marked.
 */
export function TrendChart({ points, color }: { points: { date: string; count: number }[]; color: string }) {
  // The backend buckets by day for short ranges and by week for long ones.
  const weekly = points.length > 1 && Date.parse(points[1].date) - Date.parse(points[0].date) > 86_400_000;
  const peak = points.reduce((best, p, i) => (p.count > points[best].count ? i : best), 0);
  const patternId = `hatch-${color.slice(1)}`;

  return (
    <ResponsiveContainer width="100%" height={190}>
      <BarChart data={points} margin={{ top: 22, right: 4, bottom: 0, left: -26 }} barCategoryGap={2}>
        <defs>
          <pattern id={patternId} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="5" height="5" fill={color + "26"} />
            <line x1="0" y1="0" x2="0" y2="5" stroke={color + "80"} strokeWidth="1.5" />
          </pattern>
        </defs>
        <XAxis dataKey="date" tickFormatter={shortDate} tick={{ fontSize: 11, fill: "#666" }}
          axisLine={{ stroke: "#c2c2c2" }} tickLine={false} minTickGap={36} />
        <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#666" }} axisLine={false} tickLine={false} />
        {points.length > 0 && (
          <ReferenceLine y={points[peak].count} stroke={color} strokeDasharray="4 4"
            label={<PeakLabel text={`peak ${points[peak].count}`} color={color} />} />
        )}
        <Tooltip
          cursor={{ fill: "#00000008" }}
          labelFormatter={(d) => `${weekly ? "Week of " : ""}${longDate(String(d))}`}
          formatter={(v) => [v, "Mentions"]}
          contentStyle={{ borderRadius: 10, border: "1px solid #e4e4e2", fontSize: 12 }}
        />
        <Bar dataKey="count" radius={[4, 4, 0, 0]}>
          {points.map((_, i) => <Cell key={i} fill={i === peak ? color : `url(#${patternId})`} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/** Pill label sitting above the right end of the peak line, clear of the bars. Recharts passes the line's box. */
function PeakLabel({ text, color, viewBox }: {
  text: string; color: string; viewBox?: { x: number; y: number; width: number };
}) {
  if (!viewBox) return null;
  const width = text.length * 6.2 + 14;
  return (
    <g transform={`translate(${viewBox.x + viewBox.width - width}, ${viewBox.y - 21})`}>
      <rect width={width} height={18} rx={9} fill={color} />
      <text x={width / 2} y={12.5} textAnchor="middle" fontSize={10.5} fontWeight={600} fill={textOn(color)}>{text}</text>
    </g>
  );
}
