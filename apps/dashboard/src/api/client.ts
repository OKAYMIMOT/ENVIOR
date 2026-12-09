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

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export async function fetchProjects(): Promise<Project[]> {
  const res = await fetch(`${API_BASE}/api/v1/projects`);
  if (!res.ok) throw new Error(`Failed to fetch projects: ${res.status}`);
  return res.json() as Promise<Project[]>;
}

export interface AuditEvent {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  resource_id: string;
  created_at: string;
}

export async function fetchEnvironments(): Promise<Environment[]> {
  const res = await fetch(`${API_BASE}/api/v1/environments`);
  if (!res.ok) throw new Error(`Failed to fetch environments: ${res.status}`);
  return res.json() as Promise<Environment[]>;
}

export async function transitionEnvironmentState(
  environmentId: string,
  state: string,
): Promise<Environment> {
  const res = await fetch(`${API_BASE}/api/v1/environments/${environmentId}/state`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ state }),
  });
  if (!res.ok) throw new Error(`Failed to transition environment: ${res.status}`);
  return res.json() as Promise<Environment>;
}

export async function fetchAuditEvents(): Promise<AuditEvent[]> {
  const res = await fetch(`${API_BASE}/api/v1/audit-events`);
  if (!res.ok) throw new Error(`Failed to fetch audit events: ${res.status}`);
  return res.json() as Promise<AuditEvent[]>;
}
