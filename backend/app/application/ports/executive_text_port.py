from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol


@dataclass(frozen=True)
class ExecutiveAlertSummary:
    """Resumo de alerta sem dados pessoais (PII) para geração de texto executivo."""

    severity: str
    status: str
    drop_pct: float
    days_window: int
    message: str


@dataclass(frozen=True)
class ExecutiveMonthlyPoint:
    """Ponto mensal de NDVI para contextualização de tendência."""

    month: str
    ndvi_mean: float
    delta_pct: float | None


@dataclass(frozen=True)
class ExecutiveReportInput:
    """Payload estruturado apenas com métricas agronômicas/florestais (zero PII)."""

    property_name: str
    monitored_area_ha: float
    fire_risk_level: str
    fire_risk_score: float | None
    critical_plots_count: int
    vigor_loss_area_ha: float
    biomass_variation_pct: float | None
    last_valid_observation_at: datetime | None
    is_stale: bool
    monthly_evolution: tuple[ExecutiveMonthlyPoint, ...] = ()
    alerts: tuple[ExecutiveAlertSummary, ...] = ()


@dataclass(frozen=True)
class ExecutiveReportSections:
    """Saída estruturada nos 3 blocos obrigatórios do relatório executivo."""

    resumo_executivo: str
    areas_criticas: str
    recomendacoes: str
    generated_by: Literal["llm", "fallback"] = "fallback"


class ExecutiveTextGeneratorPort(Protocol):
    """Porta de geração de texto executivo com grounding estrito nos dados."""

    def generate(
        self,
        data: ExecutiveReportInput,
        language: Literal["pt", "en"] = "pt",
    ) -> ExecutiveReportSections:
        """Gera os 3 blocos executivos a partir das métricas calculadas."""
        ...
