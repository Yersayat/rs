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
from oil_movement_app.services.operation_service import MovementOperationService, ShipmentDocumentDraft
from oil_movement_app.ui.formatting import fmt_decimal, transport_text
from oil_movement_app.ui.rsoperations_dialogs import OperationProcessDialog


class RSOperationsWindow(QMainWindow):
    columns = [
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
        self.setWindowTitle("Операции приемки и отгрузки")
        self.resize(1500, 850)
        self.operator_name = getpass.getuser()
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
        actions.addAction(self._action("Добавить", self.process_operation))
        actions.addAction(self._action("Обновить", self.refresh))
        self.menuBar().addMenu("Вид")
        self.menuBar().addMenu("Tools")
        self.menuBar().addMenu("Отчеты")

    def _build_toolbar(self) -> None:
        style = self.style()
        toolbar = QToolBar("Действия")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        toolbar.addAction(self._action("Выход", self.close, style.standardIcon(QStyle.SP_DialogCloseButton)))
        toolbar.addAction(self._action("Вид по умолчанию", self.refresh, style.standardIcon(QStyle.SP_FileDialogListView)))
        toolbar.addSeparator()
        toolbar.addAction(self._action("Добавить", self.process_operation, style.standardIcon(QStyle.SP_FileDialogNewFolder)))
        toolbar.addAction(self._action("Связи", self.links_placeholder, style.standardIcon(QStyle.SP_DialogOpenButton)))
        toolbar.addAction(self._action("Обновить", self.refresh, style.standardIcon(QStyle.SP_BrowserReload)))

    def _build_body(self) -> None:
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._left_panel())
        splitter.addWidget(self._board_panel())
        splitter.setSizes([380, 1120])
        self.setCentralWidget(splitter)

    def _left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        self.nav = QTreeWidget()
        self.nav.setHeaderLabel("Операции")
        layout.addWidget(self.nav)
        return panel

    def _board_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        filters = QToolBar("Текущий период")
        filters.setMovable(False)
        filters.addWidget(QLabel("Режим работы: "))
        filters.addWidget(self.shift_date)
        filters.addAction(self._action("Загрузить", self.refresh, self.style().standardIcon(QStyle.SP_BrowserReload)))

        self.board = QTreeWidget()
        self.board.setColumnCount(len(self.columns))
        self.board.setHeaderLabels(self.columns)
        self.board.setRootIsDecorated(True)
        self.board.setAlternatingRowColors(True)
        self.board.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.board.setSelectionMode(QAbstractItemView.SingleSelection)
        self.board.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.board.itemDoubleClicked.connect(lambda *_: self.process_operation())

        layout.addWidget(filters)
        layout.addWidget(self.board)
        return panel

    def _build_status(self) -> None:
        self.status_label = QLabel()
        status = QStatusBar()
        status.addPermanentWidget(self.status_label)
        self.setStatusBar(status)

    def refresh(self) -> None:
        with session_scope() as session:
            self.operations = OperationRepository(session).list_operations_board(self._selected_day())
        self._fill_nav()
        self._fill_board()
        pending = len([item for item in self.operations if item.status == OperationStatus.CLOSED.value])
        self.status_label.setText(f"{self._selected_day():%d.%m.%Y} - {len(self.operations)} операций, необработано: {pending}")

    def process_operation(self) -> None:
        operation = self._selected_operation()
        if operation is None or operation.status != OperationStatus.CLOSED.value:
            self._show_info("Выберите красную необработанную операцию")
            return
        dialog = OperationProcessDialog(operation, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            draft = ShipmentDocumentDraft(**dialog.values())
            with session_scope() as session:
                MovementOperationService(OperationRepository(session)).document_shipment(
                    operation.id,
                    draft,
                    self.operator_name,
                )
            self.refresh()
        except Exception as exc:
            self._show_error(exc)

    def _fill_nav(self) -> None:
        self.nav.clear()
        receipts = QTreeWidgetItem(["Поступление"])
        shipments = QTreeWidgetItem(["Отгрузка"])
        self.nav.addTopLevelItems([receipts, shipments])
        for transport in sorted({operation.transport_type for operation in self.operations}):
            transport_item = QTreeWidgetItem([transport_text(transport)])
            shipments.addChild(transport_item)
            for operation in [item for item in self.operations if item.transport_type == transport]:
                product_item = self._find_or_add_child(transport_item, operation.product_name or "Без продукта")
                label = f"<{operation.route or '-'}> ({operation.start_time:%d.%m %H:%M} - {operation.end_time:%d.%m %H:%M})"
                child = QTreeWidgetItem([label])
                child.setData(0, Qt.UserRole, operation.id)
                if operation.status == OperationStatus.CLOSED.value:
                    child.setForeground(0, Qt.GlobalColor.red)
                product_item.addChild(child)
        self.nav.expandAll()

    def _fill_board(self) -> None:
        self.board.clear()
        root = QTreeWidgetItem(["Отгрузка"])
        self.board.addTopLevelItem(root)
        transport_nodes: dict[str, QTreeWidgetItem] = {}
        for operation in self.operations:
            transport_item = transport_nodes.get(operation.transport_type)
            if transport_item is None:
                transport_item = QTreeWidgetItem([transport_text(operation.transport_type)])
                transport_nodes[operation.transport_type] = transport_item
                root.addChild(transport_item)
            product_item = self._find_or_add_child(transport_item, operation.product_name or "Без продукта")
            item = QTreeWidgetItem(self._row(operation))
            item.setData(0, Qt.UserRole, operation.id)
            if operation.status == OperationStatus.CLOSED.value:
                for column in range(len(self.columns)):
                    item.setForeground(column, Qt.GlobalColor.red)
            product_item.addChild(item)
        self.board.expandAll()

    def _row(self, operation: MovementOperation) -> list[str]:
        document = operation.shipment_document
        return [
            operation.start_time.strftime("%d.%m.%y %H:%M"),
            operation.end_time.strftime("%d.%m.%y %H:%M") if operation.end_time else "",
            operation.route or "",
            fmt_decimal(document.gross_mass if document else operation.mass_destination),
            fmt_decimal(document.net_mass if document else None),
            document.documents_ready_time.strftime("%d.%m.%y %H:%M") if document else "",
            fmt_decimal(document.density_standard, 4) if document else "",
            fmt_decimal(document.density, 4) if document else "",
            fmt_decimal(document.temperature) if document else "",
            fmt_decimal(document.volume) if document else "",
            "" if document is None or document.railcar_count is None else str(document.railcar_count),
            "Не обработана" if operation.status == OperationStatus.CLOSED.value else "Обработана",
        ]

    def _selected_operation(self) -> MovementOperation | None:
        item = self.board.currentItem() or self.nav.currentItem()
        while item is not None:
            operation_id = item.data(0, Qt.UserRole)
            if operation_id:
                return next((operation for operation in self.operations if operation.id == operation_id), None)
            item = item.parent()
        return None

    @staticmethod
    def _find_or_add_child(parent: QTreeWidgetItem, text: str) -> QTreeWidgetItem:
        for index in range(parent.childCount()):
            child = parent.child(index)
            if child.text(0) == text:
                return child
        child = QTreeWidgetItem([text])
        parent.addChild(child)
        return child

    def _selected_day(self) -> date:
        return self.shift_date.date().toPython()

    def _action(self, text: str, slot, icon=None) -> QAction:
        action = QAction(icon, text, self) if icon is not None else QAction(text, self)
        action.triggered.connect(slot)
        return action

    def links_placeholder(self) -> None:
        self._show_info("Связи понадобятся, когда будем объединять несколько резервуарных движений в один маршрут.")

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
            """
        )
