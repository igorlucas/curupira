from dataclasses import dataclass
from typing import Literal

AlertSeverity = Literal["MODERADA", "CRÍTICA"]
AlertStatus = Literal["Novo", "Inspeção Agendada", "Resolvido"]


@dataclass(frozen=True)
class VigorAlertCandidate:
    """Alerta de queda de vigor vegetativo detectado para um talhão."""

    plot_name: str
    severity: AlertSeverity
    drop_pct: float
    days_window: int
    message: str


def evaluate_vigor_drop_alert(
    plot_name: str,
    reference_ndvi: float,
    current_ndvi: float,
    days_window: int,
    observation_status: str = "VALID",
) -> VigorAlertCandidate | None:
    """Detecta quedas moderadas (>=10%) e críticas (>=15%) apenas em leituras válidas."""
    if observation_status != "VALID":
        return None
    if reference_ndvi <= 0 or days_window > 30:
        return None

    drop_pct = ((reference_ndvi - current_ndvi) / reference_ndvi) * 100.0
    if drop_pct >= 15.0:
        severity: AlertSeverity = "CRÍTICA"
    elif drop_pct >= 10.0:
        severity = "MODERADA"
    else:
        return None

    rounded_drop = int(drop_pct)
    message = (
        f"{plot_name} apresentou queda de {rounded_drop}% no vigor vegetativo "
        f"nos últimos {days_window} dias"
    )
    return VigorAlertCandidate(
        plot_name=plot_name,
        severity=severity,
        drop_pct=drop_pct,
        days_window=days_window,
        message=message,
    )
