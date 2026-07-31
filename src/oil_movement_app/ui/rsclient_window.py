from __future__ import annotations

import getpass
from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QStyle,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from oil_movement_app.db import session_scope
from oil_movement_app.domain.enums import OperationStatus
from oil_movement_app.models.domain import MovementOperation
from oil_movement_app.repositories import OperationRepository
from oil_movement_app.services.operation_service import (
    MovementCloseDraft,
    MovementOperationDraft,
    MovementOperationService,
)
from oil_movement_app.services.product_provider import StubProductProvider
from oil_movement_app.ui.formatting import fmt_decimal, status_text
from oil_movement_app.ui.rsclient_dialogs import RSClientCloseDialog, RSClientOperationDialog


class RSClientWindow(QMainWindow):
    columns = [
        "Источник",
        "Приемник",
        "Время начала",
        "Время окончания",
        "Масса по источнику",
        "Масса по приемнику",
        "Delta",
        "Статус",
    ]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Система учета движения нефти и нефтепродуктов")
        self.resize(1500, 850)
        self.operator_name = getpass.getuser()
        self.product_provider = StubProductProvider()
        self.operations: list[MovementOperation] = []

        self.shift_date = QDateEdit(QDate.currentDate())
        self.shift_date.setCalendarPopup(True)
        self.shift_date.setDisplayFormat("dd.MM.yyyy")
        self.shift_date.dateChanged.connect(self.refresh)

        self._build_menu()
        self._build_toolbar()
        self._build_body()
        self._build_status()
        self._apply_style()
        self.refresh()

    def _build_menu(self) -> None:
        self.menuBar().addMenu("Файл").addAction(self._action("Выход", self.close))
        actions = self.menuBar().addMenu("Действия")
        actions.addAction(self._action("Добавить", self.add_operation))
        actions.addAction(self._action("Закрыть", self.close_operation))
        actions.addAction(self._action("Обновить", self.refresh))
        self.menuBar().addMenu("Вид")
        self.menuBar().addMenu("Tools")

    def _build_toolbar(self) -> None:
        style = self.style()
        toolbar = QToolBar("Действия")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        toolbar.addAction(self._action("Выход", self.close, style.standardIcon(QStyle.SP_DialogCloseButton)))
        toolbar.addAction(
            self._action("Смена пользователя", self.show_user, style.standardIcon(QStyle.SP_FileDialogDetailedView))
        )
        toolbar.addSeparator()
        toolbar.addAction(self._action("Добавить", self.add_operation, style.standardIcon(QStyle.SP_FileDialogNewFolder)))
        toolbar.addAction(self._action("Закрыть", self.close_operation, style.standardIcon(QStyle.SP_DialogApplyButton)))
        toolbar.addAction(self._action("Обновить", self.refresh, style.standardIcon(QStyle.SP_BrowserReload)))

    def _build_body(self) -> None:
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._left_panel())
        splitter.addWidget(self._journal_panel())
        splitter.setSizes([330, 1170])
        self.setCentralWidget(splitter)

    def _left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        title = QLabel("Резервуары")
        title.setObjectName("panelTitle")
        self.tank_tree = QTreeWidget()
        self.tank_tree.setHeaderLabel("Список резервуаров")
        layout.addWidget(title)
        layout.addWidget(self.tank_tree)
        return panel

    def _journal_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)

        filters = QToolBar("Текущий период")
        filters.setMovable(False)
        filters.addWidget(QLabel("Суточная дата: "))
        filters.addWidget(self.shift_date)
        filters.addAction(self._action("Загрузить", self.refresh, self.style().standardIcon(QStyle.SP_BrowserReload)))

        self.journal = QTreeWidget()
        self.journal.setColumnCount(len(self.columns))
        self.journal.setHeaderLabels(self.columns)
        self.journal.setRootIsDecorated(True)
        self.journal.setAlternatingRowColors(True)
        self.journal.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.journal.setSelectionMode(QAbstractItemView.SingleSelection)
        self.journal.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.journal.itemDoubleClicked.connect(lambda *_: self.close_operation())

        layout.addWidget(filters)
        layout.addWidget(self.journal)
        return panel

    def _build_status(self) -> None:
        self.status_label = QLabel()
        status = QStatusBar()
        status.addPermanentWidget(self.status_label)
        self.setStatusBar(status)

    def refresh(self) -> None:
        with session_scope() as session:
            self.operations = OperationRepository(session).list_for_day(self._selected_day())
        self._fill_tanks()
        self._fill_journal()
        self.status_label.setText(f"{self._selected_day():%d.%m.%Y} - {len(self.operations)} операций")

    def add_operation(self) -> None:
        try:
            with session_scope() as session:
                directions = OperationRepository(session).list_active_directions()
            dialog = RSClientOperationDialog(directions, self.product_provider, self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            draft = MovementOperationDraft(**dialog.values())
            with session_scope() as session:
                MovementOperationService(OperationRepository(session)).open_operation(draft, self.operator_name)
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def close_operation(self) -> None:
        operation = self._selected_operation()
        if operation is None or operation.status != OperationStatus.OPEN.value:
            self._show_info("Выберите открытую операцию")
            return
        dialog = RSClientCloseDialog(
            operation.start_time,
            operation.mass_source,
            operation.mass_destination,
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            draft = MovementCloseDraft(**dialog.values())
            with session_scope() as session:
                MovementOperationService(OperationRepository(session)).close_operation(
                    operation.id,
                    draft,
                    self.operator_name,
                )
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def _fill_tanks(self) -> None:
        self.tank_tree.clear()
        root = QTreeWidgetItem(["Предприятие"])
        tanks = QTreeWidgetItem(["Резервуары"])
        product = QTreeWidgetItem(["Гудрон"])
        tanks.addChild(product)
        for tank in ["236/1", "236/2", "236/3"]:
            product.addChild(QTreeWidgetItem([f"Резервуар №{tank}"]))
        root.addChild(tanks)
        self.tank_tree.addTopLevelItem(root)
        self.tank_tree.expandAll()

    def _fill_journal(self) -> None:
        self.journal.clear()
        by_product: dict[str, QTreeWidgetItem] = {}
        for operation in self.operations:
            product = operation.product_name or "Без продукта"
            product_item = by_product.get(product)
            if product_item is None:
                product_item = QTreeWidgetItem([f"Продукт: {product}"])
                by_product[product] = product_item
                self.journal.addTopLevelItem(product_item)
            item = QTreeWidgetItem(self._row(operation))
            item.setData(0, Qt.UserRole, operation.id)
            if operation.status == OperationStatus.OPEN.value:
                item.setForeground(0, Qt.GlobalColor.darkRed)
            product_item.addChild(item)
        self.journal.expandAll()

    def _row(self, operation: MovementOperation) -> list[str]:
        delta = None
        if operation.mass_source is not None and operation.mass_destination is not None:
            delta = operation.mass_source - operation.mass_destination
        return [
            operation.source_name,
            operation.destination_name,
            operation.start_time.strftime("%d.%m.%Y %H:%M"),
            operation.end_time.strftime("%d.%m.%Y %H:%M") if operation.end_time else "",
            fmt_decimal(operation.mass_source),
            fmt_decimal(operation.mass_destination),
            fmt_decimal(delta),
            status_text(operation.status),
        ]

    def _selected_operation(self) -> MovementOperation | None:
        item = self.journal.currentItem()
        while item is not None:
            operation_id = item.data(0, Qt.UserRole)
            if operation_id:
                return next((operation for operation in self.operations if operation.id == operation_id), None)
            item = item.parent()
        return None

    def _selected_day(self) -> date:
        return self.shift_date.date().toPython()

    def _action(self, text: str, slot, icon=None) -> QAction:
        action = QAction(icon, text, self) if icon is not None else QAction(text, self)
        action.triggered.connect(slot)
        return action

    def show_user(self) -> None:
        self._show_info(f"Текущий пользователь: {self.operator_name}")

    def _show_error(self, exc: Exception) -> None:
        QMessageBox.critical(self, "Ошибка", str(exc))

    def _show_info(self, message: str) -> None:
        QMessageBox.information(self, "Сообщение", message)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #d5dce8; font-size: 9pt; }
            QMenuBar, QToolBar { background: #e6e9ef; border-bottom: 1px solid #9aa7b7; }
            QTreeWidget { background: white; alternate-background-color: #eef2f8; gridline-color: #c8d0dc; }
            QHeaderView::section { background: #f3f5f9; padding: 4px; border: 1px solid #b9c3d0; font-weight: 600; }
            #panelTitle { background: #40577b; color: white; padding: 5px; font-weight: 600; }
            #productValue { color: #1f5ea8; font-weight: 700; }
            """
        )
