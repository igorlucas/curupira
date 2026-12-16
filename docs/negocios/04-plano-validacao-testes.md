# 04 - Plano de Validação e Oportunidades de Teste — Projeto Curupira

Este documento registra as 5 frentes de oportunidade para testar, validar e evoluir o **Projeto Curupira** em cenários reais de silvicultura, servindo como guia para as próximas atividades de validação de produto e modelo.

---

## 1. Produtores, Cooperativas e Associações Florestais (Pilotos em Campo)

**Objetivo:** Validar a usabilidade do dashboard, a relevância dos alertas no campo e o valor percebido dos relatórios em PDF com quem toma decisão na propriedade.

- **Público-alvo prioritário:** Pequenos e médios produtores de eucalipto, pinus, teca ou acácia (que normalmente não contam com equipe interna de GIS/geoprocessamento).
- **Canais e associações:**
  - Associações de base florestal: **IBÁ** (Indústria Brasileira de Árvores), **APRE** (PR), **ACR** (SC), **ABAF** (BA) e associações regionais em polos como Três Lagoas/MS, Telêmaco Borba/PR, Imperatriz/MA e Vale do Paraíba/SP.
  - Cooperativas agroflorestais e sindicatos rurais locais.
- **Próximas atividades:**
  - [ ] Mapear 3 a 5 produtores ou cooperativas para oferecer piloto gratuito em troca de feedback estruturado.
  - [ ] Coletar polígonos de talhões reais e acompanhar um ciclo de monitoramento com retorno de campo.

---

## 2. Universidades, Empresas Juniores e Embrapa

**Objetivo:** Validar a acurácia técnica dos índices espectrais e dos modelos de IA em áreas experimentais e projetos de assistência técnica.

- **Canais e instituições:**
  - Departamentos de Engenharia Florestal e empresas juniores: **ESALQ/USP**, **UFV**, **UFPR**, **UFLA**, **UNESP** e **UFSM**.
  - **Embrapa Florestas** e grupos de pesquisa em sensoriamento remoto aplicado à silvicultura.
- **Próximas atividades:**
  - [ ] Contatar empresas juniores de Engenharia Florestal para testar a plataforma em atendimentos a pequenos produtores.
  - [ ] Buscar parceria acadêmica ou de pesquisa para comparar alertas do Curupira com medições de campo (inventário florestal).

---

## 3. Consultorias Ambientais e Engenheiros Florestais Autônomos

**Objetivo:** Validar o uso multi-propriedade da aplicação por profissionais que monitoram dezenas de talhões e precisam priorizar visitas técnicas.

- **Público-alvo:** Escritórios de georreferenciamento, licenciamento ambiental e assistência técnica florestal.
- **Próximas atividades:**
  - [ ] Identificar 2 a 3 consultores ou escritórios locais para testar o cadastro de múltiplos talhões/clientes.
  - [ ] Avaliar quais informações no relatório em PDF são mais úteis para prestação de contas aos proprietários.

---

## 4. Hubs AgTech e Programas de Validação (Fomento e Conexão)

**Objetivo:** Conectar o projeto a ecossistemas de inovação aberta, programas de prova de conceito (PoC) e editais de fomento.

- **Canais e programas:**
  - Hubs e aceleradoras: **AgTech Garage**, **EsalqTec**, **InovAtiva Brasil** e **Sistema CNA/SENAR** (conexão direta com produtores para validação).
  - Editais e inovação aberta: **Sebrae (Sebraetec / Catalisa)**, **PIPE-FAPESP** (ou FAPs estaduais) e programas de inovação aberta de empresas de papel e celulose (Suzano, Klabin, Bracell, Eldorado).
- **Próximas atividades:**
  - [ ] Levantar calendário de inscrições de programas de PoC e aceleração AgTech.
  - [ ] Preparar um pitch curto e uma demonstração (demo) com dados reais para submissões.

---

## 5. Testes Técnicos Imediatos com Dados Públicos

**Objetivo:** Validar continuamente o pipeline de ingestão Sentinel-2, geração de alertas e desempenho da aplicação sem depender de agenda de terceiros.

- **Fontes de dados:**
  - Polígonos públicos do **SICAR / CAR** (Cadastro Ambiental Rural).
  - Camadas de florestas plantadas do **MapBiomas** e **SNIF** (Sistema Nacional de Informações Florestais).
  - Séries históricas gratuitas do **Sentinel-2 (Copernicus)**.
- **Próximas atividades:**
  - [ ] Selecionar 5 a 10 áreas de silvicultura conhecidas (incluindo casos históricos de falha de plantio, estresse hídrico, corte raso ou incêndio).
  - [ ] Executar análises históricas no Curupira e documentar taxa de acerto, falsos positivos e tempo de processamento.
