import pytest

from app.domain.satellite.strategies import (
    FireRiskInput,
    MvpBiomassEstimationStrategy,
    MvpFireRiskStrategy,
    PlotBiomassSample,
)


def test_fire_risk_extreme_drought_returns_critico() -> None:
    strategy = MvpFireRiskStrategy()
    result = strategy.evaluate(
        FireRiskInput(
            ndmi_mean=-0.05,
            ndmi_delta_pct=-20.0,
            ndvi_delta_pct=-18.0,
            dry_days=20,
            relative_humidity_pct=22.0,
        )
    )
    assert result.level == "Crítico"
    assert result.score == 100.0


def test_fire_risk_healthy_and_humid_returns_baixo() -> None:
    strategy = MvpFireRiskStrategy()
    result = strategy.evaluate(
        FireRiskInput(
            ndmi_mean=0.45,
            ndmi_delta_pct=2.0,
            ndvi_delta_pct=3.0,
            dry_days=1,
            relative_humidity_pct=70.0,
        )
    )
    assert result.level == "Baixo"
    assert result.score == 0.0


def test_fire_risk_moderate_and_high_classifications() -> None:
    strategy = MvpFireRiskStrategy()
    mod = strategy.evaluate(FireRiskInput(ndmi_mean=0.10))
    high = strategy.evaluate(FireRiskInput(ndmi_mean=0.10, ndmi_delta_pct=-10.0))
    assert mod.level == "Moderado"
    assert high.level == "Alto"


def test_biomass_estimation_weighted_by_area_for_gain_and_stability() -> None:
    strategy = MvpBiomassEstimationStrategy()
    # Talhão 1: 100 ha, +10% ; Talhão 2: 300 ha, +2% -> (100*10 + 300*2)/400 = 4.0%
    result = strategy.estimate(
        [
            PlotBiomassSample(area_ha=100.0, previous_ndvi=0.50, current_ndvi=0.55),
            PlotBiomassSample(area_ha=300.0, previous_ndvi=0.50, current_ndvi=0.51),
        ]
    )
    assert result.monthly_variation_pct == pytest.approx(4.0)
    assert "Sentinel-2" in result.note


def test_biomass_estimation_empty_or_zero_area_returns_zero() -> None:
    strategy = MvpBiomassEstimationStrategy()
    assert strategy.estimate([]).monthly_variation_pct == 0.0
    assert (
        strategy.estimate(
            [PlotBiomassSample(area_ha=0.0, previous_ndvi=0.5, current_ndvi=0.6)]
        ).monthly_variation_pct
        == 0.0
    )
