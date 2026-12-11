import type { Project } from "../api/client";

function buildProjectSvg(_slug: string, name: string): string {
  if (name) {
    const letter = name.trim().charAt(0).toUpperCase() || "P";
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="8" fill="#0f766e"/>
      <text x="16" y="22" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#ffffff">${letter}</text>
    </svg>`;
  }
  // Default POC Lab emblem
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
    <defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#6366f1"/><stop offset="100%" stop-color="#38bdf8"/></linearGradient></defs>
    <rect width="32" height="32" rx="8" fill="url(#g)"/>
    <text x="16" y="22" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#ffffff">E</text>
  </svg>`;
}

export function getProjectIconDataUrl(project: Project | null): string {
  const svg = project ? buildProjectSvg(project.slug, project.name) : buildProjectSvg("", "");
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

export function updateBrowserTabIdentity(project: Project | null, sectionLabel: string): void {
  document.title = project ? `${project.name} · ${sectionLabel} — POC Lab` : `${sectionLabel} — Universal POC Lab`;
  let link = document.querySelector<HTMLLinkElement>("link[rel='icon']");
  if (!link) {
    link = document.createElement("link");
    link.rel = "icon";
    document.head.appendChild(link);
  }
  link.type = "image/svg+xml";
  link.href = getProjectIconDataUrl(project);
}
