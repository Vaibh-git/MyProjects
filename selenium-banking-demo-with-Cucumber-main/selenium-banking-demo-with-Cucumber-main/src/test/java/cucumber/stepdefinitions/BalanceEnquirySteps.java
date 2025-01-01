package cucumber.stepdefinitions;

import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import org.openqa.selenium.WebDriver;
import org.testng.Assert;
import pages.DashboardPage;
import utils.DriverManager;

public class BalanceEnquirySteps {

    private WebDriver driver = DriverManager.getDriver();
    private DashboardPage dashboardPage = new DashboardPage(driver);

    @Then("I navigate to the Balance Enquiry page")
    public void i_navigate_to_the_balance_enquiry_page() {
        dashboardPage.navigateToBalanceEnquiry();
    }

//    @When("I trigger validation on account number field ")
//    public void i_trigger_validation_on_account_number_field () {
//        dashboardPage.triggerBalanceEnquiryAccountNoValidation();
//    }
    @When("I enter account number {string}")
    public void i_enter_account_number(String accountNo) {
        dashboardPage.enterBalanceEnquiryAccountNo(accountNo);   
    }
    @And("I click the submit button")
    public void i_click_the_submit_button() {
        dashboardPage.submitBalanceEnquiry();
    }


 

    @Then("I should see an error message {string}")
    public void i_should_see_an_error_message(String expectedMessage) {
        String actualMsg = dashboardPage.getValidationMsg();
        Assert.assertTrue(
                actualMsg.contains(expectedMessage) || actualMsg.toLowerCase().contains("required")
                        || actualMsg.contains("not allowed"),
                "Expected message '" + expectedMessage + "' but got '" + actualMsg + "'");
    }

    @Then("I should see an error alert or message {string}")
    public void i_should_see_an_error_alert_or_message(String expectedMessage) {
        Assert.assertTrue(dashboardPage.isErrorMessageDisplayed(),
                "Error message '" + expectedMessage + "' not displayed");
    }
}
