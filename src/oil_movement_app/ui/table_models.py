from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from oil_movement_app.models.domain import MovementOperation


class OperationsTableModel(QAbstractTableModel):
    headers = [
        "Статус",
        "Источник",
        "Приемник",
        "Продукт",
        "Начало",
        "Окончание",
        "Масса источника",
        "Масса приемника",
    ]

    def __init__(self) -> None:
        super().__init__()
        self._rows: list[MovementOperation] = []

    def set_rows(self, rows: list[MovementOperation]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()

    def operation_at(self, row: int) -> MovementOperation | None:
        if 0 <= row < len(self._rows):
            return self._rows[row]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.headers)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole) -> Any:
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.headers[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if not index.isValid() or role != Qt.DisplayRole:
            return None

        operation = self._rows[index.row()]
        values = [
            self._status_text(operation.status),
            operation.source_name,
            operation.destination_name,
            operation.product_name or "",
            operation.start_time.strftime("%d.%m.%Y %H:%M"),
            operation.end_time.strftime("%d.%m.%Y %H:%M") if operation.end_time else "",
            "" if operation.mass_source is None else f"{operation.mass_source:,.3f}",
            "" if operation.mass_destination is None else f"{operation.mass_destination:,.3f}",
        ]
        return values[index.column()]

    @staticmethod
    def _status_text(status: str) -> str:
        return {
            "open": "Открыта",
            "closed": "Закрыта",
            "documented": "Оформлена",
        }.get(status, status)
