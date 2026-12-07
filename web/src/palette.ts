// Category colors: the validated categorical palette minus blue and red, which mean
// positive / negative sentiment here. This order passes the CVD check (see DECISIONS.md).
const CATEGORY_COLORS = ["#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"];
const OTHER = "#9a9a9a";

/** Color for a category, by its fixed position in the volume-ordered list. A 7th+ category is grey "other". */
export function categoryColor(categories: string[], parent: string): string {
  const i = categories.indexOf(parent);
  return i >= 0 && i < CATEGORY_COLORS.length ? CATEGORY_COLORS[i] : OTHER;
}

/** Same hue at low opacity, for bar tracks and soft backgrounds. */
export const tint = (hex: string, alpha = 0.16) =>
  hex + Math.round(alpha * 255).toString(16).padStart(2, "0");

/** Dark or white text, whichever reads better on `hex` (WCAG relative luminance). */
export function textOn(hex: string): string {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  const luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return luminance > 0.3 ? "#191919" : "#ffffff";
}
