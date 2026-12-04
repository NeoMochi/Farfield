import { Bar, Eyebrow, JobTag } from "../components/ui";
import { today } from "../data/mock";
import { money, useAppSettings, useToast } from "../format";

export function Today() {
  const { settings } = useAppSettings();
  const toast = useToast();
  const soon = () => toast("Daily jobs arrive in milestone 2.");
  const s = today.standing;

  return (
    <div className="tab-layout">
      <div className="stack g12 scroll" style={{ paddingRight: 4 }}>
        <section className="panel pad stack g6">
          <Eyebrow small>{today.region}</Eyebrow>
          <h2 style={{ fontSize: 20 }}>{today.headline}</h2>
          <div className="muted" style={{ fontSize: 13 }}>
            {today.subline}
          </div>
        </section>

        <section className="panel pad stack g12" aria-label="Your standing">
          <div className="row between">
            <Eyebrow small>Your standing</Eyebrow>
            <Eyebrow small>{today.region}</Eyebrow>
          </div>
          <div className="card-title">{s.title}</div>
          <div className="stack g6">
            <div className="row between muted num" style={{ fontSize: 12 }}>
              <span>
                Standing {s.score} · {s.next}
              </span>
              <span>
                {s.score} / {s.of}
              </span>
            </div>
            <Bar value={s.score / s.of} tone="good" />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px 20px" }}>
            {s.bars.map((b) => (
              <div key={b.label} className="stack g6">
                <div className="row between muted num" style={{ fontSize: 12 }}>
                  <span>{b.label}</span>
                  <span>{Math.round(b.value * 100)}</span>
                </div>
                <Bar value={b.value} tone={b.value < 0.35 ? "bad" : "white"} />
              </div>
            ))}
          </div>
          <div className="lead" style={{ fontSize: 12 }}>
            {s.hint}
          </div>
        </section>

        <section className="panel pad stack g8" aria-label="Happening now">
          <div className="row between">
            <Eyebrow small>Happening now</Eyebrow>
            <span className="tag warn">{today.happening.ends}</span>
          </div>
          <div className="row between g12">
            <div className="card-title">{today.happening.title}</div>
            <button type="button" className="btn sm" onClick={soon}>
              Fly
            </button>
          </div>
          <div className="lead" style={{ fontSize: 12 }}>
            {today.happening.text}
          </div>
        </section>

        <section className="panel pad stack g10" aria-label="Daily contracts">
          <div className="row between">
            <Eyebrow small>Daily contracts</Eyebrow>
            <Eyebrow small>New in 6 h</Eyebrow>
          </div>
          {today.contracts.map((c) => (
            <div key={c.title} className="row g12">
              <div style={{ width: 92 }}>
                <JobTag tag={c.tag} />
              </div>
              <div className="grow stack g4">
                <div style={{ fontWeight: 500, fontSize: 13 }}>{c.title}</div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {c.client} · <span className="num">{money(c.pay_gbp, settings.currency)}</span>
                </div>
              </div>
              <button type="button" className="btn sm" onClick={soon}>
                Fly
              </button>
            </div>
          ))}
        </section>

        <section className="panel pad stack g8" aria-label="Weekly challenge">
          <div className="row between">
            <Eyebrow small>Weekly challenge</Eyebrow>
            <Eyebrow small>
              {today.weekly.ends} · {money(today.weekly.reward_gbp, settings.currency)}
            </Eyebrow>
          </div>
          <div className="card-title">{today.weekly.title}</div>
          <div className="lead" style={{ fontSize: 12 }}>
            {today.weekly.text}
          </div>
          <Bar value={today.weekly.progress} />
          <div className="muted num" style={{ fontSize: 12 }}>
            {today.weekly.progressText}
          </div>
        </section>
      </div>
      <div />
    </div>
  );
}
