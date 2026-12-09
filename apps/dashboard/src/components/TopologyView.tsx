import { Activity, Cpu, Database, Globe, Layers, ShieldAlert, ShieldCheck, Zap } from "lucide-react";
import type { Environment, SimulationRun } from "../api/client";

export function EnvironmentTopology({ env, projectName }: { env: Environment; projectName: string }) {
  const isReady = env.state === "READY";
  const nodeClass = isReady ? "healthy" : env.state === "FAILED" ? "critical" : "warn";

  return (
    <div className="topology-canvas">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16, flexWrap: "wrap", gap: 8 }}>
        <div>
          <strong style={{ fontSize: 14 }}>Service Topology — {env.name}</strong>
          <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
            Project: {projectName} · Isolation: Dedicated VPC Sandbox ({env.region})
          </div>
        </div>
        <span className={`badge ${isReady ? "badge-emerald" : "badge-amber"}`}>
          {isReady ? <ShieldCheck size={12} /> : <Activity size={12} />} {env.state}
        </span>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 14, flexWrap: "wrap", justifyContent: "space-between" }}>
        <div className={`topo-node ${nodeClass}`}>
          <Globe size={16} color="var(--sky)" />
          <div style={{ fontWeight: 600, fontSize: 13, marginTop: 4 }}>Internet / ALB</div>
          <div style={{ fontSize: 11, color: "var(--text-muted)" }}>TLS + Path Rules</div>
        </div>

        <span style={{ color: "var(--text-muted)", fontSize: 18 }}>→</span>

        <div className={`topo-node ${nodeClass}`}>
          <Layers size={16} color="var(--accent)" />
          <div style={{ fontWeight: 600, fontSize: 13, marginTop: 4 }}>FastAPI Control</div>
          <div style={{ fontSize: 11, color: "var(--text-muted)" }}>ECS Fargate · 256 CPU</div>
        </div>

        <span style={{ color: "var(--text-muted)", fontSize: 18 }}>→</span>

        <div className={`topo-node ${nodeClass}`}>
          <Cpu size={16} color="var(--emerald)" />
          <div style={{ fontWeight: 600, fontSize: 13, marginTop: 4 }}>Isolated Workers</div>
          <div style={{ fontSize: 11, color: "var(--text-muted)" }}>SQS + Test/Sim Engine</div>
        </div>

        <span style={{ color: "var(--text-muted)", fontSize: 18 }}>→</span>

        <div className={`topo-node ${nodeClass}`}>
          <Database size={16} color="var(--amber)" />
          <div style={{ fontWeight: 600, fontSize: 13, marginTop: 4 }}>RDS PostgreSQL</div>
          <div style={{ fontSize: 11, color: "var(--text-muted)" }}>KMS Encrypted · Private</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 10, marginTop: 18, paddingTop: 14, borderTop: "1px solid var(--border-subtle)" }}>
        <div style={{ fontSize: 12 }}>
          <span style={{ color: "var(--text-muted)" }}>Blast Radius:</span>{" "}
          <strong style={{ color: "var(--emerald)" }}>Contained (Single Sandbox)</strong>
        </div>
        <div style={{ fontSize: 12 }}>
          <span style={{ color: "var(--text-muted)" }}>Network Policy:</span>{" "}
          <strong>Default-Deny Egress</strong>
        </div>
        <div style={{ fontSize: 12 }}>
          <span style={{ color: "var(--text-muted)" }}>Secrets:</span>{" "}
          <strong>AWS Secrets Manager</strong>
        </div>
      </div>
    </div>
  );
}

interface SimStep {
  node: string;
  status: string;
  duration: string;
}

export function SimulationFlowCanvas({ sim }: { sim: SimulationRun }) {
  let steps: SimStep[] = [];
  try {
    steps = JSON.parse(sim.steps_json) as SimStep[];
  } catch {
    steps = [];
  }

  return (
    <div className="topology-canvas">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14, flexWrap: "wrap", gap: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <Zap size={16} color="var(--amber)" />
          <strong style={{ fontSize: 14 }}>{sim.scenario}</strong>
          <span className="badge badge-indigo">{sim.fault_type}</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span className="badge badge-emerald">Resilience {sim.resilience_score}/100</span>
          <span className="badge badge-sky">{sim.status}</span>
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
        {steps.map((s, idx) => (
          <div key={s.node} style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div className={`topo-node ${idx === 1 ? "warn" : "healthy"}`} style={{ minWidth: 130 }}>
              <div style={{ fontSize: 12, fontWeight: 600 }}>{s.node}</div>
              <div style={{ fontSize: 11, color: "var(--emerald)", marginTop: 4 }}>
                {s.status} · {s.duration}
              </div>
            </div>
            {idx < steps.length - 1 && <span style={{ color: "var(--text-muted)" }}>⇢</span>}
          </div>
        ))}
      </div>

      <p style={{ margin: "14px 0 0", fontSize: 13, color: "var(--text-secondary)", display: "flex", alignItems: "center", gap: 6 }}>
        <ShieldAlert size={14} color="var(--sky)" /> {sim.impact_summary}
      </p>
    </div>
  );
}
