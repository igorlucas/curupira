import http.client
import json
from datetime import UTC, datetime
from unittest.mock import patch
from urllib.error import URLError

from app.application.ports.executive_text_port import (
    ExecutiveAlertSummary,
    ExecutiveMonthlyPoint,
    ExecutiveReportInput,
)
from app.infrastructure.ai.executive_text_adapter import (
    LLMExecutiveTextAdapter,
    build_grounded_payload,
)


def _sample_input() -> ExecutiveReportInput:
    return ExecutiveReportInput(
        property_name="Fazenda Cassol",
        monitored_area_ha=134223.84,
        fire_risk_level="Moderado",
        fire_risk_score=30.0,
        critical_plots_count=1,
        vigor_loss_area_ha=120.5,
        biomass_variation_pct=2.4,
        last_valid_observation_at=datetime(2026, 11, 12, tzinfo=UTC),
        is_stale=True,
        monthly_evolution=(
            ExecutiveMonthlyPoint(month="2026-09", ndvi_mean=0.67, delta_pct=None),
            ExecutiveMonthlyPoint(month="2026-11", ndvi_mean=0.69, delta_pct=3.3),
        ),
        alerts=(
            ExecutiveAlertSummary(
                severity="CRÍTICA",
                status="Novo",
                drop_pct=18.5,
                days_window=15,
                message="Queda acentuada de NDVI no Talhão A",
            ),
        ),
    )


def test_build_grounded_payload_has_zero_pii() -> None:
    payload = build_grounded_payload(_sample_input())
    serialized = json.dumps(payload, ensure_ascii=False).lower()

    for forbidden_key in (
        "email",
        "cpf",
        "telefone",
        "phone",
        "user_id",
        "password",
        "property_name",
        "message",
    ):
        assert forbidden_key not in payload
        assert forbidden_key not in serialized

    assert "fazenda cassol" not in serialized
    assert "talhão a" not in serialized
    assert payload["monitored_area_ha"] == 134223.84
    assert payload["fire_risk_level"] == "Moderado"


def test_llm_adapter_uses_deterministic_fallback_when_no_api_key() -> None:
    adapter = LLMExecutiveTextAdapter(api_key=None)
    result = adapter.generate(_sample_input())

    assert result.generated_by == "fallback"
    assert "A propriedade possui" in result.resumo_executivo
    assert "1 talhão(ões) crítico(s)" in result.areas_criticas
    assert result.recomendacoes


def test_llm_adapter_generates_deterministic_english_summary() -> None:
    adapter = LLMExecutiveTextAdapter(api_key=None)
    result = adapter.generate(_sample_input(), language="en")

    assert result.generated_by == "fallback"
    assert "The property has" in result.resumo_executivo
    assert "critical plot" in result.areas_criticas
    assert "field inspections" in result.recomendacoes
    assert "Moderate" in result.resumo_executivo
    assert "Moderado" not in result.resumo_executivo


def test_build_grounded_payload_uses_english_domain_values() -> None:
    payload = build_grounded_payload(_sample_input(), language="en")

    assert payload["fire_risk_level"] == "Moderate"
    assert payload["alerts"][0]["severity"] == "CRITICAL"
    assert payload["alerts"][0]["status"] == "New"


def test_scheduled_alert_status_is_translated_to_english() -> None:
    from app.infrastructure.ai.executive_text_adapter import translate_alert_status

    assert translate_alert_status("Inspeção Agendada", "en") == "Inspection Scheduled"


def test_accept_language_honors_quality_values() -> None:
    from app.presentation.api.v1.dashboard import resolve_executive_language

    assert resolve_executive_language(None, "pt;q=0.5, en;q=1.0") == "en"
    assert resolve_executive_language(None, "en;q=0.3, pt-BR;q=0.8") == "pt"


def test_llm_adapter_returns_llm_sections_on_success() -> None:
    adapter = LLMExecutiveTextAdapter(api_key="test-key")
    mock_response = {
        "resumo_executivo": "Área de 134.223,84 ha com risco de incêndio Moderado (score 30).",
        "areas_criticas": "1 talhão crítico em atenção.",
        "recomendacoes": "Inspecionar talhão crítico.",
    }

    with patch.object(adapter, "_call_llm", return_value=mock_response):
        result = adapter.generate(_sample_input())

    assert result.generated_by == "llm"
    assert "Moderado" in result.resumo_executivo


def test_llm_adapter_accepts_grounded_english_sections() -> None:
    adapter = LLMExecutiveTextAdapter(api_key="test-key")
    mock_response = {
        "resumo_executivo": "The 134223.84 ha property has Moderate fire risk (score 30).",
        "areas_criticas": "One 1 critical plot was identified.",
        "recomendacoes": "Perform a field inspection.",
    }

    with patch.object(adapter, "_call_llm", return_value=mock_response):
        result = adapter.generate(_sample_input(), language="en")

    assert result.generated_by == "llm"
    assert "Moderate" in result.resumo_executivo


def test_llm_adapter_rejects_contradictory_reversed_english_fire_risk() -> None:
    adapter = LLMExecutiveTextAdapter(api_key="test-key")
    mock_response = {
        "resumo_executivo": "The 134223.84 ha property has Moderate and High fire risk (score 30).",
        "areas_criticas": "One 1 critical plot was identified.",
        "recomendacoes": "Perform a field inspection.",
    }

    with patch.object(adapter, "_call_llm", return_value=mock_response):
        result = adapter.generate(_sample_input(), language="en")

    assert result.generated_by == "fallback"
    assert "Moderate" in result.resumo_executivo


def test_llm_adapter_falls_back_on_timeout_or_network_error() -> None:
    adapter = LLMExecutiveTextAdapter(api_key="test-key")

    with patch.object(adapter, "_call_llm", side_effect=TimeoutError("timeout")):
        result_timeout = adapter.generate(_sample_input())
    assert result_timeout.generated_by == "fallback"
    assert result_timeout.resumo_executivo

    with patch.object(adapter, "_call_llm", side_effect=URLError("offline")):
        result_error = adapter.generate(_sample_input())
    assert result_error.generated_by == "fallback"
    assert result_error.areas_criticas


def test_llm_adapter_falls_back_on_invalid_types_or_ungrounded_numbers() -> None:
    adapter = LLMExecutiveTextAdapter(api_key="test-key")

    invalid_types = {
        "resumo_executivo": None,
        "areas_criticas": ["lista"],
        "recomendacoes": "Texto",
    }
    with patch.object(adapter, "_call_llm", return_value=invalid_types):
        assert adapter.generate(_sample_input()).generated_by == "fallback"

    ungrounded = {
        "resumo_executivo": "A propriedade perdeu 9999 hectares hoje.",
        "areas_criticas": "Talhão A em atenção.",
        "recomendacoes": "Inspecionar Talhão A.",
    }
    with patch.object(adapter, "_call_llm", return_value=ungrounded):
        assert adapter.generate(_sample_input()).generated_by == "fallback"

    with patch.object(
        adapter, "_call_llm", side_effect=http.client.IncompleteRead(b"partial")
    ):
        assert adapter.generate(_sample_input()).generated_by == "fallback"

    legal_hallucination = {
        "resumo_executivo": "Área de 134.223,84 ha com risco Moderado.",
        "areas_criticas": "Desmatamento ilegal foi identificado.",
        "recomendacoes": "Contratar uma equipe jurídica.",
    }
    with patch.object(adapter, "_call_llm", return_value=legal_hallucination):
        assert adapter.generate(_sample_input()).generated_by == "fallback"

    with patch.object(adapter, "_call_llm", side_effect=IndexError("empty choices")):
        assert adapter.generate(_sample_input()).generated_by == "fallback"
