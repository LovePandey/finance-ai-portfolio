import type { FinancingOffer } from "../types";

const eur = (n: number) => n.toLocaleString("de-DE", { style: "currency", currency: "EUR" });

const TIER_COLOR: Record<string, string> = {
  Eligible: "var(--green)",
  Watch: "var(--amber)",
  Decline: "var(--red)",
  Ineligible: "var(--muted)",
};

const TIER_CLASS: Record<string, string> = {
  Eligible: "tier-eligible",
  Watch: "tier-watch",
  Decline: "tier-decline",
  Ineligible: "tier-ineligible",
};

export function FinancingCard({ offer }: { offer: FinancingOffer }) {
  return (
    <div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
        <div className="risk-score" style={{ color: TIER_COLOR[offer.tier] }}>
          {offer.risk_score.toFixed(0)}
        </div>
        <span className={`badge ${TIER_CLASS[offer.tier]}`}>{offer.tier}</span>
      </div>

      <div className="financing-grid">
        <div className="financing-stat">
          <label>Bevorschussung</label>
          <div className="value">{offer.advance_rate ? `${(offer.advance_rate * 100).toFixed(0)}%` : "—"}</div>
        </div>
        <div className="financing-stat">
          <label>Gebühr</label>
          <div className="value">{offer.fee_bps ? `${offer.fee_bps} bps` : "—"}</div>
        </div>
        <div className="financing-stat" style={{ gridColumn: "1 / -1" }}>
          <label>Angebotenes Limit</label>
          <div className="value">{offer.offered_limit ? eur(offer.offered_limit) : "—"}</div>
        </div>
      </div>

      <ul className="reasons-list">
        {offer.reasons.map((r) => (
          <li key={r}>{r.replace(/_/g, " ")}</li>
        ))}
      </ul>
    </div>
  );
}
