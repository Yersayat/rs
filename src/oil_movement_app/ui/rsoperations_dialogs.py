from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import QDateTime
from PySide6.QtWidgets import (
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from oil_movement_app.models.domain import MovementOperation
from oil_movement_app.ui.formatting import transport_text


class OperationProcessDialog(QDialog):
    def __init__(self, operation: MovementOperation, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Редактирование операции")
        self.resize(430, 430)

        suggested_mass = operation.mass_destination or operation.mass_source
        self.mass = QDoubleSpinBox()
        self.mass.setRange(0, 1_000_000_000)
        self.mass.setDecimals(3)
        self.mass.setGroupSeparatorShown(True)
        if suggested_mass is not None:
            self.mass.setValue(float(suggested_mass))

        self.net_mass = QDoubleSpinBox()
        self.net_mass.setRange(0, 1_000_000_000)
        self.net_mass.setDecimals(3)
        self.net_mass.setGroupSeparatorShown(True)
        if suggested_mass is not None:
            self.net_mass.setValue(float(suggested_mass))

        self.time = QDateTimeEdit(QDateTime.currentDateTime())
        self.time.setCalendarPopup(True)
        self.time.setDisplayFormat("dd.MM.yy HH:mm")

        self.volume = QDoubleSpinBox()
        self.volume.setRange(0, 1_000_000_000)
        self.volume.setDecimals(3)
        self.volume.setSuffix(" м3")

        self.railcar_count = QSpinBox()
        self.railcar_count.setRange(0, 1000)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("OK")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(buttons)
        layout.addWidget(self._route_box(operation))
        layout.addWidget(self._mass_box())
        layout.addWidget(self._time_box())
        layout.addWidget(self._editors_box(operation))

    def values(self) -> dict:
        return {
            "gross_mass": Decimal(str(self.mass.value())),
            "net_mass": Decimal(str(self.net_mass.value())),
            "documents_ready_time": self.time.dateTime().toPython(),
            "volume": Decimal(str(self.volume.value())) if self.volume.value() else None,
            "railcar_count": self.railcar_count.value() or None,
        }

    def _route_box(self, operation: MovementOperation) -> QGroupBox:
        box = QGroupBox("0. Свойства маршрута")
        form = QFormLayout(box)
        route = QLabel(operation.route or "")
        route.setObjectName("valueLabel")
        form.addRow("Маршрут", route)
        form.addRow("Объем, м3", QLabel("0 м3"))
        form.addRow("Комментарии", QLabel(""))
        form.addRow("Тип регистрации", QLabel("Оформление"))
        form.addRow("Направление", QLabel("Отгрузка"))
        form.addRow("Продукт", QLabel(operation.product_name or ""))
        form.addRow("Тип транспорта", QLabel(transport_text(operation.transport_type)))
        return box

    def _mass_box(self) -> QGroupBox:
        box = QGroupBox("1. Массы")
        form = QFormLayout(box)
        form.addRow("Масса Брутто, тн", self.mass)
        form.addRow("Масса Нетто, тн", self.net_mass)
        return box

    def _time_box(self) -> QGroupBox:
        box = QGroupBox("2. Время")
        form = QFormLayout(box)
        form.addRow("Время готовности документов", self.time)
        return box

    @staticmethod
    def _editors_box(operation: MovementOperation) -> QGroupBox:
        box = QGroupBox("3. Редакторы")
        form = QFormLayout(box)
        form.addRow("Редактор", QLabel(operation.created_by or ""))
        return box
