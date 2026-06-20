from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.models import User, Pact, Verification, VerificationAnswer
from app.core.security import hash_password, verify_password, create_access_token
from datetime import timedelta


class UserService:
    @staticmethod
    def create_user(db: Session, username: str, email: str, full_name: str, password: str):
        """Create a new user."""
        hashed_password = hash_password(password)
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            hashed_password=hashed_password
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    
    @staticmethod
    def get_user_by_email(db: Session, email: str):
        """Get user by email."""
        return db.query(User).filter(User.email == email).first()
    
    @staticmethod
    def get_user_by_username(db: Session, username: str):
        """Get user by username."""
        return db.query(User).filter(User.username == username).first()
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int):
        """Get user by ID."""
        return db.query(User).filter(User.id == user_id).first()
    
    @staticmethod
    def authenticate_user(db: Session, email: str, password: str):
        """Authenticate user and return access token."""
        user = UserService.get_user_by_email(db, email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        
        access_token = create_access_token(data={"sub": str(user.id)})
        return access_token, user
    
    @staticmethod
    def update_reputation(db: Session, user_id: int, score_change: float):
        """Update user reputation score."""
        user = UserService.get_user_by_id(db, user_id)
        if user:
            user.reputation_score += score_change
            db.commit()
        return user


class VerificationService:
    @staticmethod
    def calculate_confidence_score(answers: dict) -> float:
        """Calculate verification confidence score based on answers."""
        weights = {
            "q1": 0.4,  # Completion
            "q2": 0.3,  # Authenticity
            "q3": 0.2,  # Rule Adherence
            "q4": 0.1   # Reputation Confidence
        }
        
        score = 0.0
        
        # Q1 Scoring
        if answers.get("q1") == "yes":
            score += 1.0 * weights["q1"]
        elif answers.get("q1") == "unclear":
            score += 0.5 * weights["q1"]
        
        # Q2 Scoring
        if answers.get("q2") == "authentic":
            score += 1.0 * weights["q2"]
        elif answers.get("q2") == "suspicious":
            score += 0.3 * weights["q2"]
        
        # Q3 Scoring
        if answers.get("q3") == "fully_followed":
            score += 1.0 * weights["q3"]
        elif answers.get("q3") == "partially_followed":
            score += 0.5 * weights["q3"]
        
        # Q4 Scoring
        if answers.get("q4") == "yes_confident":
            score += 1.0 * weights["q4"]
        elif answers.get("q4") == "unsure":
            score += 0.5 * weights["q4"]
        
        return score
    
    @staticmethod
    def create_verification(db: Session, pact_id: int, verifier_id: int, answers: dict):
        """Create a verification record."""
        confidence_score = VerificationService.calculate_confidence_score(answers)
        
        verification = Verification(
            pact_id=pact_id,
            verifier_id=verifier_id,
            q1_answer=answers.get("q1"),
            q2_answer=answers.get("q2"),
            q3_answer=answers.get("q3"),
            q4_answer=answers.get("q4"),
            q1_reason=answers.get("q1_reason"),
            q2_reason=answers.get("q2_reason"),
            q3_reason=answers.get("q3_reason"),
            q4_reason=answers.get("q4_reason"),
            confidence_score=confidence_score
        )
        db.add(verification)
        db.commit()
        db.refresh(verification)
        return verification
    
    @staticmethod
    def get_pact_approval_percentage(db: Session, pact_id: int) -> float:
        """Calculate approval percentage for a pact."""
        total_verifications = db.query(func.count(Verification.id)).filter(
            Verification.pact_id == pact_id
        ).scalar() or 0
        
        if total_verifications == 0:
            return 0.0
        
        approved = db.query(func.count(Verification.id)).filter(
            Verification.pact_id == pact_id,
            Verification.q1_answer == "yes",
            Verification.q2_answer == "authentic"
        ).scalar() or 0
        
        return (approved / total_verifications) * 100


class WalletService:
    @staticmethod
    def deposit_funds(db: Session, wallet_id: int, amount: float):
        """Deposit funds to wallet."""
        from app.models.models import Wallet, Transaction, TransactionType
        
        wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
        if wallet:
            wallet.balance += amount
            wallet.total_transactions += 1
            
            transaction = Transaction(
                wallet_id=wallet_id,
                amount=amount,
                transaction_type=TransactionType.DEPOSIT,
                description="Fund deposit"
            )
            db.add(transaction)
            db.commit()
        return wallet
    
    @staticmethod
    def lock_funds_for_pact(db: Session, wallet_id: int, amount: float):
        """Lock funds as escrow for a pact."""
        from app.models.models import Wallet, Transaction, TransactionType
        
        wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
        if wallet and wallet.balance >= amount:
            wallet.balance -= amount
            wallet.escrow_locked += amount
            
            transaction = Transaction(
                wallet_id=wallet_id,
                amount=amount,
                transaction_type=TransactionType.STAKE,
                description="Pact stake"
            )
            db.add(transaction)
            db.commit()
            return True
        return False
    
    @staticmethod
    def release_reward(db: Session, wallet_id: int, amount: float, reason: str = "Pact completion reward"):
        """Release reward to wallet."""
        from app.models.models import Wallet, Transaction, TransactionType
        
        wallet = db.query(Wallet).filter(Wallet.id == wallet_id).first()
        if wallet:
            wallet.escrow_locked -= amount if wallet.escrow_locked >= amount else wallet.escrow_locked
            wallet.balance += amount
            wallet.rewards_earned += amount
            
            transaction = Transaction(
                wallet_id=wallet_id,
                amount=amount,
                transaction_type=TransactionType.REWARD,
                description=reason
            )
            db.add(transaction)
            db.commit()
        return wallet
