import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { longDate, shortDate } from "../format";

/** Mentions over time: one series, so no legend; the panel title names it. */
export function TrendChart({ points }: { points: { date: string; count: number }[] }) {
  // The backend buckets by day for short ranges and by week for long ones.
  const weekly = points.length > 1 && Date.parse(points[1].date) - Date.parse(points[0].date) > 86_400_000;
  return (
    <ResponsiveContainer width="100%" height={180}>
      <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: -24 }}>
        <CartesianGrid vertical={false} stroke="#e7e7e7" />
        <XAxis dataKey="date" tickFormatter={shortDate} tick={{ fontSize: 11, fill: "#666" }}
          axisLine={{ stroke: "#c2c2c2" }} tickLine={false} minTickGap={40} />
        <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#666" }} axisLine={false} tickLine={false} />
        <Tooltip
          cursor={{ stroke: "#c2c2c2", strokeWidth: 1 }}
          labelFormatter={(d) => `${weekly ? "Week of " : ""}${longDate(String(d))}`}
          formatter={(v) => [v, "Mentions"]}
          contentStyle={{ borderRadius: 8, border: "1px solid #e7e7e7", fontSize: 12 }}
        />
        <Line type="monotone" dataKey="count" stroke="#3a3a3a" strokeWidth={2} dot={false}
          activeDot={{ r: 4, stroke: "#fff", strokeWidth: 2 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}
