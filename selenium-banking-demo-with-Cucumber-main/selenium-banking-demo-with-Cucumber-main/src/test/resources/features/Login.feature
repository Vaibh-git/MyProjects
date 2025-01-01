Feature: Login Functionality
  As a bank manager
  I want to log in to the banking system
  So that I can manage customers and accounts

  Background:
    Given I am on the login page

  @severe
  Scenario: Successful Login with Valid Credentials
    When I enter valid credentials
    And I click the login button
    Then I should be redirected to the dashboard

  Scenario: Login Failure with Invalid Credentials
    When I enter invalid credentials "invalid_user" and "invalid_pass"
    And I click the login button
    Then I should see an error alert

  Scenario: Login Failure with Empty Credentials
    When I click the login button
    Then I should see an empty field alert
