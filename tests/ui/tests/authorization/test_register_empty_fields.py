from playwright.sync_api import expect
from tests.ui.components.registration_popup import RegisterPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Register with empty fields")
@allure.description("""
Test case: Register with empty fields

Steps:
1. Open Register pop-up
2. Leave fields empty
3. Click Start Playing button
4. Check validation errors
""")

def test_register_empty_fields(page, ui_base_url):
    with allure.step("Open Register pop-up"):
        page.goto(ui_base_url)

    register = RegisterPopup(page)
    with allure.step("Open Register form"):
        register.open_register_form()

    with allure.step("Click Start Playing button with empty fields"):
        register.start_btn.click()

    with allure.step("Check validation errors"):
        expect(register.validation_password).to_be_visible()
        expect(register.validation_email).to_be_visible()
        expect(register.validation_username).to_be_visible()
        expect(register.validation_confirm_password).to_be_visible()

