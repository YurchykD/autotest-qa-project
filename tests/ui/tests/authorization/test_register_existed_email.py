from playwright.sync_api import expect
from tests.ui.components.registration_popup import RegisterPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Register with existed email")
@allure.description("""
Test case: Register with existed email

Steps:
1. Open Register pop-up
2. Enter existed email
3. Enter valid username
3. Enter valid password and confirm password
4. Check user agreement checkbox
5. Click Start Playing button
6. Check notification error 
""")

def test_register_existed_email(page, ui_base_url, user_pair):
    user = user_pair["main"]

    with allure.step("Open Register pop-up"):
        page.goto(ui_base_url)

    register = RegisterPopup(page)
    with allure.step("Open Register form"):
        register.open_register_form()

    with allure.step("Register with existed email"):
        register.register(user["name"], user["email"], user["password"], user["password"])

    with allure.step("Check notification error with text 'This email already exists'"):
        expect(register.error_email_exists).to_be_visible()
