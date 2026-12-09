import { useEffect, useState } from "react";
import {
  AuditEvent,
  Environment,
  Project,
  createEnvironment,
  createProject,
  dispatchEnvironmentJob,
  fetchAuditEvents,
  fetchEnvironments,
  fetchProjects,
  transitionEnvironmentState,
} from "./api/client";

const NEXT_STATE: Record<string, string> = {
  REQUESTED: "VALIDATING",
  VALIDATING: "QUEUED",
  QUEUED: "PROVISIONING",
  PROVISIONING: "CONFIGURING",
  CONFIGURING: "DEPLOYING",
  DEPLOYING: "HEALTH_CHECK",
  HEALTH_CHECK: "READY",
};

export function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [environments, setEnvironments] = useState<Environment[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [slug, setSlug] = useState("");
  const [projName, setProjName] = useState("");
  const [ownerTeam, setOwnerTeam] = useState("platform");
  const [envName, setEnvName] = useState("");
  const [selectedProjectId, setSelectedProjectId] = useState("");

  const loadAll = () => {
    Promise.all([fetchProjects(), fetchEnvironments(), fetchAuditEvents()])
      .then(([p, e, a]) => {
        setProjects(p);
        setEnvironments(e);
        setAuditEvents(a);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load control plane data");
      });
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAdvance = async (env: Environment) => {
    const next = NEXT_STATE[env.state];
    if (!next) return;
    try {
      await transitionEnvironmentState(env.id, next);
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to transition environment");
    }
  };

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!slug.trim() || !projName.trim()) return;
    try {
      await createProject({ slug: slug.trim(), name: projName.trim(), owner_team: ownerTeam.trim() });
      setSlug("");
      setProjName("");
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    }
  };

  const handleCreateEnvironment = async (e: React.FormEvent) => {
    e.preventDefault();
    const projectId = selectedProjectId || projects[0]?.id;
    if (!projectId || !envName.trim()) return;
    try {
      await createEnvironment({ project_id: projectId, name: envName.trim() });
      setEnvName("");
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create environment");
    }
  };

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 960, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>Universal POC Lab</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <section>
        <h2>Projects ({projects.length})</h2>
        <form onSubmit={(e) => void handleCreateProject(e)} style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <input placeholder="slug" value={slug} onChange={(e) => setSlug(e.target.value)} />
          <input placeholder="name" value={projName} onChange={(e) => setProjName(e.target.value)} />
          <input placeholder="owner_team" value={ownerTeam} onChange={(e) => setOwnerTeam(e.target.value)} />
          <button type="submit">Create Project</button>
        </form>
        <ul>
          {projects.map((p) => (
            <li key={p.id}>
              <strong>{p.name}</strong> ({p.slug}) — {p.owner_team}
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Environments ({environments.length})</h2>
        <form onSubmit={(e) => void handleCreateEnvironment(e)} style={{ display: "flex", gap: 8, marginBottom: 12 }}>
          <select value={selectedProjectId || projects[0]?.id || ""} onChange={(e) => setSelectedProjectId(e.target.value)}>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          <input placeholder="env name" value={envName} onChange={(e) => setEnvName(e.target.value)} />
          <button type="submit" disabled={projects.length === 0}>Create Environment</button>
        </form>
        <ul>
          {environments.map((e) => (
            <li key={e.id}>
              <strong>{e.name}</strong> [{e.env_type} / {e.region}] — <code>{e.state}</code>
              {NEXT_STATE[e.state] && (
                <button
                  type="button"
                  onClick={() => void handleAdvance(e)}
                  style={{ marginLeft: 8 }}
                >
                  Advance to {NEXT_STATE[e.state]}
                </button>
              )}
              <button
                type="button"
                onClick={() => void dispatchEnvironmentJob(e.id, "testing").then(() => fetchAuditEvents().then(setAuditEvents))}
                style={{ marginLeft: 8 }}
              >
                Run Test
              </button>
              <button
                type="button"
                onClick={() => void dispatchEnvironmentJob(e.id, "simulation").then(() => fetchAuditEvents().then(setAuditEvents))}
                style={{ marginLeft: 4 }}
              >
                Simulate
              </button>
              <button
                type="button"
                onClick={() => void dispatchEnvironmentJob(e.id, "reporting").then(() => fetchAuditEvents().then(setAuditEvents))}
                style={{ marginLeft: 4 }}
              >
                Report
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Audit Events ({auditEvents.length})</h2>
        <ul>
          {auditEvents.slice(0, 10).map((a) => (
            <li key={a.id}>
              <code>{a.action}</code> on {a.resource_type} ({a.resource_id}) by {a.actor}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
