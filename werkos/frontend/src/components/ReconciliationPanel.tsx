import { useState } from "react";
import type { Invoice } from "../types";
import { api } from "../api";

const eur = (n: number) => n.toLocaleString("de-DE", { style: "currency", currency: "EUR" });

interface Props {
  companyId: number;
  queue: Invoice[];
  onReconciled: (invoiceId: number) => void;
}

export function ReconciliationPanel({ companyId, queue, onReconciled }: Props) {
  const [pending, setPending] = useState<number | null>(null);

  if (queue.length === 0) {
    return <div className="empty-state">Keine offenen Abstimmungen — alle manuellen Überweisungen sind zugeordnet.</div>;
  }

  const handleReconcile = async (invoiceId: number) => {
    setPending(invoiceId);
    try {
      await api.reconcile(companyId, invoiceId);
      onReconciled(invoiceId);
    } finally {
      setPending(null);
    }
  };

  return (
    <table className="data">
      <thead>
        <tr>
          <th>Nr.</th>
          <th>Kunde</th>
          <th>Bezahlt am</th>
          <th>Betrag</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        {queue.map((inv) => (
          <tr key={inv.id}>
            <td className="mono">{inv.number}</td>
            <td>{inv.customer.name}</td>
            <td className="mono">{inv.paid_date}</td>
            <td className="mono">{eur(inv.amount)}</td>
            <td>
              <button className="btn" disabled={pending === inv.id} onClick={() => handleReconcile(inv.id)}>
                {pending === inv.id ? "…" : "Abgleichen"}
              </button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
