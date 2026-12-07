import { Fragment, useState } from "react";
import type { AskResult, Citation } from "../types";
import { longDate } from "../format";
import { Card, SectionTitle } from "./Layout";

const SUGGESTIONS = [
  "Why are people unhappy with cashback?",
  "What goes wrong with bill payments?",
  "What do people like about the app?",
  "How do customers describe support?",
];

/** Chat-style Q&A. Citation markers like [3] become buttons that highlight the quoted source. */
export function AskView({ result, questionsLeft, limit }: {
  result: AskResult | null;
  questionsLeft: number;
  limit: number;
}) {
  const [question, setQuestion] = useState(result?.question ?? "");
  const [focused, setFocused] = useState<number | null>(null);
  const cite = (n: number) => {
    setFocused(n);
    document.getElementById(`source-${n}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  return (
    <section className="mx-auto max-w-3xl">
      <SectionTitle title="Ask the reviews" icon="chat" color="#1f6fd1"
        subtitle="Answers come only from customer reviews, with numbered citations. No citation, no answer." />
      <Card className="p-2">
        <form className="flex gap-2" onSubmit={(e) => e.preventDefault()}>
          <input value={question} onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask anything about what customers say…"
            className="min-w-0 flex-1 rounded-lg px-3 py-2 text-sm outline-none placeholder:text-ink-3" />
          <button className="rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white hover:bg-ink/85">Ask</button>
        </form>
      </Card>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        {SUGGESTIONS.map((s) => (
          <button key={s} onClick={() => setQuestion(s)}
            className="rounded-full bg-white px-3 py-1.5 text-xs text-ink-2 shadow-sm hover:text-ink hover:shadow">
            {s}
          </button>
        ))}
        <span className="ml-auto text-xs text-ink-3">{questionsLeft} of {limit} questions left</span>
      </div>

      {result && (
        <div className="mt-6 grid gap-4">
          <Card className="p-5">
            <div className="flex items-center justify-between"><span className="text-xs font-medium uppercase tracking-wide text-ink-3">Answer</span><span className="rounded-full bg-[#00b894]/15 px-2 py-0.5 text-[11px] font-medium text-[#00785f]">Every claim cited</span></div>
            <div className="mt-2 space-y-3 text-[15px] leading-relaxed">
              {result.answer.split(/\n\s*\n/).map((para, i) => (
                <p key={i}><CitedText text={para} onCite={cite} focused={focused} /></p>
              ))}
            </div>
          </Card>
          <Card className="p-5">
            <div className="text-xs font-medium uppercase tracking-wide text-ink-3">
              Sources · {result.citations.length} reviews
            </div>
            <ol className="mt-3 grid gap-2 sm:grid-cols-2">
              {result.citations.map((c) => <SourceCard key={c.n} c={c} active={focused === c.n} />)}
            </ol>
          </Card>
        </div>
      )}
    </section>
  );
}

function CitedText({ text, onCite, focused }: { text: string; onCite: (n: number) => void; focused: number | null }) {
  const parts = text.split(/(\[\d+\])/);
  return (
    <>
      {parts.map((part, i) => {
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
