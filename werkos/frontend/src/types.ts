export interface Company {
  id: number;
  name: string;
  trade: string;
  city: string;
  employees: number;
  onboarded_at: string;
  is_acquired_base: boolean;
}

export interface Customer {
  id: number;
  name: string;
  type: string;
}

export interface Job {
  id: number;
  title: string;
  scheduled_date: string;
  completed: boolean;
  customer: Customer;
}

export interface Invoice {
  id: number;
  number: string;
  issued_date: string;
  due_date: string;
  amount: number;
  status: string;
  payment_method: string | null;
  paid_date: string | null;
  is_xrechnung: boolean;
  reconciled: boolean;
  customer: Customer;
}

export interface Tripwire {
  key: string;
  label: string;
  value: number;
  threshold: number;
  unit: string;
  status: "green" | "amber" | "red";
  detail: string;
}

export interface DashboardSummary {
  company: Company;
  open_invoice_total: number;
  overdue_invoice_total: number;
  paid_last_30d: number;
  reconciliation_queue: number;
  tripwires: Tripwire[];
}

export interface ForecastWeek {
  week_start: string;
  expected_inflow: number;
  low: number;
  high: number;
}

export interface Forecast {
  company_id: number;
  generated_at: string;
  weeks: ForecastWeek[];
  dso_days: number;
  volatility: number;
  customer_concentration: number;
}

export interface FinancingOffer {
  company_id: number;
  generated_at: string;
  risk_score: number;
  tier: "Eligible" | "Watch" | "Decline" | "Ineligible";
  advance_rate: number | null;
  fee_bps: number | null;
  offered_limit: number | null;
  reasons: string[];
}
