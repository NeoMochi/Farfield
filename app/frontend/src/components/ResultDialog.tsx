import { useEffect, useRef } from "react";
import type { JobResult } from "../api";
import { minutes, useCareerCtx } from "../career";
import { money, useAppSettings, weight } from "../format";
import { Eyebrow, Stat } from "./ui";

const HEADLINE: Record<JobResult["outcome"], string> = {
  completed: "Job complete",
  failed: "Job failed",
  cancelled: "Job cancelled",
};

/** Shown when a job ends: what you earned, what it cost, how the landing went. */
export function ResultDialog({ result }: { result: JobResult }) {
  const { settings } = useAppSettings();
  const { dismiss } = useCareerCtx();
  const btn = useRef<HTMLButtonElement>(null);
  const cur = settings.currency;

  useEffect(() => btn.current?.focus(), []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" || e.key === "Enter") void dismiss();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [dismiss]);

  const good = result.outcome === "completed";
  return (
    <div className="modal-back" role="presentation">
      <section className="panel pad-lg stack g16 modal" role="dialog" aria-modal="true" aria-labelledby="result-title">
        <div className="stack g4">
          <Eyebrow small>{result.client}</Eyebrow>
          <h2 id="result-title" style={{ fontSize: 22 }}>
            <span className={good ? "good-text" : "bad-text"}>{HEADLINE[result.outcome]}</span>
          </h2>
          <div className="muted" style={{ fontSize: 13 }}>
            {result.title}
          </div>
        </div>
        {result.reason && <div className={`callout ${good ? "warn" : "bad"}`}>{result.reason}</div>}

        <div className="stats3">
          <Stat small label="Flight time" value={`${minutes(result.flight_time_min)}`} />
          <Stat small label="Planned" value={minutes(result.estimated_time_min)} />
          <Stat small label="Fuel used" value={weight(result.fuel_used_kg, settings.weight_unit, 1)} />
          <Stat small label="Landing" value={result.landing_rating ?? "—"} />
          <Stat small label="Touchdown" value={result.landing_vs_fpm == null ? "—" : `${result.landing_vs_fpm} ft/min`} />
          <Stat
            small
            label="Reputation"
            value={<span className={result.reputation_change > 0 ? "good-text" : result.reputation_change < 0 ? "bad-text" : ""}>{result.reputation_change > 0 ? `+${result.reputation_change}` : result.reputation_change}</span>}
          />
        </div>

        <div className="inset money-lines num">
          <div className="row">
            <span>Pay</span>
            <span>{money(result.pay_gbp, cur)}</span>
          </div>
          {result.bonus_gbp !== 0 && (
            <div className="row">
              <span>{result.bonus_gbp > 0 ? "Landing bonus" : "Deductions"}</span>
              <span>{money(result.bonus_gbp, cur, { signed: true })}</span>
            </div>
          )}
          {result.cost_lines.map(([label, v]) => (
            <div key={label} className="row muted">
              <span>{label}</span>
              <span>{money(-v, cur)}</span>
            </div>
          ))}
          <div className="row total">
            <span>{result.net_gbp >= 0 ? "You earned" : "You lost"}</span>
            <span className={result.net_gbp >= 0 ? "good-text" : "bad-text"}>{money(result.net_gbp, cur, { signed: true })}</span>
          </div>
        </div>

        <button ref={btn} type="button" className="btn primary" onClick={() => void dismiss()}>
          Back to work
        </button>
      </section>
    </div>
  );
}
