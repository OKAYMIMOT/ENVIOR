import { useEffect, useState } from "react";
import { Environment, Project, fetchEnvironments, fetchProjects } from "./api/client";

export function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [environments, setEnvironments] = useState<Environment[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([fetchProjects(), fetchEnvironments()])
      .then(([p, e]) => {
        setProjects(p);
        setEnvironments(e);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load control plane data");
      });
  }, []);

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
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
