import { useCallback, useEffect, useState } from "react";
import { createBuild, destroyBuild, listBuilds, type BuildPreview } from "../api/client";

const SAMPLE_BUILD = {
  template: "web-application",
  stack: "static",
  port: 8080,
  health_check_path: "/index.html",
  preview_ttl_minutes: 30,
};

function minutesLeft(expires: string): number {
  return Math.max(0, Math.round((new Date(expires).getTime() - Date.now()) / 60000));
}

export function PreviewsView({
  onNotify,
  onError,
}: {
  onNotify: (msg: string) => void;
  onError: (msg: string) => void;
}) {
  const [previews, setPreviews] = useState<BuildPreview[]>([]);
  const [projectId, setProjectId] = useState("my-new-product");
  const [stack, setStack] = useState("static");
  const [port, setPort] = useState(8080);
  const [health, setHealth] = useState("/index.html");
  const [ttl, setTtl] = useState(30);
  const [live, setLive] = useState(false);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setPreviews(await listBuilds());
    } catch (e) {
      onError(String(e));
    }
  }, [onError]);

  useEffect(() => {
    void refresh();
    const t = setInterval(() => void refresh(), 5000);
    return () => clearInterval(t);
  }, [refresh]);

  const submit = async () => {
    setBusy(true);
    try {
      const manifest = {
        schema_version: "1.0",
        project: { id: projectId, name: projectId, owner_team: "platform-team" },
        runtime: { provider: "aws", orchestrator: "ecs", deployment_file: "docker-compose.yml" },
        environment: { type: "sandbox", region: "us-west-2", isolation: "standard" },
        services: [{ name: "app", type: "container" }],
        network: { public_ingress: false, outbound_policy: "restricted", project_isolation: true },
        resources: { cpu_limit: 1, memory_limit: 512, storage_limit_gb: 1 },
        lifecycle: { auto_stop: true, backup_enabled: false, retention_days: 1 },
        build: { ...SAMPLE_BUILD, stack, port, health_check_path: health, preview_ttl_minutes: ttl },
      };
      const p = await createBuild(manifest, live);
      onNotify(`Preview ${p.preview_id} ${p.dry_run ? "simulated (dry-run)" : "started"}.`);
      await refresh();
    } catch (e) {
      onError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const remove = async (id: string) => {
    try {
      await destroyBuild(id);
      onNotify(`Preview ${id} destroyed.`);
      await refresh();
    } catch (e) {
      onError(String(e));
    }
  };

  return (
    <section>
      <h2>Ephemeral Previews</h2>
      <div className="card" style={{ display: "grid", gap: 8, maxWidth: 520 }}>
        <label>
          Project id
          <input value={projectId} onChange={(e) => setProjectId(e.target.value)} />
        </label>
        <label>
          Stack
          <select value={stack} onChange={(e) => setStack(e.target.value)}>
            <option value="static">static</option>
            <option value="python">python</option>
            <option value="node">node</option>
          </select>
        </label>
        <label>
          Port
          <input type="number" value={port} onChange={(e) => setPort(Number(e.target.value))} />
        </label>
        <label>
          Health path
          <input value={health} onChange={(e) => setHealth(e.target.value)} />
        </label>
        <label>
          TTL (minutes, max 60)
          <input type="number" min={5} max={60} value={ttl} onChange={(e) => setTtl(Math.min(60, Number(e.target.value)))} />
        </label>
        <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <input type="checkbox" checked={live} onChange={(e) => setLive(e.target.checked)} />
          Deploy live to AWS ECS (opt-in; max 2 active previews)
        </label>
        <button disabled={busy} onClick={() => void submit()}>
          {busy ? "Building…" : "Build preview"}
        </button>
      </div>

      <table className="table" style={{ marginTop: 16, width: "100%" }}>
        <thead>
          <tr>
            <th>Preview</th>
            <th>URL</th>
            <th>Mode</th>
            <th>Expires in</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {previews.length === 0 && (
            <tr>
              <td colSpan={5}>No active previews.</td>
            </tr>
          )}
          {previews.map((p) => (
            <tr key={p.preview_id}>
              <td>{p.preview_id}</td>
              <td>
                <a href={p.url} target="_blank" rel="noreferrer">
                  {p.url}
                </a>
              </td>
              <td>{p.dry_run ? "dry-run" : "live"}</td>
              <td>{minutesLeft(p.expires_at)} min</td>
              <td>
                <button onClick={() => void remove(p.preview_id)}>Destroy</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
