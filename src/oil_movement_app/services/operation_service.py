from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from oil_movement_app.domain.enums import OperationStatus, RegistrationType
from oil_movement_app.models.domain import MovementOperation, ShipmentDocument
from oil_movement_app.repositories import OperationRepository


@dataclass(frozen=True)
class MovementOperationDraft:
    source_name: str
    destination_name: str
    product_name: str | None
    route: str | None
    transport_type: str
    start_time: datetime
    end_time: datetime | None = None
    mass_source: Decimal | None = None
    mass_destination: Decimal | None = None


@dataclass(frozen=True)
class MovementCloseDraft:
    end_time: datetime
    mass_source: Decimal | None = None
    mass_destination: Decimal | None = None


@dataclass(frozen=True)
class ShipmentDocumentDraft:
    gross_mass: Decimal
    net_mass: Decimal | None
    documents_ready_time: datetime
    density_standard: Decimal | None = None
    density: Decimal | None = None
    temperature: Decimal | None = None
    volume: Decimal | None = None
    railcar_count: int | None = None


class MovementOperationService:
    def __init__(self, repository: OperationRepository) -> None:
        self.repository = repository

    def open_operation(self, draft: MovementOperationDraft, operator_name: str) -> MovementOperation:
        self._validate_start_end(draft.start_time, draft.end_time)
        self._validate_route(draft.route)
        self._validate_no_overlap(draft)
        return self.repository.open_operation(
            shift_date=draft.start_time.date(),
            source_name=draft.source_name,
            destination_name=draft.destination_name,
            product_name=draft.product_name,
            route=draft.route,
            transport_type=draft.transport_type,
            registration_type=RegistrationType.COMMON.value,
            start_time=draft.start_time,
            end_time=draft.end_time,
            mass_source=draft.mass_source,
            mass_destination=draft.mass_destination,
            operator_name=operator_name,
        )

    def close_operation(self, operation_id: str, draft: MovementCloseDraft, operator_name: str) -> MovementOperation:
        operation = self.repository.get_operation(operation_id)
        if operation is None:
            raise ValueError("Операция не найдена")
        if operation.status != OperationStatus.OPEN.value:
            raise ValueError("Закрыть можно только открытую операцию")
        self._validate_start_end(operation.start_time, draft.end_time)
        return self.repository.close_operation(
            operation_id,
            end_time=draft.end_time,
            mass_source=draft.mass_source,
            mass_destination=draft.mass_destination,
            operator_name=operator_name,
        )

    def document_shipment(
        self,
        operation_id: str,
        draft: ShipmentDocumentDraft,
        operator_name: str,
    ) -> ShipmentDocument:
        operation = self.repository.get_operation(operation_id)
        if operation is None:
            raise ValueError("Операция не найдена")
        if operation.status != OperationStatus.CLOSED.value:
            raise ValueError("Оформить можно только закрытый налив")
        if draft.gross_mass <= 0:
            raise ValueError("Масса брутто должна быть больше нуля")
        if operation.end_time is not None and draft.documents_ready_time < operation.end_time:
            raise ValueError("Время готовности документов не может быть раньше окончания операции")
        if draft.net_mass is not None and draft.net_mass < 0:
            raise ValueError("Масса нетто не может быть отрицательной")
        return self.repository.prepare_shipment(
            operation_id,
            gross_mass=draft.gross_mass,
            net_mass=draft.net_mass,
            documents_ready_time=draft.documents_ready_time,
            density_standard=draft.density_standard,
            density=draft.density,
            temperature=draft.temperature,
            volume=draft.volume,
            railcar_count=draft.railcar_count,
            operator_name=operator_name,
        )

    def _validate_no_overlap(self, draft: MovementOperationDraft) -> None:
        candidates = self.repository.list_by_units(
            draft.start_time.date(),
            draft.source_name,
            draft.destination_name,
            include_open=True,
        )
        new_end = draft.end_time
        for operation in candidates:
            if operation.status == OperationStatus.DOCUMENTED.value:
                continue
            if _intervals_overlap(draft.start_time, new_end, operation.start_time, operation.end_time):
                raise ValueError("Для выбранных источника и приемника уже есть пересекающаяся операция")

    @staticmethod
    def _validate_start_end(start_time: datetime, end_time: datetime | None) -> None:
        if start_time > datetime.now():
            raise ValueError("Время начала не может быть в будущем")
        if end_time is not None:
            if end_time <= start_time:
                raise ValueError("Время окончания должно быть позже времени начала")
            if end_time > datetime.now():
                raise ValueError("Время окончания не может быть в будущем")

    @staticmethod
    def _validate_route(route: str | None) -> None:
        if not route or not route.strip():
            raise ValueError("Выберите направление операции")


def _intervals_overlap(
    left_start: datetime,
    left_end: datetime | None,
    right_start: datetime,
    right_end: datetime | None,
) -> bool:
    left_end_value = left_end or datetime.max
    right_end_value = right_end or datetime.max
    return left_start < right_end_value and right_start < left_end_value
