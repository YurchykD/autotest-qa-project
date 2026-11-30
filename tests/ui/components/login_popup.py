from playwright.sync_api import expect

class LoginPopup:
    def __init__(self, page):
        self.page = page
        self.open_login_btn = page.get_by_role("button", name="Log In")
        self.username = page.get_by_role("textbox", name="Enter Username / Email")
        self.password = page.get_by_role("textbox", name="Enter Password")
        self.login_btn = page.get_by_role("button", name="Log In")
        self.two_fa_input = page.get_by_role("textbox", name="Enter 2 Factor Code")
        self.confirm_2fa_btn = page.get_by_role("button", name="Confirm")
        self.error_required_code = page.get_by_text("Code is a required field")
        self.error_wrong_creds = page.get_by_text("Your credentials are not correct")
        self.error_not_valid_username = page.get_by_text("Enter a valid username or email")
        self.root = page.locator(
            ".modal-content-wrapper:has(input[name='username']):has(input[name='password'])"
        )
        self.close_button = self.root.locator(
            "button:has(svg[data-testid='CloseRoundedIcon'])"
        ).last

    def open_login_form(self):
        self.open_login_btn.click()

    def login(self, user, password):
        self.username.fill(user)
        self.password.fill(password)
        self.login_btn.click()

    def confirm(self):
        self.confirm_2fa_btn.click()

    def submit_2fa(self, code):
        expect(self.two_fa_input).to_be_visible()
        self.two_fa_input.click()
        self.two_fa_input.press_sequentially(code)
        self.confirm_2fa_btn.click()

    def close(self):
        self.close_button.click()

    def should_be_visible(self):
        expect(self.root).to_be_visible()

    def should_not_be_visible(self):
        expect(self.root).not_to_be_visible()
