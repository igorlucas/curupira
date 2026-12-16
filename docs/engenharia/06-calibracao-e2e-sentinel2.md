# Calibração de Limiares e Validação E2E — Sentinel-2 (Issue #15)

## 1. Limiares Calibrados no Piloto

| Parâmetro | Valor Calibrado | Justificativa |
| :--- | :--- | :--- |
| Pré-filtro STAC (`eo:cloud_cover`) | `<= 60%` | Evita download de bandas em cenas totalmente nubladas sem descartar cenas parcialmente limpas sobre o talhão. |
| Máscara SCL (`valid_pixel_ratio`) | `>= 0.70` (`70%`) | Garante estabilidade estatística de NDVI/NDMI e evita falsos alertas por sombra/nuvem. |
| Janela progressiva de busca | `30d` → `90d` | Busca rápida nos últimos 30 dias; expande para 31–90 dias apenas se o talhão ainda não possuir leitura `VALID`. |
| Cap por sincronização | `5` cenas verificadas / `2` válidas | Evita timeouts HTTP em propriedades com muitos talhões (processamento paralelo em até 4 workers). |
| Alerta de queda de vigor | `-10%` (Moderada) / `-20%` (Crítica) | Sensível a estresse hídrico/supressão sem gerar ruído sazonal excessivo. |

## 2. Resultados Observados em Áreas Reais

- **Fazenda Cassol** (7 talhões, `134.223,84 ha`):
  - Evolução mensal: `2026-09` (NDVI `0.67`) → `2026-11` (NDVI `0.69`, `+3.3%`).
  - Risco de incêndio: `Moderado` (baseado em NDMI médio).
  - Sem alertas de queda de vigor; síntese executiva e exportação PDF validadas.
- **Sítio do Bosco** (1 talhão, `1.638,14 ha`):
  - 10 cenas recentes encontradas no catálogo Sentinel-2, todas classificadas como `CLOUDY_SKIPPED` (`0%` a `30,1%` de pixels válidos).
  - Dashboard exibiu corretamente a última passagem do satélite (`04/12/2026`), aviso de cenas nubladas e omitiu métricas sintéticas.

## 3. Cobertura Automatizada

- Teste E2E em [`backend/tests/integration/test_e2e_silviculture_pipeline.py`](../../backend/tests/integration/test_e2e_silviculture_pipeline.py) validando o fluxo completo: polígono brasileiro → máscara SCL → NDVI/NDMI → alerta → risco/biomassa → síntese executiva → HTML/PDF.

## 4. Estado da Issue #15

- **Issue #15:** fechada em 08/12/2026 após a calibração dos limiares documentada neste relatório e a cobertura E2E automatizada.
- Este documento registra um piloto técnico inicial. Ele não prova validação estatística em múltiplas propriedades ou operação contínua em ambiente de produção.
- Critérios operacionais adicionais permanecem no backlog da Issue #16 (hardening, segurança, LGPD e deploy).
