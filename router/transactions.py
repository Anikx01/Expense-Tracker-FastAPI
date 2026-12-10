from datetime import date as DateType
from typing import Annotated, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from database import get_db
from models import Transaction
from router.auth import get_current_user

router = APIRouter(prefix="/transactions", tags=["Transactions"])

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


class TransactionCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0, description="Amount must be a positive number")
    type: Literal["income", "expense"]
    category: str = Field(..., min_length=1, max_length=50)
    date: DateType = Field(default_factory=DateType.today)


class TransactionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=100)
    amount: Optional[float] = Field(default=None, gt=0)
    type: Optional[Literal["income", "expense"]] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=50)
    date: Optional[DateType] = None


class TransactionResponse(BaseModel):
    id: int
    title: str
    amount: float
    type: str
    category: str
    date: DateType
    owner_id: int

    model_config = ConfigDict(from_attributes=True)


@router.post(
    "", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED
)
def create_transaction(
    user: user_dependency,
    db: db_dependency,
    new_transaction: TransactionCreate,
):
    transaction_model = Transaction(
        **new_transaction.model_dump(),
        owner_id=user["id"],
    )
    db.add(transaction_model)
    db.commit()
    db.refresh(transaction_model)
    return transaction_model


@router.get("", response_model=List[TransactionResponse])
def get_all_transactions(user: user_dependency, db: db_dependency):
    return db.query(Transaction).filter(Transaction.owner_id == user["id"]).all()


@router.get("/filter", response_model=List[TransactionResponse])
def filter_transactions(
    user: user_dependency,
    db: db_dependency,
    type: Optional[Literal["income", "expense"]] = Query(
        default=None, description="Filter by 'income' or 'expense'"
    ),
    category: Optional[str] = Query(
        default=None, description="Filter by category (e.g., Food)"
    ),
    minimum_amount: Optional[float] = Query(
        default=None, ge=0, description="Minimum transaction amount"
    ),
    maximum_amount: Optional[float] = Query(
        default=None, ge=0, description="Maximum transaction amount"
    ),
):
    if (
        minimum_amount is not None
        and maximum_amount is not None
        and minimum_amount > maximum_amount
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="minimum_amount cannot be greater than maximum_amount",
        )

    query = db.query(Transaction).filter(Transaction.owner_id == user["id"])

    if type is not None:
        query = query.filter(Transaction.type == type)
    if category is not None:
        query = query.filter(Transaction.category.ilike(category))
    if minimum_amount is not None:
        query = query.filter(Transaction.amount >= minimum_amount)
    if maximum_amount is not None:
        query = query.filter(Transaction.amount <= maximum_amount)

    return query.all()


@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction_by_id(
    user: user_dependency,
    db: db_dependency,
    transaction_id: int,
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.owner_id == user["id"],
        )
        .first()
    )
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id {transaction_id} not found",
        )
    return transaction


@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    user: user_dependency,
    db: db_dependency,
    transaction_id: int,
    updated_data: TransactionUpdate,
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.owner_id == user["id"],
        )
        .first()
    )
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id {transaction_id} not found",
        )

    update_fields = updated_data.model_dump(exclude_unset=True)
    for key, value in update_fields.items():
        setattr(transaction, key, value)

    db.commit()
    db.refresh(transaction)
    return transaction


@router.delete("/{transaction_id}", status_code=status.HTTP_200_OK)
def delete_transaction(
    user: user_dependency,
    db: db_dependency,
    transaction_id: int,
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.owner_id == user["id"],
        )
        .first()
    )
    if transaction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transaction with id {transaction_id} not found",
        )

    db.delete(transaction)
    db.commit()
    return {"message": f"Transaction {transaction_id} deleted successfully"}
