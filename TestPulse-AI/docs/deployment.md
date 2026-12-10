# Public preview deployment

TestPulse has two runtime modes:

- **Local demo:** `python -m app dashboard` binds to `127.0.0.1`. It can run the fixed local browser examples and can send requirement/context text to OpenAI only after explicit consent in the UI.
- **Hosted preview:** `python -m app dashboard --host 0.0.0.0 --port $PORT --public-demo` uses curated sample data. It refuses test execution and AI generation requests. The sample report contains only fictional test data.

Use the root `Dockerfile` or `Procfile` as a host start command. Set the host's assigned port as `PORT`. Do not remove `--public-demo` from an externally accessible instance. The live local runner is not an authenticated multi-tenant service.

The deployment configuration is prepared for a read-only preview. It shows curated sample PR-impact data; the pull-request analyzer, live test execution, and requirement generation are disabled in public mode. Do not remove `--public-demo` unless authentication, rate limiting, private-data handling, and per-user API cost controls are implemented first.

No public instance has been created: this workspace has no connected hosting provider or deployment credentials. Docker is not installed here, so the image has not been built locally. To publish, connect a host such as Render or Railway, create a web service from this project, and deploy the root `Dockerfile` or `Procfile` with the host-provided `PORT`. The public preview does not need an OpenAI key or Jenkins credentials. Keep private Jenkins integration on a trusted local/internal TestPulse process; do not set Jenkins credentials on the unauthenticated public preview.
