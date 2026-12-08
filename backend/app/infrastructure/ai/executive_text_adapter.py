import http.client
import json
import re
from typing import Any
from urllib import error, request

from app.application.ports.executive_text_port import (
    ExecutiveReportInput,
    ExecutiveReportSections,
    ExecutiveTextGeneratorPort,
)


def build_grounded_payload(data: ExecutiveReportInput) -> dict[str, Any]:
    """Constrói payload JSON estritamente ancorado nas métricas calculadas (zero PII)."""
    return {
        "monitored_area_ha": round(data.monitored_area_ha, 2),
        "fire_risk_level": data.fire_risk_level,
        "fire_risk_score": (
            round(data.fire_risk_score, 1) if data.fire_risk_score is not None else None
        ),
        "critical_plots_count": data.critical_plots_count,
        "vigor_loss_area_ha": round(data.vigor_loss_area_ha, 2),
        "biomass_variation_pct": (
            round(data.biomass_variation_pct, 1)
            if data.biomass_variation_pct is not None
            else None
        ),
        "last_valid_observation_at": (
            data.last_valid_observation_at.date().isoformat()
            if data.last_valid_observation_at
            else None
        ),
        "is_stale": data.is_stale,
        "monthly_evolution": [
            {
                "month": pt.month,
                "ndvi_mean": round(pt.ndvi_mean, 2),
                "delta_pct": round(pt.delta_pct, 1) if pt.delta_pct is not None else None,
            }
            for pt in data.monthly_evolution
        ],
        "alerts": [
            {
                "severity": a.severity,
                "status": a.status,
                "drop_pct": round(a.drop_pct, 1),
                "days_window": a.days_window,
            }
            for a in data.alerts
        ],
    }


class DeterministicExecutiveTextGenerator(ExecutiveTextGeneratorPort):
    """Gerador determinístico de fallback baseado exclusivamente nos números calculados."""

    def generate(self, data: ExecutiveReportInput) -> ExecutiveReportSections:
        obs_info = (
            f"última leitura limpa em {data.last_valid_observation_at.strftime('%d/%m/%Y')}"
            if data.last_valid_observation_at
            else "sem leitura Sentinel-2 limpa registrada até o momento"
        )
        stale_note = (
            " (defasagem superior a 20 dias por nuvens ou sem coleta)" if data.is_stale else ""
        )
        if not data.last_valid_observation_at:
            resumo = (
                f"A propriedade monitorada possui {data.monitored_area_ha:,.2f} ha "
                f"cadastrados, {obs_info}{stale_note}. Os indicadores de risco de incêndio, "
                "talhões críticos e biomassa aguardam a primeira coleta válida."
            )
        else:
            score_text = (
                f"{data.fire_risk_score:.1f}/100"
                if data.fire_risk_score is not None
                else "indisponível"
            )
            biomass_text = (
                f"{data.biomass_variation_pct:+.1f}%"
                if data.biomass_variation_pct is not None
                else "indisponível"
            )
            resumo = (
                f"A propriedade monitorada possui {data.monitored_area_ha:,.2f} ha "
                f"monitorados, com {obs_info}{stale_note}. "
                f"O risco de incêndio atual é {data.fire_risk_level} "
                f"(score {score_text}) e a variação mensal estimada de "
                f"biomassa é de {biomass_text}."
            )

        if data.critical_plots_count == 0 and not data.alerts:
            areas_criticas = (
                "Nenhum talhão crítico ou alerta de queda de vigor foi registrado "
                "no período avaliado."
            )
        else:
            alerts_text = "; ".join(
                f"[{a.severity} - {a.status}] queda de {a.drop_pct:.1f}% em {a.days_window}d"
                for a in data.alerts[:5]
            )
            areas_criticas = (
                f"Foram identificados {data.critical_plots_count} talhão(ões) crítico(s), "
                f"totalizando {data.vigor_loss_area_ha:,.2f} ha com perda de vigor."
                + (f" Alertas prioritários: {alerts_text}." if alerts_text else "")
            )

        recs: list[str] = []
        if not data.last_valid_observation_at or data.is_stale:
            recs.append(
                "Aguardar ou sincronizar nova passagem Sentinel-2 sem cobertura de nuvens "
                "para atualizar os índices espectrais."
            )
        if data.critical_plots_count > 0 or data.alerts:
            recs.append(
                "Priorizar inspeção de campo nos talhões com alerta ativo para verificar "
                "estresse hídrico, pragas ou supressão vegetal."
            )
        if data.fire_risk_level in ("Alto", "Crítico"):
            recs.append(
                "Reforçar aceiros, brigada e monitoramento preventivo devido ao risco de "
                f"incêndio {data.fire_risk_level.lower()}."
            )
        if not recs:
            recs.append(
                "Manter o monitoramento periódico de rotina via satélite e acompanhar "
                "a evolução mensal do NDVI."
            )

        return ExecutiveReportSections(
            resumo_executivo=resumo,
            areas_criticas=areas_criticas,
            recomendacoes=" ".join(recs),
            generated_by="fallback",
        )


class LLMExecutiveTextAdapter(ExecutiveTextGeneratorPort):
    """Adaptador LLM com grounding estrito em JSON e fallback determinístico automático."""

    def __init__(
        self,
        api_key: str | None = None,
        api_url: str = "https://api.openai.com/v1/chat/completions",
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 10.0,
        fallback: ExecutiveTextGeneratorPort | None = None,
    ) -> None:
        self._api_key = api_key
        self._api_url = api_url
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._fallback = fallback or DeterministicExecutiveTextGenerator()

    def _build_prompt(self, payload: dict[str, Any]) -> str:
        return (
            "Você é um analista florestal. Redija 3 blocos objetivos em português "
            "usando EXCLUSIVAMENTE os números do JSON abaixo, sem inventar dados:\n"
            "1. resumo_executivo\n"
            "2. areas_criticas\n"
            "3. recomendacoes\n\n"
            "Responda apenas com um JSON válido contendo essas 3 chaves de texto.\n"
            f"Dados: {json.dumps(payload, ensure_ascii=False)}"
        )

    def _call_llm(self, prompt: str) -> dict[str, Any]:
        body = json.dumps(
            {
                "model": self._model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
            }
        ).encode("utf-8")
        req = request.Request(
            self._api_url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self._api_key}",
            },
            method="POST",
        )
        with request.urlopen(req, timeout=self._timeout_seconds) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Resposta LLM não é um objeto JSON.")
        choices = raw.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ValueError("Resposta LLM sem choices.")
        content = choices[0]["message"]["content"]
        return json.loads(content)

    def _parse_ptbr_or_iso_number(self, token: str) -> float | None:
        if "," in token and "." in token:
            normalized = token.replace(".", "").replace(",", ".")
        elif "," in token:
            normalized = token.replace(",", ".")
        elif re.fullmatch(r"[+-]?\d{1,3}(?:\.\d{3})+", token):
            normalized = token.replace(".", "")
        else:
            normalized = token
        try:
            return float(normalized)
        except ValueError:
            return None

    def _is_grounded(
        self,
        resumo: str,
        areas: str,
        recs: str,
        payload: dict[str, Any],
    ) -> bool:
        """Verifica grounding numérico (por valor) e consistência qualitativa básica."""
        combined = f"{resumo} {areas} {recs}"
        allowed_values: set[float] = set()
        for raw in re.findall(r"[+-]?\d+(?:\.\d+)?", json.dumps(payload, ensure_ascii=False)):
            try:
                p_val = float(raw)
                allowed_values.update(
                    {
                        p_val,
                        round(p_val, 2),
                        round(p_val, 1),
                        float(round(p_val)),
                    }
                )
            except ValueError:
                continue

        for token in re.findall(r"[+-]?\d+(?:[.,]\d+)*", combined):
            val = self._parse_ptbr_or_iso_number(token)
            if val is None:
                return False
            if not any(abs(val - allowed) < 1e-6 for allowed in allowed_values):
                return False

        fire_level = str(payload.get("fire_risk_level", "")).lower()
        lowered = combined.lower()
        if fire_level and fire_level not in resumo.lower():
            return False
        for other_level in ("baixo", "moderado", "alto", "crítico"):
            if other_level != fire_level and re.search(
                rf"\brisco(?:\s+de\s+incêndio)?\s+{other_level}\b", lowered
            ):
                return False

        forbidden_claims = (
            "ilegal",
            "crime",
            "multa",
            "embargo",
            "jurídic",
            "judicial",
            "autuação",
        )
        if any(term in lowered for term in forbidden_claims):
            return False

        if payload.get("is_stale") and any(
            term in lowered for term in ("dados atuais", "leitura recente", "atualizado hoje")
        ):
            return False

        biomass_var = float(payload.get("biomass_variation_pct", 0) or 0)
        if biomass_var < 0 and any(
            term in lowered
            for term in ("em aumento", "crescimento de biomassa", "alta de biomassa")
        ):
            return False
        if biomass_var > 0 and any(
            term in lowered
            for term in ("queda de biomassa", "redução de biomassa", "perda de biomassa")
        ):
            return False

        monthly = payload.get("monthly_evolution") or []
        if isinstance(monthly, list) and monthly:
            last_delta = monthly[-1].get("delta_pct")
            if isinstance(last_delta, (int, float)):
                if last_delta < 0 and any(
                    term in lowered
                    for term in (
                        "crescimento mensal",
                        "alta mensal",
                        "alta no ndvi",
                        "aumento mensal",
                    )
                ):
                    return False
                if last_delta > 0 and any(
                    term in lowered
                    for term in ("queda mensal", "redução mensal", "queda no ndvi")
                ):
                    return False

        critical_count = int(payload.get("critical_plots_count", 0) or 0)
        has_alerts = bool(payload.get("alerts"))
        areas_lower = areas.lower()
        if critical_count == 0 and not has_alerts:
            if not any(neg in areas_lower for neg in ("nenhum", "sem ", "0 ")):
                return False
        else:
            contradictions = (
                "nenhum talhão",
                "nenhum alerta",
                "sem talhões",
                "sem alertas",
                "não há talhão",
                "não há talhões",
                "não existem talhões",
                "0 talhão",
                "0 talhões",
                "0 alerta",
                "0 alertas",
            )
            if any(contra in lowered for contra in contradictions):
                return False
            if not any(kw in areas_lower for kw in ("talhão", "talhões", "alerta")):
                return False

        return True

    def generate(self, data: ExecutiveReportInput) -> ExecutiveReportSections:
        if not self._api_key or not data.last_valid_observation_at:
            return self._fallback.generate(data)

        payload = build_grounded_payload(data)
        prompt = self._build_prompt(payload)
        try:
            parsed = self._call_llm(prompt)
            if not isinstance(parsed, dict):
                return self._fallback.generate(data)
            raw_resumo = parsed.get("resumo_executivo")
            raw_areas = parsed.get("areas_criticas")
            raw_recs = parsed.get("recomendacoes")
            if not (
                isinstance(raw_resumo, str)
                and isinstance(raw_areas, str)
                and isinstance(raw_recs, str)
            ):
                return self._fallback.generate(data)
            resumo = raw_resumo.strip()
            areas = raw_areas.strip()
            recs = raw_recs.strip()
            if not (resumo and areas and recs):
                return self._fallback.generate(data)
            if not self._is_grounded(resumo, areas, recs, payload):
                return self._fallback.generate(data)
            return ExecutiveReportSections(
                resumo_executivo=resumo,
                areas_criticas=areas,
                recomendacoes=recs,
                generated_by="llm",
            )
        except (
            error.URLError,
            http.client.HTTPException,
            OSError,
            TimeoutError,
            RecursionError,
            IndexError,
            KeyError,
            ValueError,
            TypeError,
        ):
            return self._fallback.generate(data)
