from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def new_uuid() -> str:
    return str(uuid.uuid4())


def now() -> datetime:
    return datetime.now()


class Base(DeclarativeBase):
    pass


class MovementOperation(Base):
    __tablename__ = "movement_operations"
    __table_args__ = {"schema": "ops"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    legacy_transfer_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    shift_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False)
    destination_name: Mapped[str] = mapped_column(String(120), nullable=False)
    product_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    route: Mapped[str | None] = mapped_column(String(80), nullable=True)
    transport_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Rail")
    registration_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Common")
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    mass_source: Mapped[Decimal | None] = mapped_column(Numeric(18, 3), nullable=True)
    mass_destination: Mapped[Decimal | None] = mapped_column(Numeric(18, 3), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open")
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    closed_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now, onupdate=now)

    shipment_document: Mapped["ShipmentDocument | None"] = relationship(
        back_populates="operation",
        cascade="all, delete-orphan",
        uselist=False,
    )


class OperationDirectionRef(Base):
    __tablename__ = "operation_directions"
    __table_args__ = {"schema": "ops"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    transport_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Rail")
    destination_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)


class ShipmentDocument(Base):
    __tablename__ = "shipment_documents"
    __table_args__ = {"schema": "ops"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    operation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("ops.movement_operations.id"),
        nullable=False,
        unique=True,
    )
    gross_mass: Mapped[Decimal] = mapped_column(Numeric(18, 3), nullable=False)
    net_mass: Mapped[Decimal | None] = mapped_column(Numeric(18, 3), nullable=True)
    documents_ready_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    density_standard: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    density: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    temperature: Mapped[Decimal | None] = mapped_column(Numeric(18, 3), nullable=True)
    volume: Mapped[Decimal | None] = mapped_column(Numeric(18, 3), nullable=True)
    railcar_count: Mapped[int | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="prepared")
    created_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now, onupdate=now)

    operation: Mapped[MovementOperation] = relationship(back_populates="shipment_document")


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = {"schema": "ops"}

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    operator_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
