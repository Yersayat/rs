from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from oil_movement_app.models.domain import AuditEvent, MovementOperation, OperationDirectionRef, ShipmentDocument


class OperationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_for_day(self, shift_date: date) -> list[MovementOperation]:
        stmt = (
            select(MovementOperation)
            .where(MovementOperation.shift_date == shift_date)
            .options(selectinload(MovementOperation.shipment_document))
            .order_by(MovementOperation.start_time.desc())
        )
        return list(self.session.scalars(stmt))

    def get_operation(self, operation_id: str) -> MovementOperation | None:
        stmt = (
            select(MovementOperation)
            .where(MovementOperation.id == operation_id)
            .options(selectinload(MovementOperation.shipment_document))
        )
        return self.session.scalar(stmt)

    def list_by_units(
        self,
        shift_date: date,
        source_name: str,
        destination_name: str,
        *,
        include_open: bool = True,
    ) -> list[MovementOperation]:
        statuses = ["open", "closed"] if include_open else ["closed"]
        stmt = (
            select(MovementOperation)
            .where(MovementOperation.shift_date == shift_date)
            .where(MovementOperation.status.in_(statuses))
            .where(
                (
                    (MovementOperation.source_name == source_name)
                    & (MovementOperation.destination_name == destination_name)
                )
                | (
                    (MovementOperation.source_name == destination_name)
                    & (MovementOperation.destination_name == source_name)
                )
            )
            .options(selectinload(MovementOperation.shipment_document))
        )
        return list(self.session.scalars(stmt))

    def list_active_directions(self) -> list[OperationDirectionRef]:
        stmt = (
            select(OperationDirectionRef)
            .where(OperationDirectionRef.is_active == True)
            .order_by(OperationDirectionRef.name)
        )
        return list(self.session.scalars(stmt))

    def list_pending_for_operations(self, shift_date: date) -> list[MovementOperation]:
        stmt = (
            select(MovementOperation)
            .where(MovementOperation.shift_date == shift_date)
            .where(MovementOperation.status == "closed")
            .options(selectinload(MovementOperation.shipment_document))
            .order_by(MovementOperation.end_time.desc())
        )
        return list(self.session.scalars(stmt))

    def list_operations_board(self, shift_date: date) -> list[MovementOperation]:
        stmt = (
            select(MovementOperation)
            .where(MovementOperation.shift_date == shift_date)
            .where(MovementOperation.status.in_(["closed", "documented"]))
            .options(selectinload(MovementOperation.shipment_document))
            .order_by(MovementOperation.transport_type, MovementOperation.product_name, MovementOperation.start_time)
        )
        return list(self.session.scalars(stmt))

    def open_operation(
        self,
        *,
        shift_date: date,
        source_name: str,
        destination_name: str,
        product_name: str | None,
        route: str | None,
        transport_type: str,
        registration_type: str,
        start_time: datetime,
        end_time: datetime | None = None,
        mass_source: Decimal | None = None,
        mass_destination: Decimal | None = None,
        operator_name: str,
    ) -> MovementOperation:
        operation = MovementOperation(
            shift_date=shift_date,
            source_name=source_name.strip(),
            destination_name=destination_name.strip(),
            product_name=product_name.strip() if product_name else None,
            route=route.strip() if route else None,
            transport_type=transport_type,
            registration_type=registration_type,
            start_time=start_time,
            end_time=end_time,
            mass_source=mass_source,
            mass_destination=mass_destination,
            status="closed" if end_time is not None else "open",
            created_by=operator_name,
            closed_by=operator_name if end_time is not None else None,
        )
        self.session.add(operation)
        self.session.flush()
        self._audit("movement_operation", operation.id, "open", operator_name)
        return operation

    def close_operation(
        self,
        operation_id: str,
        *,
        end_time: datetime,
        mass_source: Decimal | None = None,
        mass_destination: Decimal | None = None,
        operator_name: str,
    ) -> MovementOperation:
        operation = self.session.get(MovementOperation, operation_id)
        if operation is None:
            raise ValueError("Операция не найдена")
        if operation.status != "open":
            raise ValueError("Закрыть можно только открытую операцию")
        if end_time <= operation.start_time:
            raise ValueError("Время окончания должно быть позже времени начала")

        operation.end_time = end_time
        operation.mass_source = mass_source
        operation.mass_destination = mass_destination
        operation.status = "closed"
        operation.closed_by = operator_name
        self.session.flush()
        self._audit("movement_operation", operation.id, "close", operator_name)
        return operation

    def prepare_shipment(
        self,
        operation_id: str,
        *,
        gross_mass: Decimal,
        net_mass: Decimal | None,
        documents_ready_time: datetime,
        operator_name: str,
        density_standard: Decimal | None = None,
        density: Decimal | None = None,
        temperature: Decimal | None = None,
        volume: Decimal | None = None,
        railcar_count: int | None = None,
    ) -> ShipmentDocument:
        operation = self.session.get(MovementOperation, operation_id)
        if operation is None:
            raise ValueError("Операция не найдена")
        if operation.status != "closed":
            raise ValueError("Оформить можно только закрытую операцию")
        if operation.shipment_document is not None:
            raise ValueError("Документы по этой операции уже оформлены")

        document = ShipmentDocument(
            operation=operation,
            gross_mass=gross_mass,
            net_mass=net_mass,
            documents_ready_time=documents_ready_time,
            density_standard=density_standard,
            density=density,
            temperature=temperature,
            volume=volume,
            railcar_count=railcar_count,
            created_by=operator_name,
        )
        operation.status = "documented"
        self.session.add(document)
        self.session.flush()
        self._audit("shipment_document", document.id, "prepare", operator_name)
        return document

    def _audit(self, entity_type: str, entity_id: str, action: str, operator_name: str) -> None:
        self.session.add(
            AuditEvent(
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                operator_name=operator_name,
            )
        )
