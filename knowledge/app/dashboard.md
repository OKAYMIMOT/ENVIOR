---
type: Frontend Client
title: React TypeScript Dashboard
description: Vite-based React and TypeScript web dashboard for viewing projects, environments, and submitting project creation requests.
resource: apps/dashboard/src/App.tsx
tags: [react, typescript, vite, dashboard]
status: draft
generated:
  by: antigravity-agent/v1.0
  at: 2026-12-06T23:55:00Z
---

# React TypeScript Dashboard

- **API Client:** `apps/dashboard/src/api/client.ts` (`fetchProjects`, `fetchEnvironments`, `createProject`).
- **Container:** `apps/dashboard/Dockerfile` (Node 20 build → Nginx Alpine).
- **Visual E2E:** Run `npm run e2e` in `apps/dashboard`; Playwright smoke tests save screenshots and CI uploads test artifacts for seven days.
