class RegisterPopup:
    def __init__(self, page):
        self.page = page
        self.open_register_btn = page.get_by_role("button", name="Register")
        self.username = page.get_by_role("textbox", name="Enter Username")
        self.email = page.get_by_role("textbox", name="Enter Email")
        self.password = page.get_by_role("textbox", name="Enter Password")
        self.confirm_password = page.get_by_role("textbox", name="Confirm Password")
        self.start_btn = page.get_by_role("button", name="Start Playing")
        self.error_email_exists = page.get_by_text("This email already exists")
        self.checkbox_agreement = page.get_by_role("checkbox", name="I agree to the User Agreement")
        self.validation_username = page.get_by_text("Username is a required field")
        self.validation_email = page.get_by_text("Email is a required field")
        self.validation_password = page.get_by_text("Password is a required field")
        self.validation_confirm_password = page.get_by_text("Confirm Password is required")

    def open_register_form(self):
        self.open_register_btn.click()

    def register(self, user, email, password, confirm_password):
        self.username.fill(user)
        self.email.fill(email)
        self.password.fill(password)
        self.confirm_password.fill(confirm_password)
        self.checkbox_agreement.click()
        self.start_btn.click()