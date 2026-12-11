(() => {
  const appState = {
    requirement: "",
    context: "",
    plan: null,
    samplePlan: null,
    samplePrReview: null,
    latestRun: null,
    failureRun: null,
    llmReady: false,
    reportKind: "failure",
    prReview: null,
    jenkinsConfigured: false,
    jenkinsCanTrigger: false,
    readOnly: false,
  };
  let toastTimer;

  const $ = selector => document.querySelector(selector);
  const $$ = selector => [...document.querySelectorAll(selector)];

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, character => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);
  }

  function showToast(message, isError = false) {
    const toast = $("#toast");
    toast.textContent = message;
    toast.classList.toggle("error", isError);
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 4000);
  }

  function setView(name) {
    $$(".view").forEach(view => view.classList.toggle("active", view.id === `view-${name}`));
    $$(".side-link").forEach(link => link.classList.toggle("active", link.dataset.view === name));
    if (name === "investigations") renderInvestigation(appState.reportKind);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderPlan(plan, title = "Activation test plan") {
    if (!plan) return;
    appState.plan = plan;
    const cases = Array.isArray(plan.cases) ? plan.cases : [];
    const criteria = Array.isArray(plan.acceptance_criteria) ? plan.acceptance_criteria : [];
    const covered = criteria.filter(item => item.status === "covered").length;
    $("#coverage-count").textContent = `${covered}/${criteria.length} covered`;
    $("#coverage-content").innerHTML = criteria.map(item => {
      const ids = Array.isArray(item.covered_by) ? item.covered_by : [];
      const status = item.status === "covered" ? "covered" : "uncovered";
      return `<div class="coverage-row"><span class="coverage-id">${escapeHtml(item.criterion_id)}</span><span class="coverage-evidence">${escapeHtml(item.text)}</span><span class="coverage-state ${status}">${status === "covered" ? "COVERED" : "GAP"}</span><span class="coverage-cases">${ids.length ? ids.map(id => `<span>${escapeHtml(id)}</span>`).join("") : "No linked case"}</span></div>`;
    }).join("") || `<div class="empty-state">No acceptance criteria were extracted.</div>`;
    $("#plan-title").innerHTML = `${escapeHtml(title)} <span class="plan-count">${cases.length.toString().padStart(2, "0")} cases</span>`;
    $("#metric-cases").textContent = String(cases.length).padStart(2, "0");
    $("#coverage-note").textContent = plan.clarifying_questions?.length
      ? `${plan.clarifying_questions.length} product question${plan.clarifying_questions.length === 1 ? "" : "s"} still need an owner. Review them before turning drafts into release gates.`
      : "Review assumptions and automation blockers with the product owner before making these release gates.";
    $("#plan-content").innerHTML = cases.map(testCase => {
      const id = escapeHtml(testCase.case_id);
      const titleText = escapeHtml(testCase.title);
      const category = escapeHtml(testCase.category || "functional");
      const priority = escapeHtml(testCase.priority || "P2");
      const evidence = listItems(testCase.requirement_evidence);
      const preconditions = listItems(testCase.preconditions);
      const steps = listItems(testCase.steps, true);
      const expected = listItems(testCase.expected_results);
      const assumptions = listItems(testCase.assumptions);
      const blockers = listItems(testCase.automation_blockers);
      const outline = listItems(testCase.automation_outline);
      const criterionIds = Array.isArray(testCase.criterion_ids) ? testCase.criterion_ids : [];
      const linkedCriteria = criterionIds.map(item => `<span class="criterion-chip">${escapeHtml(item)}</span>`).join("");
      return `<article class="case-card"><div class="case-card-head"><span class="case-id">${id}</span><h3>${titleText}</h3></div><div class="case-meta"><span class="case-tag">${category.toUpperCase()}</span><span class="case-tag priority-${priority.toLowerCase()}">${priority}</span>${linkedCriteria}</div><details><summary>View case details <span>＋</span></summary><div class="case-detail"><strong>Requirement evidence</strong>${evidence}<strong>Preconditions</strong>${preconditions}<strong>Steps</strong>${steps}<strong>Expected results</strong>${expected}<strong>Automation outline</strong>${outline}<strong>Assumptions / blockers</strong>${assumptions}${blockers}</div></details></article>`;
    }).join("") || `<div class="empty-state">No test cases are available. Add requirement detail and try again.</div>`;
  }

  function listItems(items, numbered = false) {
    if (!Array.isArray(items) || !items.length) return `<p>None recorded.</p>`;
    if (numbered) return `<ol>${items.map(item => `<li>${escapeHtml(item)}</li>`).join("")}</ol>`;
    return items.map(item => `<p>· ${escapeHtml(item)}</p>`).join("");
  }

  function renderRecentRuns() {
    const runs = [];
    if (appState.latestRun) runs.push({ label: "Workspace activation flow", type: "pass", run: appState.latestRun });
    if (appState.failureRun) runs.push({ label: "Seeded assertion sample", type: "failure", run: appState.failureRun });
    if (!runs.length) {
      $("#recent-runs").innerHTML = `<div class="empty-state">Run the local demo to populate this view.</div>`;
      return;
    }
    $("#recent-runs").innerHTML = runs.slice().reverse().map(item => {
      const summary = item.run.summary || {};
      return `<div class="recent-row"><span class="run-state-icon ${item.type === "pass" ? "passed" : "failed"}">${item.type === "pass" ? "✓" : "!"}</span><span><strong>${escapeHtml(item.label)}</strong><small>${summary.total || 0} tests · ${summary.failed || 0} failed</small></span><span class="run-category">${item.type === "pass" ? "PASSED" : "SEE EVIDENCE"}</span><span class="run-duration">${item.type === "pass" ? "LOCAL" : "SEEDED"}</span></div>`;
    }).join("");
  }

  function renderMetrics() {
    if (appState.latestRun) {
      const summary = appState.latestRun.summary;
      $("#metric-run").textContent = `${summary.passed}/${summary.total}`;
      $("#metric-run-note").textContent = summary.failed ? `${summary.failed} failure${summary.failed === 1 ? "" : "s"} captured` : "All recorded checks passed";
    }
    if (appState.failureRun) {
      const failed = appState.failureRun.summary.failed;
      $("#metric-failures").textContent = String(failed).padStart(2, "0");
      $("#metric-failure-note").textContent = "Seeded assertion · evidence captured";
    }
    renderRecentRuns();
  }

  function renderRunResults(run, scenario) {
    const summary = run.summary || { total: 0, passed: 0, failed: 0, skipped: 0 };
    const tag = scenario === "failure" ? "SEEDED FAILURE · EXPECTED" : summary.failed ? "FAILURES CAPTURED" : "RUN PASSED";
    $("#run-summary-pill").innerHTML = `<span></span> ${tag}`;
    $("#run-results").innerHTML = `<div class="summary-row"><div class="summary-cell"><small>TOTAL</small><strong>${summary.total}</strong></div><div class="summary-cell"><small>PASSED</small><strong>${summary.passed}</strong></div><div class="summary-cell"><small>FAILED</small><strong>${summary.failed}</strong></div><div class="summary-cell"><small>SKIPPED</small><strong>${summary.skipped}</strong></div></div>${(run.tests || []).map(test => `<div class="result-row"><span class="run-state-icon ${test.status === "passed" ? "passed" : "failed"}">${test.status === "passed" ? "✓" : "!"}</span><span><strong>${escapeHtml(test.name)}</strong><small>${escapeHtml(test.node_id)}</small></span><span class="result-status ${test.status === "passed" ? "" : "failed"}">${escapeHtml(test.status.toUpperCase())}</span><span class="result-time">${Number(test.duration_seconds || 0).toFixed(2)}s</span></div>`).join("")}`;
  }

  function renderInvestigation(kind) {
    appState.reportKind = kind;
    $$(".investigation-tab").forEach(tab => tab.classList.toggle("active", tab.dataset.kind === kind));
    const run = kind === "failure" ? appState.failureRun : appState.latestRun;
    if (!run || !run.tests?.length) {
      $("#investigation-content").innerHTML = `<div class="empty-state">${kind === "failure" ? "Run the seeded failure to populate this investigation." : "Run the passing demo to inspect the latest report."}</div>`;
      return;
    }
    const test = run.tests.find(item => item.status === "failed") || run.tests[0];
    const category = test.category || (test.status === "failed" ? "UNKNOWN" : "NO FAILURE");
    const evidence = Array.isArray(test.evidence) ? test.evidence : [];
    const checks = category === "ASSERTION"
      ? ["Compare the expected and actual values shown in the assertion.", "Check the page state and test data at the failure point."]
      : ["Inspect the captured stack trace and current page state.", "Compare with a recent passing run before assigning a cause."];
    $("#investigation-content").innerHTML = `<div class="investigation-card"><article class="investigation-main"><div class="investigation-heading"><div><div class="eyebrow muted-eyebrow">${kind === "failure" ? "CONTROLLED FIXTURE" : "LATEST TEST RESULT"}</div><h2>${escapeHtml(test.node_id)}</h2></div><span class="failure-tag">${test.status === "failed" ? "FAILED" : "PASSED"}</span></div><div class="category-row"><span class="category-pill">${escapeHtml(category)}</span><span class="confidence">${escapeHtml(test.confidence || "—")} confidence</span></div><div class="investigation-detail">${escapeHtml(test.error_message || "No failure recorded for this run.")}</div><div class="uncertainty">${escapeHtml(test.uncertainty || "This run passed. No failure cause was inferred.")}</div></article><aside class="evidence-panel"><h3>Evidence & next checks</h3>${evidence.length ? evidence.map(item => `<div class="evidence-item">${escapeHtml(item)}</div>`).join("") : `<div class="evidence-item">No error signature was found in this passing test.</div>`}<h4>Suggested debugging checks</h4>${checks.map(check => `<div class="check-item"><span>↗</span>${escapeHtml(check)}</div>`).join("")}</aside></div>`;
  }

  async function postJson(path, payload) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || `Request failed (${response.status}).`);
    return body;
  }

  function renderJenkinsStatus(data) {
    appState.jenkinsConfigured = Boolean(data.configured);
    appState.jenkinsCanTrigger = Boolean(data.can_trigger);
    $("#jenkins-run").disabled = !appState.jenkinsConfigured || !appState.jenkinsCanTrigger || appState.readOnly;
    const state = $("#jenkins-state");
    state.textContent = data.configured ? "CONNECTED" : data.read_only ? "PUBLIC PREVIEW · READ ONLY" : "NOT CONFIGURED";
    state.classList.toggle("connected", Boolean(data.configured));
    if (!data.configured) {
      $("#jenkins-results").innerHTML = `<div class="empty-state">${data.error ? escapeHtml(data.error) : "Set the four Jenkins environment variables shown below to connect this local TestPulse instance."}</div>`;
      return;
    }
    const build = data.last_build;
    if (!build) {
      $("#jenkins-results").innerHTML = `<div class="empty-state">Connected to ${escapeHtml(data.job_name)}. No build has run yet.</div>`;
      return;
    }
    const report = build.test_report;
    const result = build.building ? "BUILDING" : escapeHtml(build.result || "QUEUED");
    const tests = report ? `<div class="jenkins-summary"><span>${report.total} tests</span><span>${report.failed} failed</span><span>${report.skipped} skipped</span></div>${(report.cases || []).slice(0, 8).map(item => `<div class="jenkins-case"><strong>${escapeHtml(item.name)}</strong><span class="${item.status === "PASSED" ? "passed" : item.status === "FAILED" ? "failed" : ""}">${escapeHtml(item.status)}</span>${item.error ? `<small>${escapeHtml(item.error)}</small>` : ""}</div>`).join("")}` : `<div class="empty-state">No JUnit report is published for this build. Add Jenkins <code>junit '**/target/surefire-reports/*.xml'</code> to the job, adjusting the path for its Maven modules.</div>`;
    $("#jenkins-results").innerHTML = `<div class="jenkins-build"><strong>${escapeHtml(data.job_name)} · #${escapeHtml(build.number)}</strong><span class="jenkins-build-result ${build.building ? "building" : ""}">${result}</span>${build.url ? `<a href="${escapeHtml(build.url)}" target="_blank" rel="noopener">Open build ↗</a>` : ""}</div>${tests}`;
  }

  async function loadJenkinsStatus() {
    try {
      const response = await fetch("/api/jenkins-status", { cache: "no-store" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Jenkins status unavailable.");
      renderJenkinsStatus(data);
    } catch (error) {
      $("#jenkins-state").textContent = "UNAVAILABLE";
      $("#jenkins-results").innerHTML = `<div class="empty-state">${escapeHtml(error.message)}</div>`;
    }
  }

  async function runJenkinsJob() {
    const button = $("#jenkins-run");
    button.disabled = true;
    $("#jenkins-state").textContent = "QUEUING BUILD…";
    try {
      const result = await postJson("/api/jenkins-run", {});
      $("#jenkins-results").innerHTML = `<div class="empty-state">Build queued for ${escapeHtml(result.job_name)}. Refresh status after Jenkins starts it.</div>`;
      $("#jenkins-state").textContent = "BUILD QUEUED";
      showToast("Jenkins build queued.");
    } catch (error) {
      showToast(error.message, true);
      await loadJenkinsStatus();
    } finally {
      button.disabled = !appState.jenkinsConfigured || !appState.jenkinsCanTrigger || appState.readOnly;
      await loadJenkinsStatus();
    }
  }

  async function runDemo(scenario) {
    const button = scenario === "pass" ? $("#run-passing") : $("#run-failure");
    if (button.disabled) return;
    button.disabled = true;
    $("#run-progress").classList.remove("hidden");
    $("#run-progress-title").textContent = appState.readOnly
      ? scenario === "pass" ? "Loading curated passing report…" : "Loading seeded failure evidence…"
      : scenario === "pass" ? "Launching local Chromium…" : "Running the seeded failure…";
    try {
      const result = appState.readOnly
        ? scenario === "pass" ? appState.latestRun : appState.failureRun
        : await postJson("/api/run-demo", { scenario });
      if (!result) throw new Error("The sample report is unavailable. Refresh the page and try again.");
      if (scenario === "pass") appState.latestRun = result;
      else appState.failureRun = result;
      renderRunResults(result, scenario);
      renderMetrics();
      renderInvestigation(scenario === "failure" ? "failure" : "latest");
      showToast(appState.readOnly
        ? "Curated sample loaded. No browser tests were executed."
        : scenario === "failure" ? "Seeded assertion captured. That expected failure is ready to inspect." : "The local SaaS onboarding suite finished.");
    } catch (error) {
      showToast(error.message, true);
    } finally {
      button.disabled = false;
      $("#run-progress").classList.add("hidden");
    }
  }

  async function reviewPullRequest() {
    if (appState.readOnly) {
      if (!appState.samplePrReview) return showToast("The sample PR impact review is unavailable.", true);
      appState.prReview = appState.samplePrReview;
      renderPullRequestReview(appState.samplePrReview);
      $("#pr-review-status").textContent = "Curated sample impact · no live pull request was fetched.";
      showToast("Loaded the sample PR impact review. No external request was made.");
      return;
    }
    if (!appState.plan) return showToast("Load or generate a test plan first.", true);
    const button = $("#review-pr");
    button.disabled = true;
    $("#pr-review-status").textContent = "Fetching public pull request patch…";
    try {
      const result = await postJson("/api/review-pr", { url: $("#pr-url").value.trim(), plan: appState.plan, consent: $("#llm-consent").checked });
      appState.prReview = result;
      renderPullRequestReview(result);
      $("#pr-review-status").textContent = `${result.pull_request} reviewed · suggested impact only; no tests were run.`;
      showToast("PR impact review is ready. Review criterion links and suggested tests.");
    } catch (error) {
      $("#pr-review-status").textContent = "Review unavailable.";
      showToast(error.message, true);
    } finally {
      button.disabled = !appState.llmReady || !$("#llm-consent").checked;
    }
  }

  function renderPullRequestReview(result) {
    const review = result.review;
    const sampleLabel = result.sample ? `<div class="eyebrow muted-eyebrow">CURATED EXAMPLE · NOT A LIVE PULL REQUEST</div>` : "";
    const changed = (review.changed_files || []).map(file => `<article class="pr-file-row"><div class="pr-file-heading"><code>${escapeHtml(file.path)}</code><span>${escapeHtml((file.criterion_ids || []).length ? file.criterion_ids.join(", ") : "NO CRITERION LINK")}</span></div><p>${escapeHtml(file.change_summary)}</p><div class="pr-file-links">Existing cases: ${escapeHtml((file.case_ids || []).join(", ") || "none linked")}</div>${listItems(file.suggested_tests)}</article>`).join("");
    const gaps = (review.unmapped_criteria || []).map(id => `<span class="criterion-chip">${escapeHtml(id)}</span>`).join("") || "None flagged";
    $("#pr-review-content").innerHTML = `${sampleLabel}<div class="pr-review-summary"><strong>${escapeHtml(result.pull_request)}</strong><br><span class="coverage-state ${review.risk_level === "high" ? "uncovered" : "covered"}">${escapeHtml(review.risk_level.toUpperCase())} SUGGESTED RISK</span><p>${escapeHtml(review.summary)}</p><div>Criteria with likely impact but no linked existing test: ${gaps}</div></div><div class="pr-file-list">${changed || `<div class="empty-state">No changed files were mapped.</div>`}</div><small class="pr-review-caveat">AI assessment only. Confirm links with the code owner and inspect CI results before making release decisions.</small>`;
    $("#pr-review-content").classList.remove("hidden");
  }

  async function generatePlan() {
    if (appState.readOnly) {
      if (!appState.samplePlan) return showToast("The sample test plan is unavailable.", true);
      renderPlan(appState.samplePlan);
      $("#llm-status").textContent = "Curated sample plan loaded · no AI request was made.";
      $("#plan-content").scrollIntoView({ behavior: "smooth", block: "start" });
      showToast("Loaded the curated test plan. No AI request was made.");
      return;
    }
    if (!$("#llm-consent").checked) return showToast("Confirm external processing before generating with AI.", true);
    $("#generate-plan").disabled = true;
    $("#llm-status").textContent = "Drafting traceable cases…";
    try {
      const generated = await postJson("/api/generate-plan", {
        requirement: $("#requirement-input").value,
        context: $("#context-input").value,
        consent: true,
      });
      renderPlan(generated.plan, "AI-drafted test plan");
      $("#llm-status").textContent = `${generated.case_count} cases saved locally for review.`;
      showToast("Draft plan created. Review questions and blockers before implementation.");
    } catch (error) {
      $("#llm-status").textContent = "Generation unavailable; your sample plan is unchanged.";
      showToast(error.message, true);
    } finally {
      $("#generate-plan").disabled = !appState.llmReady || !$("#llm-consent").checked;
    }
  }

  function downloadCsv() {
    if (!appState.plan) return;
    const plan = appState.plan;
    const statuses = Object.fromEntries((plan.acceptance_criteria || []).map(item => [item.criterion_id, item.status]));
    const columns = ["case_id", "title", "category", "priority", "criterion_ids", "criterion_coverage", "uncovered_criteria", "requirement_evidence", "preconditions", "steps", "expected_results", "assumptions", "automation_outline", "automation_blockers", "playwright_draft"];
    const safe = value => {
      let text = String(value ?? "");
      if (/^[\s]*[=+\-@]/.test(text)) text = `'${text}`;
      return `"${text.replace(/"/g, '""')}"`;
    };
    const rows = (plan.cases || []).map(item => [item.case_id, item.title, item.category, item.priority,
      (item.criterion_ids || []).join("; "), (item.criterion_ids || []).map(id => `${id}=${statuses[id] || "unknown"}`).join("; "),
      (plan.acceptance_criteria || []).filter(criterion => criterion.status === "uncovered").map(criterion => `${criterion.criterion_id}: ${criterion.text}`).join(" | "),
      (item.requirement_evidence || []).join(" | "), (item.preconditions || []).join(" | "), (item.steps || []).join(" | "),
      (item.expected_results || []).join(" | "), (item.assumptions || []).join(" | "), (item.automation_outline || []).join(" | "),
      (item.automation_blockers || []).join(" | "), item.playwright_draft || ""]);
    const csv = [columns, ...rows].map(row => row.map(safe).join(",")).join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    link.download = "testpulse-test-cases.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  function downloadPlan() {
    if (!appState.plan) return;
    const blob = new Blob([JSON.stringify(appState.plan, null, 2)], { type: "application/json" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "testpulse-test-plan.json";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  async function initialize() {
    try {
      const response = await fetch("/api/state", { cache: "no-store" });
      if (!response.ok) throw new Error("Could not load dashboard demo data.");
      const data = await response.json();
      appState.requirement = data.requirement;
      appState.context = data.context;
      appState.samplePlan = data.sample_plan;
      appState.samplePrReview = data.sample_pr_review;
      appState.llmReady = data.llm_ready;
      appState.latestRun = data.latest_run;
      appState.failureRun = data.failure_run;
      $("#requirement-input").value = data.requirement;
      $("#context-input").value = data.context;
      appState.readOnly = Boolean(data.read_only);
      if (data.read_only) {
        $(".local-chip").innerHTML = "<i></i> PUBLIC PREVIEW";
        $("#readonly-banner").classList.remove("hidden");
        $(".sidebar-status strong").textContent = "Sample preview ready";
        $(".sidebar-status small").textContent = "Curated demo data only";
        $("#run-passing").innerHTML = "View passing sample <span class=\"arrow\">→</span>";
        $("#run-failure").innerHTML = "View failure sample <span class=\"arrow\">→</span>";
        $("#generate-plan").disabled = false;
        $("#generate-plan").innerHTML = "View sample plan <span class=\"arrow\">→</span>";
        $("#review-pr").disabled = false;
        $("#review-pr").innerHTML = "View sample impact <span class=\"arrow\">→</span>";
        $("#requirement-input").readOnly = true;
        $("#context-input").readOnly = true;
        $("#pr-url").disabled = true;
        $("#pr-url").placeholder = "Live PR review is disabled in this preview";
        $("#llm-consent").nextElementSibling.querySelector("small").textContent = "Live AI requests are disabled in this public preview. Explore the curated sample plan instead.";
        $("#review-pr").closest(".pr-review-controls").querySelector("small").textContent = "The sample impact review is included below. Live pull requests and AI requests are disabled in this preview.";
        $(".jenkins-heading h2").textContent = "Private CI connection unavailable in this preview";
        $(".jenkins-setup").textContent = "This public preview does not connect to Jenkins. Keep Jenkins credentials on a trusted private TestPulse instance.";
        $("#llm-consent").disabled = true;
        $("#llm-status").textContent = "Hosted preview uses curated samples. Live test execution and AI requests are disabled.";
        $("#view-runs .subpage-heading h1").innerHTML = "Explore the <span>demo results.</span>";
        $("#view-runs .subpage-heading p").textContent = "Switch between curated passing and seeded-failure reports. No browser tests run in this hosted preview.";
        $("#run-progress small").textContent = "Loading curated sample reports; no tests are being executed.";
      }
      renderPlan(data.sample_plan);
      if (data.sample_pr_review) renderPullRequestReview(data.sample_pr_review);
      renderMetrics();
      await loadJenkinsStatus();
      if (data.read_only) {
        $("#llm-status").textContent = "Curated sample plan available · live AI requests are disabled.";
      } else if (data.llm_ready) {
        $("#llm-status").textContent = "AI ready · request only after you opt in above.";
      } else {
        const reason = data.llm_key_present ? "Install requirements-llm.txt to enable AI." : "Sample plan works offline. Configure API key + optional SDK for AI.";
        $("#llm-status").textContent = reason;
      }
      if (!appState.readOnly) {
        $("#generate-plan").disabled = true;
        $("#review-pr").disabled = true;
      }
      if (appState.failureRun) renderInvestigation("failure");
      else if (appState.latestRun) renderInvestigation("latest");
    } catch (error) {
      showToast(error.message, true);
    }
  }

  $$(".side-link").forEach(link => link.addEventListener("click", () => setView(link.dataset.view)));
  $$('[data-go]').forEach(button => button.addEventListener("click", () => setView(button.dataset.go)));
  $("#workflow-link").addEventListener("click", () => window.open("/workflow", "_blank", "noopener"));
  $("#run-passing").addEventListener("click", () => runDemo("pass"));
  $("#run-failure").addEventListener("click", () => runDemo("failure"));
  $("#jenkins-run").addEventListener("click", runJenkinsJob);
  $("#jenkins-refresh").addEventListener("click", loadJenkinsStatus);
  $("#llm-consent").addEventListener("change", event => {
    $("#generate-plan").disabled = !appState.llmReady || !event.currentTarget.checked;
    $("#review-pr").disabled = !appState.llmReady || !event.currentTarget.checked;
  });
  $("#generate-plan").addEventListener("click", generatePlan);
  $("#review-pr").addEventListener("click", reviewPullRequest);
  $("#download-plan").addEventListener("click", downloadPlan);
  $("#download-csv").addEventListener("click", downloadCsv);
  $("#reset-requirement").addEventListener("click", () => {
    fetch("/api/state", { cache: "no-store" }).then(response => response.json()).then(data => {
      $("#requirement-input").value = data.requirement;
      $("#context-input").value = data.context;
      renderPlan(data.sample_plan);
    });
  });
  $$(".investigation-tab").forEach(tab => tab.addEventListener("click", () => renderInvestigation(tab.dataset.kind)));
  $("#open-full-report").addEventListener("click", () => window.open(`/api/report?kind=${appState.reportKind}`, "_blank", "noopener"));
  initialize();
})();
