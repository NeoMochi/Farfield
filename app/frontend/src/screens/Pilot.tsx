import { useState } from "react";
import { Bar, Eyebrow, Seg } from "../components/ui";
import { careerStages, licence, logbook, typeRatings } from "../data/mock";

type Section = "career" | "licence" | "logbook";

export function Pilot() {
  const [section, setSection] = useState<Section>("career");
  const [stageIdx, setStageIdx] = useState(0);
  const stage = careerStages[stageIdx];
  const totalSteps = careerStages.reduce((n, s) => n + s.total, 0);
  const doneSteps = careerStages.reduce((n, s) => n + s.done, 0);

  return (
    <div className="tab-layout wide">
      <section className="panel pad stack g16 scroll" aria-label="Pilot">
        <div className="row between g12 wrap">
          <h2 className="panel-title">Pilot</h2>
          <div style={{ width: 360, maxWidth: "100%" }}>
            <Seg
              full
              label="Pilot section"
              value={section}
              onChange={setSection}
              options={[
                { value: "career", label: "Career" },
                { value: "licence", label: "Licence" },
                { value: "logbook", label: "Logbook" },
              ]}
            />
          </div>
        </div>

        {section === "career" && (
          <>
            <div className="stack g8">
              <div className="row between">
                <Eyebrow small>Career map</Eyebrow>
                <span className="muted num" style={{ fontSize: 12 }}>
                  {doneSteps} of {totalSteps} steps
                </span>
              </div>
              <Bar value={doneSteps / totalSteps} tone="white" />
            </div>
            <div className="stage-cards">
              {careerStages.map((s, i) => (
                <button
                  key={s.name}
                  type="button"
                  className={`stage ${i === stageIdx ? "on" : ""}`}
                  onClick={() => setStageIdx(i)}
                  style={{ textAlign: "left", color: "inherit", cursor: "pointer", font: "inherit" }}
                >
                  <div className="row between muted num" style={{ fontSize: 11 }}>
                    <span>
                      {i + 1}
                      {i === 0 ? " · YOU" : ""}
                    </span>
                    <span>
                      {s.done}/{s.total}
                    </span>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 13 }}>{s.name}</div>
                  <Bar value={s.done / s.total} tone="white" />
                </button>
              ))}
            </div>

            <div className="stack g10">
              <h3 style={{ fontSize: 15 }}>
                {stageIdx + 1}. {stage.name}
              </h3>
              {stage.steps.length === 0 && <div className="lead">Finish the stage before this one to see its steps.</div>}
              {stage.steps.map((st) => (
                <div
                  key={st.text}
                  className={st.current ? "inset stack g10" : "row g12"}
                  style={st.current ? { borderColor: "var(--text-soft)" } : { padding: "4px 14px" }}
                >
                  <div className="row g12">
                    <span className={`check ${st.done ? "done" : ""}`} aria-hidden="true">
                      {st.done ? "✓" : ""}
                    </span>
                    <span className="grow" style={{ fontSize: 13, color: st.done ? "var(--text-soft)" : "var(--text)" }}>
                      {st.text}
                    </span>
                    <span className="muted" style={{ fontSize: 12 }}>
                      {st.done ? "✓ " : "★ "}
                      {st.reward}
                    </span>
                  </div>
                  {st.current && (
                    <>
                      <Bar value={0.74} />
                      <div className="row g10">
                        <a href="#hangar" className="btn sm" style={{ textDecoration: "none" }}>
                          See hangars
                        </a>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </div>

            <div className="stack g10">
              <div className="row between">
                <Eyebrow small>Type ratings</Eyebrow>
                <span className="muted num" style={{ fontSize: 12 }}>
                  {typeRatings.filter((r) => r.have).length} of {typeRatings.length}
                </span>
              </div>
              <div className="lead" style={{ fontSize: 12 }}>
                A rating lets you buy and fly a new class of aircraft. Earn it with a checkride.
              </div>
              <div className="rating-cards">
                {typeRatings.map((r) => (
                  <div key={r.name} className={`rating ${r.have ? "have" : ""} ${r.next ? "next" : ""}`}>
                    <div style={{ fontWeight: 600, fontSize: 13 }}>
                      {r.have ? "✓ " : r.next ? "▶ " : "○ "}
                      {r.name}
                    </div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      {r.example}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {section === "licence" && (
          <div className="inset stack g12" style={{ maxWidth: 520 }}>
            <Eyebrow small>Licence</Eyebrow>
            <div className="card-title">{licence.name}</div>
            <table className="table">
              <tbody>
                <tr>
                  <td className="muted">Holder</td>
                  <td>{licence.holder}</td>
                </tr>
                <tr>
                  <td className="muted">Issued</td>
                  <td>{licence.issued}</td>
                </tr>
                <tr>
                  <td className="muted">Ratings</td>
                  <td>{licence.ratings.join(", ")}</td>
                </tr>
                <tr>
                  <td className="muted">Medical</td>
                  <td>{licence.medical}</td>
                </tr>
              </tbody>
            </table>
          </div>
        )}

        {section === "logbook" && (
          <div className="stack g10">
            <div className="lead" style={{ fontSize: 12 }}>
              Sample entries. Real flights are logged automatically from milestone 2.
            </div>
            <table className="table num">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Aircraft</th>
                  <th>From</th>
                  <th>To</th>
                  <th>Job</th>
                  <th className="r">Time</th>
                  <th className="r">Landing</th>
                </tr>
              </thead>
              <tbody>
                {logbook.map((l, i) => (
                  <tr key={i}>
                    <td>{l.date}</td>
                    <td>{l.aircraft}</td>
                    <td>{l.from}</td>
                    <td>{l.to}</td>
                    <td className="muted">{l.job}</td>
                    <td className="r">{l.time_h.toFixed(1)} h</td>
                    <td className="r">{l.landing}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="muted num" style={{ fontSize: 12 }}>
              Total {logbook.reduce((n, l) => n + l.time_h, 0).toFixed(1)} h in Farfield
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
