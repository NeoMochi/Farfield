import type { LiveState } from "../api";
import { earn, minutes, useCareerCtx } from "../career";
import { LiveStrip } from "../components/LiveStrip";
import { Bar, Eyebrow, fuelTone, JobTag, Stat, Tag } from "../components/ui";
import { GOAL_TARGET_GBP, nextGoal } from "../data/mock";
import { distance, money, useAppSettings, useToast, weightValue } from "../format";

export function Home({ live }: { live: LiveState }) {
  const { settings } = useAppSettings();
  const toast = useToast();
  const { career, company, aircraft: ac, active, accept } = useCareerCtx();
  const unit = settings.weight_unit;

  if (!career || !company || !ac) {
    return (
      <div className="home-grid">
        <div className="home-left">
          <LiveStrip live={live} />
        </div>
      </div>
    );
  }

  const best = [...career.offers].sort((a, b) => earn(b) - earn(a))[0];
  const fuelFrac = ac.fuel_kg / ac.fuel_max_kg;

  return (
    <div className="home-grid">
      <div className="home-left">
        {active ? (
          <section aria-label="Active job" className="panel pad-lg stack g14">
            <div className="row g8">
              <Eyebrow small>Active job</Eyebrow>
              {active.job.tags.map((t) => (
                <JobTag key={t} tag={t} />
              ))}
            </div>
            <div className="stack g4">
              <h2 style={{ fontSize: 20, lineHeight: 1.3 }}>{active.job.title}</h2>
              <div className="muted" style={{ fontSize: 13 }}>
                {active.job.client} · {active.job.client_location}
              </div>
            </div>
            <div className="callout" role="status">
              {active.message}
            </div>
            <Bar value={active.stage === "flying" ? (active.next_leg - 1) / (active.job.legs.length - 1) : 0} tone="good" />
            <div className="stats3">
              <Stat label="Pay" value={money(active.job.pay_gbp, settings.currency)} />
              <Stat label="Leg" value={active.stage === "flying" ? `${active.next_leg} of ${active.job.legs.length - 1}` : "Not started"} />
              <Stat label="Flight" value={`${minutes(active.flight_time_s / 60)}`} />
            </div>
            <a href="#jobs" className="btn primary" style={{ textDecoration: "none" }}>
              Open job
            </a>
          </section>
        ) : best ? (
          <section aria-label="Next job" className="panel pad-lg stack g14">
            <div className="row g8">
              <Eyebrow small>Next job</Eyebrow>
              {best.tags.map((t) => (
                <JobTag key={t} tag={t} />
              ))}
            </div>
            <div className="stack g4">
              <h2 style={{ fontSize: 20, lineHeight: 1.3 }}>{best.title}</h2>
              <div className="muted" style={{ fontSize: 13 }}>
                {best.client} · {best.client_location}
              </div>
            </div>
            <div className="stats3">
              <Stat label="You'll earn" value={money(earn(best), settings.currency)} />
              <Stat label="Distance" value={distance(best.distance_nm, settings.distance_unit)} />
              <Stat label="Flight" value={minutes(best.flight_time_min)} />
            </div>
            <div className="row g10">
              <button
                type="button"
                className="btn primary flex"
                onClick={async () => {
                  if (await accept(best)) location.hash = "jobs";
                }}
              >
                Fly this job
              </button>
              <a href="#jobs" className="btn flex" style={{ textDecoration: "none" }}>
                More jobs
              </a>
            </div>
          </section>
        ) : null}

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
          <Bar value={company.balance_gbp / GOAL_TARGET_GBP} />
          <div className="muted num" style={{ fontSize: 12 }}>
            {money(company.balance_gbp, settings.currency)} of {money(GOAL_TARGET_GBP, settings.currency)} · {nextGoal.reward}
          </div>
        </section>

        <section aria-label="Fleet" className="panel pad stack g14">
          <Eyebrow small>
            Fleet · {career.fleet.length} of {company.hangar_size} bay
          </Eyebrow>
          <div className="ac-tile">
            <div style={{ alignSelf: "flex-start" }}>
              <Tag tone="solid">SELECTED</Tag>
            </div>
            <div className="card-title">{ac.registration}</div>
            <div className="muted" style={{ fontSize: 12 }}>
              {ac.type_name} · {ac.location_name}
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
