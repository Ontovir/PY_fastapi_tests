# Transaction API — Учебный проект для QA

> 🎯 **Цель:** Практическая подготовка к техническому скринингу QA-инженера  
> Фокус на **Python, Pytest, SQL-запросах** и автоматизации тестирования API

---

## 📚 Что включено

Полноценное FastAPI-приложение с базой данных и **40 автоматизированными тестами**:

### 🛠 Стек технологий:
- **Python 3.11+** — язык разработки
- **FastAPI** — REST API фреймворк
- **SQLAlchemy 2.0** — ORM для работы с БД (async)
- **SQLite** — база данных (легко переключить на PostgreSQL)
- **Pytest** — фреймворк тестирования
- **httpx** — async HTTP-клиент для API-тестов
- **Pydantic v2** — валидация данных

### 📊 Что покрывает проект:
✅ **REST API** — 8 эндпойнтов (CRUD + фильтрация + агрегация)  
✅ **База данных** — 3 таблицы с внешними ключами (User, Category, Transaction)  
✅ **26 API-тестов** — покрытие всех эндпойнтов с разными сценариями  
✅ **12 E2E-тестов** — полные сценарии + **примеры SQL-запросов**  
✅ **SQL-примеры** — INNER JOIN, LEFT JOIN, GROUP BY, subquery, HAVING, WHERE IN  

---

## 📁 Структура проекта

```
transaction-api/
├── app/
│   ├── main.py          # FastAPI приложение (8 endpoints)
│   ├── models.py        # SQLAlchemy модели (User, Category, Transaction)
│   ├── schemas.py       # Pydantic схемы для валидации
│   ├── db.py            # Настройка БД (async SQLAlchemy)
│   └── seed.py          # Seed-функции для тестовых данных
├── tests/
│   ├── conftest.py      # Pytest fixtures (db, client)
│   ├── api/
│   │   └── test_endpoints.py   # 26 API-тестов
│   └── e2e/
│       └── test_e2e.py         # 12 E2E-тестов + SQL-примеры
├── pyproject.toml       # Зависимости проекта
└── README.md
```

---

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
# Создаём виртуальное окружение
python3.11 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Устанавливаем зависимости
pip install -e ".[dev]"
```

### 2. Создание конфигурации

```bash
# Копируем пример конфига (можно оставить без изменений)
cp .env.example .env
```

### 3. Запуск приложения

```bash
# Запускаем сервер (БД создастся автоматически)
uvicorn app.main:app --reload

# Приложение доступно:
# - API: http://127.0.0.1:8000
# - Swagger UI: http://127.0.0.1:8000/docs
```

### 4. Проверка работы

```bash
# Healthcheck
curl http://127.0.0.1:8000/health

# Список транзакций
curl http://127.0.0.1:8000/transactions

# Агрегация (summary)
curl http://127.0.0.1:8000/transactions/summary
```

---

## 🧪 Запуск тестов

### Все тесты (40 тестов)

```bash
pytest -v
```

### API-тесты (26 тестов)

```bash
# Все API-тесты
pytest tests/api/test_endpoints.py -v

# Только с маркером @pytest.mark.api
pytest -m api -v

# Конкретный тест
pytest tests/api/test_endpoints.py::test_get_users_success -v
```

### E2E-тесты (12 тестов)

```bash
# Все E2E-тесты
pytest tests/e2e/test_e2e.py -v

# Только с маркером @pytest.mark.e2e
pytest -m e2e -v

# С выводом print() (для просмотра SQL результатов)
pytest tests/e2e/test_e2e.py -v -s
```

### Полезные команды pytest

```bash
# Запуск с покрытием кода (если установлен pytest-cov)
pytest --cov=app --cov-report=term-missing

# Запуск в параллель (если установлен pytest-xdist)
pytest -n auto

# Запуск только failed тестов
pytest --lf

# Остановка на первом падении
pytest -x
```

---

## 📊 SQL-примеры для изучения

Все примеры находятся в **`tests/e2e/test_e2e.py`** с подробными комментариями.

### 1. INNER JOIN
```python
# Файл: tests/e2e/test_e2e.py::test_sql_inner_join_example
# Получить транзакции с данными пользователей (только совпадающие записи)
```

**SQL:**
```sql
SELECT t.id, t.amount, u.name, u.email
FROM transactions t
INNER JOIN users u ON t.user_id = u.id
WHERE t.status = 'completed'
ORDER BY t.amount DESC
```

### 2. LEFT JOIN
```python
# Файл: tests/e2e/test_e2e.py::test_sql_left_join_example
# Получить ВСЕ категории + их транзакции (включая категории без транзакций)
```

**SQL:**
```sql
SELECT 
    c.name as category_name,
    COUNT(t.id) as transaction_count,
    COALESCE(SUM(t.amount), 0) as total_amount
FROM categories c
LEFT JOIN transactions t ON c.id = t.category_id
GROUP BY c.name
ORDER BY transaction_count DESC
```

### 3. GROUP BY с агрегатами
```python
# Файл: tests/e2e/test_e2e.py::test_sql_group_by_multiple_columns
# Статистика по пользователям и статусам (COUNT, SUM, AVG)
```

**SQL:**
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
ORDER BY u.name
```

### 4. Subquery
```python
# Файл: tests/e2e/test_e2e.py::test_sql_subquery_example
# Найти пользователей с суммой транзакций > средней
```

**SQL:**
```sql
SELECT u.name, SUM(t.amount) as total
FROM users u
INNER JOIN transactions t ON u.id = t.user_id
GROUP BY u.name
HAVING SUM(t.amount) > (
    SELECT AVG(user_total) 
    FROM (
        SELECT SUM(amount) as user_total
        FROM transactions
        GROUP BY user_id
    )
)
```

### 5. WHERE IN
```python
# Файл: tests/e2e/test_e2e.py::test_sql_where_in_clause
# Фильтрация по спискам значений
```

**SQL:**
```sql
SELECT t.id, t.amount, u.name, t.status
FROM transactions t
INNER JOIN users u ON t.user_id = u.id
WHERE u.name IN ('Alice Johnson', 'Bob Smith')
AND t.status IN ('completed', 'pending')
```

### 6. HAVING
```python
# Файл: tests/e2e/test_e2e.py::test_sql_having_clause
# Фильтрация ПОСЛЕ группировки
```

**SQL:**
```sql
SELECT 
    c.name as category_name,
    COUNT(t.id) as transaction_count,
    SUM(t.amount) as total_amount
FROM categories c
LEFT JOIN transactions t ON c.id = t.category_id
GROUP BY c.name
HAVING SUM(t.amount) >= 100
```

---

## 🎯 Что практикуется в проекте

### Python:
- ✅ Async/await (async def, AsyncSession)
- ✅ Type hints (PEP 484, mypy-friendly)
- ✅ Работа с datetime, Decimal, Enum
- ✅ Валидация через Pydantic
- ✅ Exception handling (HTTPException, try/except)

### Pytest:
- ✅ **Fixtures** — изоляция БД, HTTP-клиент, фабрики данных
- ✅ **Parametrize** — покрытие множества сценариев одним тестом
- ✅ **Markers** — группировка тестов (@pytest.mark.api, @pytest.mark.e2e)
- ✅ **Dependency overrides** — подмена зависимостей для тестов
- ✅ **Async тесты** — pytest-asyncio

### SQL:
- ✅ **INNER JOIN** — только совпадающие записи
- ✅ **LEFT JOIN** — все записи левой таблицы + совпадения
- ✅ **GROUP BY** — группировка с агрегатами (COUNT, SUM, AVG)
- ✅ **HAVING** — фильтрация после группировки
- ✅ **Subquery** — вложенные запросы
- ✅ **WHERE IN** — фильтрация по спискам
- ✅ **COALESCE** — обработка NULL

### Тест-дизайн:
- ✅ **Unit-тесты** — проверка отдельных функций
- ✅ **API-тесты** — проверка эндпойнтов (успешные кейсы + ошибки)
- ✅ **E2E-тесты** — полные сценарии (создание → проверка → обновление)
- ✅ **Граничные значения** — parametrize для amount (0, -10, валидные)
- ✅ **Проверка целостности** — FK, constraints, consistency API ↔ БД

---

## 📖 API Endpoints

### Health
- `GET /health` — Healthcheck

### Users
- `GET /users` — Список всех пользователей

### Categories
- `GET /categories` — Список всех категорий

### Transactions
- `GET /transactions` — Список транзакций (фильтры: status, user_id, category_id + пагинация)
- `POST /transactions` — Создание транзакции (валидация FK)
- `GET /transactions/{id}` — Получение транзакции с деталями (JOIN user + category)
- `PATCH /transactions/{id}/status` — Обновление статуса
- `GET /transactions/summary` — Агрегация (GROUP BY category + status)

**Swagger UI:** http://127.0.0.1:8000/docs

---

## 🎓 Рекомендации для подготовки к собеседованию

### 1. Изучите SQL-примеры
Запустите E2E-тесты с `-s` флагом и проанализируйте вывод:
```bash
pytest tests/e2e/test_e2e.py -v -s
```

### 2. Практикуйте написание тестов
- Добавьте свои тесты в `tests/api/`
- Попробуйте параметризовать существующие тесты
- Создайте негативные сценарии (невалидные данные)

### 3. Экспериментируйте с БД
Подключитесь к `test.db` через SQLite browser:
```bash
sqlite3 test.db
```

Попробуйте выполнить запросы из `tests/e2e/test_e2e.py` вручную.

### 4. Изучите структуру fixtures
Посмотрите `tests/conftest.py`:
- Как создаётся тестовая БД
- Как работает `dependency_overrides`
- Как изолируются тесты

### 5. Практика с pytest
```bash
# Запустите тесты с разными опциями
pytest -v                    # verbose
pytest -x                    # остановка на первом падении
pytest --lf                  # только failed
pytest -k "test_create"      # только тесты с "create" в имени
```

---

## 🔧 Переключение на PostgreSQL

Если хотите попробовать PostgreSQL вместо SQLite:

1. Установите драйвер:
```bash
pip install asyncpg
```

2. Измените `.env`:
```bash
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/testdb
```

3. Запустите PostgreSQL (например, через Docker):
```bash
docker run -d --name postgres \
  -e POSTGRES_USER=user \
  -e POSTGRES_PASSWORD=password \
  -e POSTGRES_DB=testdb \
  -p 5432:5432 \
  postgres:15
```

---

## 📝 Лицензия

Учебный проект — свободное использование для подготовки к собеседованиям.

---

## 💡 Дополнительные материалы

### Полезные ссылки:
- [FastAPI документация](https://fastapi.tiangolo.com/)
- [Pytest документация](https://docs.pytest.org/)
- [SQLAlchemy 2.0 Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/)
- [SQL Join Visualizer](https://sql-joins.leopard.in.ua/)

### Что изучить дальше:
- **gRPC** — протокол для микросервисов (protobuf, grpcio)
- **Kafka** — очереди сообщений для асинхронной обработки
- **Kubernetes** — оркестрация контейнеров
- **Locust/k6** — нагрузочное тестирование
- **Allure** — красивые отчёты для тестов

---

**Удачи на собеседовании! 🚀**