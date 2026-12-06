# 01. Comunicação — Alinhamento com Stakeholders, Objetivos e Expectativas

> **Projeto:** Curupira  
> **Fase:** Fase de Negócios — Etapa 1 (Comunicação)  
> **Status:** Alinhamento inicial concluído e validado com stakeholders

---

## 1. Visão do Produto e Problema de Negócio

### Visão
Desenvolver um **MVP extremamente focado** em um sistema tecnológico moderno para **silvicultura**, integrando sensoriamento remoto por satélite (fontes gratuitas **Sentinel-2 / Copernicus**) e **Inteligência Artificial** para apoiar a gestão florestal com agilidade e clareza executiva.

### Problema Atual
Hoje, gestores e empresários dependem de análise manual de mapas e relatórios dispersos para acompanhar suas áreas florestais, o que torna a tomada de decisão lenta e reativa.

### Perguntas-Chave que o Sistema Deve Responder
O gestor precisa saber rapidamente:
1. **Crescimento:** Onde a floresta está crescendo menos?
2. **Risco de Incêndio:** Onde existe risco de incêndio?
3. **Degradação:** Onde houve degradação ou perda de cobertura vegetal?
4. **Priorização de Campo:** Qual área deve receber inspeção?

---

## 2. Mapeamento de Stakeholders

| Grupo de Stakeholders | Papel / Interesse Principal | Expectativa de Valor com o Curupira |
| :--- | :--- | :--- |
| **Empresários do Campo** | Tomadores de decisão executiva e visão estratégica da propriedade | Visão consolidada da fazenda em segundos (dashboard executivo e PDF com resumo e recomendações) para proteger ativos e otimizar investimentos. |
| **Gestores / Produtores Agropecuários** | Acompanhamento operacional dos talhões e equipes de campo | Identificar anomalias por talhão (queda de vigor, risco de incêndio, perda de cobertura) e direcionar inspeções com precisão. |
| **Órgãos do Governo** | Acompanhamento, conformidade e monitoramento ambiental/florestal | Evidências objetivas e rastreáveis sobre cobertura vegetal, degradação e saúde florestal com base em dados públicos (Copernicus / Sentinel-2). |

---

## 3. Objetivos do MVP e Escopo Inicial

### 3.1. Cadastro de Propriedades e Talhões
- Nome da fazenda
- Talhões (subdivisões da propriedade, com entrada de polígonos via **importação de arquivos** e **desenho direto no mapa**)
- Área total
- Coordenadas geográficas
- Integração com mapa de satélite utilizando dados gratuitos (**Sentinel-2 / Copernicus**)

### 3.2. Visualização Geoespacial
- Visualização da vegetação
- Destaque de áreas críticas
- Visualização do índice **NDVI**

### 3.3. Monitoramento, Saúde Florestal e Alertas
- Saúde da vegetação
- Evolução mensal
- Geração de alertas claros e contextualizados por talhão  
  > *Exemplo de referência:* *"Talhão 7 apresentou queda de 18% no vigor vegetativo nos últimos 20 dias."*

### 3.4. Relatórios Automáticos com IA (PDF)
Exportação de relatório executivo em **PDF** contendo:
- **Resumo executivo**
- **Áreas críticas**
- **Recomendações** acionáveis

---

## 4. Critério de Sucesso Principal (Visão-Alvo do Dashboard)

O sucesso do MVP é representado pela capacidade de apresentar ao empresário um **dashboard executivo direto ao ponto**, consolidando a situação da propriedade em indicadores imediatos, conforme o modelo de referência abaixo:

> **FAZENDA CASSOL**  
> - **Área monitorada:** 27.500 ha  
> - **Risco de incêndio:** Moderado  
> - **Talhões críticos:** 4  
> - **Área com perda de vigor:** 380 ha  
> - **Estimativa de biomassa:** +2,1% no mês

---

## 5. Formato de Entregáveis e Ritual de Comunicação

Para garantir alinhamento contínuo entre visão de negócio e construção técnica, a comunicação do projeto seguirá este modelo:

1. **Documentação Versionada no Repositório:**  
   Cada etapa da Fase de Negócios e das fases seguintes será registrada em arquivos Markdown organizados em `docs/` (ex.: `docs/negocios/`), servindo como fonte única de verdade.
2. **Validação por Marco (Checkpoint):**  
   Ao concluir cada etapa documental, os principais pontos e premissas são revisados antes de avançar para a etapa seguinte.
3. **Critério de Clareza Executiva:**  
   Todo indicador, alerta ou relatório definido na especificação deve conectar-se diretamente às 4 perguntas do gestor (crescimento, risco de incêndio, degradação e inspeção).

---

## 6. Premissas, Restrições e Pontos para Próximas Etapas

### 6.1. Decisões e Restrições Alinhadas no MVP
- **Cultura Florestal:** Sem restrição a uma espécie específica no momento; o sistema deve atender silvicultura de forma genérica inicialmente.
- **Entrada de Talhões:** Suporte tanto à **importação de polígonos** quanto ao **desenho manual no mapa**.
- **Acesso e Portais:** Interface unificada no MVP, sem portais separados para perfis específicos (ex.: governo vs. produtor) nesta fase inicial.
- **Prazo e Orçamento:** Sem prazo rígido fechado; foco em **baixo custo** operacional e de infraestrutura na fase inicial.
- **Estratégia Tecnológica:** Priorizar soluções **open source** e fontes de dados abertas/gratuitas (**Sentinel-2 / Copernicus**).
- **Conformidade Legal:** Adequação integral à **LGPD** e demais leis vigentes aplicáveis.

### 6.2. Itens Endereçados para Investigação / Definição nas Próximas Etapas
- **Cálculo de Risco de Incêndio:** Ainda em aberto; definir metodologia/índices aplicáveis no MVP durante o levantamento de requisitos e modelagem técnica.
- **Estimativa de Biomassa:** Ainda em aberto; definir abordagem viável (ex.: modelos ou proxies por índices de vegetação) compatível com baixo custo e dados do Sentinel-2.
- **Plano de Tratamento de Nuvens e Frequência de Atualização:** Estruturar estratégia específica para lidar com cobertura de nuvens em imagens ópticas e definir cadência de atualização dos mapas e alertas.
