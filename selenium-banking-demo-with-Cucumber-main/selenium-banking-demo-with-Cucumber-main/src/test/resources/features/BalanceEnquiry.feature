Feature: Balance Enquiry
  As a bank manager
  I want to check the balance of customer accounts
  So that I can assist customers with their enquiries

  Background:
    Given I am on the login page
    When I enter valid credentials
    And I click the login button
    Then I should be redirected to the dashboard
    When I click on "Balance Enquiry" menu
	Then I should see the "Balance Enquiry" form
Scenario Outline: Balance Enquiry Validation 
    When I enter account number "<invalidAccountNumber>"
    Then I should see an error message "<errorMessage>"
Examples:
    | invalidAccountNumber | errorMessage |
    | abcd                 | Characters are not allowed |
    | 123@#                | Special characters are not allowed |





 Scenario: Balance Enquiry Validation - Empty Account Number
    When I enter account number ""
    And I click the submit button
    Then I should see an error message "Account Number must not be blank"

 # Scenario: Balance Enquiry Validation - Numeric Only
 #   When I enter account number "abcd"
 #   Then I should see an error message "Characters are not allowed"

 # Scenario: Balance Enquiry Validation - Special Characters
 #   When I enter account number "123@#"
 #   Then I should see an error message "Special characters are not allowed"

 Scenario: Balance Enquiry - Non-Existent Account
    When I enter account number "999999999"
    And I click the submit button
    Then I should see an error alert or message "Account does not exist"
