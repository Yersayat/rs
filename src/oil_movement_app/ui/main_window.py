from __future__ import annotations

import getpass
from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDialog,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QStyle,
    QTabWidget,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oil_movement_app.db import session_scope
from oil_movement_app.models.domain import MovementOperation
from oil_movement_app.repositories import OperationRepository
from oil_movement_app.ui.dialogs import CloseOperationDialog, OpenOperationDialog, PrepareShipmentDialog


class MainWindow(QMainWindow):
    operation_columns = [
        "Источник",
        "Приемник",
        "Время начала",
        "Время окончания",
        "Масса по источнику",
        "Масса по приемнику",
        "Измерители отгрузки",
        "Delta",
    ]
    shipment_columns = [
        "Начало операции",
        "Время окончания",
        "Маршрут",
        "Масса Брутто",
        "Масса Нетто",
        "Время готовности документов",
        "Плотность при НУ",
        "Плотность",
        "Температура",
        "Объем",
        "Кол-во вагоноцистерн",
        "Статус",
    ]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Система учета движения нефти и отгрузки")
        self.resize(1500, 860)
        self.operator_name = getpass.getuser()

        self.shift_date = QDateEdit(QDate.currentDate())
        self.shift_date.setCalendarPopup(True)
        self.shift_date.setDisplayFormat("dd.MM.yyyy")
        self.shift_date.dateChanged.connect(self.refresh)

        self.direction_filter = QComboBox()
        self.direction_filter.addItems(["Отгрузка", "Поступление"])
        self.transport_filter = QComboBox()
        self.transport_filter.addItems(["Все", "Rail", "Pipe", "Track"])
        self.transport_filter.currentTextChanged.connect(self._refill_views)
        self.product_filter = QComboBox()
        self.product_filter.addItems(["Все"])
        self.product_filter.currentTextChanged.connect(self._refill_views)

        self.operations: list[MovementOperation] = []
        self._build_menu()
        self._build_toolbar()
        self._build_central_widget()
        self._build_status_bar()
        self._apply_style()
        self.refresh()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("Файл")
        exit_action = QAction("Выход", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        actions_menu = self.menuBar().addMenu("Действия")
        actions_menu.addAction(self._action("Добавить", self.open_operation))
        actions_menu.addAction(self._action("Закрыть", self.close_operation))
        actions_menu.addAction(self._action("Оформить", self.prepare_shipment))
        actions_menu.addAction(self._action("Обновить", self.refresh))

        self.menuBar().addMenu("Вид")
        self.menuBar().addMenu("Tools")
        self.menuBar().addMenu("Отчеты")

    def _build_toolbar(self) -> None:
        style = self.style()
        toolbar = QToolBar("Действия")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        toolbar.addAction(self._action("Выход", self.close, style.standardIcon(QStyle.SP_DialogCloseButton)))
        toolbar.addAction(self._action("Смена пользователя", self.change_user, style.standardIcon(QStyle.SP_FileDialogDetailedView)))
        toolbar.addSeparator()
        toolbar.addAction(self._action("Добавить", self.open_operation, style.standardIcon(QStyle.SP_FileDialogNewFolder)))
        toolbar.addAction(self._action("Закрыть", self.close_operation, style.standardIcon(QStyle.SP_DialogApplyButton)))
        toolbar.addAction(self._action("Удалить", self.delete_placeholder, style.standardIcon(QStyle.SP_TrashIcon)))
        toolbar.addSeparator()
        toolbar.addAction(self._action("Оформить", self.prepare_shipment, style.standardIcon(QStyle.SP_DialogSaveButton)))
        toolbar.addAction(self._action("Отчет", self.open_report, style.standardIcon(QStyle.SP_FileDialogInfoView)))
        toolbar.addAction(self._action("Обновить", self.refresh, style.standardIcon(QStyle.SP_BrowserReload)))

    def _build_central_widget(self) -> None:
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_work_panel())
        splitter.setSizes([380, 1120])
        self.setCentralWidget(splitter)

    def _build_left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)

        title = QLabel("Текущий период")
        title.setObjectName("panelTitle")
        self.navigation_tree = QTreeWidget()
        self.navigation_tree.setHeaderLabel("31.07.2026 - операции")
        self.navigation_tree.setAlternatingRowColors(True)

        layout.addWidget(title)
        layout.addWidget(self.navigation_tree)
        return panel

    def _build_work_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)

        filters = QToolBar("Фильтры")
        filters.setMovable(False)
        filters.addWidget(QLabel("Суточная дата: "))
        filters.addWidget(self.shift_date)
        filters.addSeparator()
        filters.addWidget(QLabel("Направление "))
        filters.addWidget(self.direction_filter)
        filters.addWidget(QLabel("Тип транспорта "))
        filters.addWidget(self.transport_filter)
        filters.addWidget(QLabel("Продукт "))
        filters.addWidget(self.product_filter)
        load_btn = QPushButton("Загрузить")
        load_btn.clicked.connect(self.refresh)
        filters.addWidget(load_btn)

        self.tabs = QTabWidget()
        self.operations_tree = self._table_tree(self.operation_columns)
        self.shipments_tree = self._table_tree(self.shipment_columns)
        self.tabs.addTab(self.operations_tree, "Движение нефти")
        self.tabs.addTab(self.shipments_tree, "Операции приема и отгрузки")

        layout.addWidget(filters)
        layout.addWidget(self.tabs)
        return panel

    def _build_status_bar(self) -> None:
        status = QStatusBar()
        self.status_label = QLabel()
        status.addPermanentWidget(self.status_label)
        self.setStatusBar(status)

    def _table_tree(self, columns: list[str]) -> QTreeWidget:
        tree = QTreeWidget()
        tree.setColumnCount(len(columns))
        tree.setHeaderLabels(columns)
        tree.setRootIsDecorated(True)
        tree.setAlternatingRowColors(True)
        tree.setSelectionBehavior(QAbstractItemView.SelectRows)
        tree.setSelectionMode(QAbstractItemView.SingleSelection)
        tree.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        tree.itemDoubleClicked.connect(self._tree_double_clicked)
        return tree

    def refresh(self) -> None:
        day = self._selected_day()
        with session_scope() as session:
            repo = OperationRepository(session)
            self.operations = repo.list_for_day(day)

        self._refresh_product_filter()
        self._refill_views()
        self.status_label.setText(f"{day:%d.%m.%Y} - {len(self.operations)} операций")

    def _refill_views(self) -> None:
        self._fill_navigation_tree()
        self._fill_operations_tree()
        self._fill_shipments_tree()

    def open_operation(self) -> None:
        dialog = OpenOperationDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            with session_scope() as session:
                OperationRepository(session).open_operation(**dialog.values(), operator_name=self.operator_name)
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def close_operation(self) -> None:
        operation = self._selected_operation()
        if operation is None or operation.status != "open":
            self._show_info("Выберите открытую операцию")
            return
        dialog = CloseOperationDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            with session_scope() as session:
                OperationRepository(session).close_operation(operation.id, **dialog.values(), operator_name=self.operator_name)
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def prepare_shipment(self) -> None:
        operation = self._selected_operation(prefer_shipments=True)
        if operation is None or operation.status != "closed":
            self._show_info("Выберите закрытый налив")
            return
        dialog = PrepareShipmentDialog(operation.mass_destination or operation.mass_source, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            with session_scope() as session:
                OperationRepository(session).prepare_shipment(
                    operation.id,
                    **dialog.values(),
                    operator_name=self.operator_name,
                )
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def open_report(self) -> None:
        report = QDialog(self)
        report.setWindowTitle(f"Отчет за период времени {self._selected_day():%d.%m.%Y} 0:00:00-24:00:00")
        report.resize(1100, 620)
        layout = QVBoxLayout(report)
        tree = self._table_tree(self.shipment_columns)
        for operation in [item for item in self.operations if item.status == "documented"]:
            self._add_shipment_item(tree, operation, nested=False)
        layout.addWidget(tree)
        report.exec()

    def change_user(self) -> None:
        self._show_info(f"Текущий пользователь: {self.operator_name}")

    def delete_placeholder(self) -> None:
        self._show_info("Удаление добавим после подтверждения правил доступа и журнала.")

    def _refresh_product_filter(self) -> None:
        current = self.product_filter.currentText()
        products = sorted({operation.product_name for operation in self.operations if operation.product_name})
        self.product_filter.blockSignals(True)
        self.product_filter.clear()
        self.product_filter.addItem("Все")
        self.product_filter.addItems(products)
        index = self.product_filter.findText(current)
        self.product_filter.setCurrentIndex(index if index >= 0 else 0)
        self.product_filter.blockSignals(False)

    def _fill_navigation_tree(self) -> None:
        self.navigation_tree.clear()
        self.navigation_tree.setHeaderLabel(f"{self._selected_day():%d.%m.%Y} - {len(self.operations)} операций")
        receipts = QTreeWidgetItem(["Поступление"])
        shipments = QTreeWidgetItem(["Отгрузка"])
        self.navigation_tree.addTopLevelItems([receipts, shipments])

        by_transport: dict[str, QTreeWidgetItem] = {}
        for operation in self.operations:
            parent = shipments
            transport = operation.transport_type or "Rail"
            transport_item = by_transport.get(transport)
            if transport_item is None:
                transport_item = QTreeWidgetItem([self._transport_text(transport)])
                by_transport[transport] = transport_item
                parent.addChild(transport_item)
            product_item = self._find_or_add_child(transport_item, operation.product_name or "Без продукта")
            label = self._operation_nav_label(operation)
            item = QTreeWidgetItem([label])
            item.setData(0, Qt.UserRole, operation.id)
            product_item.addChild(item)

        self.navigation_tree.expandAll()

    def _fill_operations_tree(self) -> None:
        self.operations_tree.clear()
        products: dict[str, QTreeWidgetItem] = {}
        for operation in self._filtered_operations():
            product = operation.product_name or "Без продукта"
            product_item = products.get(product)
            if product_item is None:
                product_item = QTreeWidgetItem([f"Продукт: {product}"])
                products[product] = product_item
                self.operations_tree.addTopLevelItem(product_item)
            item = QTreeWidgetItem(self._operation_row(operation))
            item.setData(0, Qt.UserRole, operation.id)
            if operation.status == "open":
                item.setForeground(0, Qt.GlobalColor.darkRed)
            product_item.addChild(item)
        self.operations_tree.expandAll()

    def _fill_shipments_tree(self) -> None:
        self.shipments_tree.clear()
        root = QTreeWidgetItem(["Отгрузка"])
        self.shipments_tree.addTopLevelItem(root)
        transport_nodes: dict[str, QTreeWidgetItem] = {}
        for operation in [item for item in self._filtered_operations() if item.status in {"closed", "documented"}]:
            transport = operation.transport_type or "Rail"
            transport_item = transport_nodes.get(transport)
            if transport_item is None:
                transport_item = QTreeWidgetItem([self._transport_text(transport)])
                transport_nodes[transport] = transport_item
                root.addChild(transport_item)
            product_item = self._find_or_add_child(transport_item, operation.product_name or "Без продукта")
            self._add_shipment_item(product_item, operation)
        self.shipments_tree.expandAll()

    def _add_shipment_item(self, parent: QTreeWidget, operation: MovementOperation, nested: bool) -> None:
        item = QTreeWidgetItem(self._shipment_row(operation))
        item.setData(0, Qt.UserRole, operation.id)
        if operation.status == "closed":
            item.setForeground(0, Qt.GlobalColor.darkRed)
        if isinstance(parent, QTreeWidget):
            parent.addTopLevelItem(item)
        else:
            parent.addChild(item)

        document = operation.shipment_document
        if nested and document is not None:
            child = QTreeWidgetItem(
                [
                    document.documents_ready_time.strftime("%d.%m.%y %H:%M"),
                    "",
                    operation.route or "",
                    self._fmt(document.gross_mass),
                    self._fmt(document.net_mass),
                    document.documents_ready_time.strftime("%d.%m.%y %H:%M"),
                    self._fmt(document.density_standard, 4),
                    self._fmt(document.density, 4),
                    self._fmt(document.temperature),
                    self._fmt(document.volume),
                    "" if document.railcar_count is None else str(document.railcar_count),
                    "Оформление",
                ]
            )
            item.addChild(child)

    def _filtered_operations(self) -> list[MovementOperation]:
        transport = self.transport_filter.currentText()
        product = self.product_filter.currentText()
        result = self.operations
        if transport != "Все":
            result = [item for item in result if item.transport_type == transport]
        if product != "Все":
            result = [item for item in result if (item.product_name or "") == product]
        return result

    def _selected_operation(self, prefer_shipments: bool = False) -> MovementOperation | None:
        tree = self.shipments_tree if prefer_shipments or self.tabs.currentIndex() == 1 else self.operations_tree
        item = tree.currentItem()
        while item is not None:
            operation_id = item.data(0, Qt.UserRole)
            if operation_id:
                return next((operation for operation in self.operations if operation.id == operation_id), None)
            item = item.parent()
        return None

    def _tree_double_clicked(self, *_args) -> None:
        if self.tabs.currentIndex() == 1:
            self.prepare_shipment()

    def _operation_row(self, operation: MovementOperation) -> list[str]:
        return [
            operation.source_name,
            operation.destination_name,
            operation.start_time.strftime("%d.%m.%Y %H:%M"),
            operation.end_time.strftime("%d.%m.%Y %H:%M") if operation.end_time else "",
            self._fmt(operation.mass_source),
            self._fmt(operation.mass_destination),
            self._fmt(operation.shipment_document.gross_mass) if operation.shipment_document else "",
            self._fmt(self._delta(operation)),
        ]

    def _shipment_row(self, operation: MovementOperation) -> list[str]:
        document = operation.shipment_document
        return [
            operation.start_time.strftime("%d.%m.%y %H:%M"),
            operation.end_time.strftime("%d.%m.%y %H:%M") if operation.end_time else "",
            operation.route or "",
            self._fmt(document.gross_mass if document else operation.mass_destination),
            self._fmt(document.net_mass if document else None),
            document.documents_ready_time.strftime("%d.%m.%y %H:%M") if document else "",
            self._fmt(document.density_standard, 4) if document else "",
            self._fmt(document.density, 4) if document else "",
            self._fmt(document.temperature) if document else "",
            self._fmt(document.volume) if document else "",
            "" if document is None or document.railcar_count is None else str(document.railcar_count),
            self._status_text(operation.status),
        ]

    def _operation_nav_label(self, operation: MovementOperation) -> str:
        end = operation.end_time.strftime("%d %b %H:%M") if operation.end_time else "..."
        mass = operation.mass_destination or operation.mass_source
        mass_text = f" {self._fmt(mass)} тонн" if mass is not None else ""
        return f"<{operation.route or '-'}> {operation.source_name} - ({operation.start_time:%d %b %H:%M} - {end}){mass_text}"

    @staticmethod
    def _find_or_add_child(parent: QTreeWidgetItem, text: str) -> QTreeWidgetItem:
        for index in range(parent.childCount()):
            child = parent.child(index)
            if child.text(0) == text:
                return child
        child = QTreeWidgetItem([text])
        parent.addChild(child)
        return child

    @staticmethod
    def _delta(operation: MovementOperation) -> Decimal | None:
        if operation.mass_source is None or operation.mass_destination is None:
            return None
        return operation.mass_source - operation.mass_destination

    @staticmethod
    def _fmt(value: Decimal | None, decimals: int = 3) -> str:
        if value is None:
            return ""
        return f"{value:,.{decimals}f}".replace(",", " ")

    @staticmethod
    def _status_text(status: str) -> str:
        return {"open": "Открыта", "closed": "Закрыта", "documented": "Оформлена"}.get(status, status)

    @staticmethod
    def _transport_text(value: str) -> str:
        return {"Rail": "Железная дорога", "Pipe": "Трубопровод", "Track": "Авто"}.get(value, value)

    def _selected_day(self) -> date:
        return self.shift_date.date().toPython()

    def _action(self, text: str, slot, icon=None) -> QAction:
        action = QAction(icon, text, self) if icon is not None else QAction(text, self)
        action.triggered.connect(slot)
        return action

    def _show_error(self, exc: Exception) -> None:
        QMessageBox.critical(self, "Ошибка", str(exc))

    def _show_info(self, message: str) -> None:
        QMessageBox.information(self, "Сообщение", message)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #d5dce8; font-size: 9pt; }
            QMenuBar, QToolBar { background: #e6e9ef; border-bottom: 1px solid #9aa7b7; }
            QTreeWidget { background: #ffffff; alternate-background-color: #eef2f8; gridline-color: #c8d0dc; }
            QHeaderView::section { background: #f3f5f9; padding: 4px; border: 1px solid #b9c3d0; font-weight: 600; }
            QTabWidget::pane { border: 1px solid #9aa7b7; }
            QTabBar::tab { background: #e9edf5; padding: 5px 12px; border: 1px solid #aab5c3; }
            QTabBar::tab:selected { background: #ffffff; }
            #panelTitle { background: #40577b; color: white; padding: 5px; font-weight: 600; }
            """
        )
