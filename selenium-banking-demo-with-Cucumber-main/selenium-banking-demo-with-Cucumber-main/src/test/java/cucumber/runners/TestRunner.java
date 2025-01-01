package cucumber.runners;

import io.cucumber.testng.AbstractTestNGCucumberTests;
import io.cucumber.testng.CucumberOptions;

import org.testng.annotations.BeforeTest;
import org.testng.annotations.Optional;
import org.testng.annotations.Parameters;

@CucumberOptions(features = "src/test/resources/features", glue = "cucumber.stepdefinitions", plugin = { "pretty",
                "html:target/cucumber-reports.html" })
public class TestRunner extends AbstractTestNGCucumberTests // AbstractTestNGCucumberTests: Enables TestNG to run
                                                            // Cucumber tests
{
        @BeforeTest // AbstractTestNGCucumberTests has its own @BeforeMethod and @AfterMethod hooks
                    // that manage Cucumber scenarios. Adding another @BeforeMethod will cause
                    // conflicts and unexpected behavior.
        @Parameters({ "browser", "headless" })
        public void defineBrowser(@Optional("chrome") String browser, @Optional("false") String headless) {
                // Use ThreadLocal in DriverManager to ensure thread safety
                utils.DriverManager.setBrowser(browser);
                // Set headless mode as system property for DriverManager
                System.setProperty("headless", headless);
        }
}
