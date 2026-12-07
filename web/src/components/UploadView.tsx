import { useEffect, useRef, useState } from "react";
import { api, apiUrl, assetUrl } from "../api";
import type { UploadJob, UploadResult } from "../types";
import { UploadDashboard } from "./Dashboard";
import { Card, SectionTitle } from "./Layout";

const POLL_MS = 1500;

type Phase =
  | { kind: "idle" }
  | { kind: "running"; step: string; fraction: number; notes: string[] }
  | { kind: "done"; result: UploadResult; notes: string[] }
  | { kind: "error"; message: string };

/** Upload a CSV, watch the pipeline's progress, then explore the results in the same dashboard as the examples. */
export function UploadView() {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [phase, setPhase] = useState<Phase>({ kind: "idle" });
  const [limit, setLimit] = useState<{ left: number | null; max_rows: number } | null>(null);
  const maxRows = limit?.max_rows ?? 200;

  useEffect(() => {
    api<{ left: number | null; max_rows: number }>(apiUrl("/api/upload/limit")).then(setLimit, () => setLimit(null));
  }, []);

  const start = async () => {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setPhase({ kind: "running", step: "Checking your file", fraction: 0, notes: [] });
    try {
      const job = await api<{ id: string; notes: string[] }>(apiUrl("/api/upload"), { method: "POST", body: form });
      setLimit((l) => (l && l.left !== null ? { ...l, left: Math.max(0, l.left - 1) } : l));
      await poll(job.id, job.notes);
    } catch (e) {
      setPhase({ kind: "error", message: (e as Error).message });
    }
  };

  const poll = async (id: string, notes: string[]) => {
    for (;;) {
      const job = await api<UploadJob>(apiUrl(`/api/upload/${id}`));
      if (job.status === "done" && job.result) return setPhase({ kind: "done", result: job.result, notes });
      if (job.status === "error") return setPhase({ kind: "error", message: job.error ?? "The upload failed." });
      setPhase({ kind: "running", step: job.step, fraction: job.fraction, notes });
      await new Promise((r) => setTimeout(r, POLL_MS));
    }
  };

  if (phase.kind === "done") {
    return (
      <section>
        <SectionTitle title="Your feedback, sifted" icon="upload" color="#00b894"
          subtitle={`${file?.name ?? "Your file"} · results are kept only in this browser tab.`} />
        {phase.notes.map((n) => <p key={n} className="mb-2 text-xs text-ink-3">{n}</p>)}
        <UploadDashboard result={phase.result} />
      </section>
    );
  }
  const used = limit?.left === 0;
  const running = phase.kind === "running";

  return (
    <section className="mx-auto max-w-3xl">
      <SectionTitle title="Try Sift on your own feedback" icon="upload" color="#00b894"
        subtitle={`Upload a CSV and get ranked themes in about a minute. One upload per visitor per day, up to ${maxRows} rows.`} />
      <Card className="p-2">
        <button type="button" onClick={() => input.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); setFile(e.dataTransfer.files[0] ?? null); }}
          className={`flex w-full flex-col items-center rounded-lg border-2 border-dashed px-6 py-12 text-center transition-colors ${
            dragging ? "border-accent bg-accent/5" : "border-line hover:border-axis"
          }`}>
          <UploadIcon />
          {file ? (
            <span className="mt-3 text-sm font-medium">{file.name} <span className="font-normal text-ink-3">· {(file.size / 1024).toFixed(1)} KB</span></span>
          ) : (
            <>
              <span className="mt-3 text-sm font-medium">Drop a CSV here, or click to choose a file</span>
              <span className="mt-1 text-xs text-ink-3">CSV up to 2 MB</span>
            </>
          )}
        </button>
        <input ref={input} type="file" accept=".csv,text/csv" className="hidden"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </Card>

      <div className="mt-3 flex items-center justify-between gap-4">
        <a href={assetUrl("sample_feedback.csv")} download className="text-sm text-accent hover:underline">No CSV handy? Download a sample</a>
        <button disabled={!file || running || used} onClick={start}
          className="rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white enabled:hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-40">
          {running ? "Working…" : "Find themes"}
        </button>
      </div>

      {running && (
        <Card className="mt-4 p-4">
          <div className="flex justify-between text-sm">
            <span>{phase.step}…</span>
            <span className="tabular-nums text-ink-3">{Math.round(phase.fraction * 100)}%</span>
          </div>
          <div className="mt-2 h-2 rounded-full bg-[#00b894]/15">
            <div className="h-full rounded-full bg-[#00b894] transition-all" style={{ width: `${Math.max(3, phase.fraction * 100)}%` }} />
          </div>
          <p className="mt-2 text-xs text-ink-3">This takes 1–2 minutes. Keep this tab open.</p>
        </Card>
      )}
      {phase.kind === "error" && <Card className="mt-4 p-4 text-sm text-neg">{phase.message}</Card>}
      {used && !running && (
        <Card className="mt-4 p-4 text-sm text-ink-2">You've used today's upload. Thanks for trying Sift! Come back tomorrow for another.</Card>
      )}

      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        <Card className="p-4">
          <div className="text-sm font-semibold">Format</div>
          <ul className="mt-2 space-y-1 text-sm text-ink-2">
            <li><code className="rounded bg-plane px-1 text-ink">text</code> one piece of feedback per row (required)</li>
            <li><code className="rounded bg-plane px-1 text-ink">date</code> and <code className="rounded bg-plane px-1 text-ink">rating</code> (1–5) are optional</li>
            <li>The first {maxRows} usable rows are analysed</li>
          </ul>
        </Card>
        <Card className="p-4">
          <div className="text-sm font-semibold">Your data</div>
          <p className="mt-2 text-sm text-ink-2">
            Rows are sent to Anthropic's API for analysis. Results stay in server memory briefly and are never written to disk.
            Please don't upload real customer data or anything confidential.
          </p>
        </Card>
      </div>
    </section>
  );
}

function UploadIcon() {
  return (
    <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#8a8a8a" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M12 16V4M7 9l5-5 5 5" />
      <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
    </svg>
  );
}
