# 02. Planejamento — Requisitos, Escopo, Metas, Recursos e Cronograma

> **Projeto:** Curupira  
> **Fase:** Fase de Negócios — Etapa 2 (Planejamento)  
> **Base:** [01 - Comunicação: Alinhamento com Stakeholders](01-comunicacao-alinhamento.md)  
> **Status:** Validado com stakeholders

---

## 1. Requisitos do MVP

### 1.1. Requisitos Funcionais (RF)

| ID | Requisito | Descrição | Origem / Critério |
| :--- | :--- | :--- | :--- |
| **RF01** | **Cadastro de Propriedades** | Permitir cadastrar e editar fazendas com nome, localização/coordenadas de referência e área total (ha). | Escopo de cadastro (Etapa 1) |
| **RF02** | **Cadastro de Talhões (Importação e Desenho)** | Permitir delimitar talhões dentro da propriedade via **importação de arquivos geoespaciais** (ex.: GeoJSON, KML, Shapefile) e via **desenho manual direto no mapa**, calculando automaticamente a área de cada talhão. | Decisão alinhada (Etapa 1) |
| **RF03** | **Ingestão de Imagens Sentinel-2 / Copernicus** | Consultar e processar cenas gratuitas do **Sentinel-2 (L2A)** via APIs abertas do ecossistema Copernicus para os polígonos cadastrados, aplicando o plano de tratamento de nuvens. | Uso de fonte gratuita (Etapa 1) |
| **RF04** | **Visualização Geoespacial e NDVI** | Exibir mapa interativo de satélite com camadas de **vegetação**, **índice NDVI** por talhão/pixel e destaque visual para **áreas críticas**. | Visualização core (Etapa 1) |
| **RF05** | **Monitoramento de Saúde e Evolução Mensal** | Calcular e exibir série temporal mensal da saúde vegetativa (média e variação do vigor por talhão e por fazenda). | Acompanhamento mensal (Etapa 1) |
| **RF06** | **Sistema de Alertas de Anomalias** | Gerar alertas automáticos e compreensíveis quando um talhão apresentar queda relevante de vigor ou perda de cobertura vegetal em janela recente (ex.: *"Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias"*). | Resposta a crescimento, degradação e inspeção |
| **RF07** | **Indicadores de Risco de Incêndio e Biomassa** | Calcular classificação de **risco de incêndio** (ex.: Baixo, Moderado, Alto, Crítico) e **estimativa de variação mensal de biomassa (%)** com base em metodologia a ser homologada na modelagem técnica. | KPIs do dashboard-alvo (*Fazenda Cassol*) |
| **RF08** | **Dashboard Executivo Consolidado** | Apresentar visão executiva única por propriedade contendo os indicadores-chave: **Área monitorada (ha)**, **Risco de incêndio**, **Talhões críticos**, **Área com perda de vigor (ha)** e **Estimativa de biomassa (% no mês)**, além de lista priorizada de áreas para inspeção. | Critério de sucesso principal (Etapa 1) |
| **RF09** | **Relatório Automático em PDF por IA** | Gerar e exportar relatório executivo em **PDF** redigido com apoio de IA a partir dos dados reais do monitoramento, contendo obrigatoriamente: **Resumo executivo**, **Áreas críticas** e **Recomendações**, exibindo também essa síntese diretamente no Dashboard Executivo web. | Entregável executivo e regulatório |
| **RF10** | **Acesso em Interface Unificada** | Disponibilizar autenticação segura e gestão de propriedades em uma interface web única no MVP (sem portais distintos por tipo de usuário neste momento). | Decisão alinhada (Etapa 1) |

---

### 1.2. Requisitos Não Funcionais (RNF)

| ID | Categoria | Descrição |
| :--- | :--- | :--- |
| **RNF01** | **Baixo Custo e Open Source** | Priorizar bibliotecas, bancos de dados, servidores geoespaciais e ferramentas **open source**, operando com dados gratuitos (Copernicus/Sentinel-2) e infraestrutura enxuta na fase inicial. |
| **RNF02** | **Conformidade Legal (LGPD)** | Cumprir a **LGPD** e demais legislações vigentes: coleta mínima de dados pessoais, base legal/termo de consentimento, criptografia em trânsito (HTTPS) e de credenciais/dados sensíveis, controle de acesso por proprietário/organização e possibilidade de exclusão/exportação de dados do titular. |
| **RNF03** | **Processamento Assíncrono** | O download, recorte e cálculo de índices de satélite devem ocorrer em filas/tarefas em segundo plano para garantir carregamento rápido do dashboard. |
| **RNF04** | **Confiabilidade e Transparência (IA + Satélite)** | Alertas e relatórios gerados por IA devem ser estritamente ancorados nos números calculados (sem inventar métricas, validando valores, sinais, tendências e bloqueando afirmações fora do domínio com fallback determinístico), omitir nomes de propriedade/talhão no payload externo (zero PII), informar a **data da última imagem válida** e o impacto de nuvens, e não fabricar risco/biomassa quando não houver leitura válida. |
| **RNF05** | **Usabilidade Executiva** | Interface limpa e responsiva em navegador desktop/mobile, permitindo leitura imediata dos KPIs sem exigir conhecimento técnico em geoprocessamento por parte do empresário. |

---

## 2. Plano de Tratamento de Nuvens, Frequência e Definição de Indicadores

Como o **Sentinel-2** é um sensor óptico (afetado por cobertura de nuvens) e ainda não há definição fechada para cálculo de risco de incêndio e biomassa, o planejamento estabelece as seguintes diretrizes iniciais:

### 2.1. Plano de Tratamento de Nuvens e Frequência de Atualização
- **Frequência de Captura (Sensor):** Aproveitar a cadência padrão do Sentinel-2 (~5 dias entre passagens na constelação), verificando novas cenas disponíveis para os polígonos das fazendas.
- **Filtro e Máscara de Nuvens (Produto L2A):** Utilizar a banda de classificação de cena (**SCL — Scene Classification Layer**) do Sentinel-2 L2A para mascarar pixels de nuvens altas, nuvens médias, cirros e sombras de nuvem.
- **Regra de Qualidade por Talhão:**
  - Calcular o percentual de pixels válidos (livres de nuvem) dentro de cada talhão em cada passagem.
  - Cenas com cobertura excessiva de nuvens sobre o talhão (limiar inicial sugerido: < 70% de área válida, ajustável em testes) não devem disparar alertas falsos de queda de vigor.
- **Composição Temporal e Histórico Mensal:**
  - Para a **evolução mensal**, gerar compostos mensais livres de nuvens (ex.: mediana ou valor representativo dos pixels válidos no período).
  - Quando um talhão passar muitos dias sem leitura limpa, o dashboard e o PDF devem sinalizar claramente *"Última leitura válida há X dias (cobertura de nuvens)"*, exibindo também a data da **última passagem do satélite** e diferenciando quando todas as cenas recentes estiverem cobertas por nuvens (sem exibir métricas estimadas enquanto não houver ao menos uma leitura válida).
- **Janela Progressiva e Eficiência na Sincronização:**
  - A consulta STAC aplica pré-filtro de cobertura de nuvens (`eo:cloud_cover <= 60%`) e janela progressiva (30 dias iniciais, expandindo para 31–90 dias apenas se o talhão ainda não possuir leitura válida), limitando a verificação às cenas mais recentes em paralelo por talhão para evitar timeouts.

### 2.2. Diretriz Inicial para Indicadores em Aberto (para validação na Arquitetura/Modelagem)
- **Fator de Risco de Incêndio:** Como ainda está em aberto e sem cultura específica, a recomendação de baixo custo para o MVP é avaliar uma combinação de **estresse hídrico/secura espectral** derivada do próprio Sentinel-2 (ex.: índices **NDWI / NDMI** + queda recente de vigor) e, opcionalmente, **dados meteorológicos abertos gratuitos** (temperatura, umidade relativa e dias sem chuva via APIs abertas como Open-Meteo) para classificar em *Baixo / Moderado / Alto / Crítico*.
- **Estimativa de Biomassa:** Sem espécie florestal definida e sem inventário de campo inicial, não é recomendável prometer tonelagem absoluta (`t/ha`) com precisão comercial logo no MVP. A diretriz recomendada é trabalhar com **estimativa relativa de variação mensal (%)** baseada em tendência de índices de vegetação (**NDVI / EVI**) ponderada pela área útil do talhão — alinhada ao exemplo do dashboard (`+2,1% no mês`) — deixando modelos alométricos específicos por espécie para evolução futura.

---

## 3. Escopo do MVP

### 3.1. Dentro do Escopo (MVP)
- Cadastro de fazendas e talhões (importação de arquivos + desenho no mapa).
- Conexão com catálogo gratuito Sentinel-2 / Copernicus e pipeline básico de máscara de nuvens.
- Cálculo de NDVI, áreas críticas, variação mensal e alertas de queda de vigor.
- Proposta inicial de risco de incêndio e variação relativa de biomassa.
- Dashboard executivo unificado no padrão visual/informativo da *Fazenda Cassol*.
- Geração de relatório PDF automatizado com IA (resumo executivo, áreas críticas, recomendações).
- Controles essenciais de segurança e adequação à LGPD.

### 3.2. Fora do Escopo neste Momento (Backlog Futuro)
- Portais separados e fluxos exclusivos por tipo de usuário (ex.: portal dedicado para órgãos governamentais).
- Parametrização avançada por espécie florestal (eucalipto, pinus, teca, restauração nativa) e inventário de campo.
- **Expansão para Agropecuária de Alta Tecnologia:** adaptação futura do Curupira (ou módulo/projeto derivado) para atender culturas agrícolas e pecuária, aproveitando a mesma base geoespacial (propriedades, talhões, Sentinel-2 e IA) com indicadores específicos do setor agropecuário.
- Integração com imagens de radar (Sentinel-1 SAR) para penetração total de nuvens, drones ou sensores IoT em campo.
- Aplicativo mobile nativo com operação offline.
- Módulos financeiros, fiscais ou ERP florestal.

---

## 4. Metas do MVP e Critérios de Sucesso

| Meta | Indicador / Evidência de Conclusão |
| :--- | :--- |
| **M1 — Onboarding Rápido de Área** | Usuário consegue cadastrar uma propriedade e delimitar talhões tanto por **importação** quanto por **desenho no mapa** em poucos minutos. |
| **M2 — Pipeline Geoespacial Funcional e Gratuito** | Sistema coleta cenas **Sentinel-2** gratuitamente, aplica máscara de nuvens via **SCL** e exibe mapa **NDVI** e áreas críticas do polígono. |
| **M3 — Visão Executiva Completa** | Dashboard exibe os 5 KPIs centrais (Área monitorada, Risco de incêndio, Talhões críticos, Área com perda de vigor, Estimativa de biomassa) e prioriza áreas para inspeção. |
| **M4 — Alertas e Relatório IA Auditáveis** | Sistema detecta queda de vigor entre períodos, gera alerta legível por talhão e exporta **PDF** com Resumo Executivo, Áreas Críticas e Recomendações coerentes com os dados reais. |
| **M5 — Operação Enxuta e Conforme** | Arquitetura baseada em componentes **open source**, custo inicial mínimo de infraestrutura e requisitos essenciais de **LGPD** implementados. |

---

## 5. Recursos Necessários (Diretriz Open Source e Baixo Custo)

> *Nota:* A definição final da stack ocorrerá na fase de Arquitetura/Design; abaixo está o levantamento inicial de recursos alinhado às premissas de **baixo custo** e **open source**.

### 5.1. Recursos de Dados e Serviços
- **Dados de Satélite:** Copernicus Data Space Ecosystem / catálogos STAC públicos gratuitos para Sentinel-2 L2A.
- **Dados Climáticos (opcional para risco de incêndio):** APIs climáticas abertas/gratuitas (ex.: Open-Meteo / INMET).
- **Camada de IA para Relatórios:** Modelo de linguagem (LLM) de baixo custo por chamada (apenas na geração do PDF, recebendo resumo numérico estruturado — mantendo custo mínimo de tokens) ou modelo open-weights hospedado conforme viabilidade.

### 5.2. Recursos Tecnológicos (Referência Open Source)
- **Frontend & Mapa Interativo:** Aplicação Web open source com biblioteca de mapas aberta (ex.: **Leaflet** ou **MapLibre GL**) + suporte a desenho/upload de polígonos (GeoJSON/KML/Shapefile).
- **Backend & Processamento Geoespacial:** **Python** (ecossistema aberto forte para geoprocessamento: `rasterio`, `shapely`, `geopandas`, `pystac-client`) + gerenciador de filas leve para jobs de satélite e geração de PDF (ex.: WeasyPrint / ReportLab).
- **Banco de Dados:** **PostgreSQL + PostGIS** (padrão open source de mercado para geometrias e talhões).
- **Hospedagem Inicial:** VPS única enxuta ou containerização com Docker em camada gratuita/econômica para validação do MVP.

### 5.3. Papéis e Competências Envolvidas
- **Negócios / Produto (Stakeholders + PO):** Validação dos critérios de alerta, risco de incêndio, biomassa e clareza do dashboard/PDF.
- **Engenharia Geoespacial / Dados:** Pipeline Sentinel-2, tratamento de nuvens (`SCL`), cálculo de NDVI/índices e séries temporais.
- **Desenvolvimento Full-Stack & IA:** Cadastro de fazendas/talhões, dashboard executivo, autenticação/LGPD, prompts estruturados e exportação de PDF.
- **Validação Técnica Florestal (Consultoria pontual recomendada):** Revisão prática dos limiares de alerta, risco de incêndio e coerência das recomendações geradas pela IA.

---

## 6. Cronograma Macro por Marcos (Roadmap Flexível)

Como não há prazo rígido fechado no momento, o cronograma está organizado por **marcos sequenciais e dependências**, com estimativa relativa em ciclos/sprints para manter previsibilidade sem comprometer a qualidade:

| Marco | Etapa / Foco Principal | Principais Entregáveis | Duração Relativa Sugerida |
| :--- | :--- | :--- | :--- |
| **Marco 0** | **Negócios e Definição Técnica** *(em andamento)* | Alinhamento (Etapa 1), Planejamento (Etapa 2), especificação das fórmulas iniciais (nuvens, risco de incêndio, biomassa) e Arquitetura Open Source. | 1 ciclo |
| **Marco 1** | **Base, LGPD e Cadastro Geoespacial** | Estrutura do projeto, autenticação/LGPD básica, cadastro de fazenda e entrada de talhões (importação + desenho no mapa) em PostGIS. | 1 a 2 ciclos |
| **Marco 2** | **Motor Sentinel-2 e Tratamento de Nuvens** | Integração gratuita Copernicus/STAC, máscara de nuvens (`SCL`), cálculo de NDVI e histórico mensal por talhão. | 2 ciclos |
| **Marco 3** | **Indicadores, Alertas e Dashboard Executivo** | Cálculo de áreas críticas, perda de vigor, indicadores de incêndio/biomassa, alertas por talhão e tela executiva completa. | 1 a 2 ciclos |
| **Marco 4** | **IA e Relatório PDF** | Pipeline de geração de texto estruturado por IA com foco em precisão e exportação de PDF (Resumo, Áreas críticas, Recomendações). | 1 ciclo |
| **Marco 5** | **Validação em Área Real (Piloto)** | Testes com propriedade real de referência (ex.: modelo *Fazenda Cassol*), ajustes de limiares de nuvem/alertas e revisão de segurança/LGPD. | 1 ciclo |

---

## 7. Riscos de Planejamento e Mitigações

| Risco | Impacto | Mitigação Planejada |
| :--- | :--- | :--- |
| **Cobertura prolongada de nuvens** (comum em regiões tropicais/subtropicais) | Falta de leitura recente de NDVI e risco de alertas falsos | Aplicar máscara `SCL`, ignorar cenas com baixa área válida, usar compostos temporais e exibir data da última leitura confiável. |
| **Indefinição inicial de biomassa e risco de incêndio** | Divergência de expectativa dos empresários sobre precisão dos números | Deixar explícito no MVP que são estimativas/indicadores baseados em satélite (variação relativa e secura espectral) e validar limiares em piloto real. |
| **Custo inesperado de processamento/armazenamento de rasters** | Estouro do orçamento enxuto | Processar recortado apenas pelo bounding box/polígonos das fazendas cadastradas (usando COGs/STAC sem baixar cenas inteiras desnecessárias). |
| **Alucinação ou recomendação genérica da IA no PDF** | Perda de confiança do gestor/órgão | Fornecer à IA apenas métricas calculadas e validadas por talhão, com templates rígidos e revisão de saída. |
