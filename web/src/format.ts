export const fmt = (n: number) => n.toLocaleString("en-US");

export const pct = (part: number, total: number) => (total ? Math.round((100 * part) / total) : 0);

export function shortDate(iso: string): string {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short" });
}

export function longDate(iso: string): string {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}
