import type { Project } from "../api/client";

function buildProjectSvg(_slug: string, name: string): string {
  if (name) {
    const letter = name.trim().charAt(0).toUpperCase() || "P";
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="8" fill="#6b4226"/>
      <text x="16" y="22" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#ffffff">${letter}</text>
    </svg>`;
  }
  // Default ENVIOR emblem (obsidian black & warm brown border)
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
    <rect width="32" height="32" rx="8" fill="#111111" stroke="#6b4226" stroke-width="2"/>
    <text x="16" y="22" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="18" fill="#f7f5f2">E</text>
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
