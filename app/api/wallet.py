from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import User, Wallet, Transaction
from app.schemas.schemas import WalletResponse, DepositRequest, TransactionResponse
from app.services.user_service import WalletService
from app.api.auth import get_current_user

router = APIRouter(prefix="/api/wallet", tags=["Wallet"])


def get_or_create_wallet(db: Session, user_id: int) -> Wallet:
    """Get or create wallet for user."""
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        wallet = Wallet(user_id=user_id)
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    return wallet


@router.get("", response_model=WalletResponse)
def get_wallet(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user wallet."""
    wallet = get_or_create_wallet(db, current_user.id)
    return wallet


@router.post("/deposit")
def deposit_funds(
    deposit: DepositRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deposit funds to wallet."""
    if deposit.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    
    wallet = get_or_create_wallet(db, current_user.id)
    
    # In production, integrate with Razorpay here
    # For now, we'll simulate the deposit
    updated_wallet = WalletService.deposit_funds(db, wallet.id, deposit.amount)
    
    return {
        "message": "Deposit successful",
        "wallet": updated_wallet
    }


@router.get("/transactions", response_model=List[TransactionResponse])
def get_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user transaction history."""
    wallet = get_or_create_wallet(db, current_user.id)
    transactions = db.query(Transaction).filter(
        Transaction.wallet_id == wallet.id
    ).order_by(Transaction.created_at.desc()).all()
    
    return transactions


@router.post("/withdraw")
def withdraw_funds(
    amount: float,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Withdraw funds from wallet."""
    if amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    
    wallet = get_or_create_wallet(db, current_user.id)
    
    if wallet.balance < amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance"
        )
    
    wallet.balance -= amount
    transaction = Transaction(
        wallet_id=wallet.id,
        amount=amount,
        transaction_type="withdrawal",
        description="Withdrawal to bank account"
    )
    db.add(transaction)
    db.commit()
    
    return {"message": "Withdrawal initiated", "amount": amount}
