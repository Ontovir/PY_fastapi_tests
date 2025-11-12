# FastAPI приложение
"""
FastAPI приложение для управления транзакциями.

Шаг 3: Интеграция с SQLite БД через SQLAlchemy.
"""

from contextlib import asynccontextmanager
from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Path, Depends, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db import init_db, get_db, AsyncSessionLocal
from app.models import User, Category, Transaction as TransactionModel
from app.schemas import (
    HealthResponse,
    TransactionCreate,
    TransactionRead,
    TransactionReadWithDetails,
    TransactionUpdate,
    TransactionSummaryResponse,
    TransactionSummaryItem,
    TransactionStatus,
    UserRead,
    CategoryRead,
)
from app.seed import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan события: инициализация БД + seed данные при старте."""
    await init_db()
    
    # Наполняем БД тестовыми данными
    async with AsyncSessionLocal() as session:
        await seed_all(session)
    
    yield


app = FastAPI(
    title="Transaction API",
    description="API для обучения SQL и pytest",
    version="0.1.0",
    lifespan=lifespan,
)


# ============== Endpoints ==============


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """
    Healthcheck endpoint.
    
    Returns:
        HealthResponse: Статус сервиса и текущее время
    """
    return HealthResponse(status="ok", timestamp=datetime.utcnow())


@app.get("/users", response_model=list[UserRead], tags=["Users"])
async def get_users(db: AsyncSession = Depends(get_db)) -> list[UserRead]:
    """
    Получить список всех пользователей.
    
    Returns:
        list[UserRead]: Список пользователей
    """
    result = await db.execute(select(User))
    users = result.scalars().all()
    return [UserRead.model_validate(user) for user in users]


@app.get("/categories", response_model=list[CategoryRead], tags=["Categories"])
async def get_categories(db: AsyncSession = Depends(get_db)) -> list[CategoryRead]:
    """
    Получить список всех категорий.
    
    Returns:
        list[CategoryRead]: Список категорий
    """
    result = await db.execute(select(Category))
    categories = result.scalars().all()
    return [CategoryRead.model_validate(cat) for cat in categories]


@app.get("/transactions", response_model=list[TransactionRead], tags=["Transactions"])
async def get_transactions(
    db: AsyncSession = Depends(get_db),
    status: Optional[TransactionStatus] = Query(None, description="Фильтр по статусу"),
    user_id: Optional[int] = Query(None, description="Фильтр по пользователю"),
    category_id: Optional[int] = Query(None, description="Фильтр по категории"),
    limit: int = Query(10, ge=1, le=100, description="Количество записей"),
    offset: int = Query(0, ge=0, description="Смещение для пагинации"),
) -> list[TransactionRead]:
    """
    Получить список транзакций с фильтрацией и пагинацией.
    
    Args:
        db: Сессия БД
        status: Фильтр по статусу (pending/completed/failed)
        user_id: Фильтр по ID пользователя
        category_id: Фильтр по ID категории
        limit: Максимальное количество записей (по умолчанию 10)
        offset: Смещение для пагинации (по умолчанию 0)
        
    Returns:
        list[TransactionRead]: Список транзакций
    """
    # Строим запрос с фильтрами
    query = select(TransactionModel)
    
    if status:
        query = query.where(TransactionModel.status == status.value)
    
    if user_id is not None:
        query = query.where(TransactionModel.user_id == user_id)
    
    if category_id is not None:
        query = query.where(TransactionModel.category_id == category_id)
    
    # Применяем пагинацию
    query = query.offset(offset).limit(limit)
    
    result = await db.execute(query)
    transactions = result.scalars().all()
    
    return [TransactionRead.model_validate(txn) for txn in transactions]


@app.post(
    "/transactions",
    response_model=TransactionRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Transactions"],
)
async def create_transaction(
    transaction: TransactionCreate,
    db: AsyncSession = Depends(get_db)
) -> TransactionRead:
    """
    Создать новую транзакцию.
    
    Args:
        transaction: Данные транзакции (amount, status, user_id, category_id)
        db: Сессия БД
        
    Returns:
        TransactionRead: Созданная транзакция
        
    Raises:
        HTTPException: 404 если пользователь не найден
        HTTPException: 404 если категория не найдена (если указана)
    """
    # Валидация: проверяем существование пользователя
    user_result = await db.execute(select(User).where(User.id == transaction.user_id))
    user = user_result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with id={transaction.user_id} not found",
        )
    
    # Валидация: проверяем существование категории (если указана)
    if transaction.category_id is not None:
        category_result = await db.execute(
            select(Category).where(Category.id == transaction.category_id)
        )
        category = category_result.scalar_one_or_none()
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Category with id={transaction.category_id} not found",
            )
    
    # Создаём новую транзакцию
    new_transaction = TransactionModel(
        amount=transaction.amount,
        status=transaction.status.value,
        user_id=transaction.user_id,
        category_id=transaction.category_id,
    )
    
    db.add(new_transaction)
    await db.commit()
    await db.refresh(new_transaction)
    
    return TransactionRead.model_validate(new_transaction)

@app.get(
    "/transactions/summary",
    response_model=TransactionSummaryResponse,
    tags=["Transactions"],
)
async def get_transactions_summary(
    db: AsyncSession = Depends(get_db)
) -> TransactionSummaryResponse:
    """
    Получить агрегированную статистику по транзакциям.
    
    Использует SQL запрос с LEFT JOIN и GROUP BY для агрегации.
    
    SQL запрос:
    ```sql
    SELECT 
        c.name as category_name,
        t.status,
        COUNT(*) as count,
        SUM(t.amount) as total
    FROM transactions t
    LEFT JOIN categories c ON t.category_id = c.id
    GROUP BY c.name, t.status
    ORDER BY total DESC
    ```
    
    Args:
        db: Сессия БД
        
    Returns:
        TransactionSummaryResponse: Агрегированные данные + общая сумма
    """
    # SQL запрос с LEFT JOIN + GROUP BY (для обучения SQL)
    query = text("""
        SELECT 
            c.name as category_name,
            t.status,
            COUNT(*) as count,
            SUM(t.amount) as total
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        GROUP BY c.name, t.status
        ORDER BY total DESC
    """)
    
    result = await db.execute(query)
    rows = result.fetchall()
    
    # Формируем результат
    items = [
        TransactionSummaryItem(
            category_name=row.category_name,
            status=TransactionStatus(row.status),
            count=row.count,
            total=Decimal(str(row.total)),
        )
        for row in rows
    ]
    
    # Считаем общую сумму
    grand_total = sum((item.total for item in items), start=Decimal("0"))
    
    return TransactionSummaryResponse(items=items, grand_total=grand_total)

@app.get(
    "/transactions/{transaction_id}",
    response_model=TransactionReadWithDetails,
    tags=["Transactions"],
)
async def get_transaction(
    transaction_id: int = Path(..., ge=1, description="ID транзакции"),
    db: AsyncSession = Depends(get_db),
) -> TransactionReadWithDetails:
    """
    Получить транзакцию по ID с деталями (user + category).
    
    Использует SQLAlchemy selectinload для эффективной загрузки связанных объектов.
    
    Args:
        transaction_id: ID транзакции
        db: Сессия БД
        
    Returns:
        TransactionReadWithDetails: Транзакция с данными пользователя и категории
        
    Raises:
        HTTPException: 404 если транзакция не найдена
    """
    # Запрос с JOIN (загружаем user и category за один запрос)
    query = (
        select(TransactionModel)
        .options(selectinload(TransactionModel.user))
        .options(selectinload(TransactionModel.category))
        .where(TransactionModel.id == transaction_id)
    )
    
    result = await db.execute(query)
    transaction = result.scalar_one_or_none()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id={transaction_id} not found",
        )
    
    # Формируем ответ с вложенными объектами
    return TransactionReadWithDetails(
        id=transaction.id,
        amount=transaction.amount,
        status=TransactionStatus(transaction.status),
        user_id=transaction.user_id,
        category_id=transaction.category_id,
        created_at=transaction.created_at,
        user=UserRead.model_validate(transaction.user),
        category=CategoryRead.model_validate(transaction.category) if transaction.category else None,
    )


@app.patch(
    "/transactions/{transaction_id}/status",
    response_model=TransactionRead,
    tags=["Transactions"],
)
async def update_transaction_status(
    transaction_id: int = Path(..., ge=1, description="ID транзакции"),
    update_data: TransactionUpdate = ...,
    db: AsyncSession = Depends(get_db),
) -> TransactionRead:
    """
    Обновить статус транзакции.
    
    Args:
        transaction_id: ID транзакции
        update_data: Новый статус
        db: Сессия БД
        
    Returns:
        TransactionRead: Обновлённая транзакция
        
    Raises:
        HTTPException: 404 если транзакция не найдена
    """
    # Получаем транзакцию из БД
    result = await db.execute(
        select(TransactionModel).where(TransactionModel.id == transaction_id)
    )
    transaction = result.scalar_one_or_none()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id={transaction_id} not found",
        )
    
    # Обновляем статус
    transaction.status = update_data.status.value
    await db.commit()
    await db.refresh(transaction)
    
    return TransactionRead.model_validate(transaction)