import re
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


def format_vigor_alert_message(
    plot_name: str,
    drop_pct: float,
    days_window: int,
    language: Literal["pt", "en"],
) -> str:
    drop = str(int(drop_pct)) if float(drop_pct).is_integer() else f"{drop_pct:.1f}"
    if language == "en":
        return (
            f"{plot_name} showed a {drop}% drop in vegetative vigor "
            f"over the last {days_window} days"
        )
    return (
        f"{plot_name} apresentou queda de {drop}% no vigor vegetativo "
        f"nos últimos {days_window} dias"
    )


def translate_vigor_alert_message(
    message: str,
    drop_pct: float,
    days_window: int,
    language: Literal["pt", "en"],
) -> str:
    if language == "pt" or " showed " in message or " drop " in message:
        return message

    match = re.match(r"^(.+?) apresentou queda de ", message)
    plot_name = match.group(1).strip() if match else "The plot"
    return format_vigor_alert_message(plot_name, drop_pct, days_window, language)
