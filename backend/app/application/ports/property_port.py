from typing import Protocol
from uuid import UUID

from app.domain.property import Property


class PropertyRepositoryPort(Protocol):
    """Porta de persistência para propriedades florestais."""

    def create(self, prop: Property) -> Property: ...

    def list_by_user(self, user_id: UUID) -> list[Property]: ...

    def get_by_id_for_user(self, property_id: UUID, user_id: UUID) -> Property | None: ...

    def update(self, prop: Property) -> Property: ...

    def delete_for_user(self, property_id: UUID, user_id: UUID) -> bool: ...
