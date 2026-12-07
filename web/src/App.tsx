import { useEffect, useState } from "react";
import { askExample, overview, themeDetail } from "./data";
import { AskView } from "./components/AskView";
import { Hero, KpiRow } from "./components/Hero";
import { Nav, type View } from "./components/Layout";
import { Signals } from "./components/Signals";
import { ThemesView } from "./components/ThemesView";
import { UploadView } from "./components/UploadView";

const VIEWS: View[] = ["themes", "ask", "upload"];

function viewFromHash(): View {
  const v = window.location.hash.slice(1) as View;
  return VIEWS.includes(v) ? v : "themes";
}

export default function App() {
  const [view, setView] = useState<View>(viewFromHash);
  const [selected, setSelected] = useState<number | undefined>(overview.themes[0]?.id);

  useEffect(() => {
    const onHash = () => {
      if (window.location.hash === "#themes-list") {
        setView("themes");
        return; // in-page anchor: let the browser scroll to it
      }
      setView(viewFromHash());
      window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const openTheme = (id: number) => {
    setSelected(id);
    document.getElementById("themes-list")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <>
      <Nav view={view} />
      <main className="mx-auto max-w-6xl px-6 pb-20">
        {view === "themes" && (
          <>
            <Hero data={overview} />
            <KpiRow kpis={overview.kpis} categories={overview.categories.length} />
            <div className="mt-4"><Signals data={overview} onOpen={openTheme} /></div>
            <div id="themes-list" className="mt-4 scroll-mt-20">
              <ThemesView data={overview} detail={themeDetail} selected={selected} onSelect={setSelected}
                subtitle="CRED Google Play reviews. Click a theme to see its trend and quotes." />
            </div>
          </>
        )}
        {view === "ask" && <div className="pt-10"><AskView result={askExample} questionsLeft={4} limit={5} /></div>}
        {view === "upload" && <div className="pt-10"><UploadView maxRows={200} uploadsLeftToday={10} /></div>}
      </main>
      <footer className="py-8 text-center text-xs text-ink-3">
        Sift · a portfolio project · public CRED reviews from Google Play · built with Claude
      </footer>
    </>
  );
}
