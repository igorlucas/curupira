# 05. Análise de Viabilidade — TDD, BDD e DevOps no MVP Curupira

> **Projeto:** Curupira  
> **Fase:** Etapa 4 — Construção (Decisão de Engenharia)  
> **Premissas consideradas:** MVP focado, baixo custo inicial, priorização de ferramentas open source, dados Sentinel-2/Copernicus, integração com IA e conformidade LGPD.

---

## 1. Resumo Executivo da Análise

| Prática | Viabilidade | Veredito para o MVP | Ferramentas Open Source |
| :--- | :--- | :--- | :--- |
| **TDD** | **Alta** | Adotar de forma rigorosa no núcleo (`domain` e `application`) e flexível na UI | `pytest`, `pytest-cov`, `httpx`, `Vitest` |
| **BDD** | **Média-Alta (Seletiva)** | Adotar apenas nos fluxos críticos ligados às Histórias de Usuário (`US01`–`US09`) | `pytest-bdd` (Gherkin em PT-BR) |
| **DevOps** | **Alta (Enxuto)** | Adotar *Lean DevOps* (Docker Compose + Alembic + GitHub Actions CI + deploy econômico com TLS); evitar Kubernetes no MVP | `Docker`, `GitHub Actions`, `Ruff`, `Alembic`, `Caddy/Nginx` |

---

## 2. Análise Detalhada

### 2.1. TDD (Test-Driven Development)
**Por que é altamente viável:**  
O coração do Curupira envolve cálculos geoespaciais e regras críticas que **não podem falhar silenciosamente**:
- Máscara de nuvens `SCL` e corte de qualidade (`valid_pixel_ratio >= 0.70`).
- Fórmulas de `NDVI` e `NDMI` (tratando divisão por zero e pixels mascarados).
- Regras de disparo de alerta (ex.: queda $\ge 15\%$ sem falso positivo em cenas nubladas).
- Parsers de polígonos (`GeoJSON`, `KML`, `Shapefile`), reprojeção `EPSG:4326` e isolamento de dados por usuário (LGPD).
- Garantia de que o prompt enviado à IA não contém dados pessoais (PII) e que o fallback determinístico funciona.

**Onde aplicar com pragmatismo (evitar desperdício):**
- **Usar TDD estrito (Red → Green → Refactor):** camadas `domain/` e `application/` no backend e utilitários puros no frontend.
- **Não forçar TDD estrito:** ajustes visuais de CSS/Tailwind, estilização de mapa (`MapLibre`/`Leaflet`) e layout visual de PDF (`WeasyPrint`), validando esses pontos com testes de fumaça/integração e revisão visual.

**Impacto de custo e prazo:** Custo financeiro zero; pequeno investimento inicial que reduz drasticamente retrabalho em bugs de satélite e regressões.

---

### 2.2. BDD (Behavior-Driven Development)
**Por que faz sentido (com moderação):**  
O projeto possui stakeholders de negócio e regulatórios (empresários do campo, gestores agropecuários e órgãos do governo) e já conta com critérios *Dado / Quando / Então* na [03-modelagem.md](../negocios/03-modelagem.md).

**Risco de excesso de cerimônia:**  
Escrever arquivos `.feature` e *step definitions* para cada endpoint técnico ou CRUD simples gera duplicação e lentidão em um MVP enxuto.

**Estratégia recomendada (BDD Seletivo):**
- Manter especificações executáveis em Gherkin (`*.feature`) **apenas para os comportamentos centrais de negócio**, usando `pytest-bdd`:
  1. Importação/validação de talhões (`US01`)
  2. Proteção contra cenas nubladas (`US06`)
  3. Disparo de alerta de queda de vigor (`US05`)
  4. Consolidação do Dashboard Executivo (`US03`)
  5. Geração do relatório PDF com grounding e sem PII (`US07`)
  6. Exportação e exclusão de dados LGPD (`US09`)
- Assim, o BDD funciona como **contrato vivo** entre negócio e código sem engessar o desenvolvimento.

---

### 2.3. DevOps (CI/CD, Containers e Infraestrutura)
**Por que *Lean DevOps* é o caminho ideal:**  
Bibliotecas geoespaciais em Python (`rasterio`, GDAL, `geopandas`, `WeasyPrint`) costumam sofrer com diferenças de sistema operacional entre Windows local e servidores Linux. Containerizar desde a **Issue #1** elimina esse risco.

**O que é viável e recomendado no MVP:**
1. **Ambiente padronizado com Docker Compose:** `postgres` (PostGIS), `backend` (FastAPI), `worker` (processamento Sentinel-2/PDF) e `frontend` (React/Vite).
2. **CI automatizado no GitHub Actions:** disparado em todo Pull Request para `main`, executando lint (`ruff`, `eslint`), testes TDD/BDD (`pytest`) e build (`npm run build`).
3. **Banco versionado com Alembic:** toda evolução de esquema PostGIS versionada e reversível.
4. **CD e operação econômica (Marco 5):** deploy simples via Docker Compose em VPS única de baixo custo com proxy reverso **Caddy** ou **Nginx + Let's Encrypt** (HTTPS obrigatório pela LGPD) e backup agendado (`pg_dump`).
5. **Logs estruturados e seguros:** logs em JSON sem registrar e-mails, senhas, tokens ou coordenadas sensíveis indevidamente.

**O que fica explicitamente fora do MVP (evita custo e complexidade):**
- Kubernetes (EKS/GKE), service mesh, múltiplos clusters/ambientes complexos, pipelines pagos ou stacks pesados de observabilidade distribuída.

---

## 3. Como Isso Entra Já na Issue #1

Ao iniciar a **Issue #1**, o scaffold já nascerá preparado para esse modelo híbrido:
- **Backend:** `pytest`, `pytest-cov`, `pytest-bdd`, `ruff`, `alembic` + estrutura `domain / application / infrastructure / presentation`.
- **Frontend:** `Vitest` + `@testing-library/react` + TypeScript strict + ESLint.
- **DevOps local & CI:** `Dockerfile` (backend/frontend), `docker-compose.yml` com PostGIS e `.github/workflows/ci.yml` validando lint, testes unitários/BDD e build a cada PR no GitHub Flow.

---

## 4. Estado Atual de Validação (Marco 1)

- **Backend:** `ruff check .` sem erros e **37 testes automatizados** (`pytest -v`) cobrindo unidade, integração e cenários BDD (`auth`, `privacy`, `health`, `properties`, `plots` e parsers geoespaciais).
- **Frontend:** Build de produção (`tsc -b && vite build`) validado via container Docker (`curupira-frontend`).
