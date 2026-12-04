import type { LiveState } from "../api";
import { heading, int, useAppSettings, weight } from "../format";
import { statusLook } from "./Shell";

/** The proof the connection works: live values from X-Plane or the fake sim. */
export function LiveStrip({ live }: { live: LiveState }) {
  const { settings } = useAppSettings();
  const f = live.flight;
  const look = statusLook(live);

  if (!f) {
    return (
      <section aria-label="Live flight" className="panel live">
        <div className="title">
          <span className={`dot ${live.sim.status === "disconnected" ? "pulse" : ""}`} aria-hidden="true" />
          {look.label}
        </div>
        <div className="item">{live.sim.detail}</div>
      </section>
    );
  }

  const name = f.aircraft_name || f.aircraft_icao || "Unknown aircraft";
  const state = f.paused ? "Paused" : f.on_ground ? "On ground" : "Airborne";
  return (
    <section aria-label="Live flight" className="panel live" title={live.sim.detail}>
      <div className="title">
        <span className={`dot ${look.tone === "idle" ? "" : look.tone}`} aria-hidden="true" />
        {name} · {state}
      </div>
      <div className="item num">
        ALT <b>{int(f.altitude_msl_ft)} ft</b>
      </div>
      {!f.on_ground && (
        <div className="item num">
          AGL <b>{int(f.altitude_agl_ft)} ft</b>
        </div>
      )}
      <div className="item num">
        GS <b>{int(f.groundspeed_kt)} kt</b>
      </div>
      {!f.on_ground && (
        <div className="item num">
          IAS <b>{int(f.indicated_airspeed_kt)} kt</b>
        </div>
      )}
      <div className="item num">
        HDG <b>{heading(f.heading_mag_deg)}</b>
      </div>
      <div className="item num">
        FUEL <b>{weight(f.fuel_kg, settings.weight_unit)}</b>
      </div>
      <div className="item">
        Engine <b>{f.engines_running == null ? "—" : f.engines_running ? "running" : "off"}</b>
      </div>
    </section>
  );
}
