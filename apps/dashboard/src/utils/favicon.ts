import type { Project } from "../api/client";

function buildProjectSvg(slug: string, name: string): string {
  const s = slug.toLowerCase();
  if (s.includes("harborlight")) {
    // Warm gold/amber 3-bar lighthouse mark matching Harborlight
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="8" fill="#181814"/>
      <rect x="7" y="15" width="4" height="10" rx="2" fill="#d4a359"/>
      <rect x="14" y="8" width="4" height="17" rx="2" fill="#e6b972"/>
      <rect x="21" y="13" width="4" height="12" rx="2" fill="#c7954a"/>
    </svg>`;
  }
  if (s.includes("movingon")) {
    // Emerald box/logistics mark for MovingOn
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="8" fill="#064e3b"/>
      <path d="M16 6l9 5v10l-9 5-9-5V11l9-5z" fill="none" stroke="#34d399" stroke-width="2.4" stroke-linejoin="round"/>
      <path d="M7 11l9 5 9-5M16 16v10" fill="none" stroke="#34d399" stroke-width="2.2"/>
    </svg>`;
  }
  if (s.includes("filmbrain")) {
    // Violet film-frame mark for FilmBrain
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
      <rect width="32" height="32" rx="8" fill="#2e1065"/>
      <rect x="6" y="8" width="20" height="16" rx="3" fill="none" stroke="#c084fc" stroke-width="2.2"/>
      <polygon points="14,12 21,16 14,20" fill="#e879f9"/>
    </svg>`;
  }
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
