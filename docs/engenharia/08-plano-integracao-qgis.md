# Plano de Integração com QGIS

## 1. Objetivo

Definir como o Curupira poderá interoperar com o ecossistema QGIS sem transformar o
produto em uma réplica desktop de um Sistema de Informação Geográfica completo.

O princípio é:

- o Curupira continua sendo a aplicação principal para gestores e equipes de campo;
- o QGIS e suas aplicações móveis atendem análises especialistas e operação externa;
- PostgreSQL/PostGIS continua sendo a fonte geoespacial central;
- formatos e protocolos abertos evitam dependência de uma única ferramenta;
- a integração não deve abrir dados ou permitir alterações sem autorização.

O QGIS não substitui o dashboard executivo, os alertas ou o fluxo de inspeção do
Curupira. Ele complementa essas funcionalidades com ferramentas avançadas de edição,
análise, cartografia e integração com consultorias ou órgãos.

---

## 2. Estado atual

### 2.1. Funcionalidades já disponíveis

| Área | Estado atual no Curupira |
|---|---|
| Cadastro geoespacial | Propriedades com perímetro e talhões em PostGIS |
| Criação de geometria | Desenho direto no Leaflet e importação de talhões |
| Formatos vetoriais | GeoJSON, KML e Shapefile `.zip` |
| Banco espacial | PostgreSQL/PostGIS com geometria EPSG:4326 |
| Busca de imagens | Catálogo STAC Copernicus Sentinel-2 L2A |
| Processamento raster | Recorte COG, reprojeção/reamostragem e máscaras SCL |
| Índices | NDVI, NDMI e evolução mensal por talhão |
| Visualização | Camadas de satélite, NDVI agregado e áreas críticas no Leaflet |
| Alertas | Queda de vigor, severidade e status de inspeção |
| Dashboard | KPIs executivos, histórico mensal e síntese por propriedade |
| Relatórios | PDF executivo gerado pelo backend |
| Segurança geoespacial | Isolamento das consultas por proprietário |
| LGPD | Exportação, exclusão e auditoria disponíveis |

### 2.2. Lacunas identificadas

O Curupira ainda não possui:

- composição raster persistente de NDVI/NDMI;
- visualização contínua por pixel;
- comparação temporal entre duas cenas;
- exportação e importação GeoPackage;
- publicação WMS/WMTS, WFS/WFS-T ou WCS;
- integração com QGIS desktop;
- integração com QField ou Mergin Maps;
- fila permanente e agendamento automático;
- layout cartográfico avançado no PDF;
- fluxo completo de inspeção georreferenciada no campo.

Também é importante diferenciar lacunas técnicas de lacunas de integração:

- o recorte raster já existe, mas o resultado não é publicado como camada persistente;
- o processamento já ocorre em workers concorrentes em memória, mas não há fila/agendador permanente;
- as geometrias já estão no PostGIS, mas não são expostas por um serviço geoespacial padrão;
- os dados já podem ser exportados em formatos textuais ou Shapefile, mas não há interoperabilidade contínua.

---

## 3. Benefícios esperados da integração

### 3.1. Para gestores

- acesso mais rápido à saúde dos talhões;
- menos passos entre o dashboard e o mapa;
- comparação visual de períodos;
- localização no mapa de risco, inspeção e evidências;
- redução da necessidade de conhecimento avançado em GIS;
- mapas profissionais para apresentação e aprovação.

### 3.2. Para equipes técnicas

- análise avançada no QGIS sem necessidade de copiar dados manualmente;
- acesso a ferramentas de topologia, buffer, clip, zonal statistics e terrain analysis;
- reprojeção e combinação com bases externas autorizadas;
- criação de layouts cartográficos reproduzíveis;
- separação entre cálculo operacional no Curupira e análise especializada no QGIS.

### 3.3. Para órgãos e consultorias

- interoperabilidade com padrões OGC;
- consulta padronizada de propriedades e talhões;
- menor risco de divergência entre diferentes cópias de arquivos;
- integração futura com sistemas governamentais;
- uso de uma fonte oficial, auditável e atualizada.

### 3.4. Para o campo

- inspeções feitas com localização e fotos;
- alertas disponíveis em dispositivos móveis;
- trabalho offline em áreas sem cobertura;
- sincronização posterior das evidências;
- fechamento do ciclo: alerta → visita → ação → resolução.

---

## 4. Melhorias funcionais propostas

## 4.1. Análise raster por pixel

Substituir somente a leitura agregada por talhão por uma composição persistente
contendo camadas derivadas.

Funcionalidades:

- mapa NDVI contínuo;
- mapa NDMI;
- máscara de nuvens e sombras;
- mapa de perda de vigor;
- mapa de diferença entre duas datas;
- estatísticas zonais por talhão;
- legenda fixa e metadados da cena;
- indicação da cobertura válida e da data da observação;
- comparação entre períodos selecionáveis.

Benefícios:

- descoberta de focos locais dentro de um talhão;
- priorização mais precisa de inspeções;
- redução de falsos positivos causados pela média geral;
- melhor aproveitamento das imagens Sentinel-2 já adquiridas.

Critério de aceite:

- para uma observação válida, o sistema deve armazenar ou gerar sob demanda
  as classes necessárias;
- o período e a fonte de cada pixel devem ser rastreáveis;
- o mapa não pode representar dados inválidos como vigor positivo;
- ao clicar em uma área, o usuário deve obter o índice e o contexto da observação.

### 4.2. Comparação temporal

Adicionar comparação antes/depois com as observações disponíveis.

Funcionalidades:

- seleção de período;
- diferença absoluta e percentual;
- destaque de degradação e recuperação;
- restrição a pixels válidos nas duas datas;
- área por classe de mudança;
- exportação da composição.

Benefícios:

- demonstração objetiva da evolução;
- separação entre estresse temporário e perda persistente;
- apoio a auditorias e relatórios.

### 4.3. Interoperabilidade vetorial

Ampliar os formatos aceitos e publicados.

Funcionalidades:

- GeoPackage (`.gpkg`) como formato recomendado para transferência;
- exportação com propriedades, área, nome e metadados;
- Shapefile legada;
- CSV com coordenadas e atributos;
- reprojeção antes da exportação;
- validação de topologia;
- detecção de talhões sobrepostos e fora da propriedade.

Benefícios:

- consulta e edição por profissionais no QGIS;
- integração mais simples com consultorias;
- menor perda de atributos que ocorre em Shapefile;
- padrão comum para entrega de dados.

### 4.4. Cartografia profissional

Levar padrões do QGIS para os relatórios do Curupira.

Funcionalidades:

- mapas de localização;
- mapa NDVI da última observação;
- mapa de alertas;
- escala, norte, legenda e CRS;
- grade geográfica;
- antes/depois;
- tabela de áreas por classe;
- data da cena e validação de nuvens;
- seleção de template A4 ou grande formato;
- mapa individual por talhão.

Benefícios:

- PDF adequado para apresentação executiva;
- melhor rastreabilidade técnica;
- redução de criação manual em PowerPoint ou GIS desktop;
- maior confiança em relatórios externos.

### 4.5. Agendamento e processamento assíncrono

Introduzir uma fila permanente para substituir a sincronização acoplada à requisição.

Funcionalidades:

- agendamento de sincronizações;
- processamento por propriedade e talhão;
- retry com backoff;
- status do job;
- impedimento de execução duplicada;
- reprocessamento sob demanda;
- histórico de execução;
- alertas por falha persistente.

Benefícios:

- atualização periódica sem intervenção do usuário;
- menor latência da interface;
- melhor tratamento de indisponibilidade da fonte STAC;
- base para composição raster e publicação.

### 4.6. Operação no campo

Adicionar integração com QField ou Mergin Maps após estabilizar o workflow de alertas.

Funcionalidades:

- download dos talhões e alertas;
- navegação offline;
- registro georreferenciado;
- fotos como evidência;
- resultado da inspeção;
- mudança de status;
- comentários;
- sincronização posterior.

Benefícios:

- inspeção realizada no local com contexto;
- auditoria das ações;
- fechamento do ciclo de alertas;
- redução de retrabalho e comunicações por mensagens externas.

### 4.7. Análises espaciais avançadas

Implementar no PostGIS ou em processamento backend apenas as operações mais úteis
ao domínio florestal.

Funcionalidades prioritárias:

- buffer em torno de aceiros e estradas;
- distância entre alertas e recursos;
- interseção com limites ambientais;
- divisão e fusão de talhões;
- snapping e edição topológica;
- cálculo de perímetro e área efetiva;
- declividade;
- identificação de talhões sobrepostos;
- estatísticas zonais.

Benefícios:

- planejamento operacional mais preciso;
- integração futura com limitações legais;
- menor necessidade de editar dados em ferramentas externas;
- reutilização das operações por API e automação.

---

## 5. Interoperabilidade OGC

Os padrões OGC não são obrigatórios para todo usuário do Curupira, mas tornam os
dados utilizáveis por sistemas externos de forma padronizada.

### 5.1. WMS/WMTS

Usar para publicar mapas derivados somente.

Camadas iniciais:

- perímetro da propriedade;
- limites dos talhões;
- NDVI da observação mais recente;
- diferenças temporais;
- alertas e áreas críticas;
- qualidade/mascara de nuvens.

Benefícios:

- consumo imediato no QGIS;
- visualização em outros portais;
- cache e padronização;
- acesso seguro sem distribuir GeoTIFF ou tabelas internas.

O WMTS é recomendado depois que houver um conjunto estável de composições raster
que possa ser tileado e cacheado.

### 5.2. WFS

Usar inicialmente em modo somente leitura.

Camadas:

- propriedades autorizadas;
- talhões;
- alertas;
- ocorrências de campo.

Benefícios:

- consultas por atributos e geometrias;
- integração com sistemas externos;
- edição especializada no futuro.

WFS-T somente após definir:

- permissoes granulares;
- auditoria de todas as alterações;
- controle de concorrência;
- bloqueio de geometria para usuários sem autorização;
- validação topológica no backend.

### 5.3. WCS

Recomendado apenas após existir catálogo e persistência de rasters.

Dados candidatos:

- NDVI;
- NDMI;
- diferença temporal;
- máscara válida;
- rasters de um período.

Benefícios:

- download científico no recorte desejado;
- uso em análises no QGIS;
- separação entre visualização e processamento.

### 5.4. Arquitetura recomendada

```text
Curupira API
     |
     v
Views controladas no PostgreSQL/PostGIS
     |
     +--> WMS/WMTS: mapas derivados
     +--> WFS: talhões e ocorrências autorizados
     +--> WCS: rasters NDVI/NDMI armazenados
```

É preferível publicar views ou schemas específicos em vez de expor diretamente as
tabelas internas. O GeoServer ou o QGIS Server podem ser avaliados depois que os
dados publicados forem definidos.

---

## 6. Planejamento por fases

## Fase 1 — Intercâmbio seguro

Duração sugerida: curto prazo.

Entregas:

- exportação GeoPackage;
- exportação CSV e GeoJSON com atributos;
- documentação dos campos;
- teste de importação do GeoPackage no QGIS;
- reprojeção EPSG válida;
- validação de perímetro e topologia;
- auditoria de exportação.

Critério de saída:

- uma propriedade pode ser aberta no QGIS e voltada ao Curupira sem perder
  nome, área ou geometria essencial.

## Fase 2 — Composição raster e comparação

Duração sugerida: curto/médio prazo.

Entregas:

- persistência de rasters derivados;
- NDVI/NDMI por pixel;
- máscara válida;
- comparação temporal;
- metadados da cena;
- armazenamento de cobertura válida;
- mapas no dashboard.

Critério de saída:

- é possível localizar uma área crítica dentro de um talhão e identificar
  a cena que originou o resultado.

## Fase 3 — Agendamento e publicação WMS

Duração sugerida: médio prazo.

Entregas:

- fila permanente;
- scheduler periódico;
- WMS de talhões e alertas;
- WMS de NDVI;
- autenticação ou compartilhamento controlado;
- cache;
- metadados de serviço.

Critério de saída:

- o QGIS consegue adicionar uma camada remota atualizada do Curupira e o
  mesmo usuário não consegue consultar dados de outro proprietário.

## Fase 4 — Operação no campo

Duração sugerida: médio prazo.

Entregas:

- projeto móvel preparado;
- talhões e alertas disponíveis offline;
- fotos georreferenciadas;
- status da inspeção;
- sincronização;
- auditoria de alterações.

Critério de saída:

- uma inspeção realizada no celular atualiza corretamente o alerta no dashboard
  e mantém evidência rastreável.

## Fase 5 — WFS e WCS

Duração sugerida: médio/longo prazo.

Entregas:

- WFS somente leitura;
- WFS-T controlado;
- WCS para rasters aprovados;
- WMTS para camadas estáveis;
- conformidade OGC necessária ao caso;
- monitoramento de uso.

Critério de saída:

- consultorias e órgãos podem consumir dados por protocolo padrão sem
  receber credenciais do usuário ou acesso direto ao banco.

---

## 7. Requisitos de segurança

A integração não deve reduzir o isolamento multitenant atual.

Regras obrigatórias:

- manter a autorização por `user_id` e propriedade;
- não publicar tabelas de banco diretamente;
- não incluir PII em metadados ou nomes de serviço públicos;
- registrar exportações e alterações externas;
- separar dados internos de views públicas;
- exigir autenticação para todas as camadas privadas;
- validar autorização antes de qualquer WFS-T;
- impedir consulta ou edição cruzada entre usuários;
- usar HTTPS;
- aplicar limite de área e resolução para serviços públicos;
- registrar origem, data e qualidade de cada raster;
- proteger chaves e credenciais de provedores.

O estado da visualização no WMS não deve ser considerado uma autorização de
download. As permissões de WMS, WFS, WCS e exportação devem ser explícitas.

---

## 8. Requisitos não funcionais

| Requisitos | Diretriz |
|---|---|
| Performance | Leitura de mapas não deve bloquear processamento principal |
| Cache | Tiles estáveis podem ser cacheados; alertas recentes devem expirar |
| Disponibilidade | Falha no QGIS Server não pode derrubar o Curupira |
| Escalabilidade | Processamento por propriedade e não por toda a base |
| Compatibilidade | EPSG:4326 na API e reprojeção pelo serviço |
| Observabilidade | Jobs, serviços OGC e sincronizações devem possuir métricas |
| Recuperação | Reprocessamento raster a partir da observação original |
| LGPD | Exclusão deve remover camadas, exports e cache associados |
| Auditoria | Quem exportou, publicou ou alterou dados deve ser rastreável |

---

## 9. Prioridade recomendada

Não implementar o ecossistema completo de uma vez.

### Primeira entrega

1. Scheduler e fila permanente.
2. Composições raster persistentes.
3. Comparação temporal.
4. Exportação GeoPackage.
5. Mapas profissionais no relatório.

### Segunda entrega

1. WMS para propriedades autorizadas.
2. Integração do WMS no QGIS.
3. Estatísticas zonais por pixel.
4. Evidências de campo.

### Entrega posterior

1. QField/Mergin Maps.
2. WFS somente leitura.
3. WFS-T autorizado.
4. WCS/WMTS.
5. Ferramentas espaciais avançadas.

O WMS deve ser implementado antes do WFS/WCS, pois gera maior benefício imediato
com menor complexidade de autorização e alteração de dados.

---

## 10. Ferramentas open source adicionais para fusão ao Curupira

A integração não precisa adicionar todos os componentes do ecossistema GIS. As
alternativas abaixo foram selecionadas pelo valor funcional e pela capacidade de
operar dentro da mesma infraestrutura Docker do projeto.

### 10.1. RQ + Redis — fila e agendamento

O RQ é uma fila simples em Python, apoiada em Redis/Valkey, para colocar tarefas
longas em workers separados. Ele oferece scheduling, repetição e retry e tem menor
complexidade operacional que Celery/Broker + Result Backend.

Aplicação no Curupira:

- sincronização programada de Sentinel-2;
- recorte e cálculo de índices;
- geração de composições raster;
- cálculo de estatísticas zonais;
- geração de PDF;
- reprocessamento sob demanda.

Benefícios:

- elimina a execução pesada dentro da requisição HTTP;
- permite trabalhar em paralelo por propriedade/talhão;
- reduz o risco de timeout;
- permite visualizar o estado dos jobs;
- pode ser integrado ao backend Python existente.

Decisão:

- recomendada para substituir o `ThreadPoolExecutor` atual;
- adicionar Redis/Valkey e um worker ao `docker-compose.yml`;
- não é necessário um Kubernetes ou plataforma completa de workflows no MVP.

Referência: [python-rq.org](https://python-rq.org/)

### 10.2. TiTiler — publicação dinâmica de rasters

TiTiler é uma aplicação FastAPI para publicar Cloud Optimized GeoTIFF (COG),
datasets STAC e mosaicos por tiles. Ela oferece os padrões de tiles REST do OGC,
inclusive suporte a WMTS/Tiles API e parcialmente ao Maps API.

Aplicação no Curupira:

- servir NDVI, NDMI e diferença temporal como raster tiles;
- ler os COG resultantes sem duplicar dados em banco;
- exibir percentuais de pixels válidos;
- integrar a API com MapLibre GL JS;
- fornecer endpoints compatíveis com ferramentas externas.

Benefícios:

- utiliza a stack Python/FastAPI que o projeto já possui;
- reduz a necessidade de carregar imagens completas no navegador;
- funciona bem com COG, formato adequado à análise remota;
- reduz o uso do PostGIS para armazenamento binário de rasters;
- pode ser instalado como outro serviço do mesmo ambiente Docker.

Decisão:

- recomendada quando o Curupira começar a produzir rasters persistentes;
- deve ser colocada atrás de autenticação/cache para camadas privadas;
- não substituir o PostGIS como base vetorial ou fonte de metadados.

Referência: [TiTiler](https://developmentseed.org/titiler/)

### 10.3. Martin — tiles vetoriais do PostGIS

Martin é um servidor leve em Rust para transformar tabelas, funções e arquivos
PostGIS em Map Vector Tiles (MVT). Ele também serve MBTiles e PMTiles.

Aplicação no Curupira:

- visualizar propriedades e talhões em mapas de alta performance;
- renderizar alertas por zoom;
- consultar somente views autorizadas do PostGIS;
- combinar polígonos e pontos com MapLibre GL JS;
- gerar tiles estáticos ou caches para áreas pouco dinâmicas.

Benefícios:

- evita retornar todos os polígonos ao navegador;
- mantém os dados no PostGIS;
- baixa complexidade de operação;
- aprofunda o uso da stack já existente;
- pode funcionar sem OGC WFS completo.

Decisão:

- recomendada como primeira camada pública de vetor;
- usar views e funções específicas em vez das tabelas internas;
- integrar autenticação no proxy reverso quando o mapa for privado.

Referência: [Martin](https://github.com/maplibre/martin)

### 10.4. pygeoapi — API moderna OGC

pygeoapi é uma implementação Python open source dos padrões OGC API para Features,
Tiles, Processes, Coverages e Environmental Data Retrieval.

Aplicação no Curupira:

- expor coleções autorizadas de propriedades e talhões;
- publicar processos de análise, como cálculo zonal sob parâmetros controlados;
- oferecer catálogo de rasters e observações;
- gerar documentos OpenAPI;
- interoperar com QGIS através de padrões modernos, além da compatibilidade futura
  com ferramentas GIS.

Benefícios:

- mantém a linguagem Python;
- fornece endpoints REST modernos e documentados;
- pode usar plugins para integração com fontes próprias;
- é uma alternativa mais composta que um tile server isolado;
- pode substituir parte das APIs geoespaciais próprias quando houver maturidade.

Decisão:

- manter inicialmente no backlog;
- adicionar somente depois que os modelos públicos forem estáveis;
- para uma leitura simples de talhões do PostGIS, `pg_featureserv` pode ser mais
  enxuto; para processos e múltiplos padrões OGC em uma instalação única,
  `pygeoapi` é mais amplo.

Referências:

- [pygeoapi](https://pygeoapi.io/)
- [pg_featureserv](https://github.com/CrunchyData/pg_featureserv)

### 10.5. MapLibre GL JS — mapa web atualizado

MapLibre GL JS é uma biblioteca open source TypeScript para mapas vetoriais GPU.
Ela fornece interação e estilos avançados sem uma licença proprietária.

Aplicação no Curupira:

- substituir ou complementar o Leaflet;
- consumir MVT do Martin;
- consumir raster tiles do TiTiler;
- animar períodos de observação;
- controlar uma legenda baseada em `style` JSON;
- destacar áreas críticas com expressões no cliente.

Benefícios:

- melhor adequação a muitas formas e tiles;
- estilos declarativos reutilizáveis;
- maior capacidade de animação temporal;
- bom suporte a mobile;
- ecosistema relacionado ao Maputnik e ao formato MLT.

Decisão:

- migração incremental, não reescrita imediata;
- manter Leaflet até o fluxo de desenho estiver bem estabilizado;
- usar MapLibre primeiro no dashboard e nas visualizações de raster;
- avaliar WebGL suportado pelos navegadores do público alvo.

Referência: [MapLibre](https://maplibre.org/)

### 10.6. PMTiles — distribuição simples de arquivos

PMTiles é um formato único para publicar tiles raster ou vetoriais sem necessidade
de um tile server por arquivo.

Aplicação no Curupira:

- servir composições NDVI estáveis;
- distribuição para área de campo;
- instalação offline em uma pasta ou objeto de armazenamento;
- relatórios e mapas preparados periodicamente.

Benefícios:

- reduz componentes de infraestrutura;
- permite cache em CDN ou objeto de armazenamento;
- adequado a dados pouco mutáveis;
- útil para exportações oficiais.

Decisão:

- usar PMTiles para snapshots publicados;
- não como banco principal de dados dinâmicos;
- não substituir o PostGIS ou o COG para processamento.

Referência: [PMTiles](https://pmtiles.io/)

### 10.7. Open-Meteo — dados meteorológicos

Open-Meteo fornece API aberta de previsão e dados históricos com temperatura,
umidade, chuva, vento, radiação e umidade do solo.

Aplicação no Curupira:

- melhorar o fator de risco de incêndio;
- calcular dias sem chuva;
- estimar déficit hídrico;
- combinar NDMI/queda de vigor com tempo seco;
- gerar alertas climáticos por propriedade.

Benefícios:

- melhora diretamente o objetivo de risco;
- dados disponíveis por coordenada;
- não exige modelagem meteorológica própria;
- facilita um MVP com baixo custo.

Decisão:

- importante antes de qualquer modelo avançado de incêndio;
- separar fornecedor e strategy no backend;
- cachear dados por região/centroide;
- validar a metodologia com dados locais antes de afirmar risco alto.

Referência: [Open-Meteo](https://open-meteo.com/en/docs)

### 10.8. QField — operação móvel especializada

QField é um aplicativo open source voltado à coleta e edição de dados geoespaciais
offline. Ele usa projetos baseados em QGIS e suporta GeoPackage, KML, GPX e
sincronização.

Aplicação no Curupira:

- inspeção offline;
- navegação até talhões;
- fotos georreferenciadas;
- captura de ocorrências;
- fechamento de alertas.

Benefícios:

- não exige construir um aplicativo móvel completo;
- preserva ferramentas avançadas de edição no ecossistema QGIS;
- permite operação em áreas remotas;
- fortalece o workflow de inspeção.

Decisão:

- somente após o modelo de inspeção existir no backend;
- preferir um formato de sincronização único como GeoPackage;
- não usar QFieldCloud por padrão sem definir propriedade dos dados e segurança.

Referência: [QField](https://qfield.org/)

---

## 11. Recomendações descartadas ou adiadas

| Ferramenta | Motivo |
|---|---|
| GeoServer | Entrega ampla de WMS/WFS/WCS, porém maior configuração e operação que uma stack TiTiler/Martin/pygeoapi |
| Apache Superset | Excelente para BI, mas não é necessário para um dashboard geoespacial já construído em React |
| Grafana | Útil para infraestrutura e métricas, não para decisões operacionais florestais |
| Celery | Potente, porém mais complexo para o estágio atual que RQ/Redis |
| SNAPPY/SNAP | Adequado a processamento científico de alta complexidade, mas desnecessário para NDVI/NDMI Sentinel-2 básicos |
| Orfeo ToolBox | Relevante para pipelines avançados de classificação; excede o objetivo e custo operacional atuais |
| STAC-FastAPI/PGSTAC completo | Pode ser uma evolução futura do catálogo local, mas duplicaria o processamento já controlado pelo Curupira |

---

## 12. Arquitetura alvo integrada

```text
Frontend React
  |-- MapLibre GL JS
  |-- Dashboard Leaflet/MapLibre
  +-- Evidências de campo

FastAPI Backend
  |-- Casos de uso existentes
  |-- RQ para jobs
  |-- TiTiler para rasters COG
  |-- pygeoapi/pg_featureserv para APIs OGC
  +-- Open-Meteo adapter

Workers RQ
  |-- STAC Copernicus
  |-- Rasterio/GDAL
  |-- máscaras SCL
  |-- NDVI/NDMI
  |-- estatísticas zonais
  +-- PDF e PMTiles

PostgreSQL/PostGIS
  |-- propriedades e talhões
  |-- métricas
  |-- alertas
  |-- auditoria
  +-- views autorizadas

Martin
  +-- MVT a partir de views PostGIS

Armazenamento de objetos
  |-- COG
  |-- PMTiles
  +-- PDFs/evidências

Integração especializada opcional
  |-- QGIS desktop
  +-- QField/QFieldCloud
```

---

## 13. Plano de adoção por complexidade

### Primeiro

1. RQ + Redis.
2. Open-Meteo.
3. COG persistente de NDVI/NDMI.
4. TiTiler.
5. Martin para talhões e alertas.

### Segundo

1. MapLibre GL JS no dashboard.
2. PMTiles para exportações/snapshots.
3. Comparação temporal.
4. Estatísticas zonais.
5. GeoPackage.

### Terceiro

1. pygeoapi.
2. QField.
3. WFS-T controlado.
4. WMTS/WCS conforme demanda.

A regra de adoção deve ser: adicionar uma ferramenta apenas quando ela substituir
uma implementação que seria maior, manter os dados no PostGIS ou nos padrões
abertos e não exigir que o gestor troque de aplicação para executar uma tarefa
operacional.
