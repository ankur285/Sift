// Shapes served by the API (api/main.py), built in sift/views.py.

export type Sentiment = "negative" | "neutral" | "positive";
export type SentimentCounts = Record<Sentiment, number>;

export interface Kpis {
  reviews: number;
  units: number;
  themes: number;
  date_range: string;
  pct_negative: number;
}

export interface ThemeRow {
  id: number;
  name: string;
  parent: string;
  description: string;
  mentions: number;
  pct_negative: number;
  avg_rating: number | null;
  sentiment: SentimentCounts;
  change_pct: number | null; // last change_window_days vs the same span before
}

export type SignalKind = "biggest" | "most_negative" | "rising" | "top_praise";

export interface Overview {
  kpis: Kpis;
  themes: ThemeRow[];
  signals: { kind: SignalKind; theme_id: number }[];
  categories: string[]; // volume order; fixes each category's color
  change_window_days: number;
}

/** One example app on the picker. */
export interface AppCard {
  slug: string;
  name: string;
  category: string;
  kpis: Kpis;
  top_complaint: string | null;
}

export interface AppOverview extends Overview {
  slug: string;
  name: string;
  category: string;
}

export interface Quote {
  quote: string;
  date: string;
  rating: number | null;
  type: string;
  sentiment: Sentiment;
}

export interface ThemeDetail {
  id: number;
  name: string;
  parent: string;
  description: string;
  mentions: number;
  sentiment: SentimentCounts;
  trend: { date: string; count: number }[];
  quotes: Quote[];
}

export interface Citation {
  n: number;
  quote: string;
  date: string;
  rating: number | null;
  type: string;
}

export interface AskResult {
  question: string;
  answer: string;
  citations: Citation[];
  left: number | null; // questions left today; null = unlimited
}

export interface UploadResult {
  overview: Overview;
  themes: Record<string, ThemeDetail>;
}

export interface UploadJob {
  id: string;
  status: "running" | "done" | "error";
  step: string;
  fraction: number;
  error: string | null;
  result: UploadResult | null;
}
