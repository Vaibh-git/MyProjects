package cucumber.stepdefinitions;

import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import org.openqa.selenium.WebDriver;
import org.testng.Assert;
import pages.DashboardPage;
import utils.DriverManager;

public class DashboardSteps {

    private WebDriver driver = DriverManager.getDriver();
    private DashboardPage dashboardPage = new DashboardPage(driver);

    @Then("the page title should be {string}")
    public void the_page_title_should_be(String expectedTitle) {
        Assert.assertEquals(dashboardPage.getPageTitle(), expectedTitle);
    }

    @Then("I should see the manager ID {string}")
    public void i_should_see_the_manager_id(String expectedId) {
        String actualId = dashboardPage.getManagerId();
        Assert.assertTrue(actualId.contains(expectedId), "Manager ID mismatch: " + actualId);
    }

    @When("I click on {string} menu")
    public void i_click_on_menu(String menuName) {
//        if (menuName.equals("New Customer")) {
//            dashboardPage.clickNewCustomerbutton(); // This clicks the button
//        } else 
        	if (menuName.equals("Balance Enquiry")) {
            dashboardPage.clickBalanceEnquirybutton(); // This clicks the button
        } else {
            // Extend for other menus as needed
            throw new io.cucumber.java.PendingException("Menu click not implemented for: " + menuName);
        }
    }
  @Then("I should see the {string} form")
  public void i_should_see_the_form(String formName) {
      Assert.assertTrue(driver.getPageSource().contains(formName), "Form header " + formName + " not found");
  }
//    @When("I click on {string} button")
//    public void i_click_on_button(String buttonName) {
//        if (buttonName.equals("New Customer")) {
//            dashboardPage.clickNewCustomerbutton(); // This clicks the button
//        } else if (buttonName.equals("Balance Enquiry")) {
//            dashboardPage.clickBalanceEnquirybutton(); // This clicks the button
//        } else {
//            // Extend for other buttons as needed
//            throw new io.cucumber.java.PendingException("Button click not implemented for: " + buttonName);
//        }
//    }

    @When("I click on Log out")
    public void i_click_on_log_out() {
        dashboardPage.clickLogout();
    }

//    @Then("I should see the {string} form")
//    public void i_should_see_the_form(String formName) {
//        // getAddNewCustomerForm returns the header text, so we verify it here
//        // But in i_click_on_menu we already called it.
//        // Let's adjust. getAddNewCustomerForm clicks AND returns text.
//        // We should verify the check here.
//        // Since the previous step already clicked, we can check the header element
//        // directly or
//        // we need to store the result.
//        // A better way for Page Object:
//        // dashboardPage.getAddNewCustomerForm() checks existence.
//        Assert.assertTrue(driver.getPageSource().contains(formName), "Form header " + formName + " not found");
//    }

    @Then("I should be redirected to the login page")
    public void i_should_be_redirected_to_the_login_page() {
        Assert.assertTrue(driver.getCurrentUrl().contains("V4"), "Not redirected to login page");
    }
}
