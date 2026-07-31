from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from PySide6.QtCore import QDateTime, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oil_movement_app.models.domain import OperationDirectionRef
from oil_movement_app.services.product_provider import ProductProvider


class RSClientOperationDialog(QDialog):
    tanks = ["236/1", "236/2", "236/3"]

    def __init__(self, directions: list[OperationDirectionRef], product_provider: ProductProvider, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Добавление операций. Загружено: {len(directions)}")
        self.resize(1320, 720)
        self._directions = directions
        self._product_provider = product_provider

        self.tank = QComboBox()
        self.tank.addItems(self.tanks)
        self.tank.currentTextChanged.connect(self._tank_changed)

        self.direction = QComboBox()
        for item in directions:
            self.direction.addItem(item.name, item.id)
        default_direction = self.direction.findText("Эстакада Гудрон - вход")
        if default_direction >= 0:
            self.direction.setCurrentIndex(default_direction)
        self.direction.currentIndexChanged.connect(self._direction_changed)

        self.product_header = QLabel()
        self.product_panel = QLabel()
        self.source_caption = QLabel()

        self.start_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.start_time.setCalendarPopup(True)
        self.start_time.setDisplayFormat("dd.MM.yy HH:mm")
        self.end_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.end_time.setCalendarPopup(True)
        self.end_time.setDisplayFormat("dd.MM.yy HH:mm")
        self.end_time.setEnabled(False)

        self.mass_source = QDoubleSpinBox()
        self.mass_destination = QDoubleSpinBox()
        for field in (self.mass_source, self.mass_destination):
            field.setRange(0, 1_000_000_000)
            field.setDecimals(3)
            field.setGroupSeparatorShown(True)
            field.setSuffix(" тн")

        self.incomplete = QCheckBox("Незаконченная операция")
        self.incomplete.setChecked(True)
        self.incomplete.toggled.connect(lambda checked: self.end_time.setEnabled(not checked))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._toolbar())
        layout.addWidget(self.source_caption)
        layout.addLayout(self._content_layout(), 1)

        self._tank_changed(self.tank.currentText())
        self._direction_changed(self.direction.currentIndex())

    def accept(self) -> None:
        if not self._directions:
            QMessageBox.warning(self, "Ошибка", "Нет активных направлений операции")
            return
        start_time = self.start_time.dateTime().toPython()
        end_time = None if self.incomplete.isChecked() else self.end_time.dateTime().toPython()
        if start_time > datetime.now():
            QMessageBox.warning(self, "Ошибка", "Время начала не может быть в будущем")
            return
        if end_time is not None and end_time <= start_time:
            QMessageBox.warning(self, "Ошибка", "Время окончания должно быть позже времени начала")
            return
        super().accept()

    def values(self) -> dict:
        direction = self._directions[self.direction.currentIndex()]
        start_time = self.start_time.dateTime().toPython()
        end_time = None if self.incomplete.isChecked() else self.end_time.dateTime().toPython()
        return {
            "source_name": f"Резервуар №{self.tank.currentText()}",
            "destination_name": direction.destination_name,
            "product_name": self.product_panel.text(),
            "route": direction.name,
            "transport_type": direction.transport_type,
            "start_time": start_time,
            "end_time": end_time,
            "mass_source": self._optional_mass(self.mass_source),
            "mass_destination": self._optional_mass(self.mass_destination),
        }

    def _toolbar(self) -> QToolBar:
        toolbar = QToolBar()
        toolbar.setMovable(False)
        close_btn = QPushButton("Закрыть окно")
        close_btn.clicked.connect(self.reject)
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(lambda: self._tank_changed(self.tank.currentText()))
        add_btn = QPushButton("Добавить в список создания")
        add_btn.setEnabled(False)
        delete_btn = QPushButton("Удалить из списка создания")
        delete_btn.setEnabled(False)
        create_btn = QPushButton("Создать")
        create_btn.clicked.connect(self.accept)
        toolbar.addWidget(close_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addSeparator()
        toolbar.addWidget(add_btn)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(create_btn)
        return toolbar

    def _content_layout(self) -> QHBoxLayout:
        content = QHBoxLayout()
        content.addWidget(self._source_panel(), 1)
        content.addWidget(self._receiver_panel(), 1)
        content.addWidget(self._operation_panel())
        return content

    def _source_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Источник:")
        self.source_tree = QTreeWidget()
        self.source_tree.setHeaderHidden(True)
        self.source_tree.itemSelectionChanged.connect(self._source_tree_changed)
        layout.addWidget(title)
        layout.addWidget(self.source_tree)
        self._fill_source_tree()
        return panel

    def _receiver_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        title = QLabel("Приемник:")
        self.receiver_tree = QTreeWidget()
        self.receiver_tree.setHeaderHidden(True)
        self.receiver_tree.itemSelectionChanged.connect(self._receiver_tree_changed)
        layout.addWidget(title)
        layout.addWidget(self.receiver_tree)
        self._fill_receiver_tree()
        return panel

    def _operation_panel(self) -> QWidget:
        panel = QWidget()
        panel.setFixedWidth(280)
        panel.setObjectName("sidePanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 8, 8, 8)

        header = QLabel("Продукт операции:")
        header.setObjectName("sideHeader")
        self.product_header.setObjectName("productValue")

        form = QFormLayout()
        form.addRow("Резервуар", self.tank)
        form.addRow("Направление", self.direction)
        form.addRow("Время начала операции", self.start_time)
        form.addRow("Время окончания операции", self.end_time)
        form.addRow("Масса по источнику", self.mass_source)
        form.addRow("Масса по приемнику", self.mass_destination)
        form.addRow("", self.incomplete)

        layout.addWidget(header)
        layout.addWidget(self.product_header)
        layout.addSpacing(16)
        layout.addLayout(form)
        layout.addStretch()
        return panel

    def _fill_source_tree(self) -> None:
        self.source_tree.clear()
        company = QTreeWidgetItem(["Предприятие"])
        receipts = QTreeWidgetItem(["Поступление"])
        tanks = QTreeWidgetItem(["Резервуары"])
        product = QTreeWidgetItem(["Гудрон"])
        tank_group = QTreeWidgetItem(["Пром. парки"])
        for tank in self.tanks:
            item = QTreeWidgetItem([f"Резервуар №{tank}"])
            item.setData(0, Qt.UserRole, tank)
            tank_group.addChild(item)
        product.addChild(tank_group)
        tanks.addChild(product)
        company.addChild(receipts)
        company.addChild(tanks)
        self.source_tree.addTopLevelItem(company)
        self.source_tree.expandAll()
        self._select_tree_value(self.source_tree, self.tank.currentText())

    def _fill_receiver_tree(self) -> None:
        self.receiver_tree.clear()
        company = QTreeWidgetItem(["Предприятие"])
        shipment = QTreeWidgetItem(["Отгрузка"])
        trestle = QTreeWidgetItem(["ТТУ"])
        for direction in self._directions:
            direction_item = QTreeWidgetItem([direction.destination_name])
            direction_item.setData(0, Qt.UserRole, direction.id)
            direction_item.addChild(QTreeWidgetItem(["Вход"]))
            direction_item.addChild(QTreeWidgetItem(["Гудрон"]))
            trestle.addChild(direction_item)
        shipment.addChild(QTreeWidgetItem(["Отгрузка по трубопроводу"]))
        shipment.addChild(trestle)
        company.addChild(shipment)
        company.addChild(QTreeWidgetItem(["Резервуары"]))
        company.addChild(QTreeWidgetItem(["Установки"]))
        self.receiver_tree.addTopLevelItem(company)
        self.receiver_tree.expandAll()
        current_id = self.direction.currentData()
        if current_id:
            self._select_tree_value(self.receiver_tree, current_id)

    def _tank_changed(self, tank: str) -> None:
        product = self._product_provider.product_for_tank(tank)
        self.product_header.setText(product)
        self.product_panel.setText(product)
        self.source_caption.setText(f"Источник: Резервуар №{tank}, Гудрон: {product}")
        self._select_tree_value(self.source_tree, tank)

    def _direction_changed(self, index: int) -> None:
        if 0 <= index < len(self._directions):
            self._select_tree_value(self.receiver_tree, self._directions[index].id)

    def _source_tree_changed(self) -> None:
        item = self.source_tree.currentItem()
        if item is None:
            return
        tank = item.data(0, Qt.UserRole)
        if tank and self.tank.currentText() != tank:
            self.tank.setCurrentText(tank)

    def _receiver_tree_changed(self) -> None:
        item = self.receiver_tree.currentItem()
        while item is not None:
            direction_id = item.data(0, Qt.UserRole)
            if direction_id:
                index = self.direction.findData(direction_id)
                if index >= 0 and self.direction.currentIndex() != index:
                    self.direction.setCurrentIndex(index)
                return
            item = item.parent()

    @staticmethod
    def _select_tree_value(tree: QTreeWidget, value: str) -> None:
        for item in tree.findItems("*", Qt.MatchWildcard | Qt.MatchRecursive):
            if item.data(0, Qt.UserRole) == value:
                tree.setCurrentItem(item)
                return

    @staticmethod
    def _optional_mass(field: QDoubleSpinBox) -> Decimal | None:
        if field.value() == 0:
            return None
        return Decimal(str(field.value()))


class RSClientCloseDialog(QDialog):
    def __init__(
        self,
        operation_start: datetime,
        mass_source: Decimal | None = None,
        mass_destination: Decimal | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Закрыть операцию")
        self.resize(420, 220)

        self.end_time = QDateTimeEdit(QDateTime.currentDateTime())
        self.end_time.setCalendarPopup(True)
        self.end_time.setDisplayFormat("dd.MM.yy HH:mm")

        self.mass_source = QDoubleSpinBox()
        self.mass_destination = QDoubleSpinBox()
        for field in (self.mass_source, self.mass_destination):
            field.setRange(0, 1_000_000_000)
            field.setDecimals(3)
            field.setGroupSeparatorShown(True)
            field.setSuffix(" тн")
        if mass_source is not None:
            self.mass_source.setValue(float(mass_source))
        if mass_destination is not None:
            self.mass_destination.setValue(float(mass_destination))

        form = QFormLayout()
        form.addRow("Время начала", QLabel(operation_start.strftime("%d.%m.%y %H:%M")))
        form.addRow("Время окончания", self.end_time)
        form.addRow("Масса по источнику, тн", self.mass_source)
        form.addRow("Масса по приемнику, тн", self.mass_destination)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Закрыть")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> dict:
        return {
            "end_time": self.end_time.dateTime().toPython(),
            "mass_source": self._optional_mass(self.mass_source),
            "mass_destination": self._optional_mass(self.mass_destination),
        }

    @staticmethod
    def _optional_mass(field: QDoubleSpinBox) -> Decimal | None:
        if field.value() == 0:
            return None
        return Decimal(str(field.value()))
