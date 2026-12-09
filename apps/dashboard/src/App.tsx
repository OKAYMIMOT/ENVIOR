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

const cardStyle: React.CSSProperties = {
  background: "#111827",
  border: "1px solid #1f2937",
  borderRadius: 10,
  padding: 20,
  marginBottom: 20,
};

const inputStyle: React.CSSProperties = {
  background: "#0f172a",
  color: "#f8fafc",
  border: "1px solid #334155",
  borderRadius: 6,
  padding: "8px 10px",
};

const btnStyle: React.CSSProperties = {
  background: "#2563eb",
  color: "#ffffff",
  border: "none",
  borderRadius: 6,
  padding: "8px 14px",
  cursor: "pointer",
  fontWeight: 600,
};

export function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [environments, setEnvironments] = useState<Environment[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [slug, setSlug] = useState("");
  const [projName, setProjName] = useState("");
  const [ownerTeam, setOwnerTeam] = useState("");
  const [envName, setEnvName] = useState("");
  const [selectedProjectId, setSelectedProjectId] = useState("");

  const loadAll = () => {
    Promise.all([fetchProjects(), fetchEnvironments(), fetchAuditEvents()])
      .then(([p, e, a]) => {
        setProjects(p);
        setEnvironments(e);
        setAuditEvents(a);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load control plane data");
      });
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!selectedProjectId && projects.length > 0) {
      setSelectedProjectId(projects[0].id);
    }
  }, [projects, selectedProjectId]);

  const handleCreateProject = async (ev: React.FormEvent) => {
    ev.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createProject({ slug, name: projName, owner_team: ownerTeam });
      setSlug("");
      setProjName("");
      setNotice("Project registered.");
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    }
  };

  const handleCreateEnv = async (ev: React.FormEvent) => {
    ev.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createEnvironment({ project_id: selectedProjectId, name: envName });
      setEnvName("");
      setNotice("Environment requested.");
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create environment");
    }
  };

  const handleAdvance = async (env: Environment) => {
    const next = NEXT_STATE[env.state];
    if (!next) return;
    setError(null);
    try {
      await transitionEnvironmentState(env.id, next);
      setNotice(`Environment '${env.name}' transitioned to ${next}.`);
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to transition environment");
    }
  };

  const handleJob = async (env: Environment, jobType: "testing" | "simulation" | "reporting") => {
    setError(null);
    try {
      await dispatchEnvironmentJob(env.id, jobType);
      setNotice(`Queued '${jobType}' job for '${env.name}'.`);
      loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : `Failed to queue ${jobType} job`);
    }
  };

  return (
    <div style={{ minHeight: "100vh", background: "#030712", color: "#f9fafb", padding: "32px 20px", fontFamily: "system-ui, sans-serif" }}>
      <main style={{ maxWidth: 980, margin: "0 auto" }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 28 }}>Universal POC Lab</h1>
            <p style={{ margin: "4px 0 0", color: "#9ca3af" }}>Isolated cloud environments, automated testing &amp; audit trail</p>
          </div>
          <span style={{ background: error ? "#7f1d1d" : "#064e3b", color: error ? "#fecaca" : "#a7f3d0", padding: "6px 12px", borderRadius: 999, fontSize: 13, fontWeight: 600 }}>
            {error ? "API Disconnected" : "API Connected"}
          </span>
        </header>

        <section style={{ ...cardStyle, background: "#0f172a", borderColor: "#1e3a8a" }}>
          <strong style={{ display: "block", marginBottom: 6, color: "#93c5fd" }}>Quick Start Guide</strong>
          <ol style={{ margin: 0, paddingLeft: 20, color: "#cbd5e1", lineHeight: 1.6 }}>
            <li><strong>Register a Project</strong> below (e.g. slug: <code>harborlight</code>, name: <code>Harborlight</code>).</li>
            <li><strong>Create an Environment</strong> under that project (e.g. <code>sandbox-1</code>).</li>
            <li><strong>Advance</strong> its lifecycle state to <code>READY</code>, then click <strong>Run Test</strong>, <strong>Simulate</strong>, or <strong>Report</strong>.</li>
          </ol>
        </section>

        {error && <div style={{ background: "#7f1d1d", color: "#fecaca", padding: 12, borderRadius: 8, marginBottom: 16 }}>{error}</div>}
        {notice && <div style={{ background: "#064e3b", color: "#a7f3d0", padding: 12, borderRadius: 8, marginBottom: 16 }}>{notice}</div>}

        <section style={cardStyle}>
          <h2 style={{ marginTop: 0 }}>1. Projects ({projects.length})</h2>
          <form onSubmit={handleCreateProject} style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
            <input style={inputStyle} placeholder="slug (e.g. harborlight)" value={slug} onChange={(e) => setSlug(e.target.value)} required />
            <input style={inputStyle} placeholder="project name" value={projName} onChange={(e) => setProjName(e.target.value)} required />
            <input style={inputStyle} placeholder="owner team (e.g. platform)" value={ownerTeam} onChange={(e) => setOwnerTeam(e.target.value)} required />
            <button style={btnStyle} type="submit">Create Project</button>
          </form>
          {projects.length === 0 ? (
            <p style={{ color: "#9ca3af", margin: 0 }}>No projects yet. Register one above to get started.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 20, lineHeight: 1.8 }}>
              {projects.map((p) => (
                <li key={p.id}>
                  <strong>{p.name}</strong> (<code>{p.slug}</code>) — <span style={{ color: "#9ca3af" }}>{p.owner_team}</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section style={cardStyle}>
          <h2 style={{ marginTop: 0 }}>2. Environments ({environments.length})</h2>
          <p style={{ margin: "0 0 12px", color: "#9ca3af", fontSize: 13 }}>
            Each environment moves through a 15-state lifecycle (<code>REQUESTED</code> → <code>READY</code>). Click <strong>Advance</strong> to step it forward, or run <strong>Test</strong>, <strong>Simulate</strong>, and <strong>Report</strong> jobs.
          </p>
          <form onSubmit={handleCreateEnv} style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
            <select style={inputStyle} value={selectedProjectId} onChange={(e) => setSelectedProjectId(e.target.value)}>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
            <input style={inputStyle} placeholder="env name (e.g. sandbox-1)" value={envName} onChange={(e) => setEnvName(e.target.value)} required />
            <button style={{ ...btnStyle, opacity: projects.length === 0 ? 0.5 : 1 }} type="submit" disabled={projects.length === 0}>Create Environment</button>
          </form>
          {environments.length === 0 ? (
            <p style={{ color: "#9ca3af", margin: 0 }}>No environments yet.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 20, lineHeight: 2.2 }}>
              {environments.map((e) => (
                <li key={e.id}>
                  <strong>{e.name}</strong> <span style={{ color: "#9ca3af" }}>[{e.env_type} / {e.region}]</span> —{" "}
                  <code style={{ background: "#1e293b", padding: "2px 8px", borderRadius: 4, color: e.state === "READY" ? "#34d399" : "#fbbf24" }}>{e.state}</code>
                  {NEXT_STATE[e.state] && (
                    <button type="button" onClick={() => void handleAdvance(e)} style={{ ...btnStyle, marginLeft: 8, padding: "4px 10px", fontSize: 12 }}>
                      Advance → {NEXT_STATE[e.state]}
                    </button>
                  )}
                  <button type="button" onClick={() => void handleJob(e, "testing")} style={{ ...btnStyle, background: "#0f766e", marginLeft: 8, padding: "4px 10px", fontSize: 12 }}>Run Test</button>
                  <button type="button" onClick={() => void handleJob(e, "simulation")} style={{ ...btnStyle, background: "#7c3aed", marginLeft: 4, padding: "4px 10px", fontSize: 12 }}>Simulate</button>
                  <button type="button" onClick={() => void handleJob(e, "reporting")} style={{ ...btnStyle, background: "#b45309", marginLeft: 4, padding: "4px 10px", fontSize: 12 }}>Report</button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section style={cardStyle}>
          <h2 style={{ marginTop: 0 }}>3. Audit Events ({auditEvents.length})</h2>
          <p style={{ margin: "0 0 12px", color: "#9ca3af", fontSize: 13 }}>
            Every project creation, state transition, and worker job is recorded here in real time.{" "}
            <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer" style={{ color: "#60a5fa" }}>
              Open API Docs (Swagger) ↗
            </a>
          </p>
          {auditEvents.length === 0 ? (
            <p style={{ color: "#9ca3af", margin: 0 }}>No audit events recorded yet.</p>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13, textAlign: "left" }}>
                <thead>
                  <tr style={{ borderBottom: "1px solid #1f2937", color: "#9ca3af" }}>
                    <th style={{ padding: "8px 10px" }}>Time</th>
                    <th style={{ padding: "8px 10px" }}>Action</th>
                    <th style={{ padding: "8px 10px" }}>Resource</th>
                    <th style={{ padding: "8px 10px" }}>ID</th>
                    <th style={{ padding: "8px 10px" }}>Actor</th>
                  </tr>
                </thead>
                <tbody>
                  {auditEvents.slice(0, 20).map((a) => (
                    <tr key={a.id} style={{ borderBottom: "1px solid #1f2937" }}>
                      <td style={{ padding: "8px 10px", color: "#9ca3af", whiteSpace: "nowrap" }}>
                        {new Date(a.created_at).toLocaleTimeString()}
                      </td>
                      <td style={{ padding: "8px 10px" }}>
                        <code style={{ background: "#1e293b", color: "#93c5fd", padding: "2px 8px", borderRadius: 4 }}>
                          {a.action}
                        </code>
                      </td>
                      <td style={{ padding: "8px 10px", color: "#d1d5db" }}>{a.resource_type}</td>
                      <td style={{ padding: "8px 10px", color: "#9ca3af", fontFamily: "monospace" }}>
                        {a.resource_id.slice(0, 8)}…
                      </td>
                      <td style={{ padding: "8px 10px", fontWeight: 600 }}>{a.actor}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
