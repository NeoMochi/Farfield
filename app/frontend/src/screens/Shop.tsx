import { useState } from "react";
import { Eyebrow, Seg, Tag } from "../components/ui";
import { CATEGORY_NAMES, shopAircraft, shopServices, shopUpgrades } from "../data/mock";
import { money, useAppSettings, useToast } from "../format";

type Section = "aircraft" | "upgrades" | "services";

export function Shop() {
  const { settings } = useAppSettings();
  const toast = useToast();
  const [section, setSection] = useState<Section>("upgrades");
  const soon = () => toast("Buying things arrives in milestone 3.");
  const fmt = (gbp: number) => money(gbp, settings.currency);

  return (
    <div className="tab-layout">
      <section className="panel pad stack g16 scroll" aria-label="Shop">
        <h2 className="panel-title">Shop</h2>
        <Seg
          full
          label="Shop section"
          value={section}
          onChange={setSection}
          options={[
            { value: "aircraft", label: "Aircraft" },
            { value: "upgrades", label: "Upgrades" },
            { value: "services", label: "Services" },
          ]}
        />

        {section === "aircraft" && (
          <div className="stack g12">
            <div className="lead" style={{ fontSize: 12 }}>
              You need a free bay before you can buy a second aircraft.
            </div>
            {shopAircraft.map((a) => (
              <div key={a.name} className="inset stack g10">
                <div className="row between g8">
                  <div className="card-title">{a.name}</div>
                  <Tag>{CATEGORY_NAMES[a.category]}</Tag>
                </div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {a.seats} seats · {a.note}
                </div>
                <button type="button" className="btn primary" disabled onClick={soon} title="No free bay">
                  Buy · {fmt(a.price_gbp)}
                </button>
              </div>
            ))}
          </div>
        )}

        {section === "upgrades" && (
          <div className="stack g12">
            <Eyebrow small>For G-FRFD · R22 Beta II</Eyebrow>
            <div className="lead" style={{ fontSize: 12 }}>
              Upgrades change the real aircraft in X-Plane and unlock job types. No hook, no sling jobs.
            </div>
            {shopUpgrades.map((u) => (
              <div key={u.name} className="inset stack g10">
                <div className="row between g8">
                  <div className="card-title">{u.name}</div>
                  {u.owned && <Tag tone="accent">FITTED</Tag>}
                </div>
                <div className="muted" style={{ fontSize: 12 }}>
                  {u.owned ? "Already fitted" : `Unlocks: ${u.unlocks}`}
                </div>
                {!u.owned && (
                  <button type="button" className="btn primary" onClick={soon}>
                    Buy · {fmt(u.price_gbp)}
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

        {section === "services" && (
          <div className="stack g12">
            {shopServices.map((s) => (
              <div key={s.name} className="inset row g12">
                <div className="grow stack g4">
                  <div style={{ fontWeight: 600 }}>{s.name}</div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {s.text}
                  </div>
                </div>
                <button type="button" className="btn sm" onClick={soon}>
                  {fmt(s.price_gbp)}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
      <div />
    </div>
  );
}
