import type { Edge, Node, Viewport } from "@xyflow/react";
import { clearAuthSession, getAuthSession, notifyUnauthorized, type AuthSession } from "./auth";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getAuthSession()?.access_token;
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    let message = text || res.statusText;
    try {
      const payload = JSON.parse(text) as { detail?: string | { msg?: string }[] };
      if (typeof payload.detail === "string") message = payload.detail;
      if (Array.isArray(payload.detail)) {
        message = payload.detail.map((item) => item.msg || "ورودی نامعتبر").join("، ");
      }
    } catch {
      // Keep the response body as the most useful available error message.
    }
    if (res.status === 401 && path !== "/api/auth/login") {
      clearAuthSession();
      notifyUnauthorized(message);
    }
    throw new Error(message);
  }
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json();
  return res as unknown as T;
}

export type ReferenceMetadata = {
  id: string;
  adapter_id?: string | null;
  title_fa: string;
  title_en: string;
  publisher: string;
  edition: string;
  year: number;
  scope: string;
  source_url?: string | null;
  access: string;
  implementation_status: string;
  verification_status: string;
  notes_fa?: string;
};

export type Standard = {
  id: string;
  name_fa: string;
  name_en: string;
  maturity: string;
  reference?: ReferenceMetadata | null;
};

export type Project = {
  id: number;
  owner_id?: number | null;
  created_at?: string;
  updated_at?: string;
  name: string;
  description: string;
  capacity_m3_d: number;
  bod_mg_l: number;
  cod_mg_l: number;
  tss_mg_l: number;
  tn_mg_l: number;
  tp_mg_l: number;
  temperature_c: number;
  effluent_bod_mg_l: number;
  effluent_tss_mg_l: number;
  standard_id: string;
  peak_factor?: number;
  q_min_factor?: number;
  temperature_summer_c?: number | null;
  temperature_winter_c?: number | null;
  elevation_m?: number;
  vss_mg_l?: number | null;
  nh4_mg_l?: number | null;
  alkalinity_mg_l?: number | null;
  effluent_tn_mg_l?: number | null;
  effluent_tp_mg_l?: number | null;
  effluent_nh4_mg_l?: number | null;
  unit_params?: Record<string, Record<string, unknown>>;
};


export type AdminUser = {
  id: number;
  username: string;
  email: string | null;
  full_name: string;
  role: "admin" | "engineer" | "viewer";
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
  updated_at: string;
  last_login_at: string | null;
  project_count: number;
};

export type AdminProject = {
  id: number;
  name: string;
  capacity_m3_d: number;
  standard_id: string;
  owner_id: number | null;
  owner_username: string | null;
  member_count: number;
  updated_at: string;
};

export type ProjectMember = {
  user_id: number;
  username: string;
  full_name: string;
  role: "editor" | "viewer";
  created_at: string;
};

export type Flowsheet = {
  project_id: number;
  nodes: Node[];
  edges: Edge[];
  viewport: Viewport | Record<string, unknown>;
};

export type FormulaTrace = {
  unit_type?: string;
  formula_id: string;
  name: string;
  equation?: string;
  reference?: string;
  edition?: string;
  assumptions?: string;
  outputs?: unknown;
  status?: string;
};

export type DesignRun = {
  id: number;
  standard_id: string;
  status: string;
  message: string;
  unit_results: Record<string, Record<string, unknown>>;
  traces: FormulaTrace[];
  mass_balance?: Record<string, unknown>;
  input_hash?: string;
  created_at?: string;
};

export type DesignKind = "plant" | "network";

export type QtoItem = {
  id?: number;
  code: string;
  description: string;
  quantity: number;
  unit: string;
  source_unit: string;
};

export type BoqLine = {
  id?: number;
  price_book_code: string;
  description: string;
  quantity: number;
  unit: string;
  unit_price: number;
  total_price: number;
};

export type UnitCatalogItem = {
  unitType: string;
  labelFa: string;
  labelEn: string;
};

export type ParamField = {
  key: string;
  label_fa: string;
  label_en: string;
  unit: string;
  dtype: string;
  group: string;
  default: unknown;
  min?: number;
  max?: number;
  options?: string[];
  description_fa?: string;
  editable?: boolean;
};

export type FormulaGuide = {
  name_fa: string;
  equation: string;
  meaning_fa: string;
  variables_fa?: string;
};

export type UnitGuide = {
  summary_fa: string;
  purpose_fa: string;
  how_it_works_fa: string;
  when_to_use_fa?: string;
  standards_note_fa?: string;
  tips_fa: string[];
  safety_fa?: string[];
  formulas: FormulaGuide[];
};

export type UnitSchema = {
  standard_id: string;
  unit_type: string;
  label_fa: string;
  label_en: string;
  maturity: string;
  inputs: ParamField[];
  outputs: { key: string; label_fa: string; label_en: string; unit: string; group: string }[];
  guide: UnitGuide;
};

export type Revision = {
  id: number; project_id: number; title: string; actor: string; created_at: string;
  content_hash: string; status: "draft" | "in_review" | "approved" | "changes_requested";
  source_revision_id: number | null; submitted_at: string | null; reviewed_at: string | null;
  reviewer: string | null; review_note: string; is_current: boolean;
  snapshot?: {schema_version: number; basis: Record<string, unknown>; flowsheet: unknown; network: unknown};
};
export type AuditEvent = {id: number; project_id: number | null; actor: string; action: string; details: Record<string, unknown>; created_at: string};

export const api = {
  revisions: (id: number, before?: number) => request<Revision[]>(`/api/projects/${id}/revisions?limit=50${before ? "&before=" + before : ""}`),
  revision: (id: number, rev: number) => request<Revision>(`/api/projects/${id}/revisions/${rev}`),
  createRevision: (id: number, title: string) => request<Revision>(`/api/projects/${id}/revisions`, {method: "POST", body: JSON.stringify({title})}),
  restoreRevision: (id: number, rev: number) => request<Revision>(`/api/projects/${id}/revisions/${rev}/restore`, {method: "POST"}),
  submitRevision: (id: number, rev: number) => request<Revision>(`/api/projects/${id}/revisions/${rev}/submit`, {method: "POST"}),
  reviewRevision: (id: number, rev: number, decision: "approved" | "changes_requested", note: string) => request<Revision>(`/api/projects/${id}/revisions/${rev}/decision`, {method: "POST", body: JSON.stringify({decision,note})}),
  auditEvents: (id?: number, before?: number) => request<AuditEvent[]>(`${id == null ? "/api/admin/audit" : "/api/projects/" + id + "/audit"}?limit=100${before ? "&before=" + before : ""}`),
  health: () => request<{ status: string }>("/health"),
  login: (username: string, password: string) =>
    request<AuthSession>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  me: () => request<{ user_id: number | null; username: string; email: string | null; role: string; full_name: string; must_change_password: boolean }>("/api/auth/me"),
  changePassword: (current_password: string, new_password: string) =>
    request<{ status: string; must_change_password: boolean; access_token: string; token_type: string }>("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password, new_password }),
    }),
  adminUsers: () => request<AdminUser[]>("/api/admin/users"),
  createUser: (body: { username: string; full_name: string; email?: string | null; role: "admin" | "engineer" | "viewer"; password: string }) =>
    request<AdminUser>("/api/admin/users", { method: "POST", body: JSON.stringify(body) }),
  updateUser: (id: number, body: Partial<Pick<AdminUser, "full_name" | "email" | "role" | "is_active">>) =>
    request<AdminUser>(`/api/admin/users/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  resetUserPassword: (id: number, new_password: string) =>
    request<{ status: string; must_change_password: boolean }>(`/api/admin/users/${id}/reset-password`, {
      method: "POST", body: JSON.stringify({ new_password }),
    }),
  adminProjects: () => request<AdminProject[]>("/api/admin/projects"),
  projectMembers: (projectId: number) => request<ProjectMember[]>(`/api/admin/projects/${projectId}/members`),
  setProjectMember: (projectId: number, userId: number, role: "editor" | "viewer") =>
    request<{ project_id: number; user_id: number; username: string; full_name: string; role: string }>(
      `/api/admin/projects/${projectId}/members/${userId}`, { method: "PUT", body: JSON.stringify({ role }) },
    ),
  removeProjectMember: (projectId: number, userId: number) =>
    request<void>(`/api/admin/projects/${projectId}/members/${userId}`, { method: "DELETE" }),
  standards: () => request<Standard[]>("/api/standards"),
  standardReferences: () => request<ReferenceMetadata[]>("/api/standards/references"),
  unitCatalog: () => request<UnitCatalogItem[]>("/api/unit-catalog"),
  networkUnitCatalog: () => request<UnitCatalogItem[]>("/api/network-unit-catalog"),
  unitSchema: (standardId: string, unitType: string) =>
    request<UnitSchema>(`/api/standards/${standardId}/units/${unitType}/schema`),
  listProjects: () => request<Project[]>("/api/projects"),
  createProject: (body: Partial<Project> & { name: string }) =>
    request<Project>("/api/projects", { method: "POST", body: JSON.stringify(body) }),
  getProject: (id: number) => request<Project>(`/api/projects/${id}`),
  projectPermissions: (id: number) => request<{ project_id: number; role: "admin" | "owner" | "editor" | "viewer"; can_edit: boolean }>(`/api/projects/${id}/permissions`),
  updateProject: (id: number, body: Partial<Project>) =>
    request<Project>(`/api/projects/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  updateUnitParams: (id: number, unitType: string, params: Record<string, unknown>, nodeId?: string) =>
    request<Project>(`/api/projects/${id}/unit-params/${unitType}`, {
      method: "PUT",
      body: JSON.stringify({ unit_type: unitType, params, ...(nodeId ? { node_id: nodeId } : {}) }),
    }),
  getFlowsheet: (id: number) => request<Flowsheet>(`/api/projects/${id}/flowsheet`),
  saveFlowsheet: (id: number, body: { nodes: Node[]; edges: Edge[]; viewport: Viewport | Record<string, unknown> }) =>
    request<Flowsheet>(`/api/projects/${id}/flowsheet`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  getNetwork: (id: number) => request<Flowsheet>(`/api/projects/${id}/network`),
  saveNetwork: (id: number, body: { nodes: Node[]; edges: Edge[]; viewport: Viewport | Record<string, unknown> }) =>
    request<Flowsheet>(`/api/projects/${id}/network`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  runDesign: (id: number) =>
    request<DesignRun>(`/api/projects/${id}/design-runs`, { method: "POST" }),
  runNetworkDesign: (id: number) =>
    request<DesignRun>(`/api/projects/${id}/network/design-runs`, { method: "POST" }),
  latestDesign: (id: number, kind: DesignKind = "plant") =>
    request<DesignRun>(`/api/projects/${id}/design-runs/latest?kind=${kind}`),
  runQto: (id: number, kind: DesignKind, designRunId?: number) =>
    request<QtoItem[]>(`/api/projects/${id}/qto?kind=${kind}${designRunId ? `&design_run_id=${designRunId}` : ""}`, { method: "POST" }),
  runEstimate: (id: number, kind: DesignKind, designRunId?: number) =>
    request<BoqLine[]>(`/api/projects/${id}/estimate?kind=${kind}${designRunId ? `&design_run_id=${designRunId}` : ""}`, { method: "POST" }),
  downloadReport: async (id: number, format: "pdf" | "excel", kind: DesignKind, designRunId: number) => {
    const response = await request<Response>(
      `/api/projects/${id}/reports/${format}?kind=${kind}&design_run_id=${designRunId}`,
    );
    return response.blob();
  },
  pdfUrl: (id: number, kind: DesignKind = "plant", designRunId?: number) =>
    `${API_BASE}/api/projects/${id}/reports/pdf?kind=${kind}${designRunId ? `&design_run_id=${designRunId}` : ""}`,
  excelUrl: (id: number, kind: DesignKind = "plant", designRunId?: number) =>
    `${API_BASE}/api/projects/${id}/reports/excel?kind=${kind}${designRunId ? `&design_run_id=${designRunId}` : ""}`,
};
