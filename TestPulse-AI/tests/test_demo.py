from playwright.sync_api import Page, expect


BASE_URL = "https://www.saucedemo.com/"


def test_successful_login(page: Page) -> None:
    """Check that a standard demo user can open the product inventory."""
    response = page.goto(BASE_URL)

    assert response is not None
    assert response.status == 200

    page.locator('[data-test="username"]').fill("standard_user")
    page.locator('[data-test="password"]').fill("secret_sauce")
    page.locator('[data-test="login-button"]').click()

    expect(page).to_have_url(f"{BASE_URL}inventory.html")
    expect(page.get_by_text("Products", exact=True)).to_be_visible()
    expect(page.locator(".inventory_item")).to_have_count(6)
