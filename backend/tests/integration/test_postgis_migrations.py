import os

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text


def _database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        pytest.skip("DATABASE_URL is required for the PostGIS migration integration test")
    return database_url


def test_migrations_reached_head_and_postgis_columns_exist() -> None:
    engine = create_engine(_database_url())

    with engine.connect() as connection:
        postgis_enabled = connection.execute(
            text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis')")
        ).scalar_one()
        current_revisions = set(
            connection.execute(text("SELECT version_num FROM alembic_version")).scalars()
        )
        spatial_columns = set(
            connection.execute(
                text("""
                    SELECT table_name || '.' || column_name
                    FROM information_schema.columns
                    WHERE table_name IN ('properties', 'plots')
                      AND column_name IN ('centroid', 'boundary_geom', 'polygon_geom')
                """)
            ).scalars()
        )

    assert postgis_enabled, "PostGIS extension is not available"
    assert {
        "properties.centroid",
        "properties.boundary_geom",
        "plots.polygon_geom",
    }.issubset(spatial_columns)

    config = Config("alembic.ini")
    script = ScriptDirectory.from_config(config)
    assert current_revisions == set(script.get_heads()), (
        f"Migration schema is not at head: current={current_revisions}, "
        f"head={set(script.get_heads())}"
    )
