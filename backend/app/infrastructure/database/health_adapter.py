from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.domain.health import DatabaseStatus


class PostgresHealthAdapter:
    """Adaptador de infraestrutura que verifica PostgreSQL e extensão PostGIS."""

    def __init__(self, database_url: str) -> None:
        self._engine = create_engine(database_url, pool_pre_ping=True)

    def check_connection(self) -> DatabaseStatus:
        """Testa conexão simples e disponibilidade da função PostGIS_Version."""
        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                postgis_row = conn.execute(
                    text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'postgis')")
                ).scalar_one()
                return DatabaseStatus(
                    connected=True,
                    postgis_enabled=bool(postgis_row),
                )
        except SQLAlchemyError as exc:
            return DatabaseStatus(
                connected=False,
                postgis_enabled=False,
                detail=str(exc.__class__.__name__),
            )
