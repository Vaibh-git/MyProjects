# TestPulse live demo workflow

## Scenario choice

The demo uses a fictional B2B SaaS trial activation path: create a workspace, create the first project, and optionally invite a teammate. It exercises a valuable user journey plus required-field and invalid-email validation in one compact example. Trial usage and activation milestones are common product-led sales signals; the [AWS SaaS Go-to-Market Playbook](https://partners.awscloud.com/rs/302-CJJ-746/images/SaaS_Go-to-Market_Playbook_MPLS-2025.pdf) describes using in-trial engagement and usage limits as signals for trial progression. This is a representative demo scenario, not a claim that every SaaS product should use this onboarding flow.

The demo target is the local fictional app in `demo_app/`. This makes the walkthrough repeatable and avoids depending on a public demo site's selectors or uptime.

## Before recording

1. Install the project dependencies and Chromium once.
2. Start the local dashboard.
3. Confirm the dashboard's preview scenario is loaded. The requirement plan fixture is identified as a demo preview; it is not represented as a live LLM result.
4. Decide whether to record only the offline workflow or also a live AI generation. A live generation requires `OPENAI_API_KEY`, sends the requirement and context text to OpenAI, and may incur API charges. Do not record a real key or private customer requirements.

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python -m app dashboard
```

Open `http://127.0.0.1:8765` in the browser.

## Video sequence (about 90 seconds)

1. **Set the scene:** “A new B2B SaaS requirement arrives. We want test coverage before release.”
2. **Show the workflow:** requirement → test design → browser run → evidence report.
3. **Inspect the sample plan:** show traceable acceptance criteria, priorities, validation cases, assumptions, and automation blockers.
4. **Run the application flow:** choose **Run passing demo**. Playwright launches the local Launchpad app, creates a workspace and project, sends a synthetic teammate invite, and reports the run.
5. **Show failure analysis:** choose **Run seeded failure**. Explain that this intentionally failing fixture validates TestPulse's reporting pipeline; it is not a customer defect or a claim of an AI-discovered bug.
6. **Show evidence:** open the Markdown report and point to the captured error, category, uncertainty, and debugging checks.
7. **Close honestly:** explain that generated cases and code are drafts for engineers to review, and invite teams to try a limited pilot.

## Reproducible commands

Run the passing application flow and generate the normal report:

```bash
.venv/bin/python -m app run --project "$PWD" --python "$PWD/.venv/bin/python" -- -q tests/test_saas_onboarding.py
.venv/bin/python -m app artifacts/results.json --output reports/investigation.md
```

Run the controlled failure example. Pytest is expected to exit with status 1; the JSON and Markdown reports are still generated:

```bash
.venv/bin/python -m app run --project "$PWD" --python "$PWD/.venv/bin/python" --report artifacts/demo-failure-results.json --output reports/demo-failure-investigation.md -- -q examples/demo_failures/test_seeded_failure.py
```

## Keep the demo credible

- The Launchpad app is fictional and local; identify it as a demo app in the video.
- The sample plan is curated fixture data unless the optional AI generation is explicitly run.
- Never say the tool found a real customer root cause. It classifies captured error patterns and shows evidence.
- Show an intentionally seeded failure as a reporting demo, not a real regression.
- Do not show API keys, private test reports, or unredacted company data.

## Public deployment note

The dashboard starts on loopback (`127.0.0.1`) and the API can execute local pytest commands. Do not expose it directly to the public internet. A public demo needs a separate read-only/sample-data mode, authentication, and a hosting account before deployment.
