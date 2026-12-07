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

export async function fetchEnvironments(): Promise<Environment[]> {
  const res = await fetch(`${API_BASE}/api/v1/environments`);
  if (!res.ok) throw new Error(`Failed to fetch environments: ${res.status}`);
  return res.json() as Promise<Environment[]>;
}

export async function createProject(payload: {
  slug: string;
  name: string;
  owner_team: string;
}): Promise<Project> {
  const res = await fetch(`${API_BASE}/api/v1/projects`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Failed to create project: ${res.status}`);
  return res.json() as Promise<Project>;
}
