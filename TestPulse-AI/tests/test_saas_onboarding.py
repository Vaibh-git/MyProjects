from playwright.sync_api import Page, expect


def test_workspace_trial_activation_flow(page: Page, saas_demo_url: str) -> None:
    """Create a workspace and project, then invite a synthetic teammate."""
    page.goto(f"{saas_demo_url}/demo/")

    page.locator('[data-step="workspace"]').click()
    page.get_by_label("Workspace name").fill("Northstar Studio")
    page.get_by_label("Work email").fill("jordan@example.test")
    page.get_by_role("button", name="Create workspace").click()
    expect(page.get_by_role("heading", name="Welcome to Northstar Studio.")).to_be_visible()

    page.get_by_role("button", name="Create a project").click()
    page.get_by_label("Project name").fill("Q4 customer launch")
    page.get_by_role("button", name="Create project").click()
    expect(page.get_by_text("Q4 customer launch", exact=True)).to_be_visible()

    page.get_by_role("button", name="Invite a teammate").click()
    page.get_by_label("Teammate email").fill("teammate@example.test")
    page.get_by_label("Role").select_option(label="Member")
    page.get_by_role("button", name="Send invite").click()

    expect(page.get_by_text("Invitation pending · Member")).to_be_visible()
    expect(page.get_by_text("3 of 3 complete")).to_be_visible()
    expect(page.get_by_text("2 members")).to_be_visible()


def test_workspace_name_is_required(page: Page, saas_demo_url: str) -> None:
    page.goto(f"{saas_demo_url}/demo/")
    page.locator('[data-step="workspace"]').click()
    page.get_by_label("Work email").fill("jordan@example.test")
    page.get_by_role("button", name="Create workspace").click()

    expect(page.get_by_role("alert")).to_have_text("Workspace name is required.")
    expect(page.get_by_role("heading", name="Welcome to your workspace.")).to_be_visible()


def test_invalid_invite_email_is_rejected(page: Page, saas_demo_url: str) -> None:
    page.goto(f"{saas_demo_url}/demo/")
    page.locator('[data-step="workspace"]').click()
    page.get_by_label("Workspace name").fill("Northstar Studio")
    page.get_by_label("Work email").fill("jordan@example.test")
    page.get_by_role("button", name="Create workspace").click()

    page.get_by_role("button", name="Invite a teammate").click()
    page.get_by_label("Teammate email").fill("not-an-email")
    page.get_by_role("button", name="Send invite").click()

    expect(page.get_by_role("alert")).to_have_text("Enter a valid email address to send an invite.")
    expect(page.get_by_text("1 member", exact=True)).to_be_visible()
