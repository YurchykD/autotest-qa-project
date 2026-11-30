import re
from playwright.sync_api import Page, expect


class SearchPopup:
    def __init__(self, page: Page):
        self.page = page
        self.root = page.get_by_role("dialog")

        self.search_input = self.root.get_by_placeholder("Search games (min 2 chars)")
        self.provider_select = self.root.get_by_role("combobox").filter(has_text="Provider:")
        self.sort_select = self.root.get_by_role("combobox").filter(has_text="Sort By:")

    def search_game(self, query: str):
        self.search_input.click()
        self.search_input.fill(query)

    def clear_search(self):
        self.search_input.clear()

    def game_link(self, game_slug: str):
        return self.root.locator(f'a[href="/game/{game_slug}"]').first

    def category_button(self, name: str):
        return self.root.get_by_role("button", name=re.compile(fr"{re.escape(name)}$"))

    def close(self):
        self.root.locator("button.modal-close-button").click()