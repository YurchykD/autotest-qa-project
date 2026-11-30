from playwright.sync_api import expect


class RewardsPopup:
    def __init__(self, page):
        self.page = page

        # modal wrapper
        self.modal = page.locator(".modal-content-wrapper")

        # tabs
        self.tab_progress = page.get_by_role("tab", name="Progress", exact=True)
        self.tab_benefits = page.get_by_role("tab", name="Benefits", exact=True)
        self.tab_rakeback = page.get_by_role("tab", name="Rakeback", exact=True)

        # panels
        self.progress_panel = page.locator("#tabpanel-progress")
        self.benefits_panel = page.locator("#tabpanel-benefits")
        self.rakeback_panel = page.locator("#tabpanel-rakeback")

        # content only where it is stable
        self.header_progress = self.progress_panel.get_by_role(
            "heading",
            name="Your Progress",
            exact=True
        )

        # close button
        self.button_close = self.modal.locator("button.modal-close-button")

    def close(self):
        self.button_close.click()

    def open_progress_tab(self):
        self.tab_progress.click()

    def open_benefits_tab(self):
        self.tab_benefits.click()

    def open_rakeback_tab(self):
        self.tab_rakeback.click()

    def expect_progress_tab_opened(self):
        expect(self.tab_progress).to_have_attribute("aria-selected", "true")
        expect(self.progress_panel).to_be_visible()
        expect(self.header_progress).to_be_visible()

    def expect_benefits_tab_opened(self):
        expect(self.tab_benefits).to_have_attribute("aria-selected", "true")
        expect(self.benefits_panel).to_be_visible()

    def expect_rakeback_tab_opened(self):
        expect(self.tab_rakeback).to_have_attribute("aria-selected", "true")
        expect(self.rakeback_panel).to_be_visible()

    def expect_modal_visible(self):
        expect(self.modal).to_be_visible()

    def expect_modal_not_visible(self):
        expect(self.modal).not_to_be_visible()