import type { Tripwire } from "../types";

export function TripwireBar({ tripwires }: { tripwires: Tripwire[] }) {
  return (
    <div className="tripwire-bar">
      {tripwires.map((t) => (
        <div className="tripwire" key={t.key} title={t.detail}>
          <span className={`lamp ${t.status}`} />
          <div className="tripwire-body">
            <span className="tripwire-label">{t.label}</span>
            <span className="tripwire-value">
              {t.value}
              {t.unit} <span style={{ color: "var(--muted)", fontWeight: 400, fontSize: 11 }}>/ Grenze {t.threshold}{t.unit}</span>
            </span>
            <span className="tripwire-detail">{t.detail}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
