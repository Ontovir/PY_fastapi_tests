"""
Функции для наполнения БД тестовыми данными (seed).

Используется для:
- Инициализации БД при старте приложения
- Создания фикстур в тестах
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, Category, Transaction


async def seed_users(session: AsyncSession) -> list[User]:
    """
    Создать тестовых пользователей.
    
    Args:
        session: Async сессия SQLAlchemy
        
    Returns:
        list[User]: Список созданных пользователей
    """
    users_data = [
        {"name": "Alice Johnson", "email": "alice@example.com"},
        {"name": "Bob Smith", "email": "bob@example.com"},
        {"name": "Charlie Brown", "email": "charlie@example.com"},
    ]
    
    users = [User(**data) for data in users_data]
    session.add_all(users)
    await session.flush()  # Получаем ID без commit
    
    return users


async def seed_categories(session: AsyncSession) -> list[Category]:
    """
    Создать категории транзакций.
    
    Args:
        session: Async сессия SQLAlchemy
        
    Returns:
        list[Category]: Список созданных категорий
    """
    categories_data = [
        {"name": "Food", "description": "Продукты питания"},
        {"name": "Transport", "description": "Транспортные расходы"},
        {"name": "Entertainment", "description": "Развлечения"},
        {"name": "Utilities", "description": "Коммунальные услуги"},
    ]
    
    categories = [Category(**data) for data in categories_data]
    session.add_all(categories)
    await session.flush()
    
    return categories


async def seed_transactions(
    session: AsyncSession,
    users: list[User],
    categories: list[Category]
) -> list[Transaction]:
    """
    Создать тестовые транзакции.
    
    Args:
        session: Async сессия SQLAlchemy
        users: Список пользователей для связи
        categories: Список категорий для связи
        
    Returns:
        list[Transaction]: Список созданных транзакций
    """
    transactions_data = [
        {
            "amount": Decimal("150.50"),
            "status": "completed",
            "user_id": users[0].id,
            "category_id": categories[0].id,
            "created_at": datetime(2024, 1, 15, 10, 30),
        },
        {
            "amount": Decimal("75.00"),
            "status": "pending",
            "user_id": users[0].id,
            "category_id": categories[1].id,
            "created_at": datetime(2024, 1, 16, 14, 20),
        },
        {
            "amount": Decimal("200.00"),
            "status": "completed",
            "user_id": users[1].id,
            "category_id": categories[0].id,
            "created_at": datetime(2024, 1, 17, 9, 15),
        },
        {
            "amount": Decimal("50.75"),
            "status": "failed",
            "user_id": users[1].id,
            "category_id": categories[2].id,
            "created_at": datetime(2024, 1, 18, 16, 45),
        },
        {
            "amount": Decimal("120.00"),
            "status": "pending",
            "user_id": users[2].id,
            "category_id": None,  # Без категории
            "created_at": datetime(2024, 1, 19, 11, 0),
        },
    ]
    
    transactions = [Transaction(**data) for data in transactions_data]
    session.add_all(transactions)
    await session.flush()
    
    return transactions


async def seed_all(session: AsyncSession) -> None:
    """
    Наполнить БД всеми тестовыми данными.
    
    Args:
        session: Async сессия SQLAlchemy
        
    Example:
        async with AsyncSessionLocal() as session:
            await seed_all(session)
            await session.commit()
    """
    users = await seed_users(session)
    categories = await seed_categories(session)
    await seed_transactions(session, users, categories)
    await session.commit()