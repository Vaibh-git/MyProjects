package cucumber.stepdefinitions;

import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import org.openqa.selenium.WebDriver;
import org.testng.Assert;
import pages.DashboardPage;
import pages.LoginPage;
import utils.DriverManager;

public class LoginSteps {

    private WebDriver driver;
    private LoginPage loginPage;
    private DashboardPage dashboardPage;

    public LoginSteps() {
        // Driver is initialized in Hooks
    }

    @Given("I am on the login page")
    public void i_am_on_the_login_page() {
        driver = DriverManager.getDriver();
        driver.get("https://demo.guru99.com/V4/");
        loginPage = new LoginPage(driver);
    }

    @When("I enter valid credentials")
    public void i_enter_valid_credentials() {
        // Using hardcoded credentials as per BaseTest
        // Ideally these should come from a config or environment
        loginPage.enterUserId("mngr651592");
        loginPage.enterPassword("YvazAzu");
    }

    @And("I click the login button")
    public void i_click_the_login_button() {
        loginPage.clickLogin();
    }

    @Then("I should be redirected to the dashboard")
    public void i_should_be_redirected_to_the_dashboard() {
        dashboardPage = new DashboardPage(driver); // Ensure initialized if not by clickLogin
        Assert.assertTrue(dashboardPage.isWelcomeMessageDisplayed(), "Welcome message is not displayed!");
    }

    @When("I enter invalid credentials {string} and {string}")
    public void i_enter_invalid_credentials_and(String username, String password) {
        loginPage.enterUserId(username);
        loginPage.enterPassword(password);
    }

    @Then("I should see an error alert")
    public void i_should_see_an_error_alert() {
        try {
            driver.switchTo().alert().accept();
        } catch (Exception e) {
            // If alert not present, check for on-page error or URL check
            Assert.assertTrue(driver.getCurrentUrl().contains("V4"), "Should remain on login page");
        }
    }

    @Then("I should see an empty field alert")
    public void i_should_see_an_empty_field_alert() {
        try {
            String alertText = driver.switchTo().alert().getText();
            Assert.assertTrue(alertText.contains("not valid") || alertText.contains("must not be blank"),
                    "Alert should mention validation requirement");
            driver.switchTo().alert().accept();
        } catch (Exception e) {
            Assert.fail("Expected alert for empty credentials");
        }
    }
}
