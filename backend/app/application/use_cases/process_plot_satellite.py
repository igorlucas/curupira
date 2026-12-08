from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.ports.satellite_port import SatelliteCatalogPort
from app.domain.satellite.alerts import evaluate_vigor_drop_alert
from app.domain.satellite.cloud_mask import evaluate_scl_mask
from app.domain.satellite.indices import compute_vegetation_indices
from app.infrastructure.database.models import (
    AlertModel,
    PlotMetricModel,
    PlotModel,
    SatelliteObservationModel,
)


def process_plot_observation(
    db: Session,
    catalog: SatelliteCatalogPort,
    plot_id: UUID,
    geometry_geojson: dict[str, Any],
    start_date: date | None = None,
    end_date: date | None = None,
) -> int:
    """Processa cenas Sentinel-2 de um talhão e persiste observações e métricas válidas."""
    today = datetime.now(UTC).date()
    effective_end = end_date or today

    # Serializa processamento concorrente do mesmo talhão na transação
    db.execute(select(PlotModel.id).where(PlotModel.id == plot_id).with_for_update()).first()

    if start_date is not None:
        windows = [(start_date, effective_end)]
    else:
        has_valid_obs = (
            db.execute(
                select(SatelliteObservationModel.id).where(
                    SatelliteObservationModel.plot_id == plot_id,
                    SatelliteObservationModel.status == "VALID",
                )
            ).first()
            is not None
        )
        windows = [(effective_end - timedelta(days=30), effective_end)]
        if not has_valid_obs:
            windows.append((effective_end - timedelta(days=90), effective_end - timedelta(days=31)))

    processed = 0
    valid_found = 0
    checked = 0
    now = datetime.now(UTC)

    for win_start, win_end in windows:
        if valid_found > 0 or checked >= 5:
            break
        scenes = catalog.search_scenes(
            geometry_geojson=geometry_geojson,
            start_date=win_start,
            end_date=win_end,
            max_cloud_cover=60.0,
        )
        for scene in sorted(scenes, key=lambda item: item.captured_at, reverse=True):
            if checked >= 5 or valid_found >= 2:
                break
            already_exists = (
                db.execute(
                    select(SatelliteObservationModel.id).where(
                        SatelliteObservationModel.plot_id == plot_id,
                        SatelliteObservationModel.scene_id == scene.scene_id,
                    )
                ).first()
                is not None
            )
            if already_exists:
                continue

            clip = catalog.read_band_clip(scene, geometry_geojson)
            checked += 1
            mask_result = evaluate_scl_mask(clip.scl)

            obs_id = uuid4()
            try:
                with db.begin_nested():
                    db.add(
                        SatelliteObservationModel(
                            id=obs_id,
                            plot_id=plot_id,
                            scene_id=scene.scene_id,
                            captured_at=scene.captured_at,
                            valid_pixel_ratio=mask_result.valid_pixel_ratio,
                            status=mask_result.status,
                            created_at=now,
                        )
                    )
                    db.flush()
            except IntegrityError:
                continue

            if mask_result.status == "VALID":
                valid_found += 1
                indices = compute_vegetation_indices(clip, mask_result.valid_mask)
                prev_metric = (
                    db.execute(
                        select(PlotMetricModel)
                        .where(
                            PlotMetricModel.plot_id == plot_id,
                            PlotMetricModel.captured_at < scene.captured_at,
                        )
                        .order_by(PlotMetricModel.captured_at.desc())
                    )
                    .scalars()
                    .first()
                )
                db.add(
                    PlotMetricModel(
                        id=uuid4(),
                        plot_id=plot_id,
                        observation_id=obs_id,
                        captured_at=scene.captured_at,
                        ndvi_mean=indices.ndvi_mean,
                        ndmi_mean=indices.ndmi_mean,
                        valid_pixel_count=indices.valid_pixel_count,
                        created_at=now,
                    )
                )
                db.flush()
                if prev_metric is not None:
                    delta = scene.captured_at - prev_metric.captured_at
                    if delta <= timedelta(days=30):
                        plot = db.get(PlotModel, plot_id)
                        if plot is not None:
                            days_window = max(1, delta.days)
                            candidate = evaluate_vigor_drop_alert(
                                plot_name=plot.name,
                                reference_ndvi=prev_metric.ndvi_mean,
                                current_ndvi=indices.ndvi_mean,
                                days_window=days_window,
                                observation_status=mask_result.status,
                            )
                            if candidate is not None:
                                db.add(
                                    AlertModel(
                                        id=uuid4(),
                                        property_id=plot.property_id,
                                        plot_id=plot_id,
                                        severity=candidate.severity,
                                        status="Novo",
                                        drop_pct=candidate.drop_pct,
                                        days_window=candidate.days_window,
                                        message=candidate.message,
                                        created_at=now,
                                        updated_at=now,
                                    )
                                )
            processed += 1

    db.commit()
    return processed
