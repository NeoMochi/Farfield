import { useCallback, useMemo, useState } from "react";
import type { ActiveJob, Job, JobType, Leg, LiveState } from "../api";
import { sendFake } from "../api";
import { earn, minutes, useCareerCtx } from "../career";
import { JobMap } from "../components/JobMap";
import { Eyebrow, JobTag, Seg, Stat } from "../components/ui";
import { distance, heading, money, useAppSettings, weight } from "../format";

type TypeFilter = "all" | JobType;
type SortBy = "pay" | "near" | "short";

export function Jobs({ live }: { live: LiveState }) {
  const { settings } = useAppSettings();
  const { career, aircraft, active, refresh } = useCareerCtx();
  const [type, setType] = useState<TypeFilter>("all");
  const [sort, setSort] = useState<SortBy>("pay");
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const offers = career?.offers ?? [];
  const list = useMemo(() => {
    const filtered = offers.filter((j) => type === "all" || j.type === type);
    return [...filtered].sort((a, b) =>
      sort === "pay" ? earn(b) - earn(a) : sort === "near" ? a.distance_nm - b.distance_nm : a.flight_time_min - b.flight_time_min,
    );
  }, [offers, type, sort]);

  const showActive = active && (selectedId === null || selectedId === "active" || !offers.some((o) => o.id === selectedId));
  const offer = showActive ? null : (offers.find((j) => j.id === selectedId) ?? list[0] ?? null);
  const shownJob = showActive ? active!.job : offer;
  const select = useCallback((id: string) => setSelectedId(id), []);
  // Keep map inputs stable between live updates, so the map only redraws when they really change.
  const shownId = shownJob?.id ?? null;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const route = useMemo(() => shownJob?.legs ?? null, [shownId]);
  const others = useMemo(() => (showActive ? [] : offers.filter((o) => o.id !== offer?.id)), [showActive, offers, offer?.id]);

  if (!career || !aircraft) {
    return (
      <div className="tab-layout">
        <section className="panel pad">
          <div className="lead">Loading jobs…</div>
        </section>
      </div>
    );
  }

  return (
    <div className="tab-layout jobs">
      <section className="panel pad stack g14 scroll" aria-label="Job offers">
        <div className="stack g4">
          <h2 className="panel-title">Jobs</h2>
          <div className="lead">
            Offers at {aircraft.location_name} for {aircraft.registration} · {aircraft.type_name},{" "}
            {aircraft.seats === 1 ? "1 passenger" : `${aircraft.seats} passengers`} or about {weight(aircraft.payload_kg, settings.weight_unit, 0)}.
          </div>
        </div>
        {active && (
          <button type="button" className={`list-item ${showActive ? "on" : ""}`} onClick={() => setSelectedId("active")}>
            <div className="grow stack g4">
              <Eyebrow small>Active job</Eyebrow>
              <div style={{ fontWeight: 600, fontSize: 13 }}>{active.job.title}</div>
              <div className="muted" style={{ fontSize: 12 }}>
                {active.stage === "preflight" ? "Not started" : `Leg ${active.next_leg} of ${active.job.legs.length - 1}`}
              </div>
            </div>
            <span className="dot good" aria-hidden="true" />
          </button>
        )}
        <Seg
          full
          label="Job type"
          value={type}
          onChange={setType}
          options={[
            { value: "all", label: "All" },
            { value: "sightseeing", label: "Tours" },
            { value: "survey", label: "Survey" },
            { value: "charter", label: "Charter" },
            { value: "cargo", label: "Cargo" },
          ]}
        />
        <Seg
          full
          label="Sort by"
          value={sort}
          onChange={setSort}
          options={[
            { value: "pay", label: "Best pay" },
            { value: "near", label: "Nearest" },
            { value: "short", label: "Shortest" },
          ]}
        />
        <div className="row between">
          <Eyebrow small>{list.length} offers</Eyebrow>
          <Eyebrow small>You'll earn</Eyebrow>
        </div>
        <div className="stack g4">
          {list.map((j) => (
            <button key={j.id} type="button" className={`list-item ${offer?.id === j.id ? "on" : ""}`} onClick={() => setSelectedId(j.id)}>
              <div className="grow stack g4">
                <div style={{ fontWeight: 600, fontSize: 13 }}>{j.title}</div>
                <div className="muted num" style={{ fontSize: 12 }}>
                  {j.client} · {distance(j.distance_nm, settings.distance_unit)} · {minutes(j.flight_time_min)}
                </div>
              </div>
              <div className="num" style={{ fontWeight: 600 }}>
                {money(earn(j), settings.currency)}
              </div>
            </button>
          ))}
          {list.length === 0 && <div className="lead">No offers of this type right now.</div>}
        </div>
        <button type="button" className="btn sm" style={{ alignSelf: "flex-start" }} onClick={() => void refresh()} disabled={!!active}>
          New offers
        </button>
      </section>

      <section className="panel map-col" aria-label="Map">
        <JobMap
          places={career.places}
          route={route}
          routeKey={shownId}
          nextLeg={showActive ? (active!.stage === "preflight" ? 0 : active!.next_leg) : null}
          others={others}
          onSelect={select}
          flight={live.flight}
        />
      </section>

      {showActive ? <ActivePanel active={active!} live={live} /> : offer ? <OfferPanel job={offer} /> : <section className="panel pad lead">No offers right now. Try "New offers".</section>}
    </div>
  );
}

// ---------------------------------------------------------------------------

function OfferPanel({ job }: { job: Job }) {
  const { settings } = useAppSettings();
  const { active, aircraft, accept } = useCareerCtx();
  const oneWay = job.destination_icao !== job.origin_icao;
  const dest = job.legs[job.legs.length - 1];
  const lowFuel = aircraft ? aircraft.fuel_kg < job.estimated_fuel_kg * 1.3 : false;

  return (
    <section className="panel pad-lg stack g16 scroll" aria-label="Job details">
      <JobHeader job={job} />
      <div className="lead">{job.brief}</div>
      <div className="stats3">
        <Stat small label="Distance" value={distance(job.distance_nm, settings.distance_unit)} />
        <Stat small label="Flight time" value={minutes(job.flight_time_min)} />
        <Stat small label="Payload" value={job.payload} />
        <Stat small label="Fuel needed" value={weight(job.estimated_fuel_kg, settings.weight_unit, 0)} />
        <Stat small label="Ends at" value={oneWay ? dest.icao : "Back to start"} />
        <Stat small label="Legs" value={job.legs.length - 1} />
      </div>
      <div className="inset stats3">
        <Stat small label="Pay" value={money(job.pay_gbp, settings.currency)} />
        <Stat small label="Est. costs" value={money(-job.estimated_costs_gbp, settings.currency)} />
        <Stat small label="You'll earn" value={money(earn(job), settings.currency)} />
      </div>
      <LegTable legs={job.legs} />
      {lowFuel && aircraft && (
        <div className="callout warn">
          {aircraft.registration} was left with {weight(aircraft.fuel_kg, settings.weight_unit, 0)} of fuel. Fill up in X-Plane before you go: this job needs about{" "}
          {weight(job.estimated_fuel_kg, settings.weight_unit, 0)} plus a reserve.
        </div>
      )}
      <button type="button" className="btn primary" disabled={!!active} onClick={() => void accept(job)}>
        {active ? "Finish your current job first" : "Accept job"}
      </button>
      <div className="muted" style={{ fontSize: 12 }}>
        Smooth landings earn a bonus. Taking much longer than planned costs you 10%. Cancelling after take-off costs 20% of the pay.
      </div>
    </section>
  );
}

function ActivePanel({ active, live }: { active: ActiveJob; live: LiveState }) {
  const { settings } = useAppSettings();
  const { aircraft, cancel } = useCareerCtx();
  const [confirm, setConfirm] = useState(false);
  const job = active.job;
  const f = live.flight;
  const fuelUsed = active.fuel_start_kg != null && f?.fuel_kg != null ? Math.max(0, active.fuel_start_kg - f.fuel_kg) : null;
  const flying = active.stage === "flying";
  const fake = live.sim.status === "fake";
  const fee = Math.round(job.pay_gbp * 0.2);

  return (
    <section className="panel pad-lg stack g16 scroll" aria-label="Active job">
      <JobHeader job={job} />
      <div className={`callout ${active.stage === "failed" ? "bad" : ""}`} role="status">
        {active.message || "Getting ready…"}
      </div>
      {active.warnings.map((w) => (
        <div key={w} className="callout warn">
          {w}
        </div>
      ))}
      {active.stage === "preflight" && aircraft && (
        <div className="lead" style={{ fontSize: 13 }}>
          In X-Plane, start a flight at <b>{job.legs[0].name}</b> in the {aircraft.type_name} (<span className="num">{aircraft.xplane_path}</span>). The job starts
          when you take off from there.
          {fake && " Or let the fake sim fly it for you."}
        </div>
      )}
      <div className="stats3">
        <Stat small label="Next" value={flying ? distance(active.next_leg_distance_nm ?? 0, settings.distance_unit) : "—"} />
        <Stat small label="Bearing" value={flying && active.next_leg_bearing != null ? `${heading(active.next_leg_bearing)} T` : "—"} />
        <Stat small label="Flight time" value={`${minutes(active.flight_time_s / 60)} / ${minutes(job.flight_time_min)}`} />
        <Stat small label="Fuel used" value={fuelUsed == null ? "—" : weight(fuelUsed, settings.weight_unit, 1)} />
        <Stat small label="Pay" value={money(job.pay_gbp, settings.currency)} />
        <Stat small label="Payload" value={job.payload} />
      </div>
      <div className="leg-list" aria-label="Legs">
        {job.legs.map((l, i) => {
          const done = flying && i < active.next_leg;
          const next = flying ? i === active.next_leg : i === 0;
          return (
            <div key={i} className={`leg-row ${done ? "done" : ""} ${next ? "next" : ""}`}>
              <span className={`check ${done ? "done" : ""}`} aria-hidden="true">
                {done ? "✓" : ""}
              </span>
              <div className="grow">
                <div style={{ fontWeight: next ? 600 : 500 }}>{l.name}</div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {l.action}
                </div>
              </div>
              {i > 0 && <span className="muted num" style={{ fontSize: 12 }}>{distance(nmBetween(job.legs[i - 1], l), settings.distance_unit)}</span>}
            </div>
          );
        })}
      </div>
      {active.landings.length > 0 && (
        <div className="stack g6">
          <Eyebrow small>Landings</Eyebrow>
          {active.landings.map((l, i) => (
            <div key={i} className="row between num" style={{ fontSize: 13 }}>
              <span>{l.place ?? "Off-route landing"}</span>
              <span>
                {l.rating} · {l.vs_fpm} ft/min
              </span>
            </div>
          ))}
        </div>
      )}
      {fake && active.stage === "preflight" && (
        <button type="button" className="btn primary" onClick={() => void sendFake({ action: "fly_job" })}>
          Let the fake sim fly it
        </button>
      )}
      {confirm ? (
        <div className="stack g8">
          <div className="lead" style={{ fontSize: 13 }}>
            {flying ? `Cancelling now costs ${money(fee, settings.currency)} plus what you've flown so far, and some reputation.` : "You haven't taken off, so cancelling is free."}
          </div>
          <div className="row g10">
            <button
              type="button"
              className="btn flex"
              onClick={() => {
                setConfirm(false);
                void cancel();
              }}
            >
              Yes, cancel the job
            </button>
            <button type="button" className="btn flex" onClick={() => setConfirm(false)}>
              Keep it
            </button>
          </div>
        </div>
      ) : (
        <button type="button" className="btn" onClick={() => setConfirm(true)}>
          Cancel job
        </button>
      )}
    </section>
  );
}

function JobHeader({ job }: { job: Job }) {
  return (
    <>
      <div className="row g8 wrap">
        {job.tags.map((t) => (
          <JobTag key={t} tag={t} />
        ))}
      </div>
      <div className="stack g4">
        <h2 style={{ fontSize: 20, lineHeight: 1.3 }}>{job.title}</h2>
        <div className="muted" style={{ fontSize: 13 }}>
          {job.client} · {job.client_location}
        </div>
      </div>
    </>
  );
}

function LegTable({ legs }: { legs: Leg[] }) {
  const { settings } = useAppSettings();
  return (
    <table className="table num">
      <thead>
        <tr>
          <th>#</th>
          <th>Waypoint</th>
          <th>Do</th>
          <th className="r">{settings.distance_unit}</th>
        </tr>
      </thead>
      <tbody>
        {legs.slice(1).map((l, i) => (
          <tr key={i}>
            <td>{i + 1}</td>
            <td>{l.name}</td>
            <td className="muted">{l.action}</td>
            <td className="r">{distance(nmBetween(legs[i], l), settings.distance_unit).split(" ")[0]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function nmBetween(a: Leg, b: Leg): number {
  const r = 3440.065;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(b.lat - a.lat);
  const dLon = toRad(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(a.lat)) * Math.cos(toRad(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(h));
}
