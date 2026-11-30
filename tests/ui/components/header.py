from playwright.sync_api import Page, expect


class Header:
    def __init__(self, page: Page):
        self.page = page
        self.profile_menu_btn = page.locator("button#user-menu")
        self.menu_item_rewards = page.get_by_role("menuitem", name="Rewards")

        self.search_button = page.locator(
            'button:has(svg path[d^="M17.5 17.5L12.5001 12.5"])'
        )
        self.sidebar_toggle_btn = page.locator(
            "button:has(svg[width='16'][height='12'][viewBox='0 0 16 12'])"
        ).first

        self.sidebar = page.locator(".MuiDrawer-root.MuiDrawer-docked")
        self.sidebar_mines_link = self.sidebar.get_by_text("Mines", exact=True)

    def close_sidebar_if_open(self):
        if self.sidebar_mines_link.is_visible():
            self.sidebar_toggle_btn.evaluate("element => element.click()")
            expect(self.sidebar_mines_link).not_to_be_visible()

    def open_sidebar_if_closed(self):
        if not self.sidebar_mines_link.is_visible():
            self.sidebar_toggle_btn.click()
            expect(self.sidebar_mines_link).to_be_visible()

    def is_user_logged_in(self):
        return self.profile_menu_btn.is_visible()

    def open_header_profile_menu(self):
        self.profile_menu_btn.click()

    def open_menu_item_rewards(self):
        self.profile_menu_btn.click()
        self.menu_item_rewards.click()

    def open_search_popup(self):
        expect(self.search_button).to_be_visible()
        self.search_button.click()