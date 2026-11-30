from playwright.sync_api import expect
from tests.ui.components.forgot_password_popup import ForgotPassPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Reset Password with Empty Email")
@allure.description("""
Reset Password with Empty Email

Steps:
1. Open login pop-up
2. Open forgot password pop-up
3. Leave email empty
4. Click on Reset Password button
5. Check validation error
""")
def test_reset_password_empty_email(page, ui_base_url):
    with allure.step("Open login page"):
        page.goto(ui_base_url)

    reset = ForgotPassPopup(page)

    with allure.step(" Open login pop-up"):
        reset.open_login_form()

    with allure.step("Open forgot password pop-up"):
        reset.open_forgot_password_form()

    with allure.step("Click on Reset Password button"):
        reset.click_reset_password()

    with allure.step("Check validation error 'Email address is a required'"):
        expect(reset.error_email_required).to_be_visible()