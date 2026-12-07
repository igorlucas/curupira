from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

# Classes SCL Sentinel-2 L2A mantidas: 4 (Vegetação), 5 (Solo nu), 6 (Água)
VALID_SCL_CLASSES: frozenset[int] = frozenset({4, 5, 6})
MIN_VALID_PIXEL_RATIO = 0.70
STALE_OBSERVATION_DAYS = 20


@dataclass(frozen=True)
class CloudMaskResult:
    """Resultado da avaliação de máscara de nuvens SCL sobre um talhão."""

    valid_pixel_ratio: float
    total_pixels: int
    valid_pixels: int
    status: Literal["VALID", "CLOUDY_SKIPPED"]
    valid_mask: list[list[bool]]


def evaluate_scl_mask(
    scl: list[list[int]],
    min_valid_ratio: float = MIN_VALID_PIXEL_RATIO,
) -> CloudMaskResult:
    """Avalia máscara SCL pixel a pixel e aplica a regra de qualidade mínima (>= 70%)."""
    valid_mask: list[list[bool]] = []
    total_pixels = 0
    valid_pixels = 0

    for row in scl:
        mask_row: list[bool] = []
        for cell in row:
            is_valid = cell in VALID_SCL_CLASSES
            mask_row.append(is_valid)
            total_pixels += 1
            if is_valid:
                valid_pixels += 1
        valid_mask.append(mask_row)

    if total_pixels == 0:
        return CloudMaskResult(
            valid_pixel_ratio=0.0,
            total_pixels=0,
            valid_pixels=0,
            status="CLOUDY_SKIPPED",
            valid_mask=valid_mask,
        )

    ratio = valid_pixels / total_pixels
    status: Literal["VALID", "CLOUDY_SKIPPED"] = (
        "VALID" if ratio >= min_valid_ratio else "CLOUDY_SKIPPED"
    )
    return CloudMaskResult(
        valid_pixel_ratio=ratio,
        total_pixels=total_pixels,
        valid_pixels=valid_pixels,
        status=status,
        valid_mask=valid_mask,
    )


def is_observation_stale(
    last_valid_at: datetime | None,
    reference_at: datetime,
    max_age_days: int = STALE_OBSERVATION_DAYS,
) -> bool:
    """Indica se o talhão ultrapassou o limite de dias sem leitura limpa válida."""
    if last_valid_at is None:
        return True
    return (reference_at - last_valid_at) > timedelta(days=max_age_days)
