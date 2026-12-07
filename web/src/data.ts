// Design phase: data comes from fixtures exported by scripts/export_fixtures.py.
// The API step swaps these for fetch() calls with the same shapes.
import askJson from "./fixtures/ask_example.json";
import overviewJson from "./fixtures/overview.json";
import themesJson from "./fixtures/themes.json";
import type { AskResult, Overview, ThemeDetail } from "./types";

export const overview = overviewJson as Overview;
export const askExample = askJson as AskResult;
const details = themesJson as unknown as Record<string, ThemeDetail>;

export function themeDetail(id: number): ThemeDetail | undefined {
  return details[String(id)];
}
