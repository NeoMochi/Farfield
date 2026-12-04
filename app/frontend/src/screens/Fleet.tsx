import { useState } from "react";
import type { LiveState } from "../api";
import { Bar, Eyebrow, fuelTone, Stat, Tag } from "../components/ui";
import { CATEGORY_NAMES } from "../api";
import { useCareerCtx } from "../career";
import { fleetExtras } from "../data/mock";
import { useAppSettings, useToast, weightValue } from "../format";

const LIVERY_COLOURS = ["#f2f4f5", "#c8393b", "#2f5fa8", "#e7c23a", "#e47a2e"];

export function Fleet({ live }: { live: LiveState }) {
  const { settings } = useAppSettings();
  const toast = useToast();
  const { career, company, aircraft } = useCareerCtx();
  const [livery, setLivery] = useState(fleetExtras.livery);
  if (!career || !company || !aircraft) return null;
  const fleet = career.fleet;
  const ac = { ...aircraft, ...fleetExtras };
  const unit = settings.weight_unit;
  const fuelFrac = ac.fuel_kg / ac.fuel_max_kg;
  const folder = ac.xplane_path.replace(/^Aircraft\//, "");
  const loaded = !!live.flight?.aircraft_path?.includes(folder);
  const glass = ac.equipment.includes("G1000");

  return (
    <div className="tab-layout">
      <section className="panel pad stack g16 scroll" aria-label="Fleet">
        <div className="row between">
          <h2 className="panel-title">Fleet</h2>
          <span className="muted" style={{ fontSize: 13 }}>
            {fleet.length} of {company.hangar_size} bay
          </span>
        </div>

        <div className="ac-tile" style={{ gap: 12, padding: 18 }}>
          <div className="row between">
            <div className="stack g4">
              <div style={{ fontSize: 22, fontWeight: 600 }}>{ac.registration}</div>
              <div className="muted" style={{ fontSize: 13 }}>
                {ac.type_name} · {CATEGORY_NAMES[ac.category]}
              </div>
            </div>
            <div className="row g6">
              <Tag>BAY 1</Tag>
              <Tag tone="solid">SELECTED</Tag>
            </div>
          </div>
          <div className="stats3">
            <Stat
              small
              label="Fuel"
              value={`${Math.round(weightValue(ac.fuel_kg, unit))} / ${Math.round(weightValue(ac.fuel_max_kg, unit))} ${unit}`}
            />
            <Stat small label="Hours" value={`${ac.hours.toFixed(1)} h`} />
            <Stat small label="Condition" value={`${Math.round(ac.condition * 100)}%`} />
          </div>
          <Bar value={fuelFrac} tone={fuelTone(fuelFrac)} />
          <div className="muted" style={{ fontSize: 12 }}>
            {ac.location_name} · 100-hour check due in <span className="num">{ac.hours_to_check.toFixed(1)} h</span>
          </div>
          {loaded && (
            <div className="row g8" style={{ fontSize: 12 }}>
              <span className="dot good" aria-hidden="true" /> Loaded in the sim right now
            </div>
          )}
        </div>

        <div className="stack g8">
          <Eyebrow small>Livery</Eyebrow>
          <div className="lead" style={{ fontSize: 12 }}>
            Picked from the liveries installed for this aircraft in X-Plane. Nothing to buy.
          </div>
          <div className="swatches">
            {ac.liveries.map((l, i) => (
              <button key={l} type="button" className={`swatch ${l === livery ? "on" : ""}`} onClick={() => setLivery(l)} aria-pressed={l === livery}>
                <i style={{ background: LIVERY_COLOURS[i % LIVERY_COLOURS.length] }} />
                {l}
              </button>
            ))}
          </div>
        </div>

        <div className="stack g8">
          <Eyebrow small>Cockpit</Eyebrow>
          <div className="row g10">
            <div className="inset grow stack g4" style={glass ? { opacity: 0.55 } : { borderColor: "var(--accent)" }}>
              <div style={{ fontWeight: 600 }}>Dials</div>
              <div className="muted" style={{ fontSize: 12 }}>
                {glass ? "Not fitted" : "Fitted"}
              </div>
            </div>
            <div className="inset grow stack g4" style={glass ? { borderColor: "var(--accent)" } : { opacity: 0.55 }}>
              <div style={{ fontWeight: 600 }}>Screens</div>
              <div className="muted" style={{ fontSize: 12 }}>
                {glass ? "G1000 fitted" : ac.category === "piston_single" ? "G1000: swap aircraft in Settings › Career" : `Not available for the ${ac.type_name}`}
              </div>
            </div>
          </div>
        </div>

        <div className="stack g8">
          <Eyebrow small>Equipment</Eyebrow>
          <div className="row g6 wrap">
            {ac.equipment.map((e) => (
              <Tag key={e}>{e}</Tag>
            ))}
            <a href="#shop" style={{ fontSize: 12 }}>
              Get upgrades in the Shop
            </a>
          </div>
        </div>

        <div className="row g10">
          <button type="button" className="btn primary flex" onClick={() => toast("The Fly button needs the X-Plane plugin (milestone 4).")}>
            Fly {ac.registration}
          </button>
          <a href="#hangar" className="btn flex" style={{ textDecoration: "none" }}>
            See hangar
          </a>
        </div>
        <div className="lead" style={{ fontSize: 12 }}>
          Every bay is full. The two-bay hangar has room for a second aircraft.
        </div>
      </section>
      <div />
    </div>
  );
}
