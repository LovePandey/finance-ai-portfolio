import type { DashboardSummary } from "../types";

const eur = (n: number) => n.toLocaleString("de-DE", { style: "currency", currency: "EUR" });

export function KpiRow({ summary }: { summary: DashboardSummary }) {
  return (
    <div className="kpi-row">
      <div className="kpi-tile">
        <label>Offene Rechnungen</label>
        <div className="value">{eur(summary.open_invoice_total)}</div>
      </div>
      <div className="kpi-tile">
        <label>Überfällig</label>
        <div className={`value ${summary.overdue_invoice_total > 0 ? "alert" : ""}`}>
          {eur(summary.overdue_invoice_total)}
        </div>
      </div>
      <div className="kpi-tile">
        <label>Bezahlt (30 Tage)</label>
        <div className="value">{eur(summary.paid_last_30d)}</div>
      </div>
      <div className="kpi-tile">
        <label>Abstimmung offen</label>
        <div className={`value ${summary.reconciliation_queue > 0 ? "alert" : ""}`}>
          {summary.reconciliation_queue}
        </div>
      </div>
    </div>
  );
}
