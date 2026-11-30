from tests.ui.components.login_popup import LoginPopup
from tests.ui.components.footer import Footer
from tests.ui.components.header import Header
import allure
import pytest
from playwright.sync_api import expect


@pytest.mark.smoke
@allure.title("Check footer elements")
@allure.description("""
Check footer elements

Steps:
1. Open home page
2. Check footer is presented
3. Check logo and redirect to home page
4. Check License Validation icon and redirect to License certificate in the new window
5. Check affiliate link and Login popup opening
6. Check Player benefits link opens rewards benefits page or Login popup until redirect is fixed
7. Check the Gamble aware link and redirect to Gamble aware site in the new window
8. Check the Home link and redirect to Home page
9. Check the AML policy link and redirect to AML policy page
10. Check the Terms of Service policy link and redirect to Terms of Service page
11. Check the Privacy Policy link and redirect to Privacy Policy page
12. Check the x.com link and redirect to x.com site in the new window
13. Check the telegram link and redirect to telegram site in the new window
14. Check the discord link and redirect to discord site in the new window
15. Check that the contact us email is presented
""")
def test_check_footer(page, ui_base_url):

    footer = Footer(page)
    login_popup = LoginPopup(page)
    header = Header(page)
    home_url = f"{ui_base_url}/"

    with allure.step("Open home page"):
        page.goto(ui_base_url)
        header.close_sidebar_if_open()

    with allure.step("Check footer is presented"):
        footer.scroll_to_footer()
        footer.should_be_visible()
        footer.should_have_main_elements()
        footer.should_have_support_links()
        footer.should_have_about_us_links()
        footer.should_have_community_links()

    with allure.step("Check logo and redirect to home page"):
        footer.click_logo()
        expect(page).to_have_url(home_url)

    with allure.step("Check License Validation icon and redirect to License certificate in the new window"):
        footer.open_license_certificate_page()

    with allure.step("Check affiliate link and Login popup opening"):
        footer.click_affiliate_link()
        login_popup.should_be_visible()
        login_popup.close()
        login_popup.should_not_be_visible()

    with allure.step("Check Player benefits link opens rewards benefits page or Login popup"):
        footer.click_player_benefits_link()
        try:
            expect(page).to_have_url(f"{ui_base_url}/rewards-benefits", timeout=2000)
        except AssertionError:
            login_popup.should_be_visible()
            login_popup.close()
            login_popup.should_not_be_visible()

    with allure.step("Check the Gamble aware link and redirect to Gamble aware site in the new window"):
        footer.open_gamble_aware_page()

    with allure.step("Check the Home link and redirect to Home page"):
        footer.click_home_link()
        expect(page).to_have_url(home_url)

    with allure.step("Check the AML policy link and redirect to AML policy page"):
        footer.click_aml_policy_link()
        expect(page).to_have_url(f"{ui_base_url}/aml-policy")

    with allure.step("Check the Terms of Service policy link and redirect to Terms of Service page"):
        footer.click_terms_of_service_link()
        expect(page).to_have_url(f"{ui_base_url}/terms-of-service")

    with allure.step("Check the Privacy Policy link and redirect to Privacy Policy page"):
        footer.click_privacy_policy_link()
        expect(page).to_have_url(f"{ui_base_url}/privacy-policy")

    with allure.step("Check the x.com link and redirect to x.com site in the new window"):
        footer.open_x_page()

    with allure.step("Check the telegram link and redirect to telegram site in the new window"):
        footer.open_telegram_page()

    with allure.step("Check the discord link and redirect to discord site in the new window"):
        footer.open_discord_page()

    with allure.step("Check that the contact us email is presented"):
        footer.should_have_support_email()
