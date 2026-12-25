# ClauseFlow Review — web app

React + TypeScript single-page app for ClauseFlow Review. It talks only to the FastAPI backend, using the
shapes in [`../docs/design/api-contract.md`](../docs/design/api-contract.md) (mirrored in `src/api/types.ts`).

| Screen | Route | Who |
|---|---|---|
| S2 Contract list (filters, "My queue") | `/contracts` | everyone |
| S1 Upload | `/contracts/new` | Requester, Reviewer, Admin |
| Contract detail, versions, revised upload | `/contracts/:id` | everyone (review links for Reviewer/Counsel/Admin) |
| S3 Review report + S4 Document viewer, compare versions | `/reviews/:id` | Reviewer, Counsel, Admin |
| S5 Playbook (view, version history, edit and publish) | `/playbook` | everyone; publish for Counsel/Admin |
| S6 Dashboard | `/dashboard` | everyone |
| Audit log | `/audit` | Counsel, Admin |

Stack: Vite, React, TypeScript, Tailwind CSS v4, React Router, TanStack Query, MSAL (Entra ID mode only).
Tests: Vitest + Testing Library. No chart library: charts are plain CSS and SVG.

## Run it

Needs Node 22 or later. On this Mac Node is installed keg-only, so put it on your PATH first:

```bash
export PATH=/opt/homebrew/opt/node@22/bin:$PATH
```

```bash
cd frontend
npm install
```

Start the API on port 8000 (from the repo root, in another terminal), then the dev server:

```bash
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to `http://127.0.0.1:8000`.

## Build, check, test

```bash
npm run typecheck
npm test
npm run build
```

`npm run build` writes `dist/`. FastAPI serves that folder at `/` (any non-`/api` path falls back to
`index.html`), so in production the UI and API share one origin and one container.

## Sign-in

The app reads `GET /api/config` on load and follows the server's `auth_mode`:

- **demo** (default): a persona picker lists the seeded demo users (`GET /api/demo-users`). The choice is
  sent as the `X-Demo-User` header and remembered in `localStorage` (`clauseflow.demoUser`). If storage is
  blocked, the app still works; you just pick again after a reload. Switch persona from the user menu.
- **entra**: Microsoft Entra ID through MSAL (`src/auth/entra.ts`, loaded only in this mode). The server
  supplies `tenant_id`, `client_id` and `api_scope`; the SPA signs in with a redirect and sends
  `Authorization: Bearer <token>`. Register `http://localhost:5173` and the deployed URL as SPA redirect URIs.

No frontend environment variables are needed: everything comes from `/api/config` at runtime, so one build
works locally and in Azure.

## Layout

```
src/
  api/        types.ts (contract), client.ts (fetch, auth headers, errors, downloads), hooks.ts (queries)
  auth/       AuthProvider, persona picker, Entra (MSAL) wrapper, storage helpers
  components/ Layout, buttons, badges, cards, form fields, file drop zone, charts, loading/error states
  lib/        levels.ts (labels + colors), highlight.ts (quote matcher), validation.ts, format.ts, permissions.ts
  pages/      one file per screen; review/ holds the review workspace parts
  test/       Vitest setup and contract-shaped fixtures
```

Design notes:
- **Evidence first.** Every finding shows its verbatim quote; "Page N" scrolls the document viewer to the
  clause and highlights it. The matcher (`lib/highlight.ts`) ignores whitespace and curly-quote differences
  but is case-sensitive, like the backend's verbatim check.
- **Permissions come from the server.** The review's `permissions` object decides whether decision controls
  show; role checks in `lib/permissions.ts` only hide navigation the server would refuse anyway.
- **Override needs a reason.** The form won't submit without a corrected level and a reason (FR-09).
