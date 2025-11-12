"""
E2E-тесты для проверки полных сценариев транзакций.

Включает примеры сырых SQL-запросов для обучения:
- INNER JOIN, LEFT JOIN, RIGHT JOIN
- GROUP BY + агрегаты
- Subqueries
- WHERE + фильтры

Тесты работают с реальной БД и проверяют целостность данных.
"""

import pytest
from decimal import Decimal
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


# ============== E2E сценарии ==============


@pytest.mark.e2e
async def test_transaction_full_lifecycle(client: AsyncClient, db_session: AsyncSession):
    """
    E2E-сценарий: полный жизненный цикл транзакции.
    
    Шаги:
    1. Создаём транзакцию
    2. Проверяем, что она появилась в списке
    3. Получаем её с деталями (JOIN)
    4. Обновляем статус
    5. Проверяем обновление через SQL
    """
    # Шаг 1: Создаём транзакцию
    create_payload = {
        "amount": 500.00,
        "status": "pending",
        "user_id": 1,
        "category_id": 1,
    }
    
    response = await client.post("/transactions", json=create_payload)
    assert response.status_code == 201
    
    created_txn = response.json()
    txn_id = created_txn["id"]
    assert created_txn["amount"] == "500.00"
    assert created_txn["status"] == "pending"
    
    # Шаг 2: Проверяем, что транзакция в списке
    response = await client.get("/transactions")
    assert response.status_code == 200
    
    transactions = response.json()
    txn_ids = [t["id"] for t in transactions]
    assert txn_id in txn_ids, "Созданная транзакция должна быть в списке"
    
    # Шаг 3: Получаем транзакцию с деталями (проверяем JOIN)
    response = await client.get(f"/transactions/{txn_id}")
    assert response.status_code == 200
    
    txn_details = response.json()
    assert "user" in txn_details
    assert txn_details["user"]["name"] == "Alice Johnson"
    assert "category" in txn_details
    assert txn_details["category"]["name"] == "Food"
    
    # Шаг 4: Обновляем статус
    update_payload = {"status": "completed"}
    response = await client.patch(f"/transactions/{txn_id}/status", json=update_payload)
    assert response.status_code == 200
    
    updated_txn = response.json()
    assert updated_txn["status"] == "completed"
    
    # Шаг 5: Проверяем обновление через SQL
    query = text("SELECT status FROM transactions WHERE id = :txn_id")
    result = await db_session.execute(query, {"txn_id": txn_id})
    row = result.fetchone()
    assert row.status == "completed", "Статус должен быть обновлён в БД"


@pytest.mark.e2e
async def test_transaction_with_rollback_scenario(
    client: AsyncClient, 
    db_session: AsyncSession
):
    """
    E2E-сценарий: создание → ошибка → rollback.
    
    Проверяем, что при попытке создать транзакцию с несуществующим user_id
    происходит откат и БД остаётся в консистентном состоянии.
    """
    # Запоминаем количество транзакций до попытки создания
    count_before_query = text("SELECT COUNT(*) as cnt FROM transactions")
    result = await db_session.execute(count_before_query)
    count_before = result.scalar()
    
    # Пытаемся создать транзакцию с несуществующим пользователем
    invalid_payload = {
        "amount": 100.00,
        "status": "pending",
        "user_id": 999,  # Несуществующий пользователь
        "category_id": 1,
    }
    
    response = await client.post("/transactions", json=invalid_payload)
    assert response.status_code == 404
    
    # Проверяем, что количество транзакций не изменилось (rollback сработал)
    result = await db_session.execute(count_before_query)
    count_after = result.scalar()
    assert count_after == count_before, "Количество транзакций должно остаться неизменным"


# ============== SQL примеры для обучения ==============


@pytest.mark.e2e
async def test_sql_inner_join_example(db_session: AsyncSession):
    """
    Пример INNER JOIN: получить транзакции с данными пользователей.
    
    SQL:
    ```sql
    SELECT 
        t.id,
        t.amount,
        t.status,
        u.name as user_name,
        u.email as user_email
    FROM transactions t
    INNER JOIN users u ON t.user_id = u.id
    WHERE t.status = 'completed'
    ORDER BY t.amount DESC
    ```
    
    INNER JOIN возвращает только транзакции с существующими пользователями.
    """
    query = text("""
        SELECT 
            t.id,
            t.amount,
            t.status,
            u.name as user_name,
            u.email as user_email
        FROM transactions t
        INNER JOIN users u ON t.user_id = u.id
        WHERE t.status = 'completed'
        ORDER BY t.amount DESC
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    # Проверяем результаты
    assert len(rows) > 0, "Должны быть completed транзакции"
    
    for row in rows:
        assert row.status == "completed"
        assert row.user_name is not None
        assert "@" in row.user_email
        print(f"Transaction #{row.id}: {row.amount} by {row.user_name} ({row.user_email})")


@pytest.mark.e2e
async def test_sql_left_join_example(db_session: AsyncSession):
    """
    Пример LEFT JOIN: получить ВСЕ категории + их транзакции (включая без транзакций).
    
    SQL:
    ```sql
    SELECT 
        c.id as category_id,
        c.name as category_name,
        COUNT(t.id) as transaction_count,
        COALESCE(SUM(t.amount), 0) as total_amount
    FROM categories c
    LEFT JOIN transactions t ON c.id = t.category_id
    GROUP BY c.id, c.name
    ORDER BY transaction_count DESC
    ```
    
    LEFT JOIN гарантирует, что ВСЕ категории попадут в результат,
    даже если у них нет транзакций (transaction_count = 0).
    """
    query = text("""
        SELECT 
            c.id as category_id,
            c.name as category_name,
            COUNT(t.id) as transaction_count,
            COALESCE(SUM(t.amount), 0) as total_amount
        FROM categories c
        LEFT JOIN transactions t ON c.id = t.category_id
        GROUP BY c.id, c.name
        ORDER BY transaction_count DESC
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    # Проверяем, что все 4 категории присутствуют
    assert len(rows) == 4, "Должны быть все категории (даже без транзакций)"
    
    category_names = [row.category_name for row in rows]
    assert "Food" in category_names
    assert "Transport" in category_names
    assert "Entertainment" in category_names
    assert "Utilities" in category_names
    
    for row in rows:
        print(f"{row.category_name}: {row.transaction_count} transactions, "
              f"total: {row.total_amount}")
        
        # Проверяем, что у категорий без транзакций count = 0
        if row.transaction_count == 0:
            assert float(row.total_amount) == 0.0


@pytest.mark.e2e
async def test_sql_group_by_multiple_columns(db_session: AsyncSession):
    """
    Пример GROUP BY с несколькими колонками: статистика по пользователям и статусам.
    
    SQL:
    ```sql
    SELECT 
        u.name as user_name,
        t.status,
        COUNT(*) as count,
        SUM(t.amount) as total,
        AVG(t.amount) as average
    FROM transactions t
    INNER JOIN users u ON t.user_id = u.id
    GROUP BY u.name, t.status
    ORDER BY u.name, t.status
    ```
    
    Группируем по user_name И status, получаем агрегаты для каждой комбинации.
    """
    query = text("""
        SELECT 
            u.name as user_name,
            t.status,
            COUNT(*) as count,
            SUM(t.amount) as total,
            AVG(t.amount) as average
        FROM transactions t
        INNER JOIN users u ON t.user_id = u.id
        GROUP BY u.name, t.status
        ORDER BY u.name, t.status
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    assert len(rows) > 0, "Должны быть результаты группировки"
    
    for row in rows:
        print(f"{row.user_name} - {row.status}: "
              f"count={row.count}, total={row.total}, avg={row.average:.2f}")
        
        # Проверяем корректность агрегатов
        assert row.count > 0
        assert float(row.total) > 0
        assert float(row.average) > 0


@pytest.mark.e2e
async def test_sql_subquery_example(db_session: AsyncSession):
    """
    Пример subquery: найти пользователей с суммой транзакций > средней.
    
    SQL:
    ```sql
    SELECT 
        u.id,
        u.name,
        SUM(t.amount) as total_amount
    FROM users u
    INNER JOIN transactions t ON u.id = t.user_id
    GROUP BY u.id, u.name
    HAVING SUM(t.amount) > (
        SELECT AVG(user_total) 
        FROM (
            SELECT SUM(amount) as user_total
            FROM transactions
            GROUP BY user_id
        ) as subquery
    )
    ORDER BY total_amount DESC
    ```
    
    Subquery вычисляет среднюю сумму транзакций на пользователя,
    основной запрос фильтрует пользователей выше среднего.
    """
    query = text("""
        SELECT 
            u.id,
            u.name,
            SUM(t.amount) as total_amount
        FROM users u
        INNER JOIN transactions t ON u.id = t.user_id
        GROUP BY u.id, u.name
        HAVING SUM(t.amount) > (
            SELECT AVG(user_total) 
            FROM (
                SELECT SUM(amount) as user_total
                FROM transactions
                GROUP BY user_id
            ) as subquery
        )
        ORDER BY total_amount DESC
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    # Проверяем результаты
    for row in rows:
        print(f"User {row.name}: total transactions = {row.total_amount}")
        assert float(row.total_amount) > 0


@pytest.mark.e2e
async def test_sql_where_in_clause(db_session: AsyncSession):
    """
    Пример WHERE IN: получить транзакции нескольких пользователей.
    
    SQL:
    ```sql
    SELECT 
        t.id,
        t.amount,
        u.name as user_name
    FROM transactions t
    INNER JOIN users u ON t.user_id = u.id
    WHERE u.name IN ('Alice Johnson', 'Bob Smith')
    AND t.status IN ('completed', 'pending')
    ORDER BY t.amount DESC
    ```
    """
    query = text("""
        SELECT 
            t.id,
            t.amount,
            u.name as user_name,
            t.status
        FROM transactions t
        INNER JOIN users u ON t.user_id = u.id
        WHERE u.name IN ('Alice Johnson', 'Bob Smith')
        AND t.status IN ('completed', 'pending')
        ORDER BY t.amount DESC
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    assert len(rows) > 0, "Должны быть транзакции для Alice и Bob"
    
    for row in rows:
        assert row.user_name in ["Alice Johnson", "Bob Smith"]
        assert row.status in ["completed", "pending"]
        print(f"Transaction #{row.id}: {row.amount} by {row.user_name} ({row.status})")


@pytest.mark.e2e
async def test_sql_having_clause(db_session: AsyncSession):
    """
    Пример HAVING: найти категории с суммой транзакций > 100.
    
    SQL:
    ```sql
    SELECT 
        c.name as category_name,
        COUNT(t.id) as transaction_count,
        SUM(t.amount) as total_amount
    FROM categories c
    LEFT JOIN transactions t ON c.id = t.category_id
    GROUP BY c.name
    HAVING SUM(t.amount) > 100 OR SUM(t.amount) IS NULL
    ORDER BY total_amount DESC NULLS LAST
    ```
    
    HAVING фильтрует результаты ПОСЛЕ группировки (в отличие от WHERE - до группировки).
    """
    query = text("""
        SELECT 
            c.name as category_name,
            COUNT(t.id) as transaction_count,
            COALESCE(SUM(t.amount), 0) as total_amount
        FROM categories c
        LEFT JOIN transactions t ON c.id = t.category_id
        GROUP BY c.name
        HAVING COALESCE(SUM(t.amount), 0) >= 100
        ORDER BY total_amount DESC
    """)
    
    result = await db_session.execute(query)
    rows = result.fetchall()
    
    for row in rows:
        print(f"{row.category_name}: {row.transaction_count} transactions, "
              f"total: {row.total_amount}")
        assert float(row.total_amount) >= 100


# ============== Тесты целостности данных ==============


@pytest.mark.e2e
async def test_data_integrity_foreign_keys(db_session: AsyncSession):
    """
    Проверка целостности: все транзакции ссылаются на существующих пользователей.
    
    SQL проверяет отсутствие "orphaned" транзакций (с несуществующими user_id).
    """
    query = text("""
        SELECT t.id, t.user_id
        FROM transactions t
        LEFT JOIN users u ON t.user_id = u.id
        WHERE u.id IS NULL
    """)
    
    result = await db_session.execute(query)
    orphaned = result.fetchall()
    
    assert len(orphaned) == 0, "Не должно быть транзакций с несуществующими пользователями"


@pytest.mark.e2e
async def test_data_integrity_amounts(db_session: AsyncSession):
    """
    Проверка целостности: все суммы транзакций > 0.
    
    SQL проверяет constraint на amount.
    """
    query = text("SELECT COUNT(*) as cnt FROM transactions WHERE amount <= 0")
    
    result = await db_session.execute(query)
    count = result.scalar()
    
    assert count == 0, "Не должно быть транзакций с amount <= 0"


@pytest.mark.e2e
async def test_data_integrity_status_enum(db_session: AsyncSession):
    """
    Проверка целостности: все статусы валидны (pending/completed/failed).
    """
    query = text("""
        SELECT COUNT(*) as cnt 
        FROM transactions 
        WHERE status NOT IN ('pending', 'completed', 'failed')
    """)
    
    result = await db_session.execute(query)
    count = result.scalar()
    
    assert count == 0, "Все статусы должны быть из допустимого списка"


@pytest.mark.e2e
async def test_summary_calculation_consistency(
    client: AsyncClient,
    db_session: AsyncSession
):
    """
    E2E-проверка: сумма из /transactions/summary совпадает с суммой из БД.
    """
    # Получаем summary через API
    response = await client.get("/transactions/summary")
    assert response.status_code == 200
    
    summary = response.json()
    api_grand_total = Decimal(summary["grand_total"])
    
    # Считаем сумму напрямую из БД
    query = text("SELECT SUM(amount) as total FROM transactions")
    result = await db_session.execute(query)
    db_total = result.scalar()
    
    assert api_grand_total == Decimal(str(db_total)), \
        "Grand total из API должен совпадать с суммой из БД"