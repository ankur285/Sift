import { useEffect, useState, type ReactNode } from "react";
import { IconBadge } from "./Icon";

const SECTIONS = [
  { id: "examples", label: "Examples" },
  { id: "ask", label: "Ask" },
  { id: "upload", label: "Try your data" },
];

/** Highlights the section nearest the top of the screen. */
function useActiveSection(): string | null {
  const [active, setActive] = useState<string | null>(null);
  useEffect(() => {
    const onScroll = () => {
      let current: string | null = null;
      for (const { id } of SECTIONS) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top < window.innerHeight * 0.35) current = id;
      }
      setActive(current);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  return active;
}

export function Nav() {
  const view = useActiveSection();
  return (
    <header className="sticky top-0 z-20 bg-shell/85 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-6">
        <a href="#" className="flex items-center gap-2 text-[17px] font-semibold tracking-tight">
          <Logo /> Sift
        </a>
        {/* Black pill nav with a white active tab */}
        <nav className="flex gap-1 rounded-full bg-ink p-1 text-sm">
          {SECTIONS.map((t) => (
            <a key={t.id} href={`#${t.id}`}
              className={`rounded-full px-4 py-1.5 transition-colors ${
                view === t.id ? "bg-white font-medium text-ink" : "text-white/75 hover:text-white"
              }`}>
              {t.label}
            </a>
          ))}
        </nav>
        <a href="https://github.com/ankur285/Sift" target="_blank" rel="noreferrer"
          className="ml-auto rounded-full bg-white px-4 py-1.5 text-sm text-ink-2 shadow-sm hover:text-ink">
          GitHub ↗
        </a>
      </div>
    </header>
  );
}

function Logo() {
  // Three bars narrowing: many reviews in, a few themes out.
  return (
    <svg width="22" height="22" viewBox="0 0 20 20" aria-hidden>
      <rect x="2" y="3" width="16" height="3" rx="1.5" fill="#f47230" />
      <rect x="5" y="8.5" width="10" height="3" rx="1.5" fill="#00b894" />
      <rect x="8" y="14" width="4" height="3" rx="1.5" fill="#191919" />
    </svg>
  );
}

/** White card. */
export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl bg-white ${className}`}>{children}</div>;
}

/** Light-grey panel that groups white cards under a title. */
export function Panel({ title, subtitle, action, children, className = "" }: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`rounded-3xl bg-panel p-4 sm:p-5 ${className}`}>
      <div className="mb-3 flex items-end justify-between gap-4 px-1">
        <div>
          <h2 className="text-[15px] font-semibold tracking-tight">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs text-ink-2">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function SectionTitle({ title, subtitle, icon, color = "#1f6fd1" }: {
  title: string; subtitle?: string; icon?: string; color?: string;
}) {
  return (
    <div className="mb-4 flex items-start gap-3">
      {icon && <IconBadge name={icon} color={color} size={40} />}
      <div>
        <h2 className="text-xl font-semibold tracking-tight">{title}</h2>
        {subtitle && <p className="mt-0.5 text-sm text-ink-2">{subtitle}</p>}
      </div>
    </div>
  );
}
