import re

from playwright.sync_api import Locator, Page, expect


class Footer:
    def __init__(self, page: Page):
        self.page = page
        self.footer = page.get_by_label("Footer", exact=True)
        self.logo_btn = self.footer.get_by_role(
            "button", name="Navigate to home page"
        )
        self.company_info = self.footer.get_by_label("Company information")
        self.footer_navigation = self.footer.get_by_role(
            "navigation", name="Footer navigation"
        )
        self.affiliate_link = self.footer.get_by_label("Go to Affiliate page")
        self.player_benefits_link = self.footer.get_by_label(
            "Go to Player Benefits page"
        )
        self.gamble_aware_link = self.footer.get_by_label(
            "Visit BeGambleAware for responsible gambling information"
        )
        self.faq_link = self.footer.get_by_label("Go to FAQ page")
        self.home_link = self.footer.get_by_label("Go to Home page")
        self.aml_policy_link = self.footer.get_by_label("Go to AML Policy page")
        self.terms_of_service_link = self.footer.get_by_label(
            "Go to Terms of Service page"
        )
        self.privacy_policy_link = self.footer.get_by_label(
            "Go to Privacy Policy page"
        )
        self.x_link = self.footer.get_by_label(
            "Visit our X (formerly Twitter) page"
        )
        self.telegram_link = self.footer.get_by_label(
            "Visit our Telegram channel"
        )
        self.discord_link = self.footer.get_by_label(
            "Visit our Discord server"
        )
        self.age_restriction_icon = self.footer.get_by_role(
            "img", name="18+ Age Restriction - Must be 18 years or older"
        )
        self.anj_certification_seal = self.footer.get_by_label(
            "ANJ certification seal"
        )
        self.company_registration_info = self.footer.get_by_label(
            "Company registration information"
        )
        self.support_email_link = self.footer.get_by_label(
            "Send email to support@example.com"
        )
        self.copyright_info = self.footer.get_by_label("Copyright information")

    def should_be_visible(self):
        expect(self.footer).to_be_visible()

    def should_have_main_elements(self):
        expect(self.logo_btn).to_be_visible()
        expect(self.company_info).to_be_visible()
        expect(self.footer_navigation).to_be_visible()
        expect(self.age_restriction_icon).to_be_visible()
        expect(self.anj_certification_seal).to_be_visible()
        expect(self.company_registration_info).to_be_visible()
        expect(self.support_email_link).to_be_visible()
        expect(self.copyright_info).to_be_visible()

    def should_have_support_links(self):
        expect(self.affiliate_link).to_be_visible()
        expect(self.player_benefits_link).to_be_visible()
        expect(self.gamble_aware_link).to_be_visible()
        expect(self.faq_link).to_be_visible()

    def should_have_about_us_links(self):
        expect(self.home_link).to_be_visible()
        expect(self.aml_policy_link).to_be_visible()
        expect(self.terms_of_service_link).to_be_visible()
        expect(self.privacy_policy_link).to_be_visible()

    def should_have_community_links(self):
        expect(self.x_link).to_be_visible()
        expect(self.telegram_link).to_be_visible()
        expect(self.discord_link).to_be_visible()

    def should_have_support_email(self):
        expect(self.support_email_link).to_be_visible()
        expect(self.support_email_link).to_have_attribute(
            "href", "mailto:support@example.com"
        )

    def _scroll_to(self, locator: Locator):
        expect(locator).to_be_attached()
        locator.evaluate(
            """element => {
                element.scrollIntoView({ block: "center", inline: "nearest" });
            }"""
        )

    def _click_footer_link(self, locator: Locator):
        self._scroll_to(locator)
        locator.click()

    def scroll_to_footer(self):
        self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        self._scroll_to(self.footer)
        expect(self.footer).to_be_visible()

    def click_logo(self):
        self._scroll_to(self.logo_btn)
        self.logo_btn.evaluate("element => element.click()")

    def click_affiliate_link(self):
        self._click_footer_link(self.affiliate_link)

    def click_player_benefits_link(self):
        self._click_footer_link(self.player_benefits_link)

    def click_faq_link(self):
        self._click_footer_link(self.faq_link)

    def click_home_link(self):
        self._click_footer_link(self.home_link)

    def click_aml_policy_link(self):
        self._click_footer_link(self.aml_policy_link)

    def click_terms_of_service_link(self):
        self._click_footer_link(self.terms_of_service_link)

    def click_privacy_policy_link(self):
        self._click_footer_link(self.privacy_policy_link)

    def open_license_certificate_page(self):
        self._scroll_to(self.anj_certification_seal)
        with self.page.expect_popup() as popup_info:
            self.anj_certification_seal.click()

        popup = popup_info.value
        expect(popup).to_have_url(re.compile("anj|seal", re.IGNORECASE))
        popup.close()

    def open_gamble_aware_page(self):
        self._scroll_to(self.gamble_aware_link)
        with self.page.expect_popup() as popup_info:
            self.gamble_aware_link.click()

        popup = popup_info.value
        expect(popup).to_have_url(re.compile("gambleaware\\.org"))
        popup.close()

    def open_x_page(self):
        self._scroll_to(self.x_link)
        with self.page.expect_popup() as popup_info:
            self.x_link.click()

        popup = popup_info.value
        expect(popup).to_have_url(re.compile("x\\.com"))
        popup.close()

    def open_telegram_page(self):
        self._scroll_to(self.telegram_link)
        with self.page.expect_popup() as popup_info:
            self.telegram_link.click()

        popup = popup_info.value
        expect(popup).to_have_url(re.compile("t\\.me"))
        popup.close()

    def open_discord_page(self):
        self._scroll_to(self.discord_link)
        with self.page.expect_popup() as popup_info:
            self.discord_link.click()

        popup = popup_info.value
        expect(popup).to_have_url(re.compile("discord\\.com"))
        popup.close()
