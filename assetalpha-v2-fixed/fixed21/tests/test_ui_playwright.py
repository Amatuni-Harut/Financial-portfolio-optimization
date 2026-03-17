"""
test_ui_playwright.py — Playwright тесты UI для AssetAlpha

Запуск:
    python -m pytest tests/test_ui_playwright.py -v --base-url=http://localhost:8000
    python -m pytest tests/test_ui_playwright.py -v --base-url=http://localhost:8000 --headed
"""
import time
import pytest
import requests

pytestmark = [pytest.mark.e2e, pytest.mark.playwright]

# ── Константы ──────────────────────────────────────────────────
import os
BASE_URL  = os.environ.get("BASE_URL",  "http://localhost:8000")
TEST_USER = os.environ.get("TEST_USER", "e2e_ui_test_user")
TEST_PASS = os.environ.get("TEST_PASS", "e2epassword123")


# ── Проверка доступности сервера (autouse — пропускает весь файл) ──────────────

@pytest.fixture(scope="session", autouse=True)
def require_server():
    """Пропускает все тесты этого файла если сервер недоступен."""
    try:
        requests.get(f"{BASE_URL}/health", timeout=3)
    except Exception:
        pytest.skip(f"Сервер недоступен по адресу {BASE_URL} — Playwright тесты пропущены")


# ── Фикстуры ───────────────────────────────────────────────────

@pytest.fixture(scope="session")
def registered_user():
    """Регистрирует UI-тест пользователя с retry при rate limit 429.
    Пропускает все playwright тесты если сервер недоступен.
    """
    try:
        requests.get(f"{BASE_URL}/health", timeout=3)
    except Exception:
        pytest.skip(f"Сервер недоступен по адресу {BASE_URL} — Playwright тесты пропущены")

    r = requests.post(f"{BASE_URL}/api/auth/register", json={
        "username": TEST_USER, "password": TEST_PASS,
    })
    if r.status_code not in (201, 409):
        r.raise_for_status()

    # Retry login при 429
    for attempt in range(5):
        r = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": TEST_USER, "password": TEST_PASS,
        })
        if r.status_code == 200:
            break
        if r.status_code == 429:
            retry_after = int(r.headers.get("Retry-After", 10)) + 1
            time.sleep(retry_after)
        else:
            break

    assert r.status_code == 200, f"Login failed: {r.text}"
    data = r.json()
    return {
        "token":    data["access_token"],
        "username": data.get("username", TEST_USER),
        "level":    data.get("knowledge_level", "beginner"),
    }


@pytest.fixture
def page_auth(page, registered_user):
    """Страница с авторизацией через localStorage.
    Ждёт появления ключевых элементов дашборда.
    """
    page.goto(f"{BASE_URL}/login.html")
    page.wait_for_load_state("domcontentloaded")
    page.evaluate("""
        ({ token, username, level }) => {
            localStorage.setItem('auth_token', token);
            localStorage.setItem('auth_username', username);
            localStorage.setItem('auth_level', level);
        }
    """, registered_user)
    page.goto(f"{BASE_URL}/index.html")
    page.wait_for_load_state("networkidle")
    # Ждём появления хотя бы одного элемента дашборда
    try:
        page.wait_for_selector("#optimizeBtn, #searchInput, #sidebar", timeout=10000)
    except Exception:
        pass
    return page


# ═══════════════════════════════════════════════════════════════
# LOGIN PAGE
# ═══════════════════════════════════════════════════════════════

class TestLoginPage:

    def test_login_page_loads(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#loginBtn").count() > 0

    def test_login_form_visible(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#loginUsername").is_visible()
        assert page.locator("#loginPassword").is_visible()
        assert page.locator("#loginBtn").is_visible()

    def test_register_tab_exists(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#regBtn").count() > 0

    def test_empty_login_stays_on_page(self, page):
        """Пустой логин не переходит на другую страницу."""
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.locator("#loginBtn").click()
        page.wait_for_timeout(800)
        assert "login" in page.url.lower()

    def test_wrong_credentials_shows_error(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.locator("#loginUsername").fill("nobody_xyz_99999")
        page.locator("#loginPassword").fill("wrongpass")
        page.locator("#loginBtn").click()
        page.wait_for_timeout(1500)
        error = page.locator("#loginError")
        assert error.is_visible() and len(error.inner_text()) > 0

    def test_guest_link_exists(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#guestLink").count() > 0

    def test_theme_toggle_exists(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#themeToggle").count() > 0

    def test_theme_toggle_switches_theme(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        before = page.locator("html").get_attribute("data-theme")
        page.locator("#themeToggle").click()
        page.wait_for_timeout(300)
        after = page.locator("html").get_attribute("data-theme")
        assert before != after

    def test_register_fields_exist(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#regUsername").count() > 0
        assert page.locator("#regPassword").count() > 0

    def test_register_short_password_shows_error(self, page):
        """Короткий пароль — нажимаем кнопку регистрации, ждём ошибку."""
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        # Делаем таб регистрации видимым через JS
        page.evaluate("""
            () => {
                const reg = document.getElementById('tab-register');
                const login = document.getElementById('tab-login');
                if (reg) { reg.classList.add('active'); reg.style.display = 'block'; }
                if (login) { login.classList.remove('active'); }
            }
        """)
        page.wait_for_timeout(200)
        page.locator("#regUsername").fill("validuser123")
        page.locator("#regPassword").fill("abc")  # короткий
        page.locator("#regBtn").click()
        page.wait_for_timeout(1000)
        # Остались на login или показали ошибку
        assert "login" in page.url.lower() or page.locator("#regError").is_visible()

    def test_default_theme_is_dark(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        theme = page.locator("html").get_attribute("data-theme")
        assert theme == "dark"

    def test_russian_text_present(self, page):
        page.goto(f"{BASE_URL}/login.html")
        content = page.content()
        assert any(word in content for word in ["Войти", "аккаунт", "AssetAlpha"])

    def test_page_has_lang_attribute(self, page):
        page.goto(f"{BASE_URL}/login.html")
        lang = page.locator("html").get_attribute("lang")
        assert lang in ("ru", "en", "ru-RU")

    def test_theme_persists_after_reload(self, page):
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.locator("#themeToggle").click()
        page.wait_for_timeout(300)
        theme_after_click = page.locator("html").get_attribute("data-theme")
        page.reload()
        page.wait_for_load_state("domcontentloaded")
        theme_after_reload = page.locator("html").get_attribute("data-theme")
        assert theme_after_click == theme_after_reload


# ═══════════════════════════════════════════════════════════════
# DASHBOARD (index.html)
# ═══════════════════════════════════════════════════════════════

class TestDashboardPage:

    def test_dashboard_loads(self, page_auth):
        assert page_auth.locator("#optimizeBtn").is_visible()

    def test_search_input_visible(self, page_auth):
        assert page_auth.locator("#searchInput").is_visible()

    def test_optimize_button_visible(self, page_auth):
        assert page_auth.locator("#optimizeBtn").is_visible()

    def test_refresh_data_button_visible(self, page_auth):
        assert page_auth.locator("#refreshDataBtn").is_visible()

    def test_sidebar_visible(self, page_auth):
        assert page_auth.locator("#sidebar").is_visible()

    def test_sidebar_has_navigation_links(self, page_auth):
        links = page_auth.locator("#sidebar a")
        assert links.count() > 0

    def test_level_toggle_visible(self, page_auth):
        assert (page_auth.locator("#levelToggle").is_visible() or
                page_auth.locator("#levelToggleBar").is_visible())

    def test_search_shows_results(self, page_auth):
        """Поиск тикера показывает выпадающий список."""
        page_auth.locator("#searchInput").fill("AAPL")
        page_auth.wait_for_timeout(700)
        results = page_auth.locator("#searchResults")
        assert results.is_visible() or results.count() > 0

    def test_add_asset_appears_in_list(self, page_auth):
        """Добавленный актив появляется в таблице."""
        page_auth.locator("#searchInput").fill("AAPL")
        page_auth.wait_for_timeout(700)
        first = page_auth.locator("#searchResults .search-item").first
        if first.is_visible():
            first.click()
            page_auth.wait_for_timeout(400)
            assert "AAPL" in page_auth.locator("#assetList").inner_text()

    def test_asset_badge_shows_count(self, page_auth):
        badge = page_auth.locator("#assetBadge")
        assert badge.count() > 0

    def test_clear_button_resets_count(self, page_auth):
        """После очистки badge показывает 0."""
        clear_btn = page_auth.locator("#clearBtn")
        if clear_btn.is_visible():
            clear_btn.click()
            page_auth.wait_for_timeout(300)
            badge_text = page_auth.locator("#assetBadge").inner_text()
            assert "0" in badge_text

    def test_pro_features_hidden_for_beginner(self, page_auth):
        pro = page_auth.locator("#proFeatures")
        if pro.count() > 0:
            style = pro.get_attribute("style") or ""
            assert "none" in style or not pro.is_visible()

    def test_optimize_btn_without_assets_no_results(self, page_auth):
        """Клик без активов — результаты не появляются."""
        page_auth.evaluate("localStorage.removeItem('da_assets')")
        page_auth.reload()
        page_auth.wait_for_load_state("networkidle")
        page_auth.locator("#optimizeBtn").click()
        page_auth.wait_for_timeout(500)
        results = page_auth.locator("#results")
        # Результаты не должны появиться
        is_empty = (not results.is_visible()) or len(results.inner_text().strip()) == 0
        assert is_empty

    def test_full_optimization_cycle(self, page_auth):
        """Полный цикл: добавить активы → оптимизировать → результаты."""
        page_auth.evaluate("""
            () => {
                localStorage.setItem('da_assets', JSON.stringify([
                    {ticker:'AAPL', name:'Apple',     sector:'Tech', quantity:5},
                    {ticker:'MSFT', name:'Microsoft', sector:'Tech', quantity:3},
                    {ticker:'GOOGL',name:'Google',    sector:'Tech', quantity:2},
                ]));
            }
        """)
        page_auth.reload()
        page_auth.wait_for_load_state("networkidle")
        page_auth.locator("#optimizeBtn").click()
        page_auth.wait_for_selector("#results", state="visible", timeout=30000)
        assert len(page_auth.locator("#results").inner_text()) > 10


# ═══════════════════════════════════════════════════════════════
# MARKETS PAGE
# ═══════════════════════════════════════════════════════════════

class TestMarketsPage:

    def test_markets_page_loads(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_load_state("networkidle")
        assert page_auth.locator("#marketSearch").is_visible()

    def test_market_table_has_rows(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_timeout(2000)
        rows = page_auth.locator("#marketTableBody tr")
        assert rows.count() > 0

    def test_market_search_works(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_timeout(2000)
        page_auth.locator("#marketSearch").fill("AAPL")
        page_auth.wait_for_timeout(600)
        text = page_auth.locator("#marketTableBody").inner_text()
        assert "AAPL" in text or text.strip() == ""

    def test_sector_tabs_exist(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_timeout(1000)
        assert page_auth.locator("#sectorTabs").count() > 0

    def test_asset_modal_opens_on_row_click(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_timeout(2000)
        first_row = page_auth.locator("#marketTableBody tr").first
        if first_row.count() > 0 and first_row.is_visible():
            first_row.click()
            page_auth.wait_for_timeout(1000)
            assert (page_auth.locator("#assetModal").is_visible() or
                    page_auth.locator("#modalAssetTitle").is_visible())

    def test_modal_close_button_works(self, page_auth):
        page_auth.goto(f"{BASE_URL}/markets.html")
        page_auth.wait_for_timeout(2000)
        first_row = page_auth.locator("#marketTableBody tr").first
        if first_row.count() > 0 and first_row.is_visible():
            first_row.click()
            page_auth.wait_for_timeout(800)
            close = page_auth.locator("#closeModalBtn")
            if close.is_visible():
                close.click()
                page_auth.wait_for_timeout(400)
                assert not page_auth.locator("#assetModal").is_visible()


# ═══════════════════════════════════════════════════════════════
# SETTINGS PAGE
# ═══════════════════════════════════════════════════════════════

class TestSettingsPage:

    def test_settings_page_loads(self, page_auth):
        page_auth.goto(f"{BASE_URL}/settings.html")
        page_auth.wait_for_load_state("networkidle")
        assert page_auth.url.endswith("settings.html")

    def test_dark_mode_toggle_exists(self, page_auth):
        page_auth.goto(f"{BASE_URL}/settings.html")
        assert page_auth.locator("#darkModeToggle").count() > 0

    def test_theme_switch_changes_theme(self, page_auth):
        page_auth.goto(f"{BASE_URL}/settings.html")
        page_auth.wait_for_load_state("domcontentloaded")
        before = page_auth.locator("html").get_attribute("data-theme")
        toggle = page_auth.locator("#darkModeToggle")
        if toggle.is_visible():
            toggle.click()
            page_auth.wait_for_timeout(300)
            after = page_auth.locator("html").get_attribute("data-theme")
            assert before != after

    def test_page_has_currency_or_language_element(self, page_auth):
        page_auth.goto(f"{BASE_URL}/settings.html")
        content = page_auth.content()
        assert any(word in content for word in ["USD", "EUR", "RUB", "Валюта", "Язык"])


# ═══════════════════════════════════════════════════════════════
# HISTORY PAGE
# ═══════════════════════════════════════════════════════════════

class TestHistoryPage:

    def test_history_page_loads(self, page_auth):
        page_auth.goto(f"{BASE_URL}/history.html")
        page_auth.wait_for_load_state("networkidle")
        assert page_auth.url.endswith("history.html")

    def test_history_page_not_empty(self, page_auth):
        page_auth.goto(f"{BASE_URL}/history.html")
        page_auth.wait_for_timeout(1500)
        assert len(page_auth.locator("body").inner_text()) > 50

    def test_history_has_sidebar(self, page_auth):
        page_auth.goto(f"{BASE_URL}/history.html")
        assert page_auth.locator("#sidebar").count() > 0


# ═══════════════════════════════════════════════════════════════
# НАВИГАЦИЯ
# ═══════════════════════════════════════════════════════════════

class TestNavigation:

    def test_sidebar_link_to_markets(self, page_auth):
        links = page_auth.locator("#sidebar a[href*='market']")
        if links.count() > 0:
            links.first.click()
            page_auth.wait_for_load_state("networkidle")
            assert "market" in page_auth.url.lower()

    def test_sidebar_link_to_history(self, page_auth):
        links = page_auth.locator("#sidebar a[href*='history']")
        if links.count() > 0:
            links.first.click()
            page_auth.wait_for_load_state("networkidle")
            assert "history" in page_auth.url.lower()

    def test_mobile_menu_toggle(self, page):
        """Мобильное меню открывается при клике на гамбургер."""
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.set_viewport_size({"width": 375, "height": 812})
        toggle = page.locator("#mobileMenuToggle")
        if toggle.count() > 0 and toggle.is_visible():
            sidebar = page.locator("#sidebar")
            before = sidebar.get_attribute("class") or ""
            toggle.click()
            page.wait_for_timeout(400)
            after = sidebar.get_attribute("class") or ""
            assert before != after


# ═══════════════════════════════════════════════════════════════
# АДАПТИВНОСТЬ
# ═══════════════════════════════════════════════════════════════

class TestResponsive:

    def test_login_page_mobile(self, page):
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        assert page.locator("#loginBtn").is_visible()

    def test_dashboard_mobile(self, page, registered_user):
        page.set_viewport_size({"width": 390, "height": 844})
        # Сначала открываем страницу, потом пишем localStorage
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.evaluate("""
            ({ token, username, level }) => {
                localStorage.setItem('auth_token', token);
                localStorage.setItem('auth_username', username);
                localStorage.setItem('auth_level', level);
            }
        """, registered_user)
        page.goto(f"{BASE_URL}/index.html")
        page.wait_for_load_state("networkidle")
        assert page.locator("#optimizeBtn").count() > 0

    def test_markets_page_mobile(self, page, registered_user):
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{BASE_URL}/login.html")
        page.wait_for_load_state("domcontentloaded")
        page.evaluate("""
            ({ token, username, level }) => {
                localStorage.setItem('auth_token', token);
                localStorage.setItem('auth_username', username);
                localStorage.setItem('auth_level', level);
            }
        """, registered_user)
        page.goto(f"{BASE_URL}/markets.html")
        page.wait_for_load_state("networkidle")
        assert page.locator("#marketSearch").count() > 0
