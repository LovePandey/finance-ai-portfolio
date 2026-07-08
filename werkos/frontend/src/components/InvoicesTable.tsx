import type { Invoice } from "../types";

const eur = (n: number) => n.toLocaleString("de-DE", { style: "currency", currency: "EUR" });

const STATUS_LABEL: Record<string, string> = {
  paid: "Bezahlt",
  sent: "Versendet",
  overdue: "Überfällig",
  disputed: "Reklamiert",
  draft: "Entwurf",
};

const METHOD_LABEL: Record<string, string> = {
  pay_by_bank: "Pay-by-Bank",
  manual_transfer: "Überweisung",
};

export function InvoicesTable({ invoices }: { invoices: Invoice[] }) {
  if (invoices.length === 0) return <div className="empty-state">Keine Rechnungen.</div>;
  return (
    <table className="data">
      <thead>
        <tr>
          <th>Nr.</th>
          <th>Kunde</th>
          <th>Fällig</th>
          <th>Betrag</th>
          <th>Status</th>
          <th>Zahlweg</th>
        </tr>
      </thead>
      <tbody>
        {invoices.slice(0, 14).map((inv) => (
          <tr key={inv.id}>
            <td className="mono">{inv.number}</td>
            <td>{inv.customer.name}</td>
            <td className="mono">{inv.due_date}</td>
            <td className="mono">{eur(inv.amount)}</td>
            <td>
              <span className={`badge ${inv.status}`}>{STATUS_LABEL[inv.status] ?? inv.status}</span>
            </td>
            <td className="mono">{inv.payment_method ? METHOD_LABEL[inv.payment_method] : "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
