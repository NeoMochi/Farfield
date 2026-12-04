import type { LiveState } from "../api";
import { LiveStrip } from "../components/LiveStrip";
import { Bar, Eyebrow, fuelTone, JobTag, Stat, Tag } from "../components/ui";
import { company, fleet, GOAL_TARGET_GBP, jobs, nextGoal } from "../data/mock";
import { distance, money, useAppSettings, useToast, weightValue } from "../format";

export function Home({ live }: { live: LiveState }) {
  const { settings } = useAppSettings();
  const toast = useToast();
  const job = jobs[0];
  const ac = fleet[0];
  const fuelFrac = ac.fuel_kg / ac.fuel_max_kg;
  const unit = settings.weight_unit;

  return (
    <div className="home-grid">
      <div className="home-left">
        <section aria-label="Next job" className="panel pad-lg stack g14">
          <div className="row g8">
            <Eyebrow small>Next job</Eyebrow>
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
          <div className="stats3">
            <Stat label="You'll earn" value={money(job.pay_gbp - job.estimated_costs_gbp, settings.currency)} />
            <Stat label="Distance" value={distance(job.distance_nm, settings.distance_unit)} />
            <Stat label="Flight" value={`${job.flight_time_min} min`} />
          </div>
          <div className="row g10">
            <button type="button" className="btn primary flex" onClick={() => toast("Starting jobs arrives in milestone 2.")}>
              Fly this job
            </button>
            <a href="#jobs" className="btn flex" style={{ textDecoration: "none" }}>
              More jobs
            </a>
          </div>
        </section>

        <LiveStrip live={live} />
      </div>

      <div className="spacer" />

      <div className="home-right">
        <section aria-label="Next goal" className="panel goal-card stack g8">
          <div className="row between g8">
            <div className="stack" style={{ gap: 2 }}>
              <Eyebrow small>Next goal</Eyebrow>
              <h2 style={{ fontSize: 14 }}>{nextGoal.title}</h2>
            </div>
            <a href="#pilot" className="btn sm" style={{ textDecoration: "none" }}>
              See goals
            </a>
          </div>
          <Bar value={nextGoal.progress} />
          <div className="muted num" style={{ fontSize: 12 }}>
            {money(company.balance_gbp, settings.currency)} of {money(GOAL_TARGET_GBP, settings.currency)} · {nextGoal.reward}
          </div>
        </section>

        <section aria-label="Fleet" className="panel pad stack g14">
          <Eyebrow small>
            Fleet · {fleet.length} of {company.hangar_size} bay
          </Eyebrow>
          <div className="ac-tile">
            <div style={{ alignSelf: "flex-start" }}>
              <Tag tone="solid">SELECTED</Tag>
            </div>
            <div className="card-title">{ac.registration}</div>
            <div className="muted" style={{ fontSize: 12 }}>
              {ac.type_name}
            </div>
            <Bar value={fuelFrac} tone={fuelTone(fuelFrac)} />
            <div className="row between muted num" style={{ fontSize: 12 }}>
              <span>
                {Math.round(weightValue(ac.fuel_kg, unit))} / {Math.round(weightValue(ac.fuel_max_kg, unit))} {unit}
              </span>
              <span>{ac.hours.toFixed(1)} h</span>
            </div>
          </div>
          <button type="button" className="btn primary" onClick={() => toast("The Fly button needs the X-Plane plugin (milestone 4).")}>
            Fly {ac.registration}
          </button>
          <div className="row g10">
            <button type="button" className="btn flex" disabled title="No walk-around in Farfield yet">
              Walk around
            </button>
            <a href="#fleet" className="btn flex" style={{ textDecoration: "none" }}>
              Go to aircraft
            </a>
          </div>
        </section>
      </div>
    </div>
  );
}
