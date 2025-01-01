Feature: Dashboard Functionality
  As a logged-in bank manager
  I want to view the dashboard and navigate to different sections
  So that I can perform my duties

  Background:
    Given I am on the login page
    When I enter valid credentials
    And I click the login button
    Then I should be redirected to the dashboard

  Scenario: Verify Dashboard Elements
    And the page title should be "Guru99 Bank Manager HomePage"
    And I should see the manager ID "mngr651592"

  #Scenario: Verify Balance Enquiry Navigation
  #  When I click on "Balance Enquiry" menu
  #  Then I should see the "Balance Enquiry" form

  Scenario: Successful Logout
    When I click on Log out
    Then I should be redirected to the login page
