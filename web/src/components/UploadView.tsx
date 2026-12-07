import { useRef, useState } from "react";
import { Card, SectionTitle } from "./Layout";


/** Upload step: drop zone, format help, sample file and privacy note. Results reuse the Themes view. */
export function UploadView({ maxRows, uploadsLeftToday }: { maxRows: number; uploadsLeftToday: number }) {
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);

  return (
    <section className="mx-auto max-w-3xl">
      <SectionTitle title="Try Sift on your own feedback" icon="upload" color="#00b894"
        subtitle={`Upload a CSV and get ranked themes and cited answers in about a minute. One upload per visit, up to ${maxRows} rows.`} />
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
        <a href="/sample_feedback.csv" download className="text-sm text-accent hover:underline">No CSV handy? Download a sample</a>
        <button disabled={!file}
          className="rounded-lg bg-ink px-4 py-2 text-sm font-medium text-white enabled:hover:bg-ink/85 disabled:cursor-not-allowed disabled:opacity-40">
          Find themes
        </button>
      </div>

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
            Rows are sent to Anthropic's API for analysis and kept only for this visit, never saved on the server.
            Please don't upload real customer data or anything confidential.
          </p>
        </Card>
      </div>
      <p className="mt-4 text-center text-xs text-ink-3">
        {uploadsLeftToday} demo uploads left today
      </p>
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
