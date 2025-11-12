# Pytest fixtures

"""
Общие pytest fixtures для всех тестов.

Предоставляет:
- Тестовую БД (SQLite in-memory)
- HTTP-клиент для тестирования API
- Изоляцию тестов (чистая БД перед каждым тестом)
- Вспомогательные функции для создания тестовых объектов
"""

import os
from typing import AsyncGenerator

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.db import get_db
from app.main import app
from app.models import Base
from app.seed import seed_all


# ============== Настройка тестовой БД ==============

# Используем in-memory SQLite для тестов (быстро, изолированно)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Создаём engine для тестовой БД
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,  # Отключаем логи SQL в тестах
    connect_args={"check_same_thread": False},
)

# Фабрика сессий для тестов
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ============== Pytest fixtures ==============


@pytest.fixture(scope="session")
def anyio_backend():
    """Используем asyncio для async тестов."""
    return "asyncio"


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Fixture для получения тестовой сессии БД.
    
    Создаёт чистую БД перед каждым тестом и удаляет после.
    
    Yields:
        AsyncSession: Тестовая сессия SQLAlchemy
        
    Example:
        async def test_example(db_session):
            user = User(name="Test", email="test@example.com")
            db_session.add(user)
            await db_session.commit()
    """
    # Создаём все таблицы
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Создаём сессию
    async with TestSessionLocal() as session:
        # Наполняем БД тестовыми данными
        await seed_all(session)
        
        yield session
        
        # Откатываем изменения после теста
        await session.rollback()
    
    # Удаляем все таблицы после теста
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Async HTTP-клиент для тестирования API.
    
    Переопределяет dependency get_db для использования тестовой БД.
    
    Args:
        db_session: Тестовая сессия БД
        
    Yields:
        AsyncClient: HTTPX клиент для отправки запросов к FastAPI
        
    Example:
        async def test_example(client):
            response = await client.get("/health")
            assert response.status_code == 200
    """
    # Переопределяем dependency для использования тестовой БД
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Создаём клиент
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    
    # Очищаем overrides после теста
    app.dependency_overrides.clear()


# ============== Вспомогательные функции ==============


@pytest.fixture
def make_transaction_payload():
    """
    Фабрика для создания payload транзакции.
    
    Returns:
        Callable: Функция для генерации данных транзакции
        
    Example:
        async def test_create(client, make_transaction_payload):
            payload = make_transaction_payload(amount=100, user_id=1)
            response = await client.post("/transactions", json=payload)
    """
    def _make(
        amount: float = 100.0,
        status: str = "pending",
        user_id: int = 1,
        category_id: int | None = 1,
    ) -> dict:
        return {
            "amount": amount,
            "status": status,
            "user_id": user_id,
            "category_id": category_id,
        }
    
    return _make


@pytest.fixture
def make_status_update_payload():
    """
    Фабрика для создания payload обновления статуса.
    
    Returns:
        Callable: Функция для генерации данных обновления
        
    Example:
        async def test_update(client, make_status_update_payload):
            payload = make_status_update_payload("completed")
            response = await client.patch("/transactions/1/status", json=payload)
    """
    def _make(status: str = "completed") -> dict:
        return {"status": status}
    
    return _make