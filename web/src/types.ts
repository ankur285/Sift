// Shapes produced by sift/views.py (fixtures now, the API later).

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
  change_pct: number | null; // last 4 weeks vs the 4 before
}

export type SignalKind = "biggest" | "most_negative" | "rising" | "top_praise";

export interface Overview {
  kpis: Kpis;
  themes: ThemeRow[];
  signals: { kind: SignalKind; theme_id: number }[];
  categories: string[]; // volume order; fixes each category's color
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
}
