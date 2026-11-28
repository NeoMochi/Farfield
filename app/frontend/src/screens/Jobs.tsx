import { useMemo, useState } from "react";
import { Eyebrow, JobTag, Seg, Stat } from "../components/ui";
import { fleet, jobs, type Job, type Leg } from "../data/mock";
import { distance, money, useAppSettings, useToast } from "../format";

type TypeFilter = "all" | "tours" | "cargo" | "survey" | "utility";
type SortBy = "pay" | "near" | "short";

const TYPE_TAGS: Record<TypeFilter, string[]> = {
  all: [],
  tours: ["SIGHTSEEING"],
  cargo: ["CARGO"],
  survey: ["SURVEY", "PATROL"],
  utility: ["SLING"],
};

function canFly(job: Job): { ok: boolean; reason?: string } {
  const ac = fleet[0];
  if (!job.required_category.includes(ac.category)) return { ok: false, reason: "Needs a turbine helicopter" };
  const missing = job.required_equipment.filter((e) => !ac.equipment.includes(e));
  if (missing.length) return { ok: false, reason: `Needs: ${missing.join(", ")}` };
  return { ok: true };
}

export function Jobs() {
  const { settings } = useAppSettings();
  const toast = useToast();
  const [type, setType] = useState<TypeFilter>("all");
  const [sort, setSort] = useState<SortBy>("pay");
  const [selectedId, setSelectedId] = useState(jobs[0].id);

  const list = useMemo(() => {
    const tags = TYPE_TAGS[type];
    const filtered = jobs.filter((j) => !tags.length || j.tags.some((t) => tags.includes(t)));
    const keep = (j: Job) => j.pay_gbp - j.estimated_costs_gbp;
    return [...filtered].sort((a, b) =>
      sort === "pay" ? keep(b) - keep(a) : sort === "near" ? a.distance_nm - b.distance_nm : a.flight_time_min - b.flight_time_min,
    );
  }, [type, sort]);

  const job = jobs.find((j) => j.id === selectedId) ?? jobs[0];
  const fly = canFly(job);

  return (
    <div className="tab-layout jobs">
      <section className="panel pad stack g14 scroll" aria-label="Job offers">
        <div className="stack g4">
          <h2 className="panel-title">Jobs</h2>
          <div className="lead">Offers around Newquay for G-FRFD · R22, 1 passenger or about 90 kg.</div>
        </div>
        <Seg
          full
          label="Job type"
          value={type}
          onChange={setType}
          options={[
            { value: "all", label: "All" },
            { value: "tours", label: "Tours" },
            { value: "cargo", label: "Cargo" },
            { value: "survey", label: "Survey" },
            { value: "utility", label: "Utility" },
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
          {list.map((j) => {
            const ok = canFly(j).ok;
            return (
              <button key={j.id} type="button" className={`list-item ${j.id === job.id ? "on" : ""}`} onClick={() => setSelectedId(j.id)} style={{ opacity: ok ? 1 : 0.6 }}>
                <div className="grow stack g4">
                  <div style={{ fontWeight: 600, fontSize: 13 }}>{j.title}</div>
                  <div className="muted num" style={{ fontSize: 12 }}>
                    {j.client} · {distance(j.distance_nm, settings.distance_unit)} · {j.flight_time_min} min
                  </div>
                </div>
                <div className="num" style={{ fontWeight: 600 }}>
                  {money(j.pay_gbp - j.estimated_costs_gbp, settings.currency)}
                </div>
              </button>
            );
          })}
          {list.length === 0 && <div className="lead">No offers of this type right now.</div>}
        </div>
      </section>

      <section className="panel sketch-col stack" aria-label="Route sketch" style={{ padding: 16, alignSelf: "stretch" }}>
        <div className="row between">
          <Eyebrow small>Route</Eyebrow>
          <span className="muted" style={{ fontSize: 12 }}>
            Sketch only · the real map arrives in milestone 2
          </span>
        </div>
        <RouteSketch legs={job.legs} />
      </section>

      <section className="panel pad-lg stack g16 scroll" aria-label="Job details">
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
        <div className="lead">{job.brief}</div>
        <div className="stats3">
          <Stat small label="Distance" value={distance(job.distance_nm, settings.distance_unit)} />
          <Stat small label="Flight time" value={`${job.flight_time_min} min`} />
          <Stat small label="Payload" value={job.payload} />
          <Stat small label="Wind" value={job.wind} />
          <Stat small label="Conditions" value={job.conditions} />
          <Stat small label="Legs" value={job.legs.length - 1} />
        </div>
        <div className="inset stats3">
          <Stat small label="Pay" value={money(job.pay_gbp, settings.currency)} />
          <Stat small label="Est. costs" value={money(-job.estimated_costs_gbp, settings.currency)} />
          <Stat small label="You'll earn" value={money(job.pay_gbp - job.estimated_costs_gbp, settings.currency)} />
        </div>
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
            {job.legs.slice(1).map((l, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{l.name}</td>
                <td className="muted">{l.action}</td>
                <td className="r">{distance(nmBetween(job.legs[i], l), settings.distance_unit).split(" ")[0]}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!fly.ok && <div className="tag warn" style={{ alignSelf: "flex-start" }}>{fly.reason}</div>}
        <button type="button" className="btn primary" disabled={!fly.ok} onClick={() => toast("Starting jobs arrives in milestone 2.")}>
          Fly this job
        </button>
      </section>
    </div>
  );
}

function nmBetween(a: Leg, b: Leg): number {
  const r = 3440.065;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(b.lat - a.lat);
  const dLon = toRad(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(a.lat)) * Math.cos(toRad(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(h));
}

/** Numbered legs drawn to scale; not a map. */
function RouteSketch({ legs }: { legs: Leg[] }) {
  const W = 600;
  const H = 440;
  const pad = 60;
  const lats = legs.map((l) => l.lat);
  const lons = legs.map((l) => l.lon);
  const midLat = (Math.min(...lats) + Math.max(...lats)) / 2;
  const kx = Math.cos((midLat * Math.PI) / 180);
  const xs = lons.map((x) => x * kx);
  const spanX = Math.max(...xs) - Math.min(...xs) || 0.01;
  const spanY = Math.max(...lats) - Math.min(...lats) || 0.01;
  const s = Math.min((W - pad * 2) / spanX, (H - pad * 2) / spanY);
  const ox = (W - spanX * s) / 2;
  const oy = (H - spanY * s) / 2;
  const pts = legs.map((l, i) => ({
    x: ox + (xs[i] - Math.min(...xs)) * s,
    y: oy + (Math.max(...lats) - l.lat) * s,
    l,
  }));
  // Unique places, so the base shows once even when it's the start and the end.
  const seen = new Map<string, number>();
  pts.forEach((p, i) => {
    if (!seen.has(p.l.name)) seen.set(p.l.name, i);
  });

  return (
    <svg className="route-sketch" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Route: ${legs.map((l) => l.name).join(", then ")}`}>
      <defs>
        <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
          <path d="M40 0H0V40" fill="none" stroke="rgba(255,255,255,0.05)" />
        </pattern>
      </defs>
      <rect width={W} height={H} fill="url(#grid)" rx="12" />
      <polyline points={pts.map((p) => `${p.x},${p.y}`).join(" ")} fill="none" stroke="var(--text)" strokeWidth="2.5" strokeLinejoin="round" opacity="0.9" />
      {[...seen.entries()].map(([name, i]) => {
        const p = pts[i];
        const isBase = i === 0;
        const right = p.x < W - 200;
        return (
          <g key={name}>
            <circle cx={p.x} cy={p.y} r={isBase ? 9 : 12} fill={isBase ? "var(--accent)" : "var(--text)"} />
            {!isBase && (
              <text x={p.x} y={p.y + 4} textAnchor="middle" fontSize="12" fontWeight="700" fill="var(--on-accent)">
                {i}
              </text>
            )}
            <text x={p.x + (right ? 18 : -18)} y={p.y + 4} textAnchor={right ? "start" : "end"} fontSize="13" fill="var(--text-soft)">
              {name}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
