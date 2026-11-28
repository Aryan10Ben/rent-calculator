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
