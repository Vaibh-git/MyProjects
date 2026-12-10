# TestPulse AI

**Evidence-based Playwright CI failure reviews for small engineering teams.**

TestPulse turns pytest execution results into a local JSON report and a readable Markdown investigation. It labels common error patterns as `TIMEOUT`, `LOCATOR`, `ASSERTION`, `NETWORK`, or `UNKNOWN`, shows the matching error evidence, and suggests checks to investigate next.

The classifier does not confirm root causes. It does not currently inspect Playwright traces, screenshots, source code, or CI history. Treat every category as a lead for an engineer to verify.

## Try the demo

Requires Python 3.12+, a virtual environment, and internet access for the public SauceDemo browser test.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest -q
.venv/bin/python -m app artifacts/results.json
```

The pytest plugin writes `artifacts/results.json`. The CLI reads it and writes `reports/investigation.md` by default. You can choose another output path:

```bash
.venv/bin/python -m app artifacts/results.json --output reports/my-run.md
```

## Use with another pytest project

Keep this repository checked out locally. TestPulse works with any application **that already has Playwright tests running under pytest**; it does not invent application workflows or tests for you. You can run your existing suite from the target project folder:

```bash
TESTPULSE_HOME="/absolute/path/to/testpulse-ai"
"$TESTPULSE_HOME/.venv/bin/python" -m app run \
  --project "$PWD" \
  --python "$PWD/.venv/bin/python" \
  -- -q tests/
```

TestPulse loads its pytest plugin, runs the target project's test suite, and writes `artifacts/results.json` plus `reports/investigation.md` in that project. The report is generated even when tests fail, and the command preserves pytest's exit code so CI still detects failures. If the target project uses another Python path, pass it to `--python`.

You can also run the project's normal pytest command without the wrapper, then generate the Markdown report separately. The wrapper is a convenience for local use; in CI, retain the pytest exit code and store the report as a private artifact. Remove secrets before sharing reports.

## What the report contains

- Test name, file, node ID, result, failure phase, duration, retry count, and available report attachments.
- Captured error and pytest traceback for failed tests.
- A deterministic category, confidence label, matching evidence, uncertainty note, and suggested debugging checks.
- A clear `UNKNOWN` category when no supported signature matches.

## Draft test cases from a requirement

The optional LLM feature turns a requirement into traceable test cases, priorities, preconditions, steps, expected results, assumptions, open questions, and automation blockers. It extracts acceptance criteria, computes which criteria have linked tests, calls out uncovered gaps, and exports a spreadsheet-friendly CSV alongside the JSON and review-friendly Markdown plans. When the app context is detailed enough, it can also write Playwright test drafts to a separate file. Draft tests are never run or merged automatically.

Install the optional SDK and configure your OpenAI API key in the shell. Each generation call uses API credits. The requirement and context are sent to OpenAI only when you run this command with `--llm`; review them for secrets or customer data first.

```bash
.venv/bin/python -m pip install -r requirements-llm.txt
export OPENAI_API_KEY="your-api-key"
.venv/bin/python -m app spec examples/requirement.md \
  --context examples/app-context.md \
  --llm \
  --json-output reports/test-plan.json \
  --markdown-output reports/test-plan.md \
  --csv-output reports/test-cases.csv \
  --tests-output tests/generated/test_account_signin.py
```

The dashboard displays the computed acceptance-criterion coverage matrix and exports CSV for spreadsheet review or test-management import. In local mode, the GitHub PR impact reviewer compares a public pull request patch with the current plan and suggests likely affected criteria and test gaps. It is an AI review aid; it does not run CI or prove behavior. PR patch and plan text are sent to OpenAI only after the user opts in. Private repositories and authenticated GitHub Apps are not supported yet. The generator requires exact requirement excerpts for every test case and rejects citations that do not appear in the supplied requirement. If the requirement does not specify a detail, the plan should call it out as a question, assumption, or automation blocker. Have the product owner review the plan before implementing tests. A good requirement and accurate app context improve the result; no model can produce a reliable test for unspecified behavior.

To connect an existing Java/Maven project in private Jenkins, see the Jenkins integration guide at docs/jenkins-integration.md. Jenkins runs the configured job and publishes its JUnit report; TestPulse reads the result. Build triggering is disabled until you explicitly enable it in the server environment.

The code draft is optional and may be empty when required UI selectors, test data, or project fixtures are unknown. TestPulse checks draft syntax and rejects imports and some risky Python operations, but this is not a security sandbox. Review any generated code before running it. It will not overwrite an existing test file unless you add `--overwrite-tests`.

## Current limits

- The local runner launches pytest projects. The Jenkins connector can read published JUnit results from a preconfigured job; local execution for Java/Maven and other runners is not implemented.
- The classifier uses recognizable error signatures. It does not use an LLM and cannot establish the actual cause of a failure.
- Trace and screenshot files are not interpreted yet. The report may preserve attachment metadata provided by pytest plugins.
- This is an early MVP validated against the included SauceDemo test and a controlled assertion failure, not a validated commercial product.

## Local development

```bash
.venv/bin/python -m pytest -q tests/test_parser.py tests/test_classifier.py tests/test_report_generator.py tests/test_spec_generator.py
```

The browser demo is run separately because it needs Chromium and external network access:

```bash
.venv/bin/python -m pytest -q tests/test_demo.py
```

## Service pilot

TestPulse is also being explored as a hands-on failure review for teams already using Playwright and pytest. See [the pilot scope](docs/service-offer.md) and [LinkedIn draft](docs/linkedin-post.md). Customer demand and willingness to pay are not yet validated.

## Record or host the demo

Follow [the demo workflow](examples/demo_workflow.md) to record the complete local scenario. For a hosted preview, use the included Docker image; it runs in read-only mode with sanitized sample results. It cannot run tests or send requirements to an LLM:

```bash
docker build -t testpulse-demo .
docker run --rm -p 8080:8080 testpulse-demo
```

Open `http://127.0.0.1:8080`. The hosted preview shows a curated PR-impact example and remains read-only. See [deployment notes](docs/deployment.md) before publishing; this workspace has no connected deployment provider yet.
