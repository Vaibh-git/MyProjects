package cucumber.stepdefinitions;

import io.cucumber.java.After;
import io.cucumber.java.Before;
import utils.DriverManager;

public class Hooks {

    @Before// Cucumber @Before (runs before each scenario)
    public void setUp() {
        // Read browser from ThreadLocal (set by TestRunner) or default to chrome
        String browser = DriverManager.getBrowser();
        if (browser == null) {
            browser = "chrome";
        }
        DriverManager.initDriver(browser);// OPENS browser
    }

    @After// Cucumber @After (runs after each scenario)
    public void tearDown() {
        DriverManager.quitDriver();// CLOSES browser
    }
}
