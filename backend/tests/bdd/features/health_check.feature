# language: pt
Funcionalidade: Diagnóstico operacional do backend Curupira
  Como operador ou pipeline de CI
  Quero verificar a disponibilidade da API e da extensão PostGIS
  Para garantir que o ambiente base está pronto para uso

  Cenário: API e PostGIS operacionais
    Dado que o banco PostgreSQL com PostGIS está acessível
    Quando solicito a verificação de saúde da API
    Então o status retornado deve ser "ok"

  Cenário: Banco inacessível retorna estado degradado
    Dado que o banco PostgreSQL está inacessível
    Quando solicito a verificação de saúde da API
    Então o status retornado deve ser "degraded"
