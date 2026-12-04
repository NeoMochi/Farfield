import { useEffect, useRef, useState } from "react";
import { sendFake, useThrottled, type FakeCommand, type LiveState } from "../api";
import { heading, int, useAppSettings, weight } from "../format";
import { Eyebrow, Seg } from "./ui";

const PHASES: { id: string; label: string }[] = [
  { id: "parked", label: "Parked" },
  { id: "startup", label: "Start-up" },
  { id: "takeoff", label: "Take-off" },
  { id: "cruise", label: "Cruise" },
  { id: "approach", label: "Approach" },
  { id: "landed", label: "Landed" },
  { id: "shutdown", label: "Shut down" },
];

const PRESETS = [
  { label: "Hover", agl: 10, spd: 0 },
  { label: "Climb out", agl: 700, spd: 70 },
  { label: "Cruise high", agl: 1500, spd: 90 },
  { label: "Land", agl: 0, spd: 0 },
];

/**
 * Drives the built-in fake sim, so the whole app can be tested without X-Plane.
 * "Scripted flight" plays a short loop at Newquay; "Manual" lets you set
 * altitude, speed and heading yourself.
 */
export function FlightEmulator({ live, onClose, onEnableFake }: { live: LiveState; onClose: () => void; onEnableFake: () => void }) {
  const { settings } = useAppSettings();
  const fake = live.fake;
  const f = live.flight;
  const closeRef = useRef<HTMLButtonElement>(null);

  // Local slider values so dragging feels instant.
  const [agl, setAgl] = useState(0);
  const [spd, setSpd] = useState(0);
  const [hdg, setHdg] = useState(301);
  const touched = useRef(0);

  useEffect(() => closeRef.current?.focus(), []);

  useEffect(() => {
    if (!fake || Date.now() - touched.current < 1500) return;
    setAgl(Math.round(fake.target_agl_ft));
    setSpd(Math.round(fake.target_speed_kt));
    setHdg(Math.round(fake.target_heading));
  }, [fake?.target_agl_ft, fake?.target_speed_kt, fake?.target_heading, fake?.mode]);

  const send = (cmd: FakeCommand) => void sendFake(cmd);
  const sendTargets = useThrottled((t: { agl_ft?: number; speed_kt?: number; heading?: number }) => send({ action: "set", ...t }));
  const touch = () => (touched.current = Date.now());

  return (
    <aside className="panel emulator" aria-label="Flight emulator" role="dialog">
      <div className="row between g8" style={{ padding: "18px 20px 14px" }}>
        <div className="stack g4">
          <Eyebrow small>Testing</Eyebrow>
          <h2 style={{ fontSize: 18 }}>Flight emulator</h2>
        </div>
        <button ref={closeRef} type="button" className="btn sm" onClick={onClose} aria-label="Close flight emulator">
          Close
        </button>
      </div>

      <div className="body">
        {!fake ? (
          <div className="stack g12">
            <div className="lead">
              The emulator drives Farfield's built-in fake sim. Right now the app is set to use X-Plane ({live.sim.detail.replace(/\.$/, "")}).
            </div>
            <button type="button" className="btn primary" onClick={onEnableFake}>
              Turn on fake sim
            </button>
          </div>
        ) : (
          <>
            <Readout live={live} weightUnit={settings.weight_unit} />

            <Seg
              full
              label="Emulator mode"
              value={fake.mode}
              options={[
                { value: "script", label: "Scripted flight" },
                { value: "manual", label: "Manual" },
                ...(live.job || fake.mode === "job" ? [{ value: "job" as const, label: "Fly the job" }] : []),
              ]}
              onChange={(v) => send(v === "job" ? { action: "fly_job" } : { action: "mode", value: v })}
            />

            {fake.mode === "job" ? (
              <div className="stack g8">
                <div className="lead">
                  The fake sim flies the active job by itself: start-up, every leg, and gentle landings. Speed it up below to watch the whole job loop in a minute or two.
                </div>
                {live.job && (
                  <div className="lead" style={{ fontSize: 12 }}>
                    {live.job.message}
                  </div>
                )}
                <button type="button" className="btn sm" style={{ alignSelf: "flex-start" }} onClick={() => send({ action: "fly_job" })} disabled={!live.job}>
                  Start the job again
                </button>
              </div>
            ) : fake.mode === "script" ? (
              <>
                <div className="stack g8">
                  <Eyebrow small>Jump to</Eyebrow>
                  <div className="phase-list">
                    {PHASES.map((p) => (
                      <button key={p.id} type="button" className={fake.phase === p.id ? "on" : ""} onClick={() => send({ action: "jump", value: p.id })}>
                        <span className={`dot ${fake.phase === p.id ? "good" : ""}`} aria-hidden="true" />
                        {p.label}
                      </button>
                    ))}
                  </div>
                  <div className="lead">The aircraft starts up at Newquay, lifts off, flies a 3 nm loop at 700 ft and lands. It repeats until you stop it.</div>
                  {live.job && (
                    <button type="button" className="btn sm primary" style={{ alignSelf: "flex-start" }} onClick={() => send({ action: "fly_job" })}>
                      Fly the active job instead
                    </button>
                  )}
                </div>
              </>
            ) : (
              <>
                <div className="row between g12">
                  <div className="stack g4">
                    <div style={{ fontWeight: 500 }}>Engine</div>
                    <div className="lead" style={{ fontSize: 12 }}>
                      Off brings the aircraft down to the ground.
                    </div>
                  </div>
                  <Seg
                    label="Engine"
                    value={fake.engine_on ? "on" : "off"}
                    options={[
                      { value: "on", label: "On" },
                      { value: "off", label: "Off" },
                    ]}
                    onChange={(v) => send({ action: "engine", value: v === "on" })}
                  />
                </div>

                <Slider
                  label="Height above ground"
                  value={agl}
                  unit="ft"
                  min={0}
                  max={3000}
                  step={10}
                  onChange={(v) => {
                    touch();
                    setAgl(v);
                    sendTargets({ agl_ft: v });
                  }}
                />
                <Slider
                  label="Groundspeed"
                  value={spd}
                  unit="kt"
                  min={0}
                  max={120}
                  step={1}
                  onChange={(v) => {
                    touch();
                    setSpd(v);
                    sendTargets({ speed_kt: v });
                  }}
                />
                <Slider
                  label="Heading"
                  value={hdg}
                  unit="°"
                  min={0}
                  max={359}
                  step={1}
                  format={(v) => heading(v)}
                  onChange={(v) => {
                    touch();
                    setHdg(v);
                    sendTargets({ heading: v });
                  }}
                />
                <div className="row g6 wrap">
                  {PRESETS.map((p) => (
                    <button
                      key={p.label}
                      type="button"
                      className="btn sm"
                      disabled={!fake.engine_on && p.agl > 0}
                      onClick={() => {
                        touch();
                        setAgl(p.agl);
                        setSpd(p.spd);
                        send({ action: "set", agl_ft: p.agl, speed_kt: p.spd });
                      }}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
                {!fake.engine_on && <div className="lead">Start the engine to fly.</div>}
              </>
            )}

            <div className="stack g8">
              <Eyebrow small>Time</Eyebrow>
              <div className="row g8 wrap">
                <button type="button" className="btn sm" onClick={() => send({ action: fake.paused ? "resume" : "pause" })}>
                  {fake.paused ? "Resume" : "Pause"}
                </button>
                <Seg
                  label="Speed"
                  value={fake.time_scale}
                  options={[1, 2, 5, 10, 20].map((v) => ({ value: v, label: `${v}×` }))}
                  onChange={(v) => send({ action: "speed", value: v })}
                />
              </div>
            </div>

            <div className="row g8 wrap">
              <button type="button" className="btn sm" onClick={() => send({ action: "refuel" })}>
                Refuel to full
              </button>
              <button type="button" className="btn sm" onClick={() => send({ action: "restart" })}>
                Back to Newquay
              </button>
            </div>

            {f && (
              <div className="lead num" style={{ fontSize: 12 }}>
                {f.latitude?.toFixed(4)}°, {f.longitude?.toFixed(4)}° · {f.aircraft_path}
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  );
}

function Readout({ live, weightUnit }: { live: LiveState; weightUnit: "kg" | "lb" }) {
  const f = live.flight;
  const fake = live.fake;
  return (
    <div className="stack g8">
      <div className="row between">
        <div className="row g8" style={{ fontWeight: 600, fontSize: 13 }}>
          <span className={`dot ${fake?.paused ? "" : "warn"}`} aria-hidden="true" />
          {fake?.paused ? "Paused" : f?.on_ground ? "On ground" : "Airborne"}
        </div>
        <span className="tag">{fake?.phase.replace(/^\w/, (c) => c.toUpperCase())}</span>
      </div>
      <div className="readout num">
        <div>
          <span>ALT</span>
          <b>{int(f?.altitude_msl_ft)} ft</b>
        </div>
        <div>
          <span>AGL</span>
          <b>{int(f?.altitude_agl_ft)} ft</b>
        </div>
        <div>
          <span>GS</span>
          <b>{int(f?.groundspeed_kt)} kt</b>
        </div>
        <div>
          <span>HDG</span>
          <b>{heading(f?.heading_mag_deg)}</b>
        </div>
        <div>
          <span>FUEL</span>
          <b>{weight(f?.fuel_kg, weightUnit)}</b>
        </div>
        <div>
          <span>ENGINE</span>
          <b>{f?.engines_running ? "On" : "Off"}</b>
        </div>
      </div>
    </div>
  );
}

function Slider({
  label,
  value,
  unit,
  min,
  max,
  step,
  onChange,
  format,
}: {
  label: string;
  value: number;
  unit: string;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
  format?: (v: number) => string;
}) {
  return (
    <label className="slider-row">
      <div className="top">
        <span>{label}</span>
        <b className="num">{format ? format(value) : `${value.toLocaleString("en-GB")} ${unit}`}</b>
      </div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}
