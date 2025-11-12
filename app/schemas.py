# Pydantic-схемы

"""
Pydantic схемы для валидации входящих/исходящих данных.

Все схемы используют строгую типизацию и валидацию.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, ConfigDict


class TransactionStatus(str, Enum):
    """Возможные статусы транзакции."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


# ============== User Schemas ==============


class UserBase(BaseModel):
    """Базовая схема пользователя."""

    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr


class UserCreate(UserBase):
    """Схема для создания пользователя."""

    pass


class UserRead(UserBase):
    """Схема для чтения пользователя."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


# ============== Category Schemas ==============


class CategoryBase(BaseModel):
    """Базовая схема категории."""

    name: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = Field(None, max_length=200)


class CategoryCreate(CategoryBase):
    """Схема для создания категории."""

    pass


class CategoryRead(CategoryBase):
    """Схема для чтения категории."""

    model_config = ConfigDict(from_attributes=True)

    id: int


# ============== Transaction Schemas ==============


class TransactionBase(BaseModel):
    """Базовая схема транзакции."""

    amount: Decimal = Field(..., gt=0, decimal_places=2)
    status: TransactionStatus = TransactionStatus.PENDING
    category_id: Optional[int] = None


class TransactionCreate(TransactionBase):
    """Схема для создания транзакции."""

    user_id: int


class TransactionUpdate(BaseModel):
    """Схема для обновления статуса транзакции."""

    status: TransactionStatus


class TransactionRead(TransactionBase):
    """Схема для чтения транзакции."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime


class TransactionReadWithDetails(TransactionRead):
    """Схема транзакции с деталями (user + category)."""

    user: UserRead
    category: Optional[CategoryRead] = None


# ============== Summary Schemas ==============


class TransactionSummaryItem(BaseModel):
    """Элемент агрегации транзакций."""

    category_name: Optional[str]
    status: TransactionStatus
    count: int
    total: Decimal


class TransactionSummaryResponse(BaseModel):
    """Ответ с агрегированными данными."""

    items: list[TransactionSummaryItem]
    grand_total: Decimal


# ============== Health Schema ==============


class HealthResponse(BaseModel):
    """Схема ответа healthcheck."""

    status: str
    timestamp: datetime