# 03. Modelagem — Diagramas, Casos de Uso, Histórias de Usuário e Especificações Técnicas

> **Projeto:** Curupira  
> **Fase:** Fase de Negócios — Etapa 3 (Modelagem)  
> **Base:** [01 - Comunicação](01-comunicacao-alinhamento.md) | [02 - Planejamento](02-planejamento.md)  
> **Status:** Validado com stakeholders

---

## 1. Diagramas do Sistema

### 1.1. Visão Geral de Atores e Fluxo Funcional

```mermaid
flowchart LR
    U1["Empresário / Gestor Agropecuário"]
    U2["Órgão do Governo (Consumidor de Relatórios)"]

    subgraph Curupira["Sistema Curupira (Interface Web Unificada)"]
        UC_CAD["Cadastrar Fazenda e Talhões (Importação / Desenho)"]
        UC_MON["Processar Satélite e Aplicar Máscara de Nuvens"]
        UC_DASH["Visualizar Dashboard Executivo e Mapa NDVI"]
        UC_ALT["Consultar Alertas e Áreas para Inspeção"]
        UC_PDF["Gerar Relatório Executivo em PDF por IA"]
    end

    EXT_S2["Copernicus / Sentinel-2 L2A (STAC Gratuito)"]
    EXT_CLIMA["API Climática Aberta (Opcional - Incêndio)"]
    EXT_IA["Serviço de LLM (Redação Estruturada)"]

    U1 --> UC_CAD
    U1 --> UC_DASH
    U1 --> UC_ALT
    U1 --> UC_PDF
    UC_PDF -.->|"PDF compartilhado"| U2

    UC_CAD --> UC_MON
    EXT_S2 -->|"Bandas B04, B08, B11, SCL"| UC_MON
    EXT_CLIMA -->|"Umidade e Dias sem Chuva"| UC_MON
    UC_MON --> UC_DASH
    UC_MON --> UC_ALT
    UC_MON --> UC_PDF
    UC_PDF <-->|"Métricas JSON -> Texto Executivo"| EXT_IA
```

---

### 1.2. Arquitetura Lógica de Referência (Open Source e Baixo Custo)

```mermaid
flowchart TD
    WEB["Frontend Web (React + MapLibre GL / Leaflet + Desenho/Upload)"]
    API["API Backend (Python + FastAPI + Auth/LGPD)"]
    DB["PostgreSQL + PostGIS (Propriedades, Talhões, Métricas, Auditoria)"]
    QUEUE["Fila de Tarefas Assíncronas (Worker Python)"]
    GEO["Motor Geoespacial (pystac-client, rasterio, shapely, numpy)"]
    PDF["Gerador de PDF (WeasyPrint HTML/CSS)"]
    STAC["Copernicus Data Space / STAC Sentinel-2 L2A"]
    LLM["Camada de IA (LLM Desacoplado com Grounding)"]

    WEB <-->|"HTTPS / JSON / GeoJSON"| API
    API <--> DB
    API -->|"Enfileira processamento / PDF"| QUEUE
    QUEUE --> GEO
    QUEUE --> PDF
    GEO <-->|"Busca e leitura recortada (COG)"| STAC
    GEO -->|"Salva séries NDVI, NDMI, alertas"| DB
    PDF <-->|"Lê métricas consolidadas"| DB
    PDF <-->|"Gera resumo e recomendações"| LLM
```

---

### 1.3. Modelo Entidade-Relacionamento (ER)

```mermaid
erDiagram
    USER ||--o{ PROPERTY : possui
    USER ||--o{ AUDIT_LOG : gera
    PROPERTY ||--o{ PLOT : contem
    PROPERTY ||--o{ REPORT_PDF : origina
    PLOT ||--o{ SATELLITE_OBSERVATION : recebe
    PLOT ||--o{ PLOT_METRICS : consolida
    PLOT ||--o{ ALERT : dispara

    USER {
        uuid id PK
        string name
        string email
        string password_hash
        timestamp lgpd_consent_at
        timestamp created_at
    }

    PROPERTY {
        uuid id PK
        uuid user_id FK
        string name
        float total_area_ha
        geometry centroid
        timestamp created_at
    }

    PLOT {
        uuid id PK
        uuid property_id FK
        string name
        geometry polygon_geom
        float area_ha
        string input_source
        timestamp created_at
    }

    SATELLITE_OBSERVATION {
        uuid id PK
        uuid plot_id FK
        string scene_id
        date acquisition_date
        float valid_pixel_ratio
        string status
        string ndvi_tile_ref
    }

    PLOT_METRICS {
        uuid id PK
        uuid plot_id FK
        date reference_date
        float ndvi_mean
        float ndvi_delta_pct
        float ndmi_mean
        string fire_risk_level
        float biomass_delta_pct
        boolean is_critical
    }

    ALERT {
        uuid id PK
        uuid plot_id FK
        string alert_type
        string severity
        string message
        float variation_pct
        int window_days
        string status
        timestamp created_at
    }

    REPORT_PDF {
        uuid id PK
        uuid property_id FK
        date period_start
        date period_end
        string executive_summary
        string file_path
        timestamp generated_at
    }

    AUDIT_LOG {
        uuid id PK
        uuid user_id FK
        string action
        string resource_type
        timestamp occurred_at
    }
```

---

### 1.4. Diagrama de Sequência — Fluxo Crítico (Cadastro ao Alerta e PDF)

```mermaid
sequenceDiagram
    actor Gestor as Empresário / Gestor
    participant Web as Frontend Mapa
    participant API as Backend FastAPI
    participant DB as PostgreSQL/PostGIS
    participant Worker as Worker Geoespacial
    participant S2 as Copernicus Sentinel-2
    participant IA as Serviço LLM + PDF

    Gestor->>Web: Cadastra fazenda e insere talhões (Upload ou Desenho)
    Web->>API: Envia GeoJSON dos talhões
    API->>DB: Valida geometria, calcula área (ha) e salva
    API->>Worker: Enfileira busca inicial de cenas Sentinel-2
    API-->>Web: Retorna cadastro salvo e status "Processando satélite"

    Worker->>S2: Consulta catálogo STAC L2A para o polígono
    S2-->>Worker: Retorna bandas B04, B08, B11 e máscara SCL
    Worker->>Worker: Aplica máscara de nuvens SCL e verifica cobertura válida
    alt Cobertura válida >= 70%
        Worker->>Worker: Calcula NDVI, NDMI, variação mensal e risco
        Worker->>DB: Salva métricas e gera alerta se queda >= limiar
    else Cobertura de nuvens excessiva
        Worker->>DB: Registra cena como CLOUDY_SKIPPED e mantém último dado válido
    end

    Gestor->>Web: Abre Dashboard Executivo da Fazenda
    Web->>API: Solicita KPIs consolidados e camadas NDVI
    API->>DB: Consulta métricas recentes e alertas ativos
    API-->>Web: Retorna KPIs (modelo Fazenda Cassol) e mapa

    Gestor->>Web: Solicita Relatório Executivo PDF
    Web->>API: POST gerar relatório PDF
    API->>DB: Lê apenas dados numéricos e alertas (sem PII)
    API->>IA: Solicita texto (Resumo, Áreas Críticas, Recomendações)
    IA-->>API: Retorna texto ancorado nos dados
    API->>API: Renderiza PDF (WeasyPrint)
    API-->>Web: Disponibiliza download do PDF
```

---

## 2. Casos de Uso (UC)

### `UC01` — Autenticação e Gestão de Privacidade (LGPD)
- **Ator Principal:** Empresário / Gestor Agropecuário.
- **Pré-condições:** Usuário possui acesso à interface web única do Curupira.
- **Fluxo Principal:**
  1. Usuário realiza cadastro ou login com e-mail e senha.
  2. No primeiro cadastro, sistema apresenta Termo de Uso e Política de Privacidade (LGPD) e registra timestamp do consentimento.
  3. Usuário pode visualizar, exportar seus dados cadastrais ou solicitar exclusão de conta e propriedades associadas.
- **Pós-condições:** Sessão autenticada via token seguro; consentimento e ações críticas registrados em `AUDIT_LOG`.

### `UC02` — Cadastrar Propriedade Florestal
- **Ator Principal:** Empresário / Gestor.
- **Pré-condições:** Usuário autenticado (`UC01`).
- **Fluxo Principal:**
  1. Usuário acessa "Nova Fazenda" e informa nome da fazenda e localização/coordenadas de referência (ou seleciona no mapa).
  2. Sistema valida os campos obrigatórios e grava a propriedade vinculada ao usuário.
- **Fluxos Alternativos:** Usuário pode importar diretamente o perímetro ou talhões da fazenda (`UC03`), deixando o sistema calcular a área total monitorada automaticamente.

### `UC03` — Delimitar Talhões (Importação e Desenho no Mapa)
- **Ator Principal:** Empresário / Gestor.
- **Pré-condições:** Propriedade criada (`UC02`).
- **Fluxo Principal (Desenho):**
  1. Usuário ativa ferramenta de polígono sobre o mapa de satélite e desenha os vértices do talhão.
  2. Sistema calcula a área em hectares em tempo real e solicita nome/identificador do talhão (ex.: `Talhão 7`).
- **Fluxo Alternativo A (Importação):**
  1. Usuário faz upload de arquivo GeoJSON, KML ou Shapefile (`.zip`).
  2. Sistema reprojeta para `EPSG:4326`, valida auto-interseções/geometria e exibe pré-visualização para confirmação e nomeação dos talhões.
- **Exceções:** Geometria inválida ou fora de limites geográficos gera mensagem clara orientando correção antes de salvar.
- **Pós-condições:** Talhões persistidos no PostGIS e job de coleta Sentinel-2 enfileirado (`UC04`).

### `UC04` — Ingerir Imagens Sentinel-2 e Executar Plano de Nuvens
- **Ator Principal:** Sistema (Worker agendado a cada ~5 dias ou disparado por novo cadastro).
- **Pré-condições:** Talhões cadastrados com geometria válida.
- **Fluxo Principal:**
  1. Worker consulta catálogo STAC Copernicus (Sentinel-2 L2A) para o polígono da propriedade.
  2. Para cada cena nova, lê apenas os recortes das bandas `B04`, `B08`, `B11` e `SCL` sobre os talhões.
  3. Aplica máscara `SCL` removendo nuvens, cirros e sombras.
  4. Calcula percentual de pixels válidos por talhão.
  5. Se percentual válido $\ge 70\%$, calcula `NDVI`, `NDMI`, variação temporal de vigor, risco de incêndio e estimativa mensal de biomassa.
- **Fluxos Alternativos:**
  - *Cobertura excessiva de nuvens (< 70% pixels válidos):* Cena marcada como `CLOUDY_SKIPPED` para aquele talhão; mantém última leitura válida e registra indicador de defasagem temporal.
  - *Indisponibilidade temporária do Copernicus:* Job realiza retentativa com backoff exponencial sem impactar o acesso ao dashboard.

### `UC05` — Visualizar Mapa de Satélite, NDVI e Áreas Críticas
- **Ator Principal:** Empresário / Gestor.
- **Pré-condições:** Ao menos uma observação válida processada (`UC04`).
- **Fluxo Principal:**
  1. Usuário abre o mapa da propriedade e alterna camadas: imagem/base de satélite, mapa de calor **NDVI** e destaque de **áreas críticas**.
  2. Ao clicar em um talhão, exibe resumo da saúde atual, histórico mensal de NDVI e data da última imagem limpa.

### `UC06` — Consultar Dashboard Executivo Consolidado
- **Ator Principal:** Empresário / Gestor.
- **Pré-condições:** Propriedade com talhões e métricas calculadas.
- **Fluxo Principal:**
  1. Usuário seleciona a fazenda (ex.: *Fazenda Cassol*).
  2. Sistema apresenta os 5 cartões executivos: **Área monitorada (ha)**, **Risco de incêndio**, **Talhões críticos**, **Área com perda de vigor (ha)** e **Estimativa de biomassa (% no mês)**.
  3. Exibe gráfico de **evolução mensal** da saúde vegetativa e lista priorizada de áreas recomendadas para inspeção.

### `UC07` — Acompanhar e Tratar Alertas de Campo
- **Ator Principal:** Empresário / Gestor.
- **Pré-condições:** Motor de regras detectou anomalia em `UC04`.
- **Fluxo Principal:**
  1. Sistema exibe alertas ativos em ordem de criticidade (ex.: *"Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias"*).
  2. Gestor visualiza o talhão afetado no mapa e marca status operacional do alerta (*Novo*, *Inspeção Agendada*, *Resolvido*).

### `UC08` — Gerar e Exportar Relatório Executivo em PDF com IA
- **Ator Principal:** Empresário / Gestor (com possibilidade de envio posterior a **Órgãos do Governo** ou diretoria).
- **Pré-condições:** Propriedade possui métricas calculadas para o período selecionado.
- **Fluxo Principal:**
  1. Usuário clica em "Gerar Relatório PDF" e escolhe o período de referência.
  2. Backend agrega métricas reais, talhões críticos, alertas e datas de imagem válida em um JSON estruturado (sem dados pessoais sensíveis).
  3. Módulo de IA redige **Resumo Executivo**, análise das **Áreas Críticas** e **Recomendações** de inspeção/manejo estritamente baseadas nos dados recebidos.
  4. Sistema compila o HTML em arquivo PDF com cabeçalho da propriedade, tabela de indicadores e mapa/resumo, liberando o download.
- **Exceções:** Se o serviço de IA falhar ou exceder tempo limite, sistema gera o PDF com template determinístico padrão usando os mesmos indicadores calculados (degradação graciosa).

---

## 3. Histórias de Usuário (User Stories)

| ID | História de Usuário | Critérios de Aceitação (BDD) |
| :--- | :--- | :--- |
| **US01** | **Como** gestor agropecuário, **quero** cadastrar minha fazenda e importar arquivos de polígonos (GeoJSON/KML/Shapefile), **para** não precisar redesenhar centenas de hectares manualmente. | **Dado** que estou na tela de cadastro de talhões,<br>**Quando** envio um arquivo GeoJSON/KML/Shapefile válido,<br>**Então** o sistema renderiza os talhões no mapa, calcula a área total em hectares e permite confirmar e salvar. |
| **US02** | **Como** produtor rural, **quero** desenhar talhões diretamente sobre o mapa de satélite, **para** cadastrar áreas que ainda não possuem arquivo digital. | **Dado** que abri o editor do mapa da fazenda,<br>**Quando** desenho um polígono fechado de um talhão,<br>**Então** vejo imediatamente sua área estimada em hectares e posso nomeá-lo e salvá-lo. |
| **US03** | **Como** empresário do campo, **quero** ver um dashboard executivo com os números consolidados da fazenda, **para** entender a situação geral em poucos segundos. | **Dado** que acesso o dashboard da fazenda monitorada,<br>**Quando** a página carrega,<br>**Então** visualizo Área monitorada (ha), Risco de incêndio, Talhões críticos, Área com perda de vigor (ha) e Estimativa de biomassa (% no mês), junto à data da última leitura válida. |
| **US04** | **Como** gestor florestal, **quero** visualizar o mapa de NDVI e destacar áreas críticas, **para** identificar visualmente onde a floresta cresce menos ou perdeu cobertura. | **Dado** que seleciono uma fazenda com imagens processadas,<br>**Quando** ativo a camada NDVI ou Áreas Críticas,<br>**Então** o mapa colore cada talhão/pixel pela escala de vigor e evidencia os talhões abaixo do padrão esperado. |
| **US05** | **Como** gestor operacional, **quero** receber alertas claros sobre quedas bruscas de vigor em talhões específicos, **para** decidir rapidamente qual área deve receber inspeção em campo. | **Dado** que um talhão teve queda de vigor acima do limiar configurado entre leituras válidas,<br>**Quando** o processamento termina,<br>**Então** um alerta legível é criado (ex.: *"Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias"*) e o talhão entra na lista de inspeção. |
| **US06** | **Como** usuário do sistema, **quero** saber quando um dado não foi atualizado por excesso de nuvens, **para** não tomar decisões erradas com base em imagem nublada. | **Dado** que uma passagem do Sentinel-2 teve mais de 30% de nuvens/sombras sobre um talhão,<br>**Quando** consulto o talhão,<br>**Então** a leitura nublada não gera falso alerta de queda e a interface informa há quantos dias foi a última imagem limpa. |
| **US07** | **Como** empresário, **quero** gerar um relatório PDF automático escrito com apoio de IA, **para** compartilhar o resumo executivo, áreas críticas e recomendações com sócios ou órgãos públicos. | **Dado** que clico em "Gerar Relatório PDF" para uma fazenda,<br>**Quando** o processamento conclui,<br>**Então** baixo um PDF contendo Resumo Executivo, Áreas Críticas e Recomendações coerentes exclusivamente com os números do dashboard. |
| **US08** | **Como** gestor, **quero** acompanhar a evolução mensal da vegetação, **para** avaliar se as ações corretivas estão recuperando o vigor florestal. | **Dado** que abro os detalhes da fazenda ou de um talhão,<br>**Quando** visualizo o gráfico temporal,<br>**Então** vejo a série mensal do vigor vegetativo e a variação percentual mês a mês. |
| **US09** | **Como** titular de dados (LGPD), **quero** aceitar claramente a política de privacidade e poder exportar ou excluir meus dados, **para** ter segurança jurídica no uso da plataforma. | **Dado** que utilizo a plataforma,<br>**Quando** acesso as configurações de privacidade,<br>**Então** consigo visualizar meu consentimento registrado, exportar meus dados em formato legível ou solicitar exclusão da conta. |

---

## 4. Especificações Técnicas do MVP

### 4.1. Stack Tecnológica Recomendada (Open Source / Baixo Custo)

| Camada | Tecnologia Definida na Modelagem | Justificativa (Alinhada à Etapa 2) |
| :--- | :--- | :--- |
| **Frontend Web** | React + TypeScript + Vite + Tailwind CSS | Ecossistema maduro, gratuito e rápido para dashboards executivos responsivos. |
| **Mapas e Geometria UI** | MapLibre GL JS (ou Leaflet) + ferramenta de desenho (TerraDraw / Leaflet-Draw) | Totalmente open source, sem custo de licença por visualização (usando basemaps abertos / tiles próprios). |
| **API Backend** | Python 3.12 + FastAPI | Alta produtividade, tipagem forte e integração nativa com bibliotecas geoespaciais Python. |
| **Processamento Geoespacial** | `pystac-client`, `rasterio`, `shapely`, `geopandas`, `numpy`, `pyproj` | Padrão open source de sensoriamento remoto em Python; permite ler recortes (COG) sem baixar cenas inteiras de ~1 GB. |
| **Banco de Dados** | PostgreSQL 16 + PostGIS 3.4 | Banco relacional + espacial open source mais sólido para consultas de polígonos e cálculo de área. |
| **Assincronia / Fila** | Worker Python leve (ARQ/Redis ou fila baseada em tabela PostgreSQL no MVP) | Reduz custo operacional inicial mantendo jobs de satélite e PDF fora do ciclo HTTP. |
| **Geração de PDF** | WeasyPrint (HTML + CSS) | Open source, gera PDFs executivos com layout limpo, tabelas e gráficos SVG/PNG. |
| **Camada de IA** | Adaptador LLM desacoplado (Prompt estruturado com JSON Schema) | Permite trocar facilmente entre API de baixo custo ou modelo open-weights local/hospedado. |

---

### 4.2. Especificação Geoespacial e Regras de Cálculo (MVP)

#### A. Sistema de Coordenadas e Cálculo de Área
- Armazenamento canônico no PostGIS em **WGS 84 (`EPSG:4326`)**.
- Cálculo preciso de área em hectares (`area_ha`) usando `ST_Area(geom::geography) / 10000.0` no PostGIS, evitando distorções de projeção plana.

#### B. Pipeline Sentinel-2 L2A e Plano de Nuvens
- **Fonte:** Catálogo STAC público do **Copernicus Data Space Ecosystem** (coleção `sentinel-2-l2a`).
- **Cadência:** Verificação automática a cada passagem (~5 dias) + disparo imediato no cadastro de novos talhões.
- **Bandas lidas (recorte exato pelo polígono):**
  - `B04` (Red — 10m)
  - `B08` (NIR — 10m)
  - `B11` (SWIR1 — 20m, reamostrada para 10m no recorte do talhão)
  - `SCL` (Scene Classification Layer — 20m, reamostrada por vizinho mais próximo para 10m)
- **Máscara `SCL`:**
  - Pixels **mantidos**: classes `4` (Vegetação), `5` (Solo nu / não vegetado) e `6` (Água, caso haja borda, opcionalmente filtrada se fora da cobertura florestal).
  - Pixels **descartados**: `0` (Sem dado), `1` (Saturado/defeituoso), `2` (Sombra topográfica escura), `3` (Sombra de nuvem), `7` (Não classificado), `8` (Nuvem média), `9` (Nuvem alta), `10` (Cirros), `11` (Neve/gelo).
- **Critério de Aceitação da Observação por Talhão:**
  - $\text{valid\_pixel\_ratio} = \frac{\text{pixels válidos no talhão}}{\text{total de pixels do talhão}}$
  - Se $\text{valid\_pixel\_ratio} \ge 0{,}70$: observação válida (`VALID`).
  - Se $\text{valid\_pixel\_ratio} < 0{,}70$: observação descartada para alertas (`CLOUDY_SKIPPED`), mantendo último valor válido e registrando alerta informativo de cobertura de nuvens caso fique $> 20$ dias sem leitura limpa.

#### C. Fórmulas dos Índices e Regras dos KPIs (Versão Inicial MVP)
1. **NDVI (Índice de Vegetação por Diferença Normalizada):**
   $$\text{NDVI} = \frac{B08 - B04}{B08 + B04 + \epsilon}$$
   *(Valores válidos limitados a $[-1, 1]$; foco florestal tipicamente entre $0{,}2$ e $0{,}9$.)*

2. **NDMI (Índice de Umidade por Diferença Normalizada — suporte ao Risco de Incêndio):**
   $$\text{NDMI} = \frac{B08 - B11}{B08 + B11 + \epsilon}$$
   *(Mede estresse hídrico/conteúdo de umidade na copa; quedas acentuadas sinalizam ressecamento.)*

3. **Variação de Vigor e Alertas:**
   - Comparar o $\text{NDVI}_{\text{médio}}$ da observação válida atual contra a média móvel/referência dos últimos $20$ a $30$ dias (ou mesmo período anterior livre de nuvens):
   $$\Delta \text{Vigor (\%)} = \left(\frac{\text{NDVI}_{\text{atual}} - \text{NDVI}_{\text{ref}}}{\text{NDVI}_{\text{ref}}}\right) \times 100$$
   - **Regra inicial de alerta (parametrizável na validação piloto):**
     - Queda entre $10\%$ e $14{,}9\%$ em $\le 30$ dias: severidade `MODERADA` (monitorar).
     - Queda $\ge 15\%$ em $\le 30$ dias (ex.: *-18% nos últimos 20 dias*): severidade `CRÍTICA` (recomendar inspeção imediata).

4. **Área com Perda de Vigor (ha) e Talhões Críticos:**
   - **Talhão crítico:** talhão com alerta `CRÍTICA` ativo, `NDVI` médio abaixo do piso florestal esperado (ex.: $< 0{,}40$ em área previamente vegetada) ou risco de incêndio `ALTO`/`CRÍTICO`.
   - **Área com perda de vigor (ha):** soma da área dos pixels/talhões com queda de vigor $\ge 10\%$ no período avaliado.

5. **Risco de Incêndio (Proxy MVP — aberto para calibração futura):**
   - Classificação inicial por pontuação combinando:
     - Baixo `NDMI` médio no talhão (estresse hídrico / biomassa seca).
     - Queda recente de `NDMI`/`NDVI`.
     - *(Opcional via API climática aberta)* dias consecutivos sem chuva e baixa umidade relativa.
   - Faixas exibidas no dashboard: **Baixo**, **Moderado**, **Alto**, **Crítico**.

6. **Estimativa de Biomassa (% no mês — Proxy MVP):**
   - Calculada no MVP como variação percentual relativa ponderada pela área útil dos talhões entre o composto mensal atual e o mês anterior com base em `NDVI` (indicador de ganho ou perda relativa de vigor/biomassa aérea).
   - Deve ser exibida na interface com nota transparente: *"Estimativa relativa baseada em variação espectral Sentinel-2"*.

---

### 4.3. Contrato Inicial de Endpoints (API REST)

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Cadastro de usuário com registro obrigatório de consentimento LGPD |
| `POST` | `/api/v1/auth/login` | Autenticação JWT |
| `GET` | `/api/v1/privacy/export` | Exportação dos dados do titular (LGPD) |
| `DELETE` | `/api/v1/privacy/account` | Exclusão/anonimização dos dados do titular (LGPD) |
| `POST` | `/api/v1/properties` | Criação de propriedade (nome, localização) |
| `GET` | `/api/v1/properties/{id}/dashboard` | Retorna os 5 KPIs consolidados, série mensal e status de nuvens |
| `POST` | `/api/v1/properties/{id}/plots` | Salva talhão desenhado manualmente (GeoJSON) |
| `POST` | `/api/v1/properties/{id}/plots/import` | Importa arquivo GeoJSON/KML/Shapefile e cria talhões |
| `GET` | `/api/v1/properties/{id}/map-layers` | Retorna polígonos, métricas NDVI por talhão e referência de overlay |
| `GET` | `/api/v1/properties/{id}/alerts` | Lista alertas ativos/históricos priorizados para inspeção |
| `PATCH` | `/api/v1/alerts/{id}` | Atualiza status operacional do alerta (ex.: inspeção agendada) |
| `POST` | `/api/v1/properties/{id}/reports/pdf` | Dispara geração e retorna o PDF executivo elaborado com IA |

---

### 4.4. Segurança, Grounding de IA e Conformidade LGPD
1. **Isolamento de Dados Pessoais na IA:** O prompt enviado ao LLM **nunca** inclui e-mail, CPF, telefone ou credenciais do usuário; envia apenas nome da fazenda, identificadores de talhões, métricas calculadas, datas de imagem e lista de alertas.
2. **Prevenção de Alucinação (Grounding):** O LLM recebe um objeto JSON fechado e instrução explícita para citar apenas números presentes no payload e responder no formato rígido: *1) Resumo Executivo, 2) Áreas Críticas, 3) Recomendações Práticas de Inspeção*.
3. **LGPD e Segurança Básica:**
   - Senhas com hash **Argon2** ou **bcrypt**; comunicação exclusiva via **HTTPS/TLS**.
   - Controle de acesso estrito por `user_id` em todas as consultas de propriedades, talhões, alertas e PDFs.
   - Logs de auditoria (`AUDIT_LOG`) para login, alterações cadastrais, exportações e exclusões.

---

## 5. Regras de Negócio Consolidadas no Marco 1

Durante a entrega do **Marco 1**, as seguintes regras foram consolidadas entre backend e frontend:

1. **Área da Propriedade Derivada do Perímetro:**
   - Na criação da propriedade, o formulário solicita apenas o nome e o perímetro GeoJSON opcional; quando o perímetro é informado com `total_area_ha == 0`, o backend calcula a área geodésica automaticamente.
   - Propriedades com perímetro definido (`boundary`) bloqueiam edição manual de `total_area_ha` (tanto na UI quanto no servidor), exigindo correspondência de até `0.05 ha` com o perímetro informado.
2. **Restrição Espacial de Talhões:**
   - Quando a propriedade já possui perímetro definido, a criação (desenho), importação (`GeoJSON`, `KML`, `Shapefile .zip`) e edição geométrica de talhões fora do perímetro são bloqueadas com HTTP `422`.
   - A listagem de talhões existentes permanece não-bloqueante, exibindo apenas aviso caso um talhão já salvo fique fora após redimensionamento do perímetro.
3. **Ciclo Completo de Propriedades e Talhões na UI:**
   - Propriedades suportam criação, seleção, edição (nome/perímetro) e exclusão com confirmação inline.
   - Talhões suportam desenho no mapa (com validação de nome ao clicar em **Salvar Talhão**), importação em lote, edição de nome, exclusão com confirmação e destaque/popup no mapa ao clicar na lista.
4. **Conta e Privacidade (LGPD):**
   - Tela dedicada de Conta (`Minha Conta`) com edição de perfil (mínimo 2 caracteres após `strip()`), exportação de dados do titular e exclusão de conta.
5. **Controle de Acesso, Solicitações e Painel Administrativo:**
   - Entrada na plataforma controlada por solicitação de acesso (`POST /api/v1/access-requests`) com empresa, telefone, interesse e consentimento LGPD (`lgpd_consent_at`).
   - Papel `role` (`user` | `admin`) em `users` e painel administrativo (`/api/v1/admin/*`) para aprovar, rejeitar, editar e excluir solicitações, além de criar, editar e excluir usuários.
   - Proteção concorrente (`SELECT ... FOR UPDATE`) contra remoção ou rebaixamento do último administrador e tratamento de e-mail duplicado (`409 Conflict`).
6. **Padronização de UX/UI no Frontend:**
   - Landing page pública (`HomePage`), seletor global de unidade de área (`ha`, `km²`, `m²`) e biblioteca **Heroicons** (`@heroicons/react`) com ações *icon-only*, tooltips, estados *hover* padronizados e duplo clique para edição nas listas administrativas.
