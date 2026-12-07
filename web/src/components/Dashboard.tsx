import { useState } from "react";
import { dataUrl, useApi } from "../api";
import type { AppOverview, Overview, ThemeDetail, UploadResult } from "../types";
import { CategoryMix, KpiRow } from "./Hero";
import { Signals } from "./Signals";
import { ThemesView } from "./ThemesView";

/** KPIs, category mix, signals and the theme list for one dataset. */
function Dashboard({ data, detail, detailError, selected, onSelect, subtitle, anchorId }: {
  data: Overview;
  detail: ThemeDetail | undefined;
  detailError?: string | null;
  selected: number | undefined;
  onSelect: (id: number) => void;
  subtitle: string;
  anchorId: string; // where "View theme" scrolls to
}) {
  const openTheme = (id: number) => {
    onSelect(id);
    document.getElementById(anchorId)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  return (
    <div className="grid gap-4">
      <div className="grid gap-3 lg:grid-cols-[minmax(0,1fr)_360px]">
        <KpiRow kpis={data.kpis} categories={data.categories.length} compact />
        <CategoryMix data={data} />
      </div>
      {data.signals.length > 0 && <Signals data={data} onOpen={openTheme} />}
      <div id={anchorId} className="scroll-mt-20">
        <ThemesView data={data} detail={detail} detailError={detailError} selected={selected} onSelect={onSelect}
          subtitle={subtitle} />
      </div>
    </div>
  );
}

/** An example app's dashboard: overview and theme details come from the API. */
export function ExampleDashboard({ slug }: { slug: string }) {
  const { data, error } = useApi<AppOverview>(dataUrl(`${slug}/overview.json`));
  // Selection is remembered per app; until the visitor picks one, show the top theme.
  const [picked, setPicked] = useState<Record<string, number>>({});
  const selected = picked[slug] ?? (data?.slug === slug ? data.themes[0]?.id : undefined);
  const theme = useApi<ThemeDetail>(selected === undefined ? null : dataUrl(`${slug}/themes/${selected}.json`));

  if (error) return <Notice text={error} />;
  if (!data || data.slug !== slug) return <Notice text="Loading…" />;
  return (
    <Dashboard data={data} detail={theme.data} detailError={theme.error} selected={selected}
      onSelect={(id) => setPicked((p) => ({ ...p, [slug]: id }))}
      subtitle={`${data.name} Google Play reviews. Click a theme to see its trend and quotes.`}
      anchorId="example-themes" />
  );
}

/** Results of a visitor's upload: everything arrived in one payload. */
export function UploadDashboard({ result }: { result: UploadResult }) {
  const [selected, setSelected] = useState<number | undefined>(result.overview.themes[0]?.id);
  return (
    <Dashboard data={result.overview} detail={selected === undefined ? undefined : result.themes[String(selected)]}
      selected={selected} onSelect={setSelected} anchorId="upload-themes"
      subtitle="Your feedback. Click a theme to see its trend and quotes." />
  );
}

export function Notice({ text }: { text: string }) {
  return <div className="rounded-2xl bg-white p-6 text-center text-sm text-ink-2">{text}</div>;
}
