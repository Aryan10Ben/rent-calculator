import os
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Float, DateTime, Boolean, ForeignKey
from typing import List

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class Calculation(db.Model):
    __tablename__ = 'calculations'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    total_rent: Mapped[float] = mapped_column(Float, default=0.0)
    split_mode: Mapped[str] = mapped_column(String(50)) # 'equal' or 'custom'
    
    roommates: Mapped[List["Roommate"]] = relationship(back_populates="calculation", cascade="all, delete-orphan")
    expenses: Mapped[List["Expense"]] = relationship(back_populates="calculation", cascade="all, delete-orphan")
    
    def to_dict(self):
        return {
            'id': self.id,
            'created_at': self.created_at.isoformat(),
            'total_rent': self.total_rent,
            'split_mode': self.split_mode,
            'roommates': [r.to_dict() for r in self.roommates],
            'expenses': [e.to_dict() for e in self.expenses]
        }

class Roommate(db.Model):
    __tablename__ = 'roommates'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    calculation_id: Mapped[int] = mapped_column(ForeignKey('calculations.id'))
    name: Mapped[str] = mapped_column(String(100))
    split_percentage: Mapped[float] = mapped_column(Float, nullable=True) # Used if split_mode == 'custom'
    total_owed: Mapped[float] = mapped_column(Float, default=0.0)
    
    calculation: Mapped["Calculation"] = relationship(back_populates="roommates")

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'split_percentage': self.split_percentage,
            'total_owed': self.total_owed
        }

class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id: Mapped[int] = mapped_column(primary_key=True)
    calculation_id: Mapped[int] = mapped_column(ForeignKey('calculations.id'))
    label: Mapped[str] = mapped_column(String(100))
    amount: Mapped[float] = mapped_column(Float)
    split_equally: Mapped[bool] = mapped_column(Boolean, default=False)
    
    calculation: Mapped["Calculation"] = relationship(back_populates="expenses")

    def to_dict(self):
        return {
            'id': self.id,
            'label': self.label,
            'amount': self.amount,
            'split_equally': self.split_equally
        }


class CalculationOwner(db.Model):
    """New ownership table; existing unowned calculations remain inaccessible."""
    __tablename__ = "calculation_owners"
    calculation_id: Mapped[int] = mapped_column(ForeignKey("calculations.id"), primary_key=True)
    owner_token: Mapped[str] = mapped_column(String(64), index=True, nullable=False)


# Household ledger is separate from legacy calculation snapshots.
from sqlalchemy import BigInteger, Date, UniqueConstraint, CheckConstraint, JSON

class Household(db.Model):
    __tablename__ = "households"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_token: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100))
    members: Mapped[List["HouseholdMember"]] = relationship(cascade="all, delete-orphan", order_by="HouseholdMember.id")
    repayments: Mapped[List["Repayment"]] = relationship(cascade="all, delete-orphan", order_by="Repayment.id")
    activity: Mapped[List["ExpenseActivity"]] = relationship(cascade="all, delete-orphan", order_by="ExpenseActivity.id")
    entries: Mapped[List["LedgerEntry"]] = relationship(cascade="all, delete-orphan", order_by="LedgerEntry.id")

class HouseholdMember(db.Model):
    __tablename__ = "household_members"
    __table_args__ = (UniqueConstraint("household_id", "name_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    name_key: Mapped[str] = mapped_column(String(300))

class LedgerEntry(db.Model):
    __tablename__ = "ledger_entries"
    __table_args__ = (CheckConstraint("amount_minor > 0"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    payer_id: Mapped[int] = mapped_column(ForeignKey("household_members.id"))
    label: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(100))
    expense_date: Mapped[datetime] = mapped_column(Date)
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    split_mode: Mapped[str] = mapped_column(String(20))
    # Immutable allocation snapshot keyed by stable member IDs.
    shares: Mapped[dict] = mapped_column(JSON)
    detail: Mapped["LedgerDetail | None"] = relationship(cascade="all, delete-orphan", uselist=False)


class Repayment(db.Model):
    __tablename__ = "repayments"
    __table_args__ = (CheckConstraint("amount_minor > 0"), CheckConstraint("sender_id <> receiver_id"))
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("household_members.id"))
    receiver_id: Mapped[int] = mapped_column(ForeignKey("household_members.id"))
    payment_date: Mapped[datetime] = mapped_column(Date)
    amount_minor: Mapped[int] = mapped_column(BigInteger)


class LedgerDetail(db.Model):
    """Optional immutable billing inputs; separate table preserves existing schema."""
    __tablename__ = "ledger_details"
    entry_id: Mapped[int] = mapped_column(ForeignKey("ledger_entries.id"), primary_key=True)
    inputs: Mapped[dict] = mapped_column(JSON)


class ExpenseActivity(db.Model):
    __tablename__ = "expense_activity"
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    action: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    before: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    after: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class MonthlyBudget(db.Model):
    __tablename__ = "monthly_budgets"
    __table_args__ = (UniqueConstraint("household_id","month"), CheckConstraint("amount_minor > 0"))
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    month: Mapped[str] = mapped_column(String(7))
    amount_minor: Mapped[int] = mapped_column(BigInteger)

class RecurringBill(db.Model):
    __tablename__ = "recurring_bills"
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    label: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(100))
    payer_id: Mapped[int] = mapped_column(ForeignKey("household_members.id"))
    amount_minor: Mapped[int] = mapped_column(BigInteger)
    day: Mapped[int] = mapped_column()
    active: Mapped[bool] = mapped_column(Boolean,default=True)

class BillOccurrence(db.Model):
    __tablename__ = "bill_occurrences"
    __table_args__ = (UniqueConstraint("bill_id","month"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    bill_id: Mapped[int] = mapped_column(ForeignKey("recurring_bills.id"))
    month: Mapped[str] = mapped_column(String(7))

class ImportBatch(db.Model):
    __tablename__ = "import_batches"
    __table_args__ = (UniqueConstraint("household_id","digest"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"), index=True)
    digest: Mapped[str] = mapped_column(String(64))


class Account(db.Model):
    __tablename__="accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64),unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    owner_token: Mapped[str] = mapped_column(String(64),unique=True)
    session_version: Mapped[int] = mapped_column(default=0)

class HouseholdAccess(db.Model):
    __tablename__="household_access"
    __table_args__=(UniqueConstraint("household_id","account_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"),index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"),index=True)

class HouseholdInvite(db.Model):
    __tablename__="household_invites"
    id: Mapped[int] = mapped_column(primary_key=True)
    household_id: Mapped[int] = mapped_column(ForeignKey("households.id"),index=True)
    digest: Mapped[str] = mapped_column(String(64),unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean,default=False)

class AuthAttempt(db.Model):
    __tablename__="auth_attempts"
    key: Mapped[str] = mapped_column(String(64),primary_key=True)
    count: Mapped[int] = mapped_column(default=0)
    window_start: Mapped[datetime] = mapped_column(DateTime)
