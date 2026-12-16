import pytest

from app.domain.satellite.alerts import (
    evaluate_vigor_drop_alert,
    translate_vigor_alert_message,
)


def test_cloudy_skipped_reading_never_triggers_alert() -> None:
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão 7",
        reference_ndvi=0.80,
        current_ndvi=0.20,
        days_window=20,
        observation_status="CLOUDY_SKIPPED",
    )
    assert alert is None


def test_small_drop_below_10_percent_returns_none() -> None:
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão 3",
        reference_ndvi=0.80,
        current_ndvi=0.74,  # 7.5% drop
        days_window=15,
    )
    assert alert is None


def test_moderate_drop_between_10_and_15_percent_returns_moderada() -> None:
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão 5",
        reference_ndvi=0.80,
        current_ndvi=0.70,  # 12.5% drop
        days_window=25,
    )
    assert alert is not None
    assert alert.severity == "MODERADA"
    assert alert.drop_pct == pytest.approx(12.5)
    assert "Talhão 5" in alert.message
    assert "25 dias" in alert.message


def test_critical_drop_15_percent_or_more_returns_critica_with_expected_message() -> None:
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão 7",
        reference_ndvi=0.80,
        current_ndvi=0.656,  # 18% drop
        days_window=20,
    )
    assert alert is not None
    assert alert.severity == "CRÍTICA"
    assert alert.message == (
        "Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias"
    )


def test_alert_message_is_translated_to_english() -> None:
    message = translate_vigor_alert_message(
        "Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias",
        drop_pct=18.0,
        days_window=20,
        language="en",
    )
    assert message == (
        "Talhão 7 showed a 18% drop in vegetative vigor over the last 20 days"
    )


def test_drop_outside_30_day_window_returns_none() -> None:
    alert = evaluate_vigor_drop_alert(
        plot_name="Talhão 7",
        reference_ndvi=0.80,
        current_ndvi=0.50,
        days_window=31,
    )
    assert alert is None
