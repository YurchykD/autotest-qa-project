from playwright.sync_api import expect


class ForgotPassPopup:
    def __init__(self, page):
        self.page = page
        self.open_login_btn = page.get_by_role("button", name="Log In")
        self.login_popup = page.get_by_role("dialog")
        self.open_forgot_password_btn = self.login_popup.locator("a").filter(
            has_text="Forgot Password?"
        )
        self.reset_password_btn = page.get_by_role("button", name="Reset Password")
        self.error_email_required = page.get_by_text("Email address is a required")
        self.email = page.get_by_role("textbox", name="Enter Email")
        self.success_notification = page.get_by_text("Email sent successfully. Please check your email to reset the password")


    def open_login_form(self):
        self.open_login_btn.click()

    def open_forgot_password_form(self):
        expect(self.open_forgot_password_btn).to_be_visible()
        self.open_forgot_password_btn.click()

    def click_reset_password(self):
        self.reset_password_btn.click()

    def fill_email_address(self, email):
        self.email.fill(email)

