import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright, expect
from django.test import LiveServerTestCase, Client
from django.contrib.auth import get_user_model
from expenses.models import Expense, Category
from django.db import connection

User = get_user_model()


class TestExpensesE2E(LiveServerTestCase):
    def setUp(self):
        super().setUp()

        self.user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass',
            is_active=True
        )
        self.category = Category.objects.create(name='Test Category')

        self.expense = Expense.objects.create(
            amount=100,
            category=self.category,
            date='2025-11-17T10:00:00Z',
            user=self.user,
            family=None,
            slug='test-expense-slug'
        )
        print("Тестовый пользователь и расход созданы для текущего теста.")

    def tearDown(self):
        super().tearDown()


    def _get_session_cookies(self):
        connection.close()

        client = Client()
        login_successful = client.login(username='testuser', password='testpass')

        if not login_successful:
            raise Exception(
                "Ошибка: Внутренняя аутентификация клиента Django не удалась. Проверьте ваш бэкенд аутентификации.")

        if 'sessionid' not in client.cookies:
            raise Exception("Ошибка: Куки 'sessionid' не найдены после входа.")

        session_key = client.cookies['sessionid'].value

        import urllib.parse
        parsed_url = urllib.parse.urlparse(self.live_server_url)
        domain_or_host = parsed_url.hostname or 'localhost'

        cookies = [
            {
                'name': 'sessionid',
                'value': session_key,
                'domain': domain_or_host,
                'path': '/',
            }
        ]
        print("✅ Куки сессии Django получены.")
        return cookies


    def test_transaction_history_seo(self):
        print("\n--- Запуск test_transaction_history_seo ---")

        cookies = self._get_session_cookies()

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()

            context.add_cookies(cookies)
            print("✅ Playwright контекст создан с аутентифицированной сессией.")

            page = context.new_page()

            target_url = self.live_server_url + "/transaction-history/"
            page.goto(target_url)
            page.wait_for_load_state('networkidle', timeout=15000)

            current_url_after_goto = page.url
            current_title = page.title()
            print(f"После перехода URL: {current_url_after_goto}")
            print(f"Заголовок страницы: {current_title}")

            expect(page).to_have_url(target_url)
            expect(page).to_have_title("История транзакций")

            meta_tag_locator = page.locator('meta[name="description"]')
            expect(meta_tag_locator).to_have_count(1)

            description = meta_tag_locator.get_attribute("content")
            assert description, "Мета-тег <meta name='description'> найден, но его атрибут 'content' пуст."
            print(f"✅ Мета-тег <meta name='description'> успешно найден и не пуст.")

            links = page.locator('a[href*="expense/"]').all()
            assert len(links) >= 1, "На странице не найдено ссылок на детали расходов."

            browser.close()
            print("--- test_transaction_history_seo завершен ---")

    def test_expense_detail(self):
        """Тестирует страницу деталей конкретного расхода."""
        print("\n--- Запуск test_expense_detail ---")

        cookies = self._get_session_cookies()

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()

            context.add_cookies(cookies)
            print("✅ Playwright контекст создан с аутентифицированной сессией.")

            page = context.new_page()

            target_url = self.live_server_url + f"/expense/{self.expense.slug}/"
            page.goto(target_url)
            page.wait_for_load_state('networkidle', timeout=5000)

            print(f"После перехода URL: {page.url}")

            expect(page).to_have_url(target_url)

            assert str(
                self.expense.amount) in page.content(), f"Сумма '{self.expense.amount}' не найдена на странице деталей."

            browser.close()
            print("--- test_expense_detail завершен ---")