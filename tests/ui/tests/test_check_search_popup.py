from tests.ui.components.search_popup import SearchPopup
from playwright.sync_api import expect
import allure
import pytest
from tests.ui.components.header import Header


@pytest.mark.smoke
@allure.title("Test search pop-up")
@allure.description("""
Test case: Test search pop-up

Steps:
1. Open home page
2. Open search pop-up from header
3. Search Mines games
4. Check that Mines game is found
5. Clear search field
6. Check that search field is empty
7. Check that game categories are presented
8. Check that providers sorting is presented
9. Check that popularity sorting is presented
10. Close search pop-up
11. Check that search pop-up is closed
""")
def test_check_search_popup(page, ui_base_url):
    header = Header(page)
    search_popup = SearchPopup(page)

    with allure.step("Open home page"):
        page.goto(ui_base_url)

    with allure.step("Open search pop-up from header"):
        header.open_search_popup()
        expect(search_popup.root).to_be_visible()

    with allure.step("Search Mines games"):
        search_popup.search_game("mines")

    with allure.step("Check that Mines game is found"):
        expect(search_popup.game_link("mines")).to_be_visible()

    with allure.step("Clear search field"):
        search_popup.clear_search()

    with allure.step("Check that search field is empty"):
        expect(search_popup.search_input).to_have_value("")

    with allure.step("Check that game categories are presented"):
        for category in [
            "All Games",
            "Slots",
            "Table Games",
            "Game Shows",
            "Live Casino",
            "Bonus Buys",
        ]:
            expect(search_popup.category_button(category)).to_be_visible()

    with allure.step("Check that providers sorting is presented"):
        expect(search_popup.provider_select).to_be_visible()
        expect(search_popup.provider_select).to_contain_text("Provider:")
        expect(search_popup.provider_select).to_contain_text("All")

    with allure.step("Check that popularity sorting is presented"):
        expect(search_popup.sort_select).to_be_visible()
        expect(search_popup.sort_select).to_contain_text("Sort By:")
        expect(search_popup.sort_select).to_contain_text("Popularity")

    with allure.step("Close search pop-up"):
        search_popup.close()

    with allure.step("Check that search pop-up is closed"):
        expect(search_popup.root).to_be_hidden()