from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

import numpy as np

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


def compute_vegetation_indices(
    clip: BandClip,
    valid_mask: list[list[bool]],
    eps: float = EPSILON,
) -> VegetationIndicesResult:
    """Calcula NDVI e NDMI médios (vetorizado) apenas nos pixels válidos da máscara SCL."""
    if not valid_mask or not valid_mask[0]:
        raise ValueError("Nenhum pixel válido disponível para cálculo de NDVI/NDMI.")

    mask_arr = np.asarray(valid_mask, dtype=bool)
    count = int(np.count_nonzero(mask_arr))
    if count == 0:
        raise ValueError("Nenhum pixel válido disponível para cálculo de NDVI/NDMI.")

    b04 = np.asarray(clip.b04, dtype=np.float64)[mask_arr]
    b08 = np.asarray(clip.b08, dtype=np.float64)[mask_arr]
    b11 = np.asarray(clip.b11, dtype=np.float64)[mask_arr]

    ndvi = np.clip((b08 - b04) / (b08 + b04 + eps), -1.0, 1.0)
    ndmi = np.clip((b08 - b11) / (b08 + b11 + eps), -1.0, 1.0)

    return VegetationIndicesResult(
        ndvi_mean=float(np.mean(ndvi)),
        ndmi_mean=float(np.mean(ndmi)),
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
