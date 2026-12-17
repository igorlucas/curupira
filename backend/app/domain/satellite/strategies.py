from dataclasses import dataclass
from typing import Literal, Protocol

FireRiskLevel = Literal["Baixo", "Moderado", "Alto", "Crítico"]


@dataclass(frozen=True)
class FireRiskInput:
    """Entradas espectrais e climáticas opcionais para avaliação de risco de incêndio."""

    ndmi_mean: float
    ndmi_delta_pct: float | None = None
    ndvi_delta_pct: float | None = None
    dry_days: int | None = None
    relative_humidity_pct: float | None = None


@dataclass(frozen=True)
class FireRiskResult:
    """Resultado da classificação de risco de incêndio."""

    level: FireRiskLevel
    score: float


class FireRiskStrategy(Protocol):
    """Interface de estratégia para cálculo do fator de risco de incêndio."""

    def evaluate(self, data: FireRiskInput) -> FireRiskResult:
        """Avalia o risco de incêndio e retorna nível e pontuação (0-100)."""
        ...


class MvpFireRiskStrategy(FireRiskStrategy):
    """Estratégia MVP combinando NDMI médio, queda recente e suporte climático opcional."""

    def evaluate(self, data: FireRiskInput) -> FireRiskResult:
        score = 0.0

        if data.ndmi_mean < 0.0:
            score += 45.0
        elif data.ndmi_mean < 0.15:
            score += 30.0
        elif data.ndmi_mean < 0.30:
            score += 15.0

        if data.ndmi_delta_pct is not None:
            if data.ndmi_delta_pct <= -15.0:
                score += 25.0
            elif data.ndmi_delta_pct <= -8.0:
                score += 15.0

        if data.ndvi_delta_pct is not None:
            if data.ndvi_delta_pct <= -15.0:
                score += 15.0
            elif data.ndvi_delta_pct <= -10.0:
                score += 8.0

        if data.dry_days is not None:
            if data.dry_days >= 15:
                score += 15.0
            elif data.dry_days >= 7:
                score += 8.0

        if data.relative_humidity_pct is not None:
            if data.relative_humidity_pct <= 30.0:
                score += 15.0
            elif data.relative_humidity_pct <= 45.0:
                score += 8.0

        clamped_score = min(100.0, score)
        if clamped_score >= 70.0:
            level: FireRiskLevel = "Crítico"
        elif clamped_score >= 45.0:
            level = "Alto"
        elif clamped_score >= 25.0:
            level = "Moderado"
        else:
            level = "Baixo"

        return FireRiskResult(level=level, score=clamped_score)


@dataclass(frozen=True)
class PlotBiomassSample:
    """Amostra mensal de talhão para estimativa relativa de biomassa."""

    area_ha: float
    previous_ndvi: float
    current_ndvi: float


@dataclass(frozen=True)
class BiomassEstimationResult:
    """Resultado da estimativa relativa de biomassa (% no mês)."""

    monthly_variation_pct: float
    note: str = "Estimativa relativa baseada em variação espectral de satélite"


class BiomassEstimationStrategy(Protocol):
    """Interface de estratégia para estimativa relativa de biomassa."""

    def estimate(self, samples: list[PlotBiomassSample]) -> BiomassEstimationResult:
        """Calcula variação percentual mensal ponderada pela área útil."""
        ...


class MvpBiomassEstimationStrategy(BiomassEstimationStrategy):
    """Estratégia MVP baseada em variação relativa de NDVI ponderada por área."""

    def estimate(self, samples: list[PlotBiomassSample]) -> BiomassEstimationResult:
        weighted_sum = 0.0
        total_area = 0.0

        for sample in samples:
            if sample.area_ha <= 0 or sample.previous_ndvi <= 0:
                continue
            variation_pct = (
                (sample.current_ndvi - sample.previous_ndvi) / sample.previous_ndvi
            ) * 100.0
            weighted_sum += sample.area_ha * variation_pct
            total_area += sample.area_ha

        if total_area == 0.0:
            return BiomassEstimationResult(monthly_variation_pct=0.0)

        return BiomassEstimationResult(monthly_variation_pct=weighted_sum / total_area)
