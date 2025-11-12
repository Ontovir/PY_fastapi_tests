# Настройка БД

"""
Настройка подключения к БД и сессии.

Используется SQLite для простоты, легко переключается на PostgreSQL.
"""

import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base


# Читаем DATABASE_URL из .env или используем SQLite по умолчанию
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./test.db")

# Для SQLite используем StaticPool для избежания проблем с многопоточностью
engine = create_async_engine(
    DATABASE_URL,
    echo=True,  # Логирование SQL-запросов (для обучения)
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
)

# Фабрика сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency для получения сессии БД.
    
    Yields:
        AsyncSession: Асинхронная сессия SQLAlchemy
        
    Example:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db() -> None:
    """
    Инициализация БД: создание всех таблиц.
    
    Вызывается при старте приложения.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    Удаление всех таблиц (для тестов).
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)