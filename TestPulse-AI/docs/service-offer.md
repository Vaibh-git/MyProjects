# Playwright CI Failure Review — Pilot Scope

## Who it is for

Small B2B SaaS engineering teams already running Playwright tests with pytest in CI, especially when an unexpected failure is taking time to investigate.

## What the pilot includes

For an agreed, limited set of requirements or failing tests in an existing Playwright + pytest suite, TestPulse provides:

1. For requirements: draft test cases linked to exact requirement excerpts, plus open questions, assumptions, and automation blockers.
2. When the app context is sufficient: optional Playwright test code drafts, written separately and never run automatically.
3. For failures: a local run of the team's existing pytest suite with the TestPulse plugin, or a parse of an existing TestPulse JSON report.
4. A Markdown failure report with cautious categories, matching evidence, and debugging checks.

The engineer on the customer team verifies the findings. A category is not a confirmed root cause, code fix, or guarantee that a failure is flaky or an application regression.

## What the pilot does not include yet

- Automatic source-code changes or pull requests.
- Interpretation of screenshots, videos, or Playwright trace files.
- Automatic acceptance of AI-generated cases or test code without customer review.
- CI history analysis or flakiness-rate calculations.
- A hosted dashboard, uptime guarantee, or enterprise security program.
- Guaranteed fixes or promised time savings.

## Customer data

The deterministic failure report runs locally. Requirement text and context are sent to OpenAI only when the customer explicitly invokes the optional `--llm` requirement generator; agree on that data flow first and remove secrets, personal data, internal URLs, and proprietary details the customer does not want sent. Do not send a full repository or CI access. Agree on what data may be shared before beginning a pilot.

## Pilot terms

Agree on the number of failures, report format, price, and delivery date in writing before starting. Start with a small paid pilot so both sides can evaluate usefulness before considering ongoing work. Do not describe a pilot as proof of product-market fit.
