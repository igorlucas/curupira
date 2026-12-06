# language: pt
Funcionalidade: Autenticação e Direitos de Privacidade (LGPD)
  Como titular de dados na plataforma Curupira
  Quero me cadastrar com aceite explícito da LGPD, autenticar via JWT e gerenciar meus dados
  Para ter segurança jurídica e controle sobre minhas informações

  Cenário: Cadastro bloqueado sem consentimento LGPD
    Dado que a API de autenticação está disponível
    Quando tento me cadastrar sem aceitar a política de privacidade
    Então o cadastro deve ser recusado com código 422

  Cenário: Exportação e exclusão de conta pelo titular autenticado
    Dado que sou um usuário cadastrado com consentimento LGPD e autenticado
    Quando solicito a exportação dos meus dados pessoais
    Então recebo meus dados cadastrais com código 200
    Quando solicito a exclusão da minha conta
    Então a exclusão é concluída com código 204
