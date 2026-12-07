import { Fragment, useEffect, useState } from "react";
import { api, apiUrl, postJson } from "../api";
import type { AppCard, AskResult, Citation } from "../types";
import { parseAnswer } from "../answer";
import { longDate } from "../format";
import { Card, SectionTitle } from "./Layout";

// Starter questions by app category; the visitor can ask anything.
const SUGGESTIONS: Record<string, string[]> = {
  fintech: [
    "What goes wrong with payments?",
    "Why are people unhappy with cashback or rewards?",
    "How do customers describe support?",
    "What do people like about the app?",
  ],
  food: [
    "What goes wrong with deliveries?",
    "How do people feel about fees and prices?",
    "How are refunds handled?",
    "What do people like about the app?",
  ],
};

/** Cited Q&A over the selected example app. Citation markers like [3] become buttons that highlight the source. */
export function AskView({ apps, slug, onSelect }: {
  apps: AppCard[];
  slug: string;
  onSelect: (slug: string) => void;
}) {
  const app = apps.find((a) => a.slug === slug);
  const suggestions = SUGGESTIONS[app?.category.startsWith("Food") ? "food" : "fintech"];
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<AskResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [left, setLeft] = useState<{ left: number | null; limit: number } | null>(null);
  const [focused, setFocused] = useState<number | null>(null);

  useEffect(() => {
    api<{ left: number | null; limit: number }>(apiUrl("/api/ask/limit")).then(setLeft, () => setLeft(null));
  }, []);
  // A new app means a new conversation.
  useEffect(() => {
    setResult(null);
    setError(null);
  }, [slug]);

  const ask = async (q: string) => {
    if (q.trim().length < 3 || busy) return;
    setQuestion(q);
    setBusy(true);
    setError(null);
    try {
      const r = await postJson<AskResult>(apiUrl(`/api/apps/${slug}/ask`), { question: q.trim() });
      setResult(r);
      setFocused(null);
      setLeft((l) => (l ? { ...l, left: r.left } : l));
    } catch (e) {
      setError((e as Error).message);
      if ((e as { status?: number }).status === 429) setLeft((l) => (l ? { ...l, left: 0 } : l));
    } finally {
      setBusy(false);
    }
  };
  const cite = (n: number) => {
    setFocused(n);
    document.getElementById(`source-${n}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  };
  const outOfQuestions = left?.left === 0;

  return (
    <section className="mx-auto max-w-3xl">
      <SectionTitle title={`Ask ${app?.name ?? "the"} reviews`} icon="chat" color="#1f6fd1"
        subtitle="Answers come only from customer reviews, with numbered citations. No citation, no answer." />
      <div className="mb-3 flex flex-wrap gap-1.5">
        {apps.map((a) => (
          <button key={a.slug} onClick={() => onSelect(a.slug)}
            className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${
              a.slug === slug ? "bg-ink text-white" : "bg-white text-ink-2 shadow-sm hover:text-ink"
            }`}>
            {a.name}
          </button>
        ))}
      </div>
      <Card className="p-2">
        <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(question); }}>
          <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={300} disabled={outOfQuestions}
            placeholder={`Ask anything about what ${app?.name ?? ""} customers say…`}
            className="min-w-0 flex-1 rounded-lg px-3 py-2 text-sm outline-none placeholder:text-ink-3" />
          <button disabled={busy || outOfQuestions || question.trim().length < 3}
            className="rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white enabled:hover:bg-ink/85 disabled:opacity-40">
            {busy ? "Thinking…" : "Ask"}
          </button>
        </form>
      </Card>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {suggestions.map((s) => (
          <button key={s} onClick={() => ask(s)} disabled={busy || outOfQuestions}
            className="rounded-full bg-white px-3 py-1.5 text-xs text-ink-2 shadow-sm enabled:hover:text-ink enabled:hover:shadow disabled:opacity-50">
            {s}
          </button>
        ))}
        {left && left.left !== null && (
          <span className="ml-auto text-xs text-ink-3">{left.left} of {left.limit} questions left today</span>
        )}
      </div>

      {busy && <Card className="mt-6 p-5 text-sm text-ink-2">Searching {app?.name} reviews and writing a cited answer… This takes 10–20 seconds, or up to a minute more if the server was asleep.</Card>}
      {error && !busy && <Card className="mt-6 p-5 text-sm text-neg">{error}</Card>}
      {result && !busy && (
        <div className="mt-6 grid gap-4">
          <Card className="p-5">
            <div className="flex items-center justify-between"><span className="text-xs font-medium uppercase tracking-wide text-ink-3">Answer</span><span className="rounded-full bg-[#00b894]/15 px-2 py-0.5 text-[11px] font-medium text-[#00785f]">Every claim cited</span></div>
            <div className="mt-2 space-y-3 text-[15px] leading-relaxed">
              <AnswerBody text={result.answer} onCite={cite} focused={focused} />
            </div>
          </Card>
          {result.citations.length > 0 && (
            <Card className="p-5">
              <div className="text-xs font-medium uppercase tracking-wide text-ink-3">
                Sources · {result.citations.length} reviews
              </div>
              <ol className="mt-3 grid gap-2 sm:grid-cols-2">
                {result.citations.map((c) => <SourceCard key={c.n} c={c} active={focused === c.n} />)}
              </ol>
            </Card>
          )}
        </div>
      )}
    </section>
  );
}

type CiteProps = { onCite: (n: number) => void; focused: number | null };

/** Renders the answer's paragraphs and bullet lists, with citation chips and **bold** inline. */
function AnswerBody({ text, ...cite }: { text: string } & CiteProps) {
  return (
    <>
      {parseAnswer(text).map((b, i) =>
        b.kind === "ul" ? (
          <ul key={i} className="list-disc space-y-1.5 pl-5">
            {b.lines.map((l, j) => <li key={j}><CitedText text={l} {...cite} /></li>)}
          </ul>
        ) : (
          <p key={i}><CitedText text={b.lines.join(" ")} {...cite} /></p>
        ),
      )}
    </>
  );
}

function CitedText({ text, onCite, focused }: { text: string } & CiteProps) {
  const parts = text.split(/(\[\d+\]|\*\*[^*]+\*\*)/);
  return (
    <>
      {parts.map((part, i) => {
        if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
          return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
        }
        const m = part.match(/^\[(\d+)\]$/);
        if (!m) return <Fragment key={i}>{part}</Fragment>;
        const n = Number(m[1]);
        return (
          <button key={i} onClick={() => onCite(n)}
            className={`mx-[1px] inline-flex h-[18px] min-w-[18px] items-center justify-center rounded px-1 align-[2px] text-[11px] font-semibold tabular-nums transition-colors ${
              focused === n ? "bg-accent text-white" : "bg-accent/10 text-accent hover:bg-accent/20"
            }`}>
            {n}
          </button>
        );
      })}
    </>
  );
}

function SourceCard({ c, active }: { c: Citation; active: boolean }) {
  return (
    <li id={`source-${c.n}`} className={`rounded-lg border px-3 py-2 transition-colors ${active ? "border-accent bg-accent/5" : "border-transparent bg-plane"}`}>
      <div className="flex gap-2">
        <span className="mt-0.5 text-[11px] font-semibold tabular-nums text-accent">{c.n}</span>
        <div>
          <p className="text-sm leading-relaxed">“{c.quote}”</p>
          <p className="mt-1 text-xs text-ink-3">
            {longDate(c.date)} · {c.rating === null ? "no rating" : "★".repeat(Math.round(c.rating))}
          </p>
        </div>
      </div>
    </li>
  );
}
