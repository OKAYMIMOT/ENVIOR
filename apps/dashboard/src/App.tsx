import { useEffect, useState } from "react";
import {
  AuditEvent,
  Environment,
  Project,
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

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 960, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>Universal POC Lab</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <section>
        <h2>Projects ({projects.length})</h2>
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
