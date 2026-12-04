import { useCallback, useEffect, useRef, useState } from "react";
import { useLiveState, useSettings } from "./api";
import { CareerProvider, useCareerCtx } from "./career";
import { FlightEmulator } from "./components/FlightEmulator";
import { ResultDialog } from "./components/ResultDialog";
import { Backdrop, Hints, Nav, TABS, TopBar, type TabId } from "./components/Shell";
import { SettingsContext, ToastContext } from "./format";
import { Fleet } from "./screens/Fleet";
import { Hangar } from "./screens/Hangar";
import { Home } from "./screens/Home";
import { Jobs } from "./screens/Jobs";
import { Pilot } from "./screens/Pilot";
import { Settings } from "./screens/Settings";
import { Shop } from "./screens/Shop";
import { Today } from "./screens/Today";

const tabFromHash = (): TabId => {
  const h = location.hash.replace("#", "");
  return (TABS.find((t) => t.id === h)?.id ?? "home") as TabId;
};

export function App() {
  const { live } = useLiveState();
  const { settings, save } = useSettings();
  const [tab, setTab] = useState<TabId>(tabFromHash);
  const [emulatorOpen, setEmulatorOpen] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    window.clearTimeout(toastTimer.current);
    toastTimer.current = window.setTimeout(() => setToast(null), 2600);
  }, []);

  useEffect(() => {
    const onHash = () => setTab(tabFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // Keyboard: 1–8 switch tabs, E toggles the flight emulator, Esc closes it.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (el.closest("input, textarea, select, [contenteditable]") || e.ctrlKey || e.metaKey || e.altKey) return;
      const n = Number(e.key);
      if (n >= 1 && n <= TABS.length) {
        location.hash = TABS[n - 1].id;
      } else if (e.key.toLowerCase() === "e") {
        setEmulatorOpen((o) => !o);
      } else if (e.key === "Escape") {
        setEmulatorOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const enableFake = () => void save({ fake_sim: true });

  return (
    <SettingsContext.Provider value={{ settings, save }}>
      <ToastContext.Provider value={showToast}>
        <CareerProvider live={live}>
        <div className="app">
          {tab === "home" && <Backdrop />}
          <TopBar live={live} onBadge={() => setEmulatorOpen((o) => !o)} />
          <Nav tab={tab} />
          <main className="screen">
            {tab === "home" && <Home live={live} />}
            {tab === "jobs" && <Jobs live={live} />}
            {tab === "today" && <Today />}
            {tab === "fleet" && <Fleet live={live} />}
            {tab === "hangar" && <Hangar />}
            {tab === "shop" && <Shop />}
            {tab === "pilot" && <Pilot />}
            {tab === "settings" && <Settings live={live} onOpenEmulator={() => setEmulatorOpen(true)} />}
          </main>
          <Hints emulatorOpen={emulatorOpen} />
          {emulatorOpen && <FlightEmulator live={live} onClose={() => setEmulatorOpen(false)} onEnableFake={enableFake} />}
          <JobResultPopup />
          {toast && (
            <div className="toast" role="status">
              <span className="dot warn" aria-hidden="true" />
              {toast}
            </div>
          )}
        </div>
        </CareerProvider>
      </ToastContext.Provider>
    </SettingsContext.Provider>
  );
}

function JobResultPopup() {
  const { career } = useCareerCtx();
  return career?.last_result ? <ResultDialog result={career.last_result} /> : null;
}
