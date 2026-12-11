(() => {
  const state = { workspace: null, project: null, invites: [] };
  const dialogs = {
    workspace: document.querySelector("#workspace-modal"),
    project: document.querySelector("#project-modal"),
    invite: document.querySelector("#invite-modal"),
  };
  let toastTimer;

  function openDialog(name) {
    dialogs[name].showModal();
    const firstInput = dialogs[name].querySelector("input");
    if (firstInput) window.setTimeout(() => firstInput.focus(), 30);
  }

  function showToast(message) {
    const toast = document.querySelector("#toast");
    document.querySelector("#toast-message").textContent = message;
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 3200);
  }

  function showError(id, message) {
    document.querySelector(id).textContent = message;
  }

  function emailIsValid(value) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim());
  }

  function render() {
    const completed = Number(Boolean(state.workspace)) + Number(Boolean(state.project)) + Number(state.invites.length > 0);
    document.querySelector("#progress-fill").style.width = `${completed / 3 * 100}%`;
    document.querySelector("#progress-label").textContent = completed === 2
      ? "2 of 3 complete · invite optional"
      : `${completed} of 3 complete`;
    for (const [name, isDone] of [["workspace", Boolean(state.workspace)], ["project", Boolean(state.project)], ["invite", state.invites.length > 0]]) {
      const step = document.querySelector(`[data-step="${name}"]`);
      step.classList.toggle("done", isDone);
      step.querySelector(".step-check").textContent = isDone ? "✓" : String(name === "workspace" ? 1 : name === "project" ? 2 : 3);
      step.querySelector(".step-arrow")?.classList.toggle("hidden", isDone);
    }

    if (state.workspace) {
      document.querySelector("#welcome-heading").innerHTML = `Welcome to ${escapeText(state.workspace.name)}<span class="period">.</span>`;
      document.querySelector(".workspace-switcher strong").textContent = state.workspace.name;
      document.querySelector(".workspace-avatar").textContent = state.workspace.name.charAt(0).toUpperCase();
      document.querySelector(".owner-row strong").textContent = state.workspace.email;
    }
    if (state.project) {
      document.querySelector("#project-empty").classList.add("hidden");
      const list = document.querySelector("#project-list");
      list.classList.remove("hidden");
      list.innerHTML = `<div class="project-card"><span class="project-icon">◫</span><span><strong>${escapeText(state.project.name)}</strong><small>${escapeText(state.project.type)} · Created just now</small></span><span class="project-status">IN PROGRESS</span></div>`;
    }
    if (state.invites.length) {
      document.querySelector("#member-count").textContent = `${state.invites.length + 1} members`;
      const callout = document.querySelector(".invite-callout");
      callout.innerHTML = `<span class="person-avatar" style="background:#fde7dc;color:#986650">${escapeText(state.invites[0].email.slice(0, 2).toUpperCase())}</span><div><strong>${escapeText(state.invites[0].email)}</strong><p>Invitation pending · ${escapeText(state.invites[0].role)}</p></div>`;
      document.querySelector("#invite-teammate").innerHTML = "Invite another teammate <span>→</span>";
    }
  }

  function escapeText(value) {
    return value.replace(/[&<>"']/g, character => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);
  }

  document.querySelector("[data-step='workspace']").addEventListener("click", () => openDialog("workspace"));
  document.querySelector("[data-step='project']").addEventListener("click", () => openDialog("project"));
  document.querySelector("[data-step='invite']").addEventListener("click", () => openDialog("invite"));
  document.querySelector("#create-first-project").addEventListener("click", () => openDialog("project"));
  document.querySelector("#add-project").addEventListener("click", () => openDialog("project"));
  document.querySelector("#invite-teammate").addEventListener("click", () => openDialog("invite"));
  document.querySelectorAll(".nav-item").forEach(item => item.addEventListener("click", event => {
    event.preventDefault();
    if (item.hash === "#projects") openDialog("project");
    if (item.hash === "#team") openDialog("invite");
    if (item.hash === "#settings") showToast("Workspace settings are part of the full product experience.");
  }));

  document.querySelector("#workspace-form").addEventListener("submit", event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const name = String(form.get("workspace") || "").trim();
    const email = String(form.get("email") || "").trim();
    showError("#workspace-error", "");
    if (!name) return showError("#workspace-error", "Workspace name is required.");
    if (!emailIsValid(email)) return showError("#workspace-error", "Enter a valid work email.");
    state.workspace = { name, email };
    dialogs.workspace.close();
    render();
    showToast("Your workspace is ready.");
  });

  document.querySelector("#project-form").addEventListener("submit", event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const name = String(form.get("project") || "").trim();
    showError("#project-error", "");
    if (!name) return showError("#project-error", "Project name is required.");
    state.project = { name, type: String(form.get("type") || "Project") };
    dialogs.project.close();
    event.currentTarget.reset();
    render();
    showToast("Your first project is ready.");
  });

  document.querySelector("#invite-form").addEventListener("submit", event => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("invite") || "").trim();
    const role = String(form.get("role") || "Member");
    showError("#invite-error", "");
    if (!emailIsValid(email)) return showError("#invite-error", "Enter a valid email address to send an invite.");
    if (state.invites.some(invite => invite.email.toLowerCase() === email.toLowerCase())) {
      return showError("#invite-error", "This teammate has already been invited.");
    }
    state.invites.push({ email, role });
    dialogs.invite.close();
    event.currentTarget.reset();
    render();
    showToast("Invitation added. No email was sent in this demo.");
  });

  document.querySelectorAll(".modal-close").forEach(button => button.addEventListener("click", () => button.closest("dialog").close()));
  render();
})();
