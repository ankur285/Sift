import { useEffect, useState } from "react";
import { askExample, overview, themeDetail } from "./data";
import { AskView } from "./components/AskView";
import { Hero, KpiRow } from "./components/Hero";
import { Nav, type View } from "./components/Layout";
import { ThemesView } from "./components/ThemesView";
import { UploadView } from "./components/UploadView";

const VIEWS: View[] = ["themes", "ask", "upload"];

function viewFromHash(): View {
  const v = window.location.hash.slice(1) as View;
  return VIEWS.includes(v) ? v : "themes";
}

export default function App() {
  const [view, setView] = useState<View>(viewFromHash);
  useEffect(() => {
    const onHash = () => { setView(viewFromHash()); window.scrollTo({ top: 0 }); };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  return (
    <>
      <Nav view={view} />
      <main className="mx-auto max-w-6xl px-6 pb-20">
        {view === "themes" && (
          <>
            <Hero kpis={overview.kpis} />
            <KpiRow kpis={overview.kpis} />
            <div className="mt-10">
              <ThemesView data={overview} detail={themeDetail}
                subtitle={`CRED Google Play reviews, ${overview.kpis.date_range}. Click a theme to see its trend and quotes.`} />
            </div>
          </>
        )}
        {view === "ask" && <div className="pt-12"><AskView result={askExample} questionsLeft={4} limit={5} /></div>}
        {view === "upload" && <div className="pt-12"><UploadView maxRows={200} uploadsLeftToday={10} /></div>}
      </main>
      <footer className="border-t border-line py-6 text-center text-xs text-ink-3">
        Sift · a portfolio project · public CRED reviews from Google Play · built with Claude
      </footer>
    </>
  );
}
