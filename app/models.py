# SQLAlchemy модели

"""
SQLAlchemy модели для БД.

Три таблицы: User, Category, Transaction с внешними ключами.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import CheckConstraint, ForeignKey, String, Numeric, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Базовый класс для всех моделей."""

    pass


class User(Base):
    """
    Модель пользователя.
    
    Attributes:
        id: Уникальный идентификатор
        name: Имя пользователя
        email: Email (уникальный)
        created_at: Дата создания
        transactions: Связь с транзакциями
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Связь с транзакциями
    transactions: Mapped[List["Transaction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, name='{self.name}', email='{self.email}')>"


class Category(Base):
    """
    Модель категории транзакции.
    
    Attributes:
        id: Уникальный идентификатор
        name: Название категории (уникальное)
        description: Описание
        transactions: Связь с транзакциями
    """

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(200))

    # Связь с транзакциями
    transactions: Mapped[List["Transaction"]] = relationship(back_populates="category")

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, name='{self.name}')>"


class Transaction(Base):
    """
    Модель транзакции.
    
    Attributes:
        id: Уникальный идентификатор
        amount: Сумма (должна быть > 0)
        status: Статус (pending, completed, failed)
        user_id: ID пользователя (FK)
        category_id: ID категории (FK, может быть NULL)
        created_at: Дата создания
        user: Связь с пользователем
        category: Связь с категорией
    """

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="check_amount_positive"),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')", name="check_status_enum"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="transactions")
    category: Mapped[Optional["Category"]] = relationship(back_populates="transactions")

    def __repr__(self) -> str:
        return (
            f"<Transaction(id={self.id}, amount={self.amount}, "
            f"status='{self.status}', user_id={self.user_id})>"
        )