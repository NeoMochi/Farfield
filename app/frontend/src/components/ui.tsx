import type { ReactNode } from "react";

export function Bar({ value, tone }: { value: number; tone?: "good" | "warn" | "bad" | "white" }) {
  const pct = Math.max(0, Math.min(1, value)) * 100;
  return (
    <div className={`bar ${tone ?? ""}`} role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}>
      <div style={{ width: `${pct}%` }} />
    </div>
  );
}

export function fuelTone(frac: number): "good" | "warn" | "bad" {
  return frac > 0.4 ? "good" : frac > 0.2 ? "warn" : "bad";
}

export function Tag({ children, tone }: { children: ReactNode; tone?: "accent" | "warn" | "solid" }) {
  return <span className={`tag ${tone ?? ""}`}>{children}</span>;
}

/** Colours for job type tags. */
export function JobTag({ tag }: { tag: string }) {
  const tone = tag === "FEATURED" ? undefined : tag === "URGENT" ? "warn" : "accent";
  return <Tag tone={tone}>{tag}</Tag>;
}

export function Eyebrow({ children, small }: { children: ReactNode; small?: boolean }) {
  return <div className={`eyebrow ${small ? "sm" : ""}`}>{children}</div>;
}

export function Seg<T extends string | number>({
  value,
  options,
  onChange,
  full,
  label,
}: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
  full?: boolean;
  label: string;
}) {
  return (
    <div className={`seg ${full ? "full" : ""}`} role="radiogroup" aria-label={label}>
      {options.map((o) => (
        <button
          key={String(o.value)}
          type="button"
          role="radio"
          aria-checked={o.value === value}
          className={o.value === value ? "on" : ""}
          onClick={() => onChange(o.value)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Stat({ label, value, small }: { label: string; value: ReactNode; small?: boolean }) {
  return (
    <div>
      <div className="stat-label">{label}</div>
      <div className={`stat-value num ${small ? "sm" : ""}`}>{value}</div>
    </div>
  );
}

export function SettingRow({ label, help, children }: { label: string; help: string; children: ReactNode }) {
  return (
    <div className="setting-row">
      <div>
        <div className="label">{label}</div>
        <div className="help">{help}</div>
      </div>
      <div>{children}</div>
    </div>
  );
}

export function PanelHeader({ title, lead, right }: { title: string; lead?: string; right?: ReactNode }) {
  return (
    <div className="row between g12" style={{ alignItems: "flex-start" }}>
      <div className="stack g6">
        <h2 className="panel-title">{title}</h2>
        {lead && <div className="lead">{lead}</div>}
      </div>
      {right}
    </div>
  );
}
