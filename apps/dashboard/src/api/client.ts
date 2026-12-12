export interface Project {
  id: string;
  slug: string;
  name: string;
  owner_team: string;
  description: string;
  created_at: string;
}

export interface Environment {
  id: string;
  project_id: string;
  name: string;
  env_type: string;
  region: string;
  state: string;
  created_at: string;
}

export interface AuditEvent {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
}

export interface ProjectTemplate {
  id: string;
  slug: string;
  name: string;
  version: string;
  description: string;
  created_at: string;
}

export interface TestRun {
  id: string;
  project_id: string;
  environment_id: string;
  category: string;
  suite: string;
  status: string;
  passed_count: number;
  failed_count: number;
  duration_ms: number;
  commit_sha: string;
  summary: string;
  logs: string;
  created_at: string;
}

export interface SimulationRun {
  id: string;
  project_id: string;
  environment_id: string;
  scenario: string;
  fault_type: string;
  status: string;
  resilience_score: number;
  impact_summary: string;
  steps_json: string;
  created_at: string;
}

export interface SecurityFinding {
  id: string;
  project_id: string;
  environment_id: string | null;
  severity: string;
  category: string;
  component: string;
  title: string;
  remediation: string;
  status: string;
  created_at: string;
}

export interface ValidationReport {
  id: string;
  project_id: string;
  environment_id: string | null;
  version: string;
  verdict: string;
  readiness_score: number;
  summary: string;
  markdown_body: string;
  created_at: string;
}

export interface AssistantResponse {
  analysis: string;
  recommended_actions: string[];
  risk_level: string;
}

export const API_BASE =
  import.meta.env.VITE_API_BASE_URL ??
  (typeof window !== "undefined" && window.location.port === "5173"
    ? "http://127.0.0.1:8000"
    : "");

const TOKEN_KEY = "envior_api_token";

export function getApiToken(): string {
  try {
    return window.sessionStorage.getItem(TOKEN_KEY) ?? "";
  } catch {
    return "";
  }
}

export function setApiToken(token: string): void {
  try {
    if (token.trim()) {
      window.sessionStorage.setItem(TOKEN_KEY, token.trim());
    } else {
      window.sessionStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // Ignore storage errors in restricted environments
  }
}

const ADMIN_HEADERS = {
  "Content-Type": "application/json",
  "X-User-Role": "platform_admin",
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getApiToken();
  const headers = new Headers(init?.headers);
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${text || res.statusText}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const fetchProjects = () => req<Project[]>("/api/v1/projects");
export const fetchEnvironments = () => req<Environment[]>("/api/v1/environments");
export const fetchAuditEvents = () => req<AuditEvent[]>("/api/v1/audit-events");
export const fetchTemplates = () => req<ProjectTemplate[]>("/api/v1/templates");
export const fetchTestRuns = () => req<TestRun[]>("/api/v1/test-runs");
export const fetchSimulations = () => req<SimulationRun[]>("/api/v1/simulations");
export const fetchSecurityFindings = () => req<SecurityFinding[]>("/api/v1/security-findings");
export const fetchReports = () => req<ValidationReport[]>("/api/v1/reports");

export const createProject = (payload: {
  slug: string;
  name: string;
  owner_team: string;
  description?: string;
}) => req<Project>("/api/v1/projects", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const createEnvironment = (payload: {
  project_id: string;
  name: string;
  env_type?: string;
  region?: string;
}) => req<Environment>("/api/v1/environments", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const transitionEnvironmentState = (environmentId: string, state: string) =>
  req<Environment>(`/api/v1/environments/${environmentId}/state`, {
    method: "PATCH",
    headers: ADMIN_HEADERS,
    body: JSON.stringify({ state }),
  });

export const provisionEnvironmentAll = (environmentId: string) =>
  req<Environment>(`/api/v1/environments/${environmentId}/provision-all`, {
    method: "POST",
    headers: ADMIN_HEADERS,
  });

export const runEnvironmentLifecycle = (
  environmentId: string,
  action: "stop" | "start" | "reset" | "destroy",
) =>
  req<Environment>(`/api/v1/environments/${environmentId}/lifecycle/${action}`, {
    method: "POST",
    headers: ADMIN_HEADERS,
  });

export const createTestRun = (payload: {
  environment_id: string;
  category: string;
  suite: string;
  commit_sha?: string;
}) => req<TestRun>("/api/v1/test-runs", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const createSimulation = (payload: {
  environment_id: string;
  scenario: string;
  fault_type: string;
  target_url?: string | null;
}) => req<SimulationRun>("/api/v1/simulations", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const runRepoSecurityScan = (projectId: string) =>
  req<SecurityFinding[]>(`/api/v1/security-scans/${projectId}`, {
    method: "POST",
    headers: ADMIN_HEADERS,
  });

export const createSecurityFinding = (payload: {
  project_id: string;
  severity: string;
  category: string;
  component: string;
  title: string;
  remediation: string;
}) => req<SecurityFinding>("/api/v1/security-findings", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const updateSecurityFinding = (findingId: string, status: "OPEN" | "RESOLVED") =>
  req<SecurityFinding>(`/api/v1/security-findings/${findingId}`, {
    method: "PATCH",
    headers: ADMIN_HEADERS,
    body: JSON.stringify({ status }),
  });

export const generateReport = (payload: { project_id: string; environment_id?: string | null; version?: string }) =>
  req<ValidationReport>("/api/v1/reports", { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(payload) });

export const askAssistant = (payload: { project_id?: string | null; prompt: string }) =>
  req<AssistantResponse>("/api/v1/assistant/analyze", {
    method: "POST",
    headers: ADMIN_HEADERS,
    body: JSON.stringify(payload),
  });


export interface BuildPreview {
  preview_id: string;
  url: string;
  image_tag: string;
  started_at: string;
  expires_at: string;
  dry_run: boolean;
  files: string[];
}

export const listBuilds = () => req<BuildPreview[]>("/api/v1/builds", { headers: ADMIN_HEADERS });

export interface CatalogComponent {
  id: string;
  source_project: string;
  source_type: string;
  source_ref: string;
  category: string;
  name: string;
  summary: string;
  tags: string[];
  files: string[];
}

export const listCatalogComponents = (q?: string) =>
  req<CatalogComponent[]>(
    q ? `/api/v1/catalog/components?q=${encodeURIComponent(q)}` : "/api/v1/catalog/components",
    { headers: ADMIN_HEADERS }
  );

export const scanCatalogRepos = (paths: string[] = []) =>
  req<CatalogComponent[]>("/api/v1/catalog/scan", {
    method: "POST",
    headers: ADMIN_HEADERS,
    body: JSON.stringify({ paths }),
  });

export const createBuild = (
  manifest: Record<string, unknown>,
  live = false,
  reuseComponents: string[] = []
) =>
  req<BuildPreview>("/api/v1/builds", {
    method: "POST",
    headers: ADMIN_HEADERS,
    body: JSON.stringify({ manifest, live, reuse_components: reuseComponents }),
  });

export const destroyBuild = (previewId: string) =>
  req<void>(`/api/v1/builds/${previewId}`, { method: "DELETE", headers: ADMIN_HEADERS });

export interface RecipeItem {
  id: string;
  name: string;
  description: string;
  required_categories: string[];
  ports: number[];
  env_vars: string[];
}

export const listRecipes = () => req<RecipeItem[]>("/api/v1/catalog/recipes", { headers: ADMIN_HEADERS });

export const resolveRecipes = (recipeIds: string[]) =>
  req<{ recipes: string[]; component_ids: string[]; conflicts: string[]; ok: boolean }>(
    "/api/v1/catalog/recipes/resolve",
    { method: "POST", headers: ADMIN_HEADERS, body: JSON.stringify(recipeIds) }
  );

export const reapExpiredBuilds = () =>
  req<{ reaped: string[]; count: number }>("/api/v1/builds/reap", {
    method: "POST",
    headers: ADMIN_HEADERS,
  });

export const runPurpleTeam = (targetUrl: string, dryRun = true) =>
  req<{ target_url: string; total_scenarios: number; blocked_count: number; all_blocked: boolean }>(
    "/api/v1/simulations/purple-team",
    {
      method: "POST",
      headers: ADMIN_HEADERS,
      body: JSON.stringify({ target_url: targetUrl, dry_run: dryRun }),
    }
  );
