from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from app.application.ports.satellite_port import BandClip

EPSILON = 1e-6


@dataclass(frozen=True)
class VegetationIndicesResult:
    """Médias de NDVI e NDMI calculadas sobre pixels válidos pós-máscara SCL."""

    ndvi_mean: float
    ndmi_mean: float
    valid_pixel_count: int


@dataclass(frozen=True)
class MonthlyEvolutionPoint:
    """Ponto da série mensal de vigor vegetativo (NDVI) e variação percentual."""

    month: str
    ndvi_mean: float
    delta_pct: float | None


def _clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def compute_vegetation_indices(
    clip: BandClip,
    valid_mask: list[list[bool]],
    eps: float = EPSILON,
) -> VegetationIndicesResult:
    """Calcula NDVI e NDMI médios apenas nos pixels válidos da máscara SCL."""
    ndvi_sum = 0.0
    ndmi_sum = 0.0
    count = 0

    for r_idx, mask_row in enumerate(valid_mask):
        for c_idx, is_valid in enumerate(mask_row):
            if not is_valid:
                continue
            b04 = clip.b04[r_idx][c_idx]
            b08 = clip.b08[r_idx][c_idx]
            b11 = clip.b11[r_idx][c_idx]

            ndvi = _clamp((b08 - b04) / (b08 + b04 + eps))
            ndmi = _clamp((b08 - b11) / (b08 + b11 + eps))

            ndvi_sum += ndvi
            ndmi_sum += ndmi
            count += 1

    if count == 0:
        raise ValueError("Nenhum pixel válido disponível para cálculo de NDVI/NDMI.")

    return VegetationIndicesResult(
        ndvi_mean=ndvi_sum / count,
        ndmi_mean=ndmi_sum / count,
        valid_pixel_count=count,
    )


def compute_monthly_evolution(
    observations: list[tuple[datetime, float]],
) -> list[MonthlyEvolutionPoint]:
    """Agrupa leituras válidas por mês (YYYY-MM) e calcula variação percentual mensal."""
    buckets: dict[str, list[float]] = defaultdict(list)
    for captured_at, ndvi_mean in observations:
        buckets[captured_at.strftime("%Y-%m")].append(ndvi_mean)

    series: list[MonthlyEvolutionPoint] = []
    prev_mean: float | None = None
    for month in sorted(buckets.keys()):
        values = buckets[month]
        mean_val = sum(values) / len(values)
        delta_pct: float | None = None
        if prev_mean is not None and abs(prev_mean) > EPSILON:
            delta_pct = ((mean_val - prev_mean) / prev_mean) * 100.0
        series.append(
            MonthlyEvolutionPoint(
                month=month,
                ndvi_mean=mean_val,
                delta_pct=delta_pct,
            )
        )
        prev_mean = mean_val
    return series
