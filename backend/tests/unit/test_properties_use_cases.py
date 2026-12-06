from uuid import UUID, uuid4

import pytest

from app.application.use_cases.properties import (
    CreatePropertyUseCase,
    DeletePropertyUseCase,
    GetPropertyUseCase,
    ListPropertiesUseCase,
    UpdatePropertyUseCase,
    _calculate_geojson_area_ha,
)
from app.domain.property import InvalidPropertyDataError, Property, PropertyNotFoundError
from app.domain.user import AuditLogEntry


class InMemoryPropertyRepo:
    def __init__(self) -> None:
        self._items: dict[UUID, Property] = {}

    def create(self, prop: Property) -> Property:
        self._items[prop.id] = prop
        return prop

    def list_by_user(self, user_id: UUID) -> list[Property]:
        return [p for p in self._items.values() if p.user_id == user_id]

    def get_by_id_for_user(self, property_id: UUID, user_id: UUID) -> Property | None:
        prop = self._items.get(property_id)
        if prop is None or prop.user_id != user_id:
            return None
        return prop

    def update(self, prop: Property) -> Property:
        self._items[prop.id] = prop
        return prop

    def delete_for_user(self, property_id: UUID, user_id: UUID) -> bool:
        prop = self._items.get(property_id)
        if prop is None or prop.user_id != user_id:
            return False
        del self._items[property_id]
        return True


class InMemoryAuditRepo:
    def __init__(self) -> None:
        self.entries: list[AuditLogEntry] = []

    def record(self, entry: AuditLogEntry) -> None:
        self.entries.append(entry)

    def list_by_user(self, user_id: UUID) -> list[AuditLogEntry]:
        return [e for e in self.entries if e.user_id == user_id]


def test_create_property_validates_coordinates_and_area() -> None:
    repo = InMemoryPropertyRepo()
    audit = InMemoryAuditRepo()
    uc = CreatePropertyUseCase(repo, audit)
    user_id = uuid4()

    with pytest.raises(InvalidPropertyDataError):
        uc.execute(user_id=user_id, name="Fazenda X", latitude=-12.5, longitude=None)

    with pytest.raises(InvalidPropertyDataError):
        uc.execute(user_id=user_id, name="Fazenda X", total_area_ha=-10.0)

    created = uc.execute(
        user_id=user_id,
        name="Fazenda Cassol",
        total_area_ha=27500.0,
        latitude=-12.78,
        longitude=-60.14,
    )
    assert created.name == "Fazenda Cassol"
    assert created.total_area_ha == 27500.0
    assert len(audit.entries) == 1


def test_crud_enforces_user_isolation() -> None:
    repo = InMemoryPropertyRepo()
    audit = InMemoryAuditRepo()
    user_a = uuid4()
    user_b = uuid4()

    prop = CreatePropertyUseCase(repo, audit).execute(user_id=user_a, name="Fazenda A")

    assert len(ListPropertiesUseCase(repo).execute(user_a)) == 1
    assert len(ListPropertiesUseCase(repo).execute(user_b)) == 0

    with pytest.raises(PropertyNotFoundError):
        GetPropertyUseCase(repo).execute(prop.id, user_b)

    updated = UpdatePropertyUseCase(repo, audit).execute(
        property_id=prop.id, user_id=user_a, total_area_ha=1500.0
    )
    assert updated.total_area_ha == 1500.0

    with pytest.raises(PropertyNotFoundError):
        DeletePropertyUseCase(repo, audit).execute(prop.id, user_b)

    DeletePropertyUseCase(repo, audit).execute(prop.id, user_a)
    assert len(ListPropertiesUseCase(repo).execute(user_a)) == 0


def test_update_property_blocks_manual_area_when_boundary_exists() -> None:
    repo = InMemoryPropertyRepo()
    audit = InMemoryAuditRepo()
    user_id = uuid4()
    boundary = {
        "type": "Polygon",
        "coordinates": [[[-60.15, -12.8], [-60.14, -12.8], [-60.14, -12.79], [-60.15, -12.8]]],
    }
    prop = CreatePropertyUseCase(repo, audit).execute(
        user_id=user_id,
        name="Fazenda Perímetro",
        total_area_ha=0.0,
        boundary_geojson=boundary,
    )

    with pytest.raises(InvalidPropertyDataError):
        UpdatePropertyUseCase(repo, audit).execute(
            property_id=prop.id, user_id=user_id, total_area_ha=999.0
        )

    with pytest.raises(InvalidPropertyDataError):
        UpdatePropertyUseCase(repo, audit).execute(
            property_id=prop.id,
            user_id=user_id,
            total_area_ha=999.0,
            boundary_geojson=boundary,
        )

    # Atualização conjunta de boundary + área compatível com o perímetro é permitida
    expected_ha = round(_calculate_geojson_area_ha(boundary) or 0.0, 2)
    updated = UpdatePropertyUseCase(repo, audit).execute(
        property_id=prop.id,
        user_id=user_id,
        total_area_ha=expected_ha,
        boundary_geojson=boundary,
    )
    assert updated.total_area_ha == expected_ha


def test_create_property_calculates_area_from_boundary_when_zero() -> None:
    repo = InMemoryPropertyRepo()
    audit = InMemoryAuditRepo()
    boundary = {
        "type": "Polygon",
        "coordinates": [[[-60.15, -12.8], [-60.14, -12.8], [-60.14, -12.79], [-60.15, -12.8]]],
    }
    prop = CreatePropertyUseCase(repo, audit).execute(
        user_id=uuid4(),
        name="Fazenda Auto Área",
        total_area_ha=0.0,
        boundary_geojson=boundary,
    )
    assert prop.total_area_ha == round(_calculate_geojson_area_ha(boundary) or 0.0, 2)
    assert prop.total_area_ha > 0

    with pytest.raises(InvalidPropertyDataError):
        CreatePropertyUseCase(repo, audit).execute(
            user_id=uuid4(),
            name="Fazenda Área Inconsistente",
            total_area_ha=999.0,
            boundary_geojson=boundary,
        )
