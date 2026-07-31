from __future__ import annotations

from enum import StrEnum


class TransportType(StrEnum):
    RAIL = "Rail"
    PIPE = "Pipe"
    TRACK = "Track"

    @property
    def label(self) -> str:
        return {
            TransportType.RAIL: "Железная дорога",
            TransportType.PIPE: "Трубопровод",
            TransportType.TRACK: "Авто",
        }[self]


class OperationDirection(StrEnum):
    RECEIPTS = "Receipts"
    SHIPMENTS = "Shipments"

    @property
    def label(self) -> str:
        return {
            OperationDirection.RECEIPTS: "Поступление",
            OperationDirection.SHIPMENTS: "Отгрузка",
        }[self]


class RegistrationType(StrEnum):
    COMMON = "Common"
    EMERGENCY_DRAINAGE = "EmergencyDrainage"
    LOSSES = "Losses"
    WATER_DRAINAGE = "WaterDrainage"

    @property
    def label(self) -> str:
        return {
            RegistrationType.COMMON: "Оформление",
            RegistrationType.EMERGENCY_DRAINAGE: "Аварийный дренаж",
            RegistrationType.LOSSES: "Потери",
            RegistrationType.WATER_DRAINAGE: "Дренаж воды",
        }[self]


class OperationStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    DOCUMENTED = "documented"

    @property
    def label(self) -> str:
        return {
            OperationStatus.OPEN: "Открыта",
            OperationStatus.CLOSED: "Передана в RSOperations",
            OperationStatus.DOCUMENTED: "Оформлена",
        }[self]
