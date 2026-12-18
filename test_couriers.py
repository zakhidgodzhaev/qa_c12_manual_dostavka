"""Стартовые тесты клиента из предыдущего спринта."""

import json
import os

import allure
import pytest
import requests
from dotenv import load_dotenv

from api_client import CourierAPIClient
from models import CourierModel

load_dotenv()


@allure.step("Подготовка данных курьера")
def prepare_courier_payload(data):
    return data.copy()


@allure.step("Отправка запроса на создание курьера")
def send_create_request(client, payload):
    response = client.create_courier(payload)

    allure.attach(
        json.dumps(payload, indent=2, ensure_ascii=False),
        name="Тело запроса",
        attachment_type=allure.attachment_type.JSON,
    )

    allure.attach(
        json.dumps(response, indent=2, ensure_ascii=False),
        name="Тело ответа",
        attachment_type=allure.attachment_type.JSON,
    )

    allure.attach(
        f"curl -X POST '{client.base_url}/couriers' "
        "-H 'Content-Type: application/json' "
        "-H 'Authorization: Bearer <TOKEN>' "
        f"-d '{json.dumps(payload, ensure_ascii=False)}'",
        name="curl для воспроизведения",
        attachment_type=allure.attachment_type.TEXT,
    )

    return response


@allure.step("Проверка ответа при создании курьера")
def check_create_response(response):
    assert "id" in response
    assert isinstance(response["id"], int)


@pytest.fixture(scope="session")
def client():
    """Создаёт клиент API один раз за сессию."""
    base_url = os.getenv("API_BASE_URL", "http://127.0.0.1:5001/api")
    token = os.getenv("AUTH_TOKEN", "test_token_123")
    return CourierAPIClient(base_url, token)


@pytest.fixture
def new_courier_data():
    """Возвращает данные для создания курьера."""
    return {
        "first_name": "Мария",
        "last_name": "Сидорова",
        "phone": "+79997654321",
    }


@pytest.mark.usefixtures("fake_server")
class TestCourierClient:

    def test_get_courier_by_id(self, client):
        courier = client.get_courier_by_id(1)

        validated = CourierModel(**courier)

        assert validated.id == 1
        assert validated.first_name == "Иван"

    def test_update_courier(self, client, new_courier_data):
        # Arrange
        payload = prepare_courier_payload(new_courier_data)
        created = send_create_request(client, payload)
        check_create_response(created)
        courier_id = created["id"]

        # Act
        updated = client.update_courier(
            courier_id,
            {"first_name": "Анна"}
        )

        # Assert
        assert updated["first_name"] == "Анна"

    def test_delete_courier(self, client, new_courier_data):
        # Arrange
        created = client.create_courier(new_courier_data)
        courier_id = created["id"]

        # Act
        result = client.delete_courier(courier_id)

        # Assert
        assert result == {"status": "deleted"}

        with pytest.raises(requests.exceptions.HTTPError) as error:
            client.get_courier_by_id(courier_id)

        assert error.value.response.status_code == 404

    def test_create_courier_without_first_name(self, client):
        # Arrange
        data = {
            "last_name": "Сидорова",
            "phone": "+79997654321",
        }

        # Act и Assert
        with pytest.raises(requests.exceptions.HTTPError):
            client.create_courier(data)

    def test_update_nonexistent_courier(self, client):
        # Arrange
        courier_id = 99999
        data = {"first_name": "Анна"}

        # Act и Assert
        with pytest.raises(requests.exceptions.HTTPError):
            client.update_courier(courier_id, data)
