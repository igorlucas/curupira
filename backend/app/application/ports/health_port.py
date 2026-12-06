from typing import Protocol

from app.domain.health import DatabaseStatus


class DatabaseHealthPort(Protocol):
    """Porta de saída para verificar conectividade com PostgreSQL e PostGIS."""

    def check_connection(self) -> DatabaseStatus:
        """Executa sondagem leve de conexão e extensão espacial."""
        ...
