import { FormEvent, useEffect, useState } from "react";
import { Environment, Project, createProject, fetchEnvironments, fetchProjects } from "./api/client";

export function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [environments, setEnvironments] = useState<Environment[]>([]);
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [ownerTeam, setOwnerTeam] = useState("platform-team");
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    Promise.all([fetchProjects(), fetchEnvironments()])
      .then(([p, e]) => {
        setProjects(p);
        setEnvironments(e);
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load control plane data");
      });
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateProject = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await createProject({ slug, name, owner_team: ownerTeam });
      setSlug("");
      setName("");
      loadData();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    }
  };

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", maxWidth: 960, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>Universal POC Lab</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}

      <form onSubmit={handleCreateProject} style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem" }}>
        <input placeholder="slug (e.g. harborlight)" value={slug} onChange={(e) => setSlug(e.target.value)} required />
        <input placeholder="Project Name" value={name} onChange={(e) => setName(e.target.value)} required />
        <input placeholder="Owner Team" value={ownerTeam} onChange={(e) => setOwnerTeam(e.target.value)} required />
        <button type="submit">Create Project</button>
      </form>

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
