import type { Job } from "../types";

export function JobsTable({ jobs }: { jobs: Job[] }) {
  if (jobs.length === 0) return <div className="empty-state">Keine Aufträge.</div>;
  return (
    <table className="data">
      <thead>
        <tr>
          <th>Datum</th>
          <th>Auftrag</th>
          <th>Kunde</th>
        </tr>
      </thead>
      <tbody>
        {jobs.slice(0, 12).map((j) => (
          <tr key={j.id}>
            <td className="mono">{j.scheduled_date}</td>
            <td>{j.title}</td>
            <td>{j.customer.name}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
