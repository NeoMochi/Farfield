import type { LiveState } from "../api";
import { useCareerCtx } from "../career";
import { money, useAppSettings } from "../format";

export const TABS = [
  { id: "home", label: "Home" },
  { id: "jobs", label: "Jobs" },
  { id: "today", label: "Today" },
  { id: "fleet", label: "Fleet" },
  { id: "hangar", label: "Hangar" },
  { id: "shop", label: "Shop" },
  { id: "pilot", label: "Pilot" },
  { id: "settings", label: "Settings" },
] as const;

export type TabId = (typeof TABS)[number]["id"];

export function Backdrop() {
  return (
    <div className="backdrop" aria-hidden="true">
      <div className="line" style={{ left: 60, bottom: 0, width: 6, height: 300, opacity: 0.55, transform: "skewX(18deg)" }} />
      <div className="line" style={{ right: 60, bottom: 0, width: 6, height: 300, opacity: 0.55, transform: "skewX(-18deg)" }} />
      <div className="line" style={{ left: 120, right: 120, bottom: 210, height: 6, opacity: 0.45 }} />
      <div className="bay">BAY 1</div>
      <svg
        viewBox="0 0 400 140"
        style={{ position: "absolute", left: 160, bottom: 120, width: 400, height: 140, opacity: 0.5 }}
        fill="none"
        stroke="var(--bay-sketch)"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M20 20 H380" />
        <path d="M200 20 V34" />
        <path d="M150 40 C150 34 160 34 200 34 C250 34 268 46 270 74 C272 96 256 102 230 102 H170 C150 102 140 92 142 70 Z" />
        <path d="M270 62 H360 L372 48" />
        <path d="M150 112 H260 M170 102 V112 M240 102 V112" />
      </svg>
    </div>
  );
}

export function statusLook(live: LiveState): { tone: "good" | "warn" | "idle"; label: string } {
  switch (live.sim.status) {
    case "connected":
      return { tone: "good", label: "X-Plane connected" };
    case "fake":
      return { tone: "warn", label: "Fake sim" };
    case "waiting":
      return { tone: "idle", label: "X-Plane: no flight loaded" };
    default:
      return { tone: "idle", label: "Not connected" };
  }
}

export function TopBar({ live, onBadge }: { live: LiveState; onBadge: () => void }) {
  const { settings } = useAppSettings();
  const look = statusLook(live);
  const { company } = useCareerCtx();
  if (!company) return <header className="topbar" />;
  const hangar = company.hangar_size === 1 ? "Single-bay hangar" : `${company.hangar_size}-bay hangar`;
  return (
    <header className="topbar">
      <div className="stack g6">
        <div className="eyebrow">
          {hangar} · {company.base_name} ({company.base_icao}) · Reputation {company.reputation}
        </div>
        <div className="company">
          <h1>{company.name}</h1>
          <div className="pill num">{money(company.balance_gbp, settings.currency)}</div>
        </div>
      </div>
      <div className="topbar-right">
        <button
          type="button"
          className="badge"
          onClick={onBadge}
          title={`${live.sim.detail}\nClick to open the flight emulator.`}
          aria-label={`${look.label}. Open the flight emulator.`}
        >
          <span className={`dot ${look.tone === "idle" ? "" : look.tone} ${live.sim.status === "disconnected" ? "pulse" : ""}`} aria-hidden="true" />
          {look.label}
        </button>
      </div>
    </header>
  );
}

export function Nav({ tab }: { tab: TabId }) {
  return (
    <nav className="nav" aria-label="Main">
      {TABS.map((t) => (
        <a key={t.id} href={`#${t.id}`} className={t.id === tab ? "active" : ""} aria-current={t.id === tab ? "page" : undefined}>
          {t.label}
        </a>
      ))}
    </nav>
  );
}

export function Hints({ emulatorOpen }: { emulatorOpen: boolean }) {
  return (
    <div className="hints" aria-hidden="true">
      <span>
        <span className="kbd">1–8</span>Sections
      </span>
      <span>
        <span className="kbd">E</span>Flight emulator
      </span>
      {emulatorOpen && (
        <span>
          <span className="kbd">Esc</span>Close
        </span>
      )}
    </div>
  );
}
