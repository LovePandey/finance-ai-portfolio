import { useEffect, useState, useCallback } from "react";
import { api } from "./api";
import type { Company, DashboardSummary, Job, Invoice, Forecast, FinancingOffer } from "./types";
import { TitleBlock } from "./components/TitleBlock";
import { TripwireBar } from "./components/TripwireBar";
import { KpiRow } from "./components/KpiRow";
import { JobsTable } from "./components/JobsTable";
import { InvoicesTable } from "./components/InvoicesTable";
import { ReconciliationPanel } from "./components/ReconciliationPanel";
import { ForecastChart } from "./components/ForecastChart";
import { FinancingCard } from "./components/FinancingCard";

export default function App() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companyId, setCompanyId] = useState<number | null>(null);

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [queue, setQueue] = useState<Invoice[]>([]);
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [offer, setOffer] = useState<FinancingOffer | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .companies()
      .then((cs) => {
        setCompanies(cs);
        if (cs.length > 0) setCompanyId(cs[0].id);
      })
      .catch(() => setError("Backend nicht erreichbar (http://127.0.0.1:8000)."));
  }, []);

  const loadCompanyData = useCallback((id: number) => {
    setError(null);
    Promise.all([
      api.dashboard(id),
      api.jobs(id),
      api.invoices(id),
      api.reconciliationQueue(id),
      api.forecast(id),
      api.financing(id),
    ])
      .then(([s, j, i, q, f, o]) => {
        setSummary(s);
        setJobs(j);
        setInvoices(i);
        setQueue(q);
        setForecast(f);
        setOffer(o);
      })
      .catch(() => setError("Backend nicht erreichbar (http://127.0.0.1:8000)."));
  }, []);

  useEffect(() => {
    if (companyId !== null) loadCompanyData(companyId);
  }, [companyId, loadCompanyData]);

  const handleReconciled = (invoiceId: number) => {
    setQueue((q) => q.filter((inv) => inv.id !== invoiceId));
    setSummary((s) => (s ? { ...s, reconciliation_queue: Math.max(0, s.reconciliation_queue - 1) } : s));
  };

  if (error) {
    return <div className="error-banner">{error}</div>;
  }

  if (!summary || !forecast || !offer || companyId === null) {
    return <div className="loading">Lade WerkOS Cockpit…</div>;
  }

  return (
    <div className="app-shell">
      <TitleBlock companies={companies} selectedId={companyId} onSelect={setCompanyId} />
      <TripwireBar tripwires={summary.tripwires} />
      <KpiRow summary={summary} />

      <div className="grid-2col">
        <div>
          <div className="panel">
            <div className="panel-header">
              <h2>Aufträge</h2>
              <span className="tag">letzte 12</span>
            </div>
            <div className="panel-body">
              <JobsTable jobs={jobs} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h2>Rechnungen</h2>
              <span className="tag">e-Rechnung / XRechnung-fähig</span>
            </div>
            <div className="panel-body">
              <InvoicesTable invoices={invoices} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h2>Zahlungsabgleich</h2>
              <span className="tag">manuelle Überweisungen</span>
            </div>
            <div className="panel-body">
              <ReconciliationPanel companyId={companyId} queue={queue} onReconciled={handleReconciled} />
            </div>
          </div>
        </div>

        <div>
          <div className="panel">
            <div className="panel-header">
              <h2>Cashflow-Prognose · 13 Wochen</h2>
              <span className="tag">statistisches Modell</span>
            </div>
            <div className="panel-body">
              <ForecastChart forecast={forecast} />
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h2>Finanzierungsangebot</h2>
              <span className="tag">Underwriting</span>
            </div>
            <div className="panel-body">
              <FinancingCard offer={offer} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
