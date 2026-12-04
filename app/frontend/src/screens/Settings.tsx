import { useEffect, useState } from "react";
import type { Currency, LiveState } from "../api";
import { statusLook } from "../components/Shell";
import { Seg, SettingRow } from "../components/ui";
import { useCareerCtx } from "../career";
import { useAppSettings } from "../format";

type Section = "connection" | "units" | "career";

export function Settings({ live, onOpenEmulator }: { live: LiveState; onOpenEmulator: () => void }) {
  const { settings, save } = useAppSettings();
  const [section, setSection] = useState<Section>("connection");
  const [host, setHost] = useState(settings.xplane_host);
  const [port, setPort] = useState(String(settings.xplane_port));
  const [saved, setSaved] = useState<string | null>(null);

  useEffect(() => {
    setHost(settings.xplane_host);
    setPort(String(settings.xplane_port));
  }, [settings.xplane_host, settings.xplane_port]);

  const portNum = Number(port);
  const portOk = Number.isInteger(portNum) && portNum >= 1 && portNum <= 65535;
  const dirty = host.trim() !== settings.xplane_host || port !== String(settings.xplane_port);
  const look = statusLook(live);

  const saveAddress = async () => {
    if (!portOk || !host.trim()) return;
    await save({ xplane_host: host.trim(), xplane_port: portNum });
    setSaved("Saved");
    window.setTimeout(() => setSaved(null), 2000);
  };

  return (
    <div className="settings-layout">
      <nav className="panel settings-nav" aria-label="Settings sections">
        <button type="button" className={section === "connection" ? "on" : ""} onClick={() => setSection("connection")}>
          Connection
        </button>
        <button type="button" className={section === "units" ? "on" : ""} onClick={() => setSection("units")}>
          Units and money
        </button>
        <button type="button" className={section === "career" ? "on" : ""} onClick={() => setSection("career")}>
          Career
        </button>
      </nav>

      <section className="panel pad stack g12 scroll" aria-label="Settings" style={{ maxWidth: 820 }}>
        {section === "connection" && (
          <>
            <h2 style={{ fontSize: 16 }}>Connection</h2>
            <div className="inset row g10" style={{ fontSize: 13 }}>
              <span className={`dot ${look.tone === "idle" ? "" : look.tone}`} aria-hidden="true" />
              <div className="grow">
                <b>{look.label}</b>
                <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
                  {live.sim.detail}
                  {live.sim.xplane_version ? ` · X-Plane ${live.sim.xplane_version}` : ""}
                </div>
              </div>
            </div>

            <SettingRow label="Fake sim" help="Use Farfield's built-in pretend X-Plane, so you can test without the sim. Turn off to connect to X-Plane.">
              <Seg
                label="Fake sim"
                value={settings.fake_sim ? "on" : "off"}
                options={[
                  { value: "on", label: "On" },
                  { value: "off", label: "Off" },
                ]}
                onChange={(v) => void save({ fake_sim: v === "on" })}
              />
            </SettingRow>

            <SettingRow label="Flight emulator" help="Controls for the fake sim: jump through a scripted flight, or set height, speed and heading yourself. Shortcut: E.">
              <button type="button" className="btn sm" onClick={onOpenEmulator}>
                Open
              </button>
            </SettingRow>

            <SettingRow
              label="X-Plane address"
              help="Where X-Plane's web API is listening. Leave it as localhost and 8086 unless you changed X-Plane's port. The same address works with the Windows build under Proton and the native Linux build."
            >
              <form
                className="row g8"
                onSubmit={(e) => {
                  e.preventDefault();
                  void saveAddress();
                }}
              >
                <input className="input" style={{ width: 150 }} aria-label="X-Plane host" value={host} onChange={(e) => setHost(e.target.value)} spellCheck={false} />
                <input
                  className="input num"
                  style={{ width: 84, borderColor: portOk ? undefined : "var(--bad)" }}
                  aria-label="X-Plane port"
                  inputMode="numeric"
                  value={port}
                  onChange={(e) => setPort(e.target.value.replace(/[^0-9]/g, ""))}
                />
                <button type="submit" className="btn sm" disabled={!dirty || !portOk || !host.trim()}>
                  {saved ?? "Save"}
                </button>
              </form>
            </SettingRow>
          </>
        )}

        {section === "career" && <CareerSettings />}

        {section === "units" && (
          <>
            <h2 style={{ fontSize: 16 }}>Units and money</h2>
            <SettingRow label="Weight" help="Fuel and payload.">
              <Seg
                label="Weight unit"
                value={settings.weight_unit}
                options={[
                  { value: "kg", label: "kg" },
                  { value: "lb", label: "lb" },
                ]}
                onChange={(v) => void save({ weight_unit: v })}
              />
            </SettingRow>
            <SettingRow label="Distances" help="Job distances and legs.">
              <Seg
                label="Distance unit"
                value={settings.distance_unit}
                options={[
                  { value: "nm", label: "nm" },
                  { value: "km", label: "km" },
                ]}
                onChange={(v) => void save({ distance_unit: v })}
              />
            </SettingRow>
            <SettingRow label="Currency" help="Money is shown in this currency everywhere. Exchange rates are fixed placeholders for now.">
              <Seg<Currency>
                label="Currency"
                value={settings.currency}
                options={(["GBP", "USD", "EUR", "SEK", "CAD"] as Currency[]).map((c) => ({ value: c, label: c }))}
                onChange={(v) => void save({ currency: v })}
              />
            </SettingRow>
          </>
        )}
      </section>
    </div>
  );
}

const AIRCRAFT_CHOICES = [
  { value: "r22", label: "R22" },
  { value: "c172", label: "C172" },
  { value: "c172_g1000", label: "C172 G1000" },
];

function CareerSettings() {
  const { career, aircraft, active, setAircraft, reset } = useCareerCtx();
  const [sure, setSure] = useState(false);
  if (!career || !aircraft) return null;
  return (
    <>
      <h2 style={{ fontSize: 16 }}>Career</h2>
      <SettingRow
        label="Your aircraft"
        help={`Until the full fleet arrives, swap which default X-Plane aircraft ${aircraft.registration} is. Jobs change to suit it.${active ? " Finish or cancel the active job first." : ""}`}
      >
        <Seg label="Your aircraft" value={aircraft.type_id} options={AIRCRAFT_CHOICES} onChange={(v) => !active && void setAircraft(v)} />
      </SettingRow>
      <SettingRow
        label="Start a new career"
        help="Back to the starting money, reputation and a fresh job board at Newquay. Your job history is cleared. This can't be undone."
      >
        {sure ? (
          <div className="row g8">
            <button
              type="button"
              className="btn sm"
              onClick={() => {
                setSure(false);
                void reset();
              }}
            >
              Yes, start again
            </button>
            <button type="button" className="btn sm" onClick={() => setSure(false)}>
              Keep playing
            </button>
          </div>
        ) : (
          <button type="button" className="btn sm" onClick={() => setSure(true)}>
            New career
          </button>
        )}
      </SettingRow>
    </>
  );
}
