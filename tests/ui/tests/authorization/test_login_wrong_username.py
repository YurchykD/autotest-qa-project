from playwright.sync_api import expect
from tests.ui.components.login_popup import LoginPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Login with wrong password")
@allure.description("""
Test case: Login with wrong password

Steps:
1. Open login pop-up
2. Enter wrong username and valid password
3. Click Login
4. Verify validation error is displayed
""")

def test_login_wrong_username(page, ui_base_url, user_pair):
    user = user_pair["main"]

    with allure.step("Open login pop-up"):
        page.goto(ui_base_url)

        login = LoginPopup(page)

    with allure.step("Open login form"):
        login.open_login_form()

    with allure.step("Login with wrong username"):
        login.login("wrong_username", user["password"])

    with allure.step("Check validation error with text 'Enter a valid username or email'"):
        expect(login.error_not_valid_username).to_be_visible()
