from __future__ import annotations

from decimal import Decimal


def fmt_decimal(value: Decimal | None, decimals: int = 3) -> str:
    if value is None:
        return ""
    return f"{value:,.{decimals}f}".replace(",", " ")


def status_text(status: str) -> str:
    return {"open": "Открыта", "closed": "Закрыта", "documented": "Оформлена"}.get(status, status)


def transport_text(value: str) -> str:
    return {"Rail": "Железная дорога", "Pipe": "Трубопровод", "Track": "Авто"}.get(value, value)
