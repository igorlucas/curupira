from datetime import UTC, datetime, timedelta

from app.domain.satellite.cloud_mask import evaluate_scl_mask, is_observation_stale


def test_evaluate_scl_mask_clean_matrix_returns_valid() -> None:
    scl = [
        [4, 4, 5],
        [4, 6, 4],
    ]
    result = evaluate_scl_mask(scl)
    assert result.total_pixels == 6
    assert result.valid_pixels == 6
    assert result.valid_pixel_ratio == 1.0
    assert result.status == "VALID"
    assert result.valid_mask == [[True, True, True], [True, True, True]]


def test_evaluate_scl_mask_exact_70_percent_threshold_is_valid() -> None:
    # 7 valid (4, 5, 6) + 3 invalid (3=cloud shadow, 8=medium cloud, 10=cirrus)
    scl = [[4, 4, 4, 5, 5, 6, 4, 3, 8, 10]]
    result = evaluate_scl_mask(scl)
    assert result.total_pixels == 10
    assert result.valid_pixels == 7
    assert result.valid_pixel_ratio == 0.7
    assert result.status == "VALID"


def test_evaluate_scl_mask_partially_cloudy_below_70_percent_is_skipped() -> None:
    # 6 valid + 4 invalid = 0.60 (< 0.70)
    scl = [[4, 4, 5, 6, 4, 4, 2, 3, 9, 10]]
    result = evaluate_scl_mask(scl)
    assert result.valid_pixel_ratio == 0.6
    assert result.status == "CLOUDY_SKIPPED"
    assert result.valid_mask == [[True, True, True, True, True, True, False, False, False, False]]


def test_evaluate_scl_mask_totally_cloudy_returns_zero_ratio() -> None:
    scl = [
        [8, 9, 10],
        [0, 1, 3],
    ]
    result = evaluate_scl_mask(scl)
    assert result.valid_pixels == 0
    assert result.valid_pixel_ratio == 0.0
    assert result.status == "CLOUDY_SKIPPED"
    assert result.valid_mask == [[False, False, False], [False, False, False]]


def test_evaluate_scl_mask_empty_matrix_returns_cloudy_skipped() -> None:
    assert evaluate_scl_mask([]).status == "CLOUDY_SKIPPED"
    assert evaluate_scl_mask([[]]).valid_pixel_ratio == 0.0


def test_is_observation_stale_after_20_days() -> None:
    now = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
    assert is_observation_stale(None, now) is True
    assert is_observation_stale(now - timedelta(days=20), now) is False
    assert is_observation_stale(now - timedelta(days=21), now) is True
