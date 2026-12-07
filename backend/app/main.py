from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.infrastructure.config.settings import get_settings
from app.presentation.api.v1.access_requests import router as access_requests_router
from app.presentation.api.v1.admin import router as admin_router
from app.presentation.api.v1.alerts import router as alerts_router
from app.presentation.api.v1.auth import router as auth_router
from app.presentation.api.v1.dashboard import router as dashboard_router
from app.presentation.api.v1.health import router as health_router
from app.presentation.api.v1.plots import router as plots_router
from app.presentation.api.v1.privacy import router as privacy_router
from app.presentation.api.v1.properties import router as properties_router


def create_app() -> FastAPI:
    """Factory da aplicação FastAPI configurada para o projeto Curupira."""
    settings = get_settings()

    application = FastAPI(
        title="Curupira API",
        description="API de monitoramento florestal inteligente para silvicultura.",
        version="0.1.0",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(access_requests_router)
    application.include_router(admin_router)
    application.include_router(alerts_router)
    application.include_router(auth_router)
    application.include_router(dashboard_router)
    application.include_router(privacy_router)
    application.include_router(properties_router)
    application.include_router(plots_router)
    return application


app = create_app()
