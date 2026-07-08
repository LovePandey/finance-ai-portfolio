import type { Company } from "../types";

interface Props {
  companies: Company[];
  selectedId: number;
  onSelect: (id: number) => void;
}

export function TitleBlock({ companies, selectedId, onSelect }: Props) {
  const company = companies.find((c) => c.id === selectedId);
  const today = new Date().toISOString().slice(0, 10);

  return (
    <div className="din-header">
      <div className="din-title">
        <div className="mark">W</div>
        <div>
          <h1>WERKOS — BETRIEBSCOCKPIT</h1>
          <div className="subtitle">Vertical SaaS + Embedded Finance · Deutsches Handwerk</div>
        </div>
      </div>
      <div className="din-cells">
        <div className="din-cell">
          <label>Mandant</label>
          <select value={selectedId} onChange={(e) => onSelect(Number(e.target.value))}>
            {companies.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
        <div className="din-cell">
          <label>Gewerk</label>
          <div className="value">{company?.trade ?? "—"}</div>
        </div>
        <div className="din-cell">
          <label>Standort</label>
          <div className="value">{company?.city ?? "—"}</div>
        </div>
        <div className="din-cell">
          <label>Mitarbeiter</label>
          <div className="value">{company?.employees ?? "—"}</div>
        </div>
        <div className="din-cell">
          <label>Datum</label>
          <div className="value">{today}</div>
        </div>
        <div className="din-cell">
          <label>Blatt</label>
          <div className="value">01/01</div>
        </div>
      </div>
    </div>
  );
}
