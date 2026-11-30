from playwright.sync_api import expect
from tests.ui.components.forgot_password_popup import ForgotPassPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Reset Password successful")
@allure.description("""
Reset Password successful

Steps:
1. Open login pop-up
2. Open forgot password pop-up
3. Fill email
4. Click on Reset Password button
5. Check success notification
""")
def test_reset_password_successful(page, ui_base_url, user_pair):
    user = user_pair["main"]

    with allure.step("Open login page"):
        page.goto(ui_base_url)

    reset = ForgotPassPopup(page)

    with allure.step("Open login pop-up"):
        reset.open_login_form()

    with allure.step("Open forgot password pop-up"):
        reset.open_forgot_password_form()

    with allure.step("Fill email"):
        reset.fill_email_address(user["email"])

    with allure.step("Click on Reset Password button"):
        reset.click_reset_password()

    with allure.step("Check success notification with text 'Email sent successfully. Please check your email to reset the password'"):
        expect(reset.success_notification).to_be_visible()