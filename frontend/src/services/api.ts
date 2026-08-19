import axios, { AxiosError } from "axios";
import type { AxiosInstance } from "axios";
import { API_BASE } from "../config";

export interface ApiUser {
  id: number;
  email: string;
  full_name?: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface Profile {
  id: number;
  user_type: string;
  currency_code: string;
  monthly_income_target?: number | null;
  monthly_savings_target?: number | null;
  financial_goal?: string | null;
  risk_tolerance?: string | null;
  created_at: string;
  updated_at: string;
}

export interface Category {
  id: number;
  name: string;
  parent_name?: string | null;
  color?: string | null;
  icon?: string | null;
  is_default: number;
}

export interface Account {
  id: number;
  user_id: number;
  name: string;
  account_type: string;
  institution?: string | null;
  currency: string;
  opening_balance: number;
  current_balance: number;
  created_at: string;
  updated_at: string;
}

export interface Transaction {
  id: number;
  user_id: number;
  account_id?: number | null;
  transaction_date: string;
  description: string;
  amount: number;
  transaction_type: "income" | "expense";
  category?: string | null;
  subcategory?: string | null;
  merchant?: string | null;
  currency: string;
  source: string;
  confidence_score?: number | null;
  classification_method?: string | null;
  is_anomaly: number;
  anomaly_score?: number | null;
  anomaly_reason?: string | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TransactionListResponse {
  items: Transaction[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface DashboardKPI {
  total_income: number;
  total_expenses: number;
  net_cash_flow: number;
  savings_rate: number;
  avg_monthly_income: number;
  avg_monthly_expenses: number;
  current_balance: number;
  burn_rate: number;
  financial_health_score?: number | null;
  runway_months?: number | null;
  tx_count: number;
  window_income?: number;
  window_expenses?: number;
  window_net?: number;
}

export interface DashboardResponse {
  range_start: string;
  range_end: string;
  kpi: DashboardKPI;
  income_vs_expense: Array<{ period: string; income: number; expenses: number; net: number }>;
  expense_breakdown: Array<{ category: string; total: number; tx_count: number; percentage: number }>;
  cash_flow: Array<{ date: string; balance: number; inflow: number; outflow: number }>;
  monthly_trends: Array<{ period: string; income: number; expenses: number; savings: number; savings_rate: number }>;
  category_trends: Array<{ category: string; points: Array<{ period: string; value: number }> }>;
  period_label: string;
  financial_health: { overall_score: number; rating: string; factors: string[]; explanation: string };
  forecast: { horizon_days: number; expected_income: number; expected_expenses: number; expected_savings: number; ending_balance_predicted: number };
}

export interface ForecastResponse {
  horizon_days: number;
  period_start: string;
  period_end: string;
  starting_balance: number;
  expected_income: number;
  expected_expenses: number;
  expected_savings: number;
  ending_balance_predicted: number;
  confidence_lower?: number | null;
  confidence_upper?: number | null;
  runway_months_adjusted?: number | null;
  points: Array<{ date: string; predicted_balance: number; predicted_income: number; predicted_expense: number; lower_bound?: number | null; upper_bound?: number | null }>;
  methodology: string;
  notes: string[];
}

export interface AnomalyDetail {
  id: number;
  transaction_id: number;
  severity: string;
  anomaly_score: number;
  method: string;
  reason: string;
  expected_value?: number | null;
  actual_value?: number | null;
  deviation_factor?: number | null;
  transaction_date?: string | null;
  is_reviewed: number;
  transaction?: Transaction | null;
  detected_at: string;
}

export interface AnomalyListResponse {
  items: AnomalyDetail[];
  total: number;
}

export interface HealthResponse {
  overall_score: number;
  rating: string;
  components: Record<string, { score: number; weight: number; explanation: string }>;
  explanation: string;
  factors: string[];
  computed_at: string;
  period_months: number;
}

export interface ScenarioPublic {
  id: number;
  name: string;
  description?: string | null;
  inputs: Record<string, unknown>;
  results: Record<string, unknown> & {
    base_balance: number; new_balance: number;
    base_savings_rate: number; new_savings_rate: number;
    base_runway_months?: number | null; new_runway_months?: number | null;
    income_delta: number; expense_delta: number; net_delta: number;
    explanation: string; warnings: string[];
  };
  horizon_days: number;
  created_at: string;
  updated_at: string;
}

export interface Recommendation {
  category: string;
  title: string;
  explanation: string;
  impact_estimate: number;
  priority: string;
}

export interface ChatMessage {
  conversation_id: number;
  user_message_id: number;
  assistant_message_id: number;
  intent: string;
  structured?: Record<string, unknown> | null;
  answer: string;
  citations: Array<{ type: string; label: string; detail?: string | null }>;
  provider?: string | null;
  latency_ms: number;
  created_at: string;
}

export interface Report {
  id: number;
  title: string;
  report_type: string;
  period_start: string;
  period_end: string;
  sections: Array<{ heading: string; content: string; data?: unknown; source: string }>;
  pdf_path?: string | null;
  created_at: string;
}

class ApiClient {
  private http: AxiosInstance;
  token: string | null = null;

  constructor() {
    this.http = axios.create({ baseURL: API_BASE });
    this.token = localStorage.getItem("afi.token");
    if (this.token) {
      this.http.defaults.headers.common["Authorization"] = `Bearer ${this.token}`;
    }
    this.http.interceptors.response.use(
      (resp) => resp,
      (err: AxiosError) => {
        if (err.response?.status === 401) {
          this.clearToken();
          // Soft redirect handled by app routing
        }
        return Promise.reject(err);
      }
    );
  }

  setToken(token: string) {
    this.token = token;
    localStorage.setItem("afi.token", token);
    this.http.defaults.headers.common["Authorization"] = `Bearer ${token}`;
  }

  clearToken() {
    this.token = null;
    localStorage.removeItem("afi.token");
    delete this.http.defaults.headers.common["Authorization"];
  }

  // ----- auth -----
  register = (email: string, password: string, full_name?: string) =>
    this.http.post("/auth/register", { email, password, full_name }).then((r) => r.data);

  login = (email: string, password: string) =>
    this.http.post("/auth/login", { email, password }).then((r) => r.data);

  me = () => this.http.get<ApiUser>("/auth/me").then((r) => r.data);

  // ----- profile -----
  getProfile = () => this.http.get<Profile>("/users/profile").then((r) => r.data);
  upsertProfile = (profile: Partial<Profile>) =>
    this.http.post<Profile>("/users/profile", profile).then((r) => r.data);
  patchProfile = (profile: Partial<Profile>) =>
    this.http.patch<Profile>("/users/profile", profile).then((r) => r.data);

  // ----- accounts -----
  listAccounts = () => this.http.get<Account[]>("/accounts").then((r) => r.data);
  createAccount = (payload: Partial<Account>) =>
    this.http.post<Account>("/accounts", payload).then((r) => r.data);
  updateAccount = (id: number, payload: Partial<Account>) =>
    this.http.patch<Account>(`/accounts/${id}`, payload).then((r) => r.data);
  deleteAccount = (id: number) => this.http.delete(`/accounts/${id}`).then((r) => r.data);

  // ----- categories -----
  listCategories = () => this.http.get<Category[]>("/categories").then((r) => r.data);
  createCategory = (payload: Partial<Category>) =>
    this.http.post<Category>("/categories", payload).then((r) => r.data);
  deleteCategory = (id: number) => this.http.delete(`/categories/${id}`).then((r) => r.data);

  // ----- transactions -----
  listTransactions = (params: Record<string, unknown> = {}) =>
    this.http.get<TransactionListResponse>("/transactions", { params }).then((r) => r.data);
  createTransaction = (payload: Partial<Transaction>) =>
    this.http.post<Transaction>("/transactions", payload).then((r) => r.data);
  updateTransaction = (id: number, payload: Partial<Transaction>) =>
    this.http.patch<Transaction>(`/transactions/${id}`, payload).then((r) => r.data);
  deleteTransaction = (id: number) => this.http.delete(`/transactions/${id}`).then((r) => r.data);
  bulkUpdateTransactions = (ids: number[], payload: Partial<Transaction>) =>
    this.http.post<{ updated: number }>("/transactions/bulk-update", { ids, ...payload }).then((r) => r.data);

  // ----- imports -----
  previewCsv = (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return this.http
      .post<{ columns: string[]; sample_rows: Record<string, string>[]; total_rows: number; suggested_mapping: Record<string, unknown> }>(
        "/imports/preview",
        fd
      )
      .then((r) => r.data);
  };
  importCsv = (file: File, mapping: Record<string, unknown>, accountName?: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("mapping", JSON.stringify(mapping));
    if (accountName) fd.append("account_name", accountName);
    return this.http
      .post<{ total_rows: number; imported: number; duplicates: number; invalid: number; income_total: number; expense_total: number; net_flow: number; errors: string[] }>(
        "/imports/csv",
        fd
      )
      .then((r) => r.data);
  };

  // ----- dashboard / analytics -----
  dashboard = (params: Record<string, unknown> = {}) =>
    this.http.get<DashboardResponse>("/dashboard", { params }).then((r) => r.data);
  categoryBreakdown = (params: Record<string, unknown> = {}) =>
    this.http.get<{ items: Array<{ category: string; total: number; tx_count: number; percentage: number }>; total: number }>(
      "/analytics/category-breakdown",
      { params }
    ).then((r) => r.data);
  monthlyTrends = (params: Record<string, unknown> = {}) =>
    this.http.get<{ items: Array<{ period: string; income: number; expenses: number; net: number; savings_rate: number }> }>(
      "/analytics/monthly-trends",
      { params }
    ).then((r) => r.data);
  topMerchants = (params: Record<string, unknown> = {}) =>
    this.http.get<{ items: Array<{ merchant: string; total: number; tx_count: number; avg_per_tx: number }> }>(
      "/analytics/merchants",
      { params }
    ).then((r) => r.data);
  largest = (params: Record<string, unknown> = {}) =>
    this.http.get<{ items: Array<{ id: number; amount: number; description: string; merchant?: string; category?: string; transaction_date: string }> }>(
      "/analytics/largest",
      { params }
    ).then((r) => r.data);
  comparison = (params: Record<string, unknown> = {}) =>
    this.http.get<{
      period_a_label: string;
      period_b_label: string;
      income_diff: number;
      income_diff_pct: number;
      expenses_diff: number;
      expenses_diff_pct: number;
      savings_diff: number;
      top_changes: Array<{ category: string; current_total: number; previous_total: number; delta: number; delta_pct: number }>;
    }>("/analytics/comparison", { params }).then((r) => r.data);

  // ----- forecast / anomalies / risk -----
  forecast = (horizon_days = 30) =>
    this.http.get<ForecastResponse>("/forecast", { params: { horizon_days } }).then((r) => r.data);
  anomalies = (run = false, limit = 50) =>
    this.http.get<AnomalyListResponse>("/anomalies", { params: { run, limit } }).then((r) => r.data);
  reviewAnomaly = (id: number) => this.http.post<{ id: number; is_reviewed: number }>(`/anomalies/${id}/review`).then((r) => r.data);
  health = (period_months = 6) =>
    this.http.get<HealthResponse>("/risk", { params: { period_months } }).then((r) => r.data);

  // ----- scenarios -----
  listScenarios = () => this.http.get<ScenarioPublic[]>("/scenarios").then((r) => r.data);
  simulateScenario = (payload: { name: string; description?: string; inputs: Record<string, unknown>; horizon_days: number }) =>
    this.http.post<ScenarioPublic["results"]>("/scenarios/simulate", payload).then((r) => r.data);
  saveScenario = (payload: { name: string; description?: string; inputs: Record<string, unknown>; horizon_days: number }) =>
    this.http.post<ScenarioPublic>("/scenarios/save", payload).then((r) => r.data);
  deleteScenario = (id: number) => this.http.delete(`/scenarios/${id}`).then((r) => r.data);

  // ----- AI -----
  chat = (message: string, conversation_id?: number) =>
    this.http.post<ChatMessage>("/ai/chat", { message, conversation_id: conversation_id ?? null }).then((r) => r.data);
  recommendations = () =>
    this.http.get<{ items: Recommendation[] }>("/ai/recommendations").then((r) => r.data);
  listConversations = () =>
    this.http.get<{ items: Array<{ id: number; title?: string; created_at: string; updated_at: string }> }>("/ai/conversations").then((r) => r.data);
  listMessages = (id: number) =>
    this.http
      .get<{
        conversation: { id: number; title?: string; created_at: string; updated_at: string };
        items: Array<{ id: number; role: string; content: string; intent?: string; structured_payload?: unknown; sources?: unknown[]; provider?: string; latency_ms?: number; created_at: string }>;
      }>(`/ai/conversations/${id}/messages`).then((r) => r.data);

  // ----- reports -----
  listReports = () => this.http.get<Report[]>("/reports").then((r) => r.data);
  generateReport = (params: { report_type?: string; title?: string; period_start?: string; period_end?: string } = {}) =>
    this.http.post<Report>("/reports", null, { params }).then((r) => r.data);
  getReport = (id: number) => this.http.get<Report>(`/reports/${id}`).then((r) => r.data);
  reportPdfUrl = (id: number) => `${API_BASE}/reports/${id}/pdf`;

  // ----- settings -----
  aiStatus = () => this.http.get<{ provider: string; model: string; available: boolean; message: string }>("/settings/ai-status").then((r) => r.data);
  clearData = () => this.http.post<{ ok: boolean }>("/settings/clear-data").then((r) => r.data);
  loadDemoData = () => this.http.post<{ ok: boolean }>("/settings/load-demo-data").then((r) => r.data);
  resetAll = () => this.http.post<{ ok: boolean }>("/settings/reset-all").then((r) => r.data);
}

export const API = new ApiClient();
