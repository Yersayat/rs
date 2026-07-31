from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import QDate, QDateTime
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
)


def _mass_spin(value: Decimal | None = None) -> QDoubleSpinBox:
    spin = QDoubleSpinBox()
    spin.setRange(0, 1_000_000_000)
    spin.setDecimals(3)
    spin.setGroupSeparatorShown(True)
    if value is not None:
        spin.setValue(float(value))
    return spin


def _decimal(value: float) -> Decimal:
    return Decimal(str(value))


class OpenOperationDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Добавление операции")
        self.resize(720, 420)

        self.shift_date = QDateEdit(QDate.currentDate())
        self.shift_date.setCalendarPopup(True)
        self.source_name = QLineEdit()
        self.source_name.setPlaceholderText("Резервуар №236/2")
        self.destination_name = QLineEdit("Эстакада")
        self.product_name = QLineEdit("Нефть")
        self.route = QLineEdit()
        self.route.setPlaceholderText("Например 64")
        self.transport_type = QComboBox()
        self.transport_type.addItems(["Rail", "Pipe", "Track"])
        self.registration_type = QComboBox()
        self.registration_type.addItems(["Common", "EmergencyDrainage", "Losses", "WaterDrainage"])
        self.start_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.start_time.setCalendarPopup(True)
        self.incomplete = QCheckBox("Незаконченная операция")
        self.incomplete.setChecked(True)

        route_box = QGroupBox("0. Свойства маршрута")
        route_form = QFormLayout(route_box)
        route_form.addRow("Маршрут", self.route)
        route_form.addRow("Источник", self.source_name)
        route_form.addRow("Приемник", self.destination_name)
        route_form.addRow("Продукт", self.product_name)
        route_form.addRow("Тип транспорта", self.transport_type)
        route_form.addRow("Тип регистрации", self.registration_type)

        time_box = QGroupBox("1. Время")
        time_form = QFormLayout(time_box)
        time_form.addRow("Суточная дата", self.shift_date)
        time_form.addRow("Время начала операции", self.start_time)
        time_form.addRow("", self.incomplete)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Создать")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        columns = QHBoxLayout()
        columns.addWidget(route_box, 2)
        columns.addWidget(time_box, 1)

        layout = QVBoxLayout(self)
        layout.addLayout(columns)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "shift_date": self.shift_date.date().toPython(),
            "source_name": self.source_name.text(),
            "destination_name": self.destination_name.text(),
            "product_name": self.product_name.text() or None,
            "route": self.route.text() or None,
            "transport_type": self.transport_type.currentText(),
            "registration_type": self.registration_type.currentText(),
            "start_time": self.start_time.dateTime().toPython(),
        }


class CloseOperationDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Закрытие операции")
        self.resize(420, 260)

        self.end_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.end_time.setCalendarPopup(True)
        self.mass_source = _mass_spin()
        self.mass_destination = _mass_spin()

        mass_box = QGroupBox("1. Массы")
        mass_form = QFormLayout(mass_box)
        mass_form.addRow("Масса по источнику, тн", self.mass_source)
        mass_form.addRow("Масса по приемнику, тн", self.mass_destination)

        time_box = QGroupBox("2. Время")
        time_form = QFormLayout(time_box)
        time_form.addRow("Время окончания", self.end_time)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Закрыть")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(mass_box)
        layout.addWidget(time_box)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "end_time": self.end_time.dateTime().toPython(),
            "mass_source": _decimal(self.mass_source.value()),
            "mass_destination": _decimal(self.mass_destination.value()),
        }


class PrepareShipmentDialog(QDialog):
    def __init__(self, suggested_mass: Decimal | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Редактирование операции")
        self.resize(420, 390)

        self.gross_mass = _mass_spin(suggested_mass)
        self.net_mass = _mass_spin(suggested_mass)
        self.documents_ready_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.documents_ready_time.setCalendarPopup(True)
        self.density_standard = QDoubleSpinBox()
        self.density_standard.setRange(0, 10)
        self.density_standard.setDecimals(4)
        self.density = QDoubleSpinBox()
        self.density.setRange(0, 10)
        self.density.setDecimals(4)
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(-100, 200)
        self.temperature.setDecimals(3)
        self.volume = _mass_spin()
        self.railcar_count = QSpinBox()
        self.railcar_count.setRange(0, 10000)

        mass_box = QGroupBox("1. Массы")
        mass_form = QFormLayout(mass_box)
        mass_form.addRow("Масса Брутто, тн", self.gross_mass)
        mass_form.addRow("Масса Нетто, тн", self.net_mass)

        time_box = QGroupBox("2. Время")
        time_form = QFormLayout(time_box)
        time_form.addRow("Время готовности документов", self.documents_ready_time)

        params_box = QGroupBox("3. Параметры")
        params_form = QFormLayout(params_box)
        params_form.addRow("Плотность при НУ", self.density_standard)
        params_form.addRow("Плотность", self.density)
        params_form.addRow("Температура", self.temperature)
        params_form.addRow("Объем", self.volume)
        params_form.addRow("Кол-во вагоноцистерн", self.railcar_count)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("OK")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(mass_box)
        layout.addWidget(time_box)
        layout.addWidget(params_box)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "gross_mass": _decimal(self.gross_mass.value()),
            "net_mass": _decimal(self.net_mass.value()),
            "documents_ready_time": self.documents_ready_time.dateTime().toPython(),
            "density_standard": _decimal(self.density_standard.value()) if self.density_standard.value() else None,
            "density": _decimal(self.density.value()) if self.density.value() else None,
            "temperature": _decimal(self.temperature.value()) if self.temperature.value() else None,
            "volume": _decimal(self.volume.value()) if self.volume.value() else None,
            "railcar_count": self.railcar_count.value() or None,
        }
