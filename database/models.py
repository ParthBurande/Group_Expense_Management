from __future__ import annotations

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.schema import PrimaryKeyConstraint


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    google_id: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(Text)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    name: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (PrimaryKeyConstraint("group_id", "user_id"),)

    group_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("groups.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"))
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (CheckConstraint("amount_cents > 0"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    group_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    paid_by: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    settlement_snapshot: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    splits: Mapped[list["ExpenseSplit"]] = relationship(cascade="all, delete-orphan")
    items: Mapped[list["ExpenseItem"]] = relationship(cascade="all, delete-orphan")


class ExpenseSplit(Base):
    __tablename__ = "expense_splits"
    __table_args__ = (PrimaryKeyConstraint("expense_id", "user_id"), CheckConstraint("share_cents >= 0"))

    expense_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("expenses.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    share_cents: Mapped[int] = mapped_column(Integer, nullable=False)


class ExpenseItem(Base):
    __tablename__ = "expense_items"
    __table_args__ = (CheckConstraint("amount_cents >= 0"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    expense_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("expenses.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    participants: Mapped[list["ExpenseItemParticipant"]] = relationship(cascade="all, delete-orphan")


class ExpenseItemParticipant(Base):
    __tablename__ = "expense_item_participants"
    __table_args__ = (PrimaryKeyConstraint("expense_item_id", "user_id"), CheckConstraint("share_cents >= 0"))

    expense_item_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("expense_items.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"))
    share_cents: Mapped[int] = mapped_column(Integer, nullable=False)


class Receipt(Base):
    __tablename__ = "receipts"
    __table_args__ = (CheckConstraint("total_cents >= 0"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    uploaded_by: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    merchant: Mapped[str | None] = mapped_column(Text)
    purchased_at = mapped_column(DateTime(timezone=True))
    currency: Mapped[str] = mapped_column(Text, nullable=False, server_default="INR")
    total_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ReceiptItem(Base):
    __tablename__ = "receipt_items"
    __table_args__ = (CheckConstraint("amount_cents >= 0"),)

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, server_default=func.uuid_generate_v4())
    receipt_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    quantity = mapped_column(Numeric, nullable=False, server_default="1")
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
