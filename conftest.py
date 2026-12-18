"""
Фикстура для автоматического запуска fake_api перед тестами.
Сервер стартует в отдельном потоке.
"""
import json
import threading
import time

import allure
import pytest
from fake_api import app


@pytest.fixture(scope="session")
def fake_server():
    """Запускает fake_api на порту 5001."""
    server_thread = threading.Thread(
        target=app.run,
        kwargs={"port": 5001, "debug": False, "use_reloader": False},
        daemon=True,
    )
    server_thread.start()
    time.sleep(0.5)
    yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when != "call" or not report.failed:
        return

    client = item.funcargs.get("client")
    if client is None:
        return

    if client.last_request_body is not None:
        allure.attach(
            json.dumps(
                client.last_request_body,
                indent=2,
                ensure_ascii=False,
            ),
            name="Запрос на момент падения (авто)",
            attachment_type=allure.attachment_type.JSON,
        )

    if client.last_response is not None:
        allure.attach(
            f"Статус: {client.last_response.status_code}\n\n"
            f"{client.last_response.text}",
            name="Ответ на момент падения (авто)",
            attachment_type=allure.attachment_type.TEXT,
        )