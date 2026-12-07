import { useEffect, useState } from "react";
import { apiUrl, dataUrl, useApi } from "./api";
import type { AppCard } from "./types";
import { AskView } from "./components/AskView";
import { ExampleDashboard, Notice } from "./components/Dashboard";
import { AppPicker, Hero } from "./components/Hero";
import { Nav, SectionTitle } from "./components/Layout";
import { UploadView } from "./components/UploadView";

/** One page: what Sift does, worked examples on real apps, Ask, then try it on your own data. */
export default function App() {
  const apps = useApi<AppCard[]>(dataUrl("apps.json"));
  // Wake the API now: on a free host it sleeps when idle, and takes about a minute to start.
  useEffect(() => {
    fetch(apiUrl("/api/health")).catch(() => {});
  }, []);
  const [picked, setPicked] = useState<string | undefined>();
  const slug = picked ?? apps.data?.[0]?.slug;

  return (
    <>
      <Nav />
      <main className="mx-auto max-w-6xl px-6 pb-20">
        <Hero />

        <section id="examples" className="scroll-mt-20 pt-6">
          <SectionTitle title="Examples: real Google Play reviews" icon="bars" color="#f47230"
            subtitle="Five Indian consumer apps, analysed end to end. Pick one to explore its themes." />
          {apps.error && <Notice text={apps.error} />}
          {apps.loading && <Notice text="Loading examples…" />}
          {apps.data && slug && (
            <>
              <AppPicker apps={apps.data} selected={slug} onSelect={setPicked} />
              <div className="mt-4"><ExampleDashboard slug={slug} /></div>
            </>
          )}
        </section>

        <section id="ask" className="scroll-mt-20 pt-16">
          {apps.data && slug && <AskView apps={apps.data} slug={slug} onSelect={setPicked} />}
        </section>

        <section id="upload" className="scroll-mt-20 pt-16">
          <UploadView />
        </section>
      </main>
      <footer className="py-8 text-center text-xs text-ink-3">
        Sift · a portfolio project · public Google Play reviews · built with Claude
      </footer>
    </>
  );
}
