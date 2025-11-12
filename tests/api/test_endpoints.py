"""
API-тесты для эндпойнтов FastAPI.

Часть 1: Тестирование простых GET-эндпойнтов без параметров.
"""
from decimal import Decimal
import pytest
from httpx import AsyncClient


# ============== Healthcheck ==============

@pytest.mark.api
async def test_health_check(client: AsyncClient):
    """
    Тест healthcheck эндпойнта.
    
    Проверяем:
    - Статус код 200
    - Структуру ответа (status, timestamp)
    - Значение status == "ok"
    """

    response = await client.get("/health")
    
    assert response.status_code == 200
    
    data = response.json()
    assert "status" in data
    assert "timestamp" in data
    assert data["status"] == "ok"


# ============== Users ==============


@pytest.mark.api
async def test_get_users_success(client: AsyncClient):
    """
    Тест получения списка всех пользователей.
    
    Проверяем:
    - Статус код 200
    - Возвращается список из 3 пользователей (из mock-данных)
    - Структуру объектов (id, name, email, created_at)
    - Корректность данных первого пользователя
    """
    response = await client.get("/users")
    
    assert response.status_code == 200
    
    users = response.json()
    assert isinstance(users, list)
    assert len(users) == 3
    
    # Проверяем структуру первого пользователя
    first_user = users[0]
    assert "id" in first_user
    assert "name" in first_user
    assert "email" in first_user
    assert "created_at" in first_user
    
    # Проверяем конкретные данные (из INITIAL_USERS в conftest.py)
    assert first_user["id"] == 1
    assert first_user["name"] == "Alice Johnson"
    assert first_user["email"] == "alice@example.com"


@pytest.mark.api
async def test_get_users_response_format(client: AsyncClient):
    """
    Тест формата ответа /users (все поля присутствуют у всех пользователей).
    
    Проверяем:
    - У каждого пользователя есть все обязательные поля
    - email имеет формат email (содержит @)
    - id положительный
    """
    response = await client.get("/users")
    
    assert response.status_code == 200
    
    users = response.json()
    
    required_fields = ["id", "name", "email", "created_at"]
    
    for user in users:
        # Проверяем наличие всех полей
        for field in required_fields:
            assert field in user, f"Field '{field}' missing in user {user.get('id')}"
        
        # Дополнительные проверки
        assert isinstance(user["id"], int)
        assert user["id"] > 0
        assert "@" in user["email"], f"Invalid email format: {user['email']}"
        assert len(user["name"]) > 0


# ============== Categories ==============


@pytest.mark.api
async def test_get_categories_success(client: AsyncClient):
    """
    Тест получения списка всех категорий.
    
    Проверяем:
    - Статус код 200
    - Возвращается список из 4 категорий (из mock-данных)
    - Структуру объектов (id, name, description)
    - Корректность данных первой категории
    """
    response = await client.get("/categories")
    
    assert response.status_code == 200
    
    categories = response.json()
    assert isinstance(categories, list)
    assert len(categories) == 4
    
    # Проверяем структуру первой категории
    first_category = categories[0]
    assert "id" in first_category
    assert "name" in first_category
    assert "description" in first_category
    
    # Проверяем конкретные данные
    assert first_category["id"] == 1
    assert first_category["name"] == "Food"
    assert first_category["description"] == "Продукты питания"


@pytest.mark.api
async def test_get_categories_names(client: AsyncClient):
    """
    Тест проверки имён всех категорий.
    
    Проверяем:
    - Наличие всех ожидаемых категорий
    - Уникальность имён
    """
    response = await client.get("/categories")
    
    assert response.status_code == 200
    
    categories = response.json()
    category_names = [c["name"] for c in categories]
    
    # Проверяем наличие всех ожидаемых категорий
    expected_names = ["Food", "Transport", "Entertainment", "Utilities"]
    assert set(category_names) == set(expected_names)
    
    # Проверяем уникальность имён
    assert len(category_names) == len(set(category_names)), "Category names must be unique"

# ============== Transactions: GET /transactions ==============


@pytest.mark.api
async def test_get_transactions_default(client: AsyncClient):
    """
    Тест получения транзакций без параметров (дефолтная пагинация).
    
    Проверяем:
    - Статус код 200
    - Возвращается список (не больше 10 элементов по умолчанию)
    - Структуру объектов транзакций
    """
    response = await client.get("/transactions")
    
    assert response.status_code == 200
    
    transactions = response.json()
    assert isinstance(transactions, list)
    assert len(transactions) == 5  # У нас 5 транзакций в mock-данных
    
    # Проверяем структуру первой транзакции
    if transactions:
        first_txn = transactions[0]
        required_fields = ["id", "amount", "status", "user_id", "category_id", "created_at"]
        for field in required_fields:
            assert field in first_txn


@pytest.mark.api
@pytest.mark.parametrize("status_filter,expected_count", [
    ("pending", 2),      # 2 транзакции со статусом pending
    ("completed", 2),    # 2 транзакции со статусом completed
    ("failed", 1),       # 1 транзакция со статусом failed
])
async def test_get_transactions_filter_by_status(
    client: AsyncClient,
    status_filter: str,
    expected_count: int
):
    """
    Тест фильтрации транзакций по статусу (parametrize).
    
    Проверяем:
    - Количество транзакций соответствует фильтру
    - Все возвращённые транзакции имеют запрашиваемый статус
    """
    response = await client.get(f"/transactions?status={status_filter}")
    
    assert response.status_code == 200
    
    transactions = response.json()
    assert len(transactions) == expected_count
    
    # Проверяем, что все транзакции имеют правильный статус
    for txn in transactions:
        assert txn["status"] == status_filter


@pytest.mark.api
@pytest.mark.parametrize("user_id,expected_count", [
    (1, 2),  # Alice имеет 2 транзакции
    (2, 2),  # Bob имеет 2 транзакции
    (3, 1),  # Charlie имеет 1 транзакцию
])
async def test_get_transactions_filter_by_user(
    client: AsyncClient,
    user_id: int,
    expected_count: int
):
    """
    Тест фильтрации транзакций по пользователю (parametrize).
    
    Проверяем:
    - Количество транзакций соответствует фильтру
    - Все возвращённые транзакции принадлежат указанному пользователю
    """
    response = await client.get(f"/transactions?user_id={user_id}")
    
    assert response.status_code == 200
    
    transactions = response.json()
    assert len(transactions) == expected_count
    
    # Проверяем, что все транзакции принадлежат правильному пользователю
    for txn in transactions:
        assert txn["user_id"] == user_id


@pytest.mark.api
async def test_get_transactions_filter_by_category(client: AsyncClient):
    """
    Тест фильтрации транзакций по категории.
    
    Проверяем:
    - Фильтр по category_id=1 (Food) возвращает 2 транзакции
    """
    response = await client.get("/transactions?category_id=1")
    
    assert response.status_code == 200
    
    transactions = response.json()
    assert len(transactions) == 2
    
    for txn in transactions:
        assert txn["category_id"] == 1


@pytest.mark.api
async def test_get_transactions_pagination(client: AsyncClient):
    """
    Тест пагинации транзакций (limit + offset).
    
    Проверяем:
    - limit=2 возвращает ровно 2 записи
    - offset=2 пропускает первые 2 записи
    - Разные страницы содержат разные транзакции
    """
    # Первая страница (limit=2, offset=0)
    response_page1 = await client.get("/transactions?limit=2&offset=0")
    assert response_page1.status_code == 200
    page1 = response_page1.json()
    assert len(page1) == 2
    
    # Вторая страница (limit=2, offset=2)
    response_page2 = await client.get("/transactions?limit=2&offset=2")
    assert response_page2.status_code == 200
    page2 = response_page2.json()
    assert len(page2) == 2
    
    # Проверяем, что страницы содержат разные транзакции
    page1_ids = {txn["id"] for txn in page1}
    page2_ids = {txn["id"] for txn in page2}
    assert page1_ids.isdisjoint(page2_ids), "Pages should not overlap"


@pytest.mark.api
async def test_get_transactions_combined_filters(client: AsyncClient):
    """
    Тест комбинированных фильтров (user_id + status).
    
    Проверяем:
    - Фильтры применяются одновременно (AND логика)
    """
    response = await client.get("/transactions?user_id=1&status=pending")
    
    assert response.status_code == 200
    
    transactions = response.json()
    assert len(transactions) == 1  # У Alice одна pending транзакция
    
    txn = transactions[0]
    assert txn["user_id"] == 1
    assert txn["status"] == "pending"


# ============== Transactions: POST /transactions ==============


@pytest.mark.api
async def test_create_transaction_success(
    client: AsyncClient,
    make_transaction_payload
):
    """
    Тест успешного создания транзакции.
    
    Проверяем:
    - Статус код 201 (Created)
    - Возвращается созданная транзакция с id
    - Данные соответствуют отправленным
    """
    payload = make_transaction_payload(
        amount=250.75,
        status="pending",
        user_id=1,
        category_id=2
    )
    
    response = await client.post("/transactions", json=payload)
    
    assert response.status_code == 201
    
    created_txn = response.json()
    assert "id" in created_txn
    assert created_txn["amount"] == "250.75"  # Decimal в JSON как string
    assert created_txn["status"] == "pending"
    assert created_txn["user_id"] == 1
    assert created_txn["category_id"] == 2


@pytest.mark.api
async def test_create_transaction_without_category(
    client: AsyncClient,
    make_transaction_payload
):
    """
    Тест создания транзакции без категории (category_id=null).
    
    Проверяем:
    - Статус код 201
    - category_id == null в ответе
    """
    payload = make_transaction_payload(
        amount=100.00,
        user_id=2,
        category_id=None  # Без категории
    )
    
    response = await client.post("/transactions", json=payload)
    
    assert response.status_code == 201
    
    created_txn = response.json()
    assert created_txn["category_id"] is None


@pytest.mark.api
async def test_create_transaction_user_not_found(
    client: AsyncClient,
    make_transaction_payload
):
    """
    Тест создания транзакции с несуществующим пользователем.
    
    Проверяем:
    - Статус код 404 (Not Found)
    - Сообщение об ошибке содержит "User with id=999 not found"
    """
    payload = make_transaction_payload(
        amount=100.00,
        user_id=999,  # Несуществующий пользователь
        category_id=1
    )
    
    response = await client.post("/transactions", json=payload)
    
    assert response.status_code == 404
    
    error = response.json()
    assert "detail" in error
    assert "User with id=999 not found" in error["detail"]


@pytest.mark.api
async def test_create_transaction_category_not_found(
    client: AsyncClient,
    make_transaction_payload
):
    """
    Тест создания транзакции с несуществующей категорией.
    
    Проверяем:
    - Статус код 404 (Not Found)
    - Сообщение об ошибке содержит "Category with id=999 not found"
    """
    payload = make_transaction_payload(
        amount=100.00,
        user_id=1,
        category_id=999  # Несуществующая категория
    )
    
    response = await client.post("/transactions", json=payload)
    
    assert response.status_code == 404
    
    error = response.json()
    assert "detail" in error
    assert "Category with id=999 not found" in error["detail"]


@pytest.mark.api
@pytest.mark.parametrize("invalid_amount", [
    0,       # Ноль
    -10.50,  # Отрицательное число
    -0.01,   # Отрицательное маленькое число
])
async def test_create_transaction_invalid_amount(
    client: AsyncClient,
    make_transaction_payload,
    invalid_amount: float
):
    """
    Тест создания транзакции с невалидной суммой (parametrize).
    
    Проверяем:
    - Статус код 422 (Validation Error) от Pydantic
    - amount должно быть > 0
    """
    payload = make_transaction_payload(
        amount=invalid_amount,
        user_id=1,
        category_id=1
    )
    
    response = await client.post("/transactions", json=payload)
    
    assert response.status_code == 422  # Pydantic validation error


# ============== Transactions: GET /transactions/{id} ==============


@pytest.mark.api
async def test_get_transaction_by_id_success(client: AsyncClient):
    """
    Тест получения транзакции по ID с деталями (user + category).
    
    Проверяем:
    - Статус код 200
    - Вложенные объекты user и category присутствуют
    - Корректность данных
    """
    response = await client.get("/transactions/1")
    
    assert response.status_code == 200
    
    txn = response.json()
    
    # Проверяем основные поля транзакции
    assert txn["id"] == 1
    assert txn["amount"] == "150.50"
    assert txn["status"] == "completed"
    assert txn["user_id"] == 1
    assert txn["category_id"] == 1
    
    # Проверяем вложенный объект user (JOIN)
    assert "user" in txn
    assert txn["user"]["id"] == 1
    assert txn["user"]["name"] == "Alice Johnson"
    assert txn["user"]["email"] == "alice@example.com"
    
    # Проверяем вложенный объект category (JOIN)
    assert "category" in txn
    assert txn["category"]["id"] == 1
    assert txn["category"]["name"] == "Food"


@pytest.mark.api
async def test_get_transaction_by_id_without_category(client: AsyncClient):
    """
    Тест получения транзакции без категории (category=null).
    
    Проверяем:
    - Статус код 200
    - category == null
    - user присутствует
    """
    response = await client.get("/transactions/5")  # ID 5 без категории
    
    assert response.status_code == 200
    
    txn = response.json()
    assert txn["id"] == 5
    assert txn["category_id"] is None
    assert txn["category"] is None
    assert "user" in txn
    assert txn["user"]["id"] == 3


@pytest.mark.api
async def test_get_transaction_by_id_not_found(client: AsyncClient):
    """
    Тест получения несуществующей транзакции.
    
    Проверяем:
    - Статус код 404 (Not Found)
    - Сообщение об ошибке
    """
    response = await client.get("/transactions/999")
    
    assert response.status_code == 404
    
    error = response.json()
    assert "detail" in error
    assert "Transaction with id=999 not found" in error["detail"]


# ============== Transactions: PATCH /transactions/{id}/status ==============


@pytest.mark.api
async def test_update_transaction_status_success(
    client: AsyncClient,
    make_status_update_payload
):
    """
    Тест успешного обновления статуса транзакции.
    
    Проверяем:
    - Статус код 200
    - Статус изменился на новый
    - Остальные поля не изменились
    """
    # Сначала получаем текущую транзакцию
    response_before = await client.get("/transactions/2")
    txn_before = response_before.json()
    assert txn_before["status"] == "pending"
    
    # Обновляем статус
    payload = make_status_update_payload("completed")
    response = await client.patch("/transactions/2/status", json=payload)
    
    assert response.status_code == 200
    
    txn_after = response.json()
    assert txn_after["status"] == "completed"
    assert txn_after["id"] == txn_before["id"]
    assert txn_after["amount"] == txn_before["amount"]
    assert txn_after["user_id"] == txn_before["user_id"]


@pytest.mark.api
@pytest.mark.parametrize("new_status", ["pending", "completed", "failed"])
async def test_update_transaction_status_all_values(
    client: AsyncClient,
    make_status_update_payload,
    new_status: str
):
    """
    Тест обновления статуса на все возможные значения (parametrize).
    
    Проверяем:
    - Все три статуса валидны
    """
    payload = make_status_update_payload(new_status)
    response = await client.patch("/transactions/1/status", json=payload)
    
    assert response.status_code == 200
    
    txn = response.json()
    assert txn["status"] == new_status


@pytest.mark.api
async def test_update_transaction_status_not_found(
    client: AsyncClient,
    make_status_update_payload
):
    """
    Тест обновления статуса несуществующей транзакции.
    
    Проверяем:
    - Статус код 404 (Not Found)
    """
    payload = make_status_update_payload("completed")
    response = await client.patch("/transactions/999/status", json=payload)
    
    assert response.status_code == 404
    
    error = response.json()
    assert "Transaction with id=999 not found" in error["detail"]


# ============== Transactions: GET /transactions/summary ==============


@pytest.mark.api
async def test_get_transactions_summary_structure(client: AsyncClient):
    """
    Тест структуры ответа /transactions/summary.
    
    Проверяем:
    - Статус код 200
    - Наличие полей items и grand_total
    - Структуру элементов (category_name, status, count, total)
    """
    response = await client.get("/transactions/summary")
    
    assert response.status_code == 200
    
    summary = response.json()
    assert "items" in summary
    assert "grand_total" in summary
    
    items = summary["items"]
    assert isinstance(items, list)
    assert len(items) > 0
    
    # Проверяем структуру первого элемента
    first_item = items[0]
    assert "category_name" in first_item
    assert "status" in first_item
    assert "count" in first_item
    assert "total" in first_item


@pytest.mark.api
async def test_get_transactions_summary_calculations(client: AsyncClient):
    """
    Тест правильности расчётов в /transactions/summary.
    
    Проверяем:
    - grand_total совпадает с суммой всех транзакций
    - Суммы по группам корректны
    """
    response = await client.get("/transactions/summary")
    
    assert response.status_code == 200
    
    summary = response.json()
    
    # Проверяем grand_total
    # У нас в mock: 150.50 + 75.00 + 200.00 + 50.75 + 120.00 = 596.25
    expected_grand_total = Decimal("596.25")
    actual_grand_total = Decimal(summary["grand_total"])
    assert actual_grand_total == expected_grand_total
    
    # Проверяем, что сумма всех групп равна grand_total
    sum_of_groups = sum(Decimal(item["total"]) for item in summary["items"])
    assert sum_of_groups == expected_grand_total


@pytest.mark.api
async def test_get_transactions_summary_sorting(client: AsyncClient):
    """
    Тест сортировки результатов summary (по убыванию total).
    
    Проверяем:
    - Элементы отсортированы по total DESC
    """
    response = await client.get("/transactions/summary")
    
    assert response.status_code == 200
    
    summary = response.json()
    items = summary["items"]
    
    # Проверяем, что каждый следующий total <= предыдущего
    for i in range(len(items) - 1):
        current_total = Decimal(items[i]["total"])
        next_total = Decimal(items[i + 1]["total"])
        assert current_total >= next_total, "Items should be sorted by total DESC"