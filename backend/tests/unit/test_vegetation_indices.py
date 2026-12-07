from datetime import UTC, datetime

import pytest

from app.application.ports.satellite_port import BandClip
from app.domain.satellite.indices import (
    compute_monthly_evolution,
    compute_vegetation_indices,
)


def test_compute_vegetation_indices_ignores_masked_cloudy_pixels() -> None:
    clip = BandClip(
        b04=[[0.1, 0.9], [0.2, 0.8]],
        b08=[[0.7, 0.1], [0.6, 0.1]],
        b11=[[0.2, 0.9], [0.2, 0.9]],
        scl=[[4, 8], [4, 9]],
    )
    valid_mask = [[True, False], [True, False]]

    result = compute_vegetation_indices(clip, valid_mask)
    # Pixel (0,0): NDVI=(0.7-0.1)/0.8=0.75, NDMI=(0.7-0.2)/0.9=0.555555...
    # Pixel (1,0): NDVI=(0.6-0.2)/0.8=0.50, NDMI=(0.6-0.2)/0.8=0.50
    assert result.valid_pixel_count == 2
    assert result.ndvi_mean == pytest.approx((0.75 + 0.50) / 2, abs=1e-5)
    assert result.ndmi_mean == pytest.approx(((0.5 / 0.9) + 0.50) / 2, abs=1e-5)


def test_compute_vegetation_indices_raises_when_no_valid_pixels() -> None:
    clip = BandClip(b04=[[0.1]], b08=[[0.5]], b11=[[0.2]], scl=[[8]])
    with pytest.raises(ValueError, match="Nenhum pixel válido"):
        compute_vegetation_indices(clip, [[False]])


def test_compute_monthly_evolution_groups_and_calculates_delta_pct() -> None:
    observations = [
        (datetime(2026, 10, 5, tzinfo=UTC), 0.60),
        (datetime(2026, 10, 20, tzinfo=UTC), 0.80),
        (datetime(2026, 11, 10, tzinfo=UTC), 0.56),
    ]
    series = compute_monthly_evolution(observations)
    assert len(series) == 2
    assert series[0].month == "2026-10"
    assert series[0].ndvi_mean == pytest.approx(0.70)
    assert series[0].delta_pct is None

    assert series[1].month == "2026-11"
    assert series[1].ndvi_mean == pytest.approx(0.56)
    assert series[1].delta_pct == pytest.approx(-20.0)
