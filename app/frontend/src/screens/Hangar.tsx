import { Bar, Eyebrow } from "../components/ui";
import { useCareerCtx } from "../career";
import { hangarLadder } from "../data/mock";
import { money, useAppSettings, useToast } from "../format";

export function Hangar() {
  const { settings } = useAppSettings();
  const toast = useToast();
  const next = hangarLadder.find((h) => !h.owned);
  const { company } = useCareerCtx();
  if (!company) return null;

  return (
    <div className="tab-layout">
      <div className="stack g12 scroll">
        <section className="panel pad stack g14" aria-label="Your hangar">
          <h2 className="panel-title">Hangar</h2>
          <div className="inset stack g12">
            <Eyebrow small>Your hangar</Eyebrow>
            <div className="ladder">
              {hangarLadder.map((h) => (
                <div key={h.name} className="ladder-step">
                  <span className={`ladder-dot ${h.owned ? "on" : ""}`} aria-hidden="true" />
                  <div className="stack g4">
                    <div style={{ fontWeight: h.owned ? 600 : 400, color: h.owned ? "var(--text-strong)" : "var(--text-soft)" }}>
                      {h.name} · <span className="num">{h.owned ? "yours" : money(h.price_gbp, settings.currency)}</span>
                    </div>
                    {h.owned && (
                      <div className="muted" style={{ fontSize: 12 }}>
                        1 of 1 bay used · {company.base_name} ({company.base_icao})
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {next && (
          <section className="panel pad stack g12" aria-label="Next hangar">
            <Eyebrow small>Next: {next.name}</Eyebrow>
            <div className="lead">{next.text}</div>
            <ul className="stack g6" style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
              {next.perks.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
            <div className="stack g6">
              <Bar value={company.balance_gbp / next.price_gbp} />
              <div className="muted num" style={{ fontSize: 12 }}>
                {money(company.balance_gbp, settings.currency)} of {money(next.price_gbp, settings.currency)}
              </div>
            </div>
            <button
              type="button"
              className="btn primary"
              disabled={company.balance_gbp < next.price_gbp}
              onClick={() => toast("Upgrading the hangar arrives in milestone 3.")}
            >
              Upgrade · {money(next.price_gbp, settings.currency)}
            </button>
            {company.balance_gbp < next.price_gbp && (
              <div className="muted num" style={{ fontSize: 12 }}>
                {money(next.price_gbp - company.balance_gbp, settings.currency)} to go
              </div>
            )}
          </section>
        )}
      </div>
      <div />
    </div>
  );
}
