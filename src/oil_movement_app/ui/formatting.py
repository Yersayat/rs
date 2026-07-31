from __future__ import annotations

from decimal import Decimal

from oil_movement_app.domain.enums import OperationStatus, TransportType


def fmt_decimal(value: Decimal | None, decimals: int = 3) -> str:
    if value is None:
        return ""
    return f"{value:,.{decimals}f}".replace(",", " ")


def status_text(status: str) -> str:
    try:
        return OperationStatus(status).label
    except ValueError:
        return status


def transport_text(value: str) -> str:
    try:
        return TransportType(value).label
    except ValueError:
        return value
