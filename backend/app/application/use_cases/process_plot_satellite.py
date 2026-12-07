from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.ports.satellite_port import SatelliteCatalogPort
from app.domain.satellite.cloud_mask import evaluate_scl_mask
from app.domain.satellite.indices import compute_vegetation_indices
from app.infrastructure.database.models import PlotMetricModel, SatelliteObservationModel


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
    effective_start = start_date or (effective_end - timedelta(days=30))

    scenes = catalog.search_scenes(
        geometry_geojson=geometry_geojson,
        start_date=effective_start,
        end_date=effective_end,
    )
    processed = 0
    now = datetime.now(UTC)

    for scene in scenes:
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
        mask_result = evaluate_scl_mask(clip.scl)

        obs_id = uuid4()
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

        if mask_result.status == "VALID":
            indices = compute_vegetation_indices(clip, mask_result.valid_mask)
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
        processed += 1

    db.commit()
    return processed
