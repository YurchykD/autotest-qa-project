from tests.ui.components.header import Header
from tests.ui.components.rewards_popup import RewardsPopup
import allure
import pytest

@pytest.mark.smoke
@allure.title("Check rewards popup")
@allure.description("""
Check rewards popup

Steps:
1. Open site as logged in user
2. Open Rewards popup from header profile menu
3. Check Progress tab
4. Check Benefits tab
5. Check Rakeback tab
6. Close Rewards popup
7. Check that rewards pop-up is closed
""")
def test_check_rewards_popup(logged_in_page, ui_base_url):
    page = logged_in_page
    header = Header(page)
    rewards_popup = RewardsPopup(page)

    with allure.step("Open site as logged in user"):
        page.goto(ui_base_url)

    with allure.step("Open Rewards popup from header profile menu"):
        header.open_menu_item_rewards()
        rewards_popup.expect_modal_visible()

    with allure.step("Check Progress tab"):
        rewards_popup.open_progress_tab()
        rewards_popup.expect_progress_tab_opened()

    with allure.step("Check Benefits tab"):
        rewards_popup.open_benefits_tab()
        rewards_popup.expect_benefits_tab_opened()

    with allure.step("Check Rakeback tab"):
        rewards_popup.open_rakeback_tab()
        rewards_popup.expect_rakeback_tab_opened()

    with allure.step("Close Rewards popup"):
        rewards_popup.close()

    with allure.step("Check that rewards pop-up is closed"):
        rewards_popup.expect_modal_not_visible()

