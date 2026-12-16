# 04. Construção (Desenvolvimento) — Metodologia Ágil, GitHub Flow, Padrões de Projeto e Backlog

> **Projeto:** Curupira  
> **Fase:** Etapa 4 — Construção (Desenvolvimento)  
> **Base:** [01 - Comunicação](../negocios/01-comunicacao-alinhamento.md) | [02 - Planejamento](../negocios/02-planejamento.md) | [03 - Modelagem](../negocios/03-modelagem.md)  
> **Status:** Plano de engenharia e backlog prontos para execução

---

## 1. Metodologia Ágil Adotada (Scrum + Kanban + XP)

O desenvolvimento do Curupira combina práticas enxutas de **Scrum**, **Kanban** e **XP (Extreme Programming)** adequadas a um MVP de baixo custo:

### 1.1. Scrum + Kanban (Fluxo de Entrega)
- **Ciclos Curtos (Sprints) por Marco:** Cada marco do roadmap (Marcos 1 a 5) é quebrado em entregas incrementais executáveis e testáveis ao fim de cada ciclo.
- **Gestão Visual no GitHub Projects (Kanban):**
  - Colunas: `Backlog` → `Ready` → `In Progress` → `In Review` → `Done`.
  - **Limite de WIP (Work In Progress):** Máximo de 2 issues em `In Progress` simultaneamente por pessoa/frente para evitar trabalho inacabado.
  - **Campos customizados no GitHub Projects:**
    - `Marco` (`Marco 1` .. `Marco 5`)
    - `Área` (`Backend/API`, `Geo/Satélite`, `Frontend/Mapa`, `IA/PDF`, `Infra/LGPD`)
    - `Prioridade` (`P0 - Crítica`, `P1 - Alta`, `P2 - Média`)
    - `Tamanho` (`XS`, `S`, `M`, `L`)

### 1.2. Práticas de XP (Qualidade Técnica Contínua)
- **Testes Automatizados (TDD/Test-First nos núcleos críticos):** Regras de máscara de nuvens (`SCL`), cálculo `NDVI`/`NDMI`, variação de vigor, cálculo de área e parsers de polígonos devem nascer acompanhados de testes unitários (`pytest`).
- **Integração Contínua (CI):** Todo Pull Request dispara validações automáticas de lint, tipagem e testes antes do merge.
- **Refatoração Contínua e Código Simples (YAGNI + KISS):** Construir exatamente o necessário para o MVP sem abstrações especulativas, mantendo acoplamento baixo para evoluções futuras.
- **Revisão de Código por Pull Request:** Nenhuma alteração entra na branch `main` sem revisão e checklist verificado.

---

## 2. GitHub Flow (Fluxo de Branches e Pull Requests)

Adotaremos estritamente o **GitHub Flow**:

1. **Branch `main` sempre estável e deployável.**
2. **Uma branch por Issue**, criada sempre a partir de `main`:
   - `feat/issue-<num>-<slug>` (nova funcionalidade)
   - `fix/issue-<num>-<slug>` (correção de bug)
   - `docs/issue-<num>-<slug>` (documentação)
   - `chore/issue-<num>-<slug>` (infraestrutura, CI, dependências)
3. **Commits claros e rastreáveis** (padrão *Conventional Commits*):
   - Ex.: `feat(geo): implementa mascara de nuvens SCL para Sentinel-2 (#8)`
4. **Pull Request (PR) pequeno e focado:**
   - Vinculado à Issue com `Closes #<num>` para movimentação automática no GitHub Projects.
   - Passa pelo checklist do PR (testes, SOLID, aderência à LGPD e ausência de segredos expostos).
5. **Merge após aprovação + CI verde**, seguido da remoção da branch temporária.

---

## 3. Arquitetura de Código, SOLID e Padrões de Projeto

Para manter baixo custo de manutenção e permitir evolução segura (ex.: trocar provedor de LLM, evoluir fórmula de risco de incêndio ou adicionar novos formatos de arquivo), o software seguirá **Clean Architecture / Ports & Adapters enxuta** com aplicação prática dos princípios **SOLID**:

### 3.1. Estrutura Alvo do Repositório

```text
curupira/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   ├── workflows/ci.yml
│   └── PULL_REQUEST_TEMPLATE.md
├── docs/
│   ├── negocios/          # Etapas 1, 2 e 3
│   └── engenharia/        # Etapa 4 (construção, ADRs, guias)
├── backend/
│   ├── app/
│   │   ├── domain/        # Entidades, Value Objects e Regras puras (sem framework)
│   │   ├── application/   # Casos de Uso e Portas (Interfaces/Protocols)
│   │   ├── infrastructure/# PostGIS, STAC Copernicus, LLM, WeasyPrint, Auth/LGPD
│   │   └── presentation/  # Rotas FastAPI e Schemas Pydantic
│   └── tests/             # Testes unitários e de integração
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── features/      # properties, map, dashboard, alerts, reports, privacy
│   │   ├── services/      # Cliente HTTP tipado
│   │   └── types/
│   └── tests/
└── docker-compose.yml     # Ambiente local open source (API + Worker + PostGIS + Frontend)
```

### 3.2. Aplicação dos Princípios SOLID

| Princípio | Aplicação Concreta no Curupira |
| :--- | :--- |
| **S — Single Responsibility** | Rotas FastAPI apenas validam entrada/saída HTTP; casos de uso orquestram fluxos; `domain` calcula índices/limiares; `infrastructure` fala com PostGIS, Copernicus e LLM. |
| **O — Open/Closed** | Novos formatos de polígono (ex.: GeoPackage futuro) ou novas estratégias de cálculo de risco de incêndio/biomassa são adicionados criando novas classes de estratégia sem modificar o caso de uso principal. |
| **L — Liskov Substitution** | Qualquer implementação de `SatelliteProviderPort` (ex.: `CopernicusSTACAdapter` em produção ou `MockSatelliteAdapter` nos testes) ou `LLMProviderPort` funciona de forma intercambiável. |
| **I — Interface Segregation** | Portas separadas por responsabilidade (`PlotRepository`, `SatelliteCatalogReader`, `CloudMaskProcessor`, `PDFReportRenderer`, `ExecutiveTextGenerator`), evitando interfaces inchadas. |
| **D — Dependency Inversion** | `application/use_cases` depende exclusivamente de abstrações (`Protocol` / ABCs definidas em `application/ports`), recebendo implementações concretas por injeção de dependência. |

### 3.3. Padrões de Projeto (Design Patterns) Previstos

| Padrão | Onde Será Aplicado | Benefício Direto |
| :--- | :--- | :--- |
| **Ports & Adapters (Hexagonal)** | Separação entre núcleo geoespacial/negócio e APIs externas (Copernicus, LLM, banco, web). | Facilita testes rápidos offline sem depender de internet ou APIs externas. |
| **Repository Pattern** | `PropertyRepository`, `PlotRepository`, `MetricsRepository`, `AlertRepository`. | Isola SQL/PostGIS da lógica de negócio. |
| **Strategy Pattern** | `FireRiskStrategy`, `BiomassEstimationStrategy`, `CloudCompositeStrategy`. | Permite evoluir os modelos de risco de incêndio e biomassa (atualmente em aberto para calibração) sem reescrever o pipeline. |
| **Factory Pattern** | `PlotParserFactory` (seleciona parser `GeoJSON`, `KML` ou `Shapefile` conforme extensão/MIME). | Centraliza criação e validação de importadores de polígono. |
| **Adapter Pattern** | `CopernicusSTACAdapter`, `OpenMeteoAdapter`, `LLMClientAdapter`, `WeasyPrintPDFAdapter`. | Protege o sistema contra mudanças de SDKs ou troca de provedor de IA. |
| **Template Method / Fallback** | `ExecutiveReportBuilder` (tenta enriquecer texto com IA; se falhar, aplica resumo determinístico). | Garante geração confiável do PDF mesmo se o serviço de IA estiver indisponível. |
| **Async Job / Producer-Consumer** | Disparo de processamento Sentinel-2 ao salvar talhões (`UC03` → `UC04`). | Mantém a resposta da API imediata e processa rasters em background. |

---

## 4. Backlog de Issues para GitHub Projects (Marcos 1 a 5)

As issues abaixo representam o plano completo de execução para importação/cadastro no **GitHub Issues** e organização no board do **GitHub Projects**:

### Marco 1 — Base, Infraestrutura Open Source, LGPD e Cadastro Geoespacial

| Issue | Título Sugerido | Tipo / Labels | Critérios Principais de Aceite |
| :--- | :--- | :--- | :--- |
| **#1** | Setup inicial do monorepo (`backend`, `frontend`, `docker-compose` com PostGIS) e CI | `chore`, `Infra/LGPD`, `P0` | Ambiente sobe localmente via Docker com PostgreSQL+PostGIS, FastAPI healthcheck e React; CI verde no PR. |
| **#2** | Autenticação JWT, modelo de usuário e controles essenciais de LGPD (`UC01`, `US09`) | `feat`, `Backend/API`, `Infra/LGPD`, `P0` | Cadastro com hash Argon2/bcrypt, registro de `lgpd_consent_at`, `AUDIT_LOG`, exportação e exclusão de dados do titular. |
| **#3** | CRUD de Propriedades Florestais (`UC02`) | `feat`, `Backend/API`, `Frontend/Mapa`, `P0` | Criar, listar, editar e remover fazenda vinculada ao usuário autenticado com validação de coordenadas. |
| **#4** | Parser Factory para importação de talhões GeoJSON, KML e Shapefile (`UC03`, `US01`) | `feat`, `Geo/Satélite`, `Backend/API`, `P0` | Factory valida geometria, reprojeta para `EPSG:4326`, calcula `area_ha` via PostGIS e rejeita polígonos inválidos com erro claro. |
| **#5** | Editor interativo de desenho e upload de talhões no mapa (`UC03`, `US01`, `US02`) | `feat`, `Frontend/Mapa`, `P0` | Usuário desenha polígono no mapa ou importa arquivo, visualiza área em hectares em tempo real e salva os talhões. |

### Marco 2 — Motor Sentinel-2 e Plano de Tratamento de Nuvens

| Issue | Título Sugerido | Tipo / Labels | Critérios Principais de Aceite |
| :--- | :--- | :--- | :--- |
| **#6** | Adaptador STAC Copernicus para busca e leitura recortada Sentinel-2 L2A (`UC04`) | `feat`, `Geo/Satélite`, `P0` | Consulta catálogo gratuito Copernicus para o polígono e lê bandas `B04`, `B08`, `B11` e `SCL` via recorte COG sem baixar cenas inteiras. |
| **#7** | Processador de máscara de nuvens `SCL` e regra de qualidade >= 70% (`UC04`, `US06`) | `feat`, `Geo/Satélite`, `P0` | Mascara nuvens/sombras/cirros, calcula `valid_pixel_ratio`, descarta cenas nubladas (`CLOUDY_SKIPPED`) e preserva último dado válido com testes unitários. |
| **#8** | Cálculo de `NDVI`, `NDMI`, evolução mensal e worker assíncrono (`UC04`, `US08`) | `feat`, `Geo/Satélite`, `Backend/API`, `P0` | Processa talhões em fila assíncrona ao cadastrar e em rotina periódica (~5 dias), persistindo séries em `PLOT_METRICS`. |

### Marco 3 — Indicadores, Alertas e Dashboard Executivo

| Issue | Título Sugerido | Tipo / Labels | Critérios Principais de Aceite |
| :--- | :--- | :--- | :--- |
| **#9** | Estratégias iniciais de Risco de Incêndio e Estimativa de Biomassa (`RF07`) | `feat`, `Geo/Satélite`, `Backend/API`, `P1` | `FireRiskStrategy` (via `NDMI`/tendência e suporte climático opcional) e `BiomassEstimationStrategy` (variação % mensal relativa) testadas e configuráveis. |
| **#10** | Motor de alertas de queda de vigor e priorização de inspeção (`UC07`, `US05`) | `feat`, `Backend/API`, `P0` | Detecta quedas moderadas (>=10%) e críticas (>=15%), gera mensagem contextualizada (modelo Talhão 7) e permite atualizar status do alerta. |
| **#11** | Endpoint e tela do Dashboard Executivo consolidado (`UC06`, `US03`, `US08`) | `feat`, `Frontend/Mapa`, `Backend/API`, `P0` | Exibe os 5 KPIs do modelo *Fazenda Cassol*, gráfico de evolução mensal, lista de alertas/inspeção e aviso de defasagem por nuvens. |
| **#12** | Camadas visuais de vegetação, NDVI e áreas críticas no mapa (`UC05`, `US04`) | `feat`, `Frontend/Mapa`, `P0` | Mapa exibe talhões coloridos por escala NDVI, destaque de áreas críticas e popup com histórico ao clicar no talhão. |

### Marco 4 — Inteligência Artificial e Relatório PDF

| Issue | Título Sugerido | Tipo / Labels | Critérios Principais de Aceite |
| :--- | :--- | :--- | :--- |
| **#13** | Adaptador LLM com grounding estrito e fallback determinístico (`UC08`) | `feat`, `IA/PDF`, `P0` | Recebe apenas métricas numéricas da fazenda (sem PII), gera Resumo Executivo, Áreas Críticas e Recomendações sem inventar dados. |
| **#14** | Gerador de Relatório Executivo em PDF com WeasyPrint e endpoint de exportação (`UC08`, `US07`) | `feat`, `IA/PDF`, `Frontend/Mapa`, `P0` | Gera PDF limpo com KPIs, tabela de áreas críticas, recomendações e nota da última imagem válida; botão de download no dashboard. |

### Marco 5 — Validação em Área Real (Piloto), Hardening e Qualidade

| Issue | Título Sugerido | Tipo / Labels | Critérios Principais de Aceite |
| :--- | :--- | :--- | :--- |
| **#15** | Testes end-to-end com polígonos reais e calibração de limiares de nuvem/alerta | `test`, `Geo/Satélite`, `P1` | Validação com propriedade real de silvicultura verificando tempo de processamento, aderência dos alertas e legibilidade do PDF. |
| **#16** | Revisão de segurança, checklist LGPD e guia de deploy econômico | `chore`, `Infra/LGPD`, `P1` | Revisão de headers HTTPS, isolamento por `user_id`, auditoria LGPD e documentação de deploy em VPS open source de baixo custo. |

---

## 5. Status Atual de Execução (Marco 1 Concluído)

- **Marco 1 — Concluído:** Infraestrutura Docker (`postgres` + PostGIS, `backend`, `frontend`), autenticação/perfil/privacidade, CRUD completo de propriedades (com perímetro GeoJSON e cálculo automático de área) e CRUD + importação (`GeoJSON`, `KML`, `Shapefile .zip`) de talhões com restrição espacial pelo perímetro.
- **Evoluções Pós-Marco 1 — Concluídas:** Landing page pública, fluxo de solicitações de acesso (`POST /api/v1/access-requests`), painel administrativo de solicitações e usuários (`/api/v1/admin/*`), seletor de unidade de área (`ha`, `km²`, `m²`) e padronização visual com **Heroicons**.
- **Marco 2 — Concluído (núcleo de processamento):** Porta `SatelliteCatalogPort` + `CopernicusSTACAdapter` (busca STAC, recorte COG com conversão de CRS e reamostragem 20 m -> 10 m), funções de domínio para máscara de nuvens `SCL` (`evaluate_scl_mask` >= 70% e `is_observation_stale` > 20 dias), cálculo de `NDVI`/`NDMI` e evolução mensal (`compute_monthly_evolution`), além do caso de uso `process_plot_observation` e modelos `satellite_observations` e `plot_metrics` com idempotência. *(Agendamento periódico e exposição nos endpoints ficam para o Marco 3.)*
- **Marco 3 — Concluído:** indicadores de risco/biomassa, motor de alertas, dashboard executivo, mapa de camadas e atualização de status dos alertas possuem implementação e testes.
- **Marco 4 — Concluído no núcleo:** adaptador LLM com grounding/fallback determinístico e exportação PDF via WeasyPrint estão implementados; a expansão para resumo bilíngue PT/EN está prevista no backlog aberto #75/#76.
- **Marco 5 — Parcialmente concluído:** a Issue #15 foi fechada após a calibração piloto e os testes E2E automatizados documentados em [`06-calibracao-e2e-sentinel2.md`](06-calibracao-e2e-sentinel2.md). A validação com dados reais não substitui um piloto formal de adoção nem transforma o MVP em homologação de campo contínua. A Issue #16 segue como item de hardening/deploy a verificar contra o ambiente vigente.

### Endpoints Implementados na API v1
- **Saúde:** `GET /api/v1/health`
- **Autenticação & Perfil:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`
- **Solicitações de Acesso:** `POST /api/v1/access-requests`
- **Administração:** `GET /api/v1/admin/access-requests`, `PATCH /api/v1/admin/access-requests/{request_id}`, `DELETE /api/v1/admin/access-requests/{request_id}`, `POST /api/v1/admin/access-requests/{request_id}/approve`, `POST /api/v1/admin/access-requests/{request_id}/reject`, `GET /api/v1/admin/users`, `POST /api/v1/admin/users`, `PATCH /api/v1/admin/users/{user_id}`, `DELETE /api/v1/admin/users/{user_id}`
- **Privacidade (LGPD):** `GET /api/v1/privacy/export`, `DELETE /api/v1/privacy/account`
- **Propriedades:** `POST /api/v1/properties`, `GET /api/v1/properties`, `GET /api/v1/properties/{property_id}`, `PATCH /api/v1/properties/{property_id}`, `DELETE /api/v1/properties/{property_id}`
- **Talhões:** `POST /api/v1/properties/{property_id}/plots/import`, `POST /api/v1/properties/{property_id}/plots`, `GET /api/v1/properties/{property_id}/plots`, `PATCH /api/v1/properties/{property_id}/plots/{plot_id}`, `DELETE /api/v1/properties/{property_id}/plots/{plot_id}`
- **Dashboard e Alertas:** `GET /api/v1/properties/{property_id}/dashboard`, `GET /api/v1/properties/{property_id}/map-layers`, `POST /api/v1/properties/{property_id}/alerts/process`, `GET /api/v1/properties/{property_id}/alerts`, `PATCH /api/v1/alerts/{alert_id}`
- **Síntese e Relatórios:** `GET /api/v1/properties/{property_id}/executive-summary`, `POST /api/v1/properties/{property_id}/reports/pdf`

### Reconciliação do backlog (#77)

| Marco/critério | Estado atual | Evidência |
| :--- | :--- | :--- |
| Marco 1 e LGPD | Concluído | Docker/PostGIS, autenticação, propriedades/talhões e testes LGPD no repositório |
| Marco 2 — motor Sentinel-2 | Concluído no núcleo | Adaptador STAC, máscara SCL, NDVI/NDMI, idempotência e pipeline E2E |
| Marco 3 — indicadores/dashboard | Concluído | Dashboard, alertas, mapa e testes unitários/integrados |
| Marco 4 — IA/PDF | Concluído no núcleo | Síntese grounded/fallback e PDF WeasyPrint; i18n bilíngue em #75/#76 |
| Marco 5 — piloto/calibração | Parcialmente concluído | #15 fechada; resultados documentados, mas não há evidência de homologação operacional contínua |
| Marco 5 — segurança/deploy | Pendente de validação explícita | A Issue #16 continua como backlog de hardening até a revisão de ambiente ser concluída |
