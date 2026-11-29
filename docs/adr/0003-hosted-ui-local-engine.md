# ADR 0003: A hosted web UI (Lovable) may call the local engine

Date: 2026-11-29 · Status: accepted

## Context

Tyson wants the workbench rebuilt on Lovable, which hosts a React + Tailwind app on its own HTTPS domain. Lovable cannot run the Python analysis (Demucs, SwiftF0, Beat This!, raga scoring). SPEC.md and CLAUDE.md require that user audio never leaves the machine, and the API only answers requests whose Host is `127.0.0.1` or `localhost`.

Two shapes were considered:

1. Host the engine on a cloud GPU and keep stems in cloud storage. Audio would leave the machine, it costs money per hour, and it needs auth, storage and a deploy pipeline.
2. Keep the engine on the user's own computer (Docker, bound to `127.0.0.1:8000`) and let the hosted page's JavaScript call it directly from the user's browser.

## Decision

Option 2. The Lovable app is only the UI; the browser talks to `http://127.0.0.1:8000`, so audio and stems stay on the machine and the engine is unchanged apart from CORS.

- `create_app` adds CORS for the exact origins in `SWARAMATH_CORS_ORIGINS` (comma-separated). Empty, the default, keeps today's same-origin behaviour.
- The CORS layer sends `Access-Control-Allow-Private-Network: true` for Chrome's private-network preflight. Chrome and Edge also ask the user once to allow the site to reach local devices.
- The Host allow-list stays. A hosted page still reaches only `127.0.0.1`, and only from origins the user listed.

## Consequences

- The app works only on a computer running the engine, in Chrome or Edge. Safari and Firefox may block an HTTPS page calling `http://127.0.0.1`.
- Option 1 stays possible later, but it breaks the local-only rule and needs its own ADR.
