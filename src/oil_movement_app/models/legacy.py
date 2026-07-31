from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, LargeBinary, String
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class LegacyBase(DeclarativeBase):
    pass


class LegacyUnit(LegacyBase):
    __tablename__ = "mtable"
    __table_args__ = {"schema": "dbo"}

    id: Mapped[str] = mapped_column(UNIQUEIDENTIFIER(as_uuid=False), primary_key=True)
    typeid: Mapped[int] = mapped_column(Integer)
    pid: Mapped[str | None] = mapped_column(UNIQUEIDENTIFIER(as_uuid=False), nullable=True)
    data: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    iconid: Mapped[int] = mapped_column(Integer)


class LegacyTransfer(LegacyBase):
    __tablename__ = "Transfers"
    __table_args__ = {"schema": "dbo"}

    id: Mapped[str] = mapped_column("ID", UNIQUEIDENTIFIER(as_uuid=False), primary_key=True)
    source_id: Mapped[str] = mapped_column("Source", UNIQUEIDENTIFIER(as_uuid=False))
    destination_id: Mapped[str] = mapped_column("Destination", UNIQUEIDENTIFIER(as_uuid=False))
    start_time: Mapped[datetime] = mapped_column("StartTime", DateTime)
    end_time: Mapped[datetime | None] = mapped_column("EndTime", DateTime, nullable=True)
    data: Mapped[bytes | None] = mapped_column("Data", LargeBinary, nullable=True)
    alias_id: Mapped[str | None] = mapped_column("AliasID", UNIQUEIDENTIFIER(as_uuid=False), nullable=True)
    data_type_id: Mapped[int] = mapped_column("DataTypeID", Integer)
    transfer_type_id: Mapped[int] = mapped_column("TransTypeID", Integer)


class LegacyUser(LegacyBase):
    __tablename__ = "Users"
    __table_args__ = {"schema": "dbo"}

    id: Mapped[int] = mapped_column("ID", Integer, primary_key=True)
    username: Mapped[str] = mapped_column("UserName", String(100))
    domain_name: Mapped[str | None] = mapped_column("DomainName", String(100), nullable=True)
    role: Mapped[str] = mapped_column("Role", String(100))
    description: Mapped[str | None] = mapped_column("Description", String(510), nullable=True)
