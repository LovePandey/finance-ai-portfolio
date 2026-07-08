import type { Company, Job, Invoice, DashboardSummary, Forecast, FinancingOffer } from "./types";

const BASE = "http://127.0.0.1:8000/api";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json();
}

async function post<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { method: "POST" });
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json();
}

export const api = {
  companies: () => get<Company[]>("/companies"),
  dashboard: (id: number) => get<DashboardSummary>(`/companies/${id}/dashboard`),
  jobs: (id: number) => get<Job[]>(`/companies/${id}/jobs`),
  invoices: (id: number) => get<Invoice[]>(`/companies/${id}/invoices`),
  reconciliationQueue: (id: number) => get<Invoice[]>(`/companies/${id}/reconciliation-queue`),
  reconcile: (companyId: number, invoiceId: number) =>
    post<Invoice>(`/companies/${companyId}/invoices/${invoiceId}/reconcile`),
  forecast: (id: number) => get<Forecast>(`/companies/${id}/forecast`),
  financing: (id: number) => get<FinancingOffer>(`/companies/${id}/financing`),
};
