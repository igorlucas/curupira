# Guia de Contribuição — Projeto Curupira

Seguimos **GitHub Flow**, práticas de **XP** e princípios **SOLID** conforme detalhado em [04-construcao-plano-execucao.md](docs/engenharia/04-construcao-plano-execucao.md).

## Fluxo de Trabalho (GitHub Flow + GitHub Projects)

1. Escolha uma issue na coluna `Ready` do **GitHub Projects** e mova para `In Progress` (respeitando limite de WIP).
2. Crie uma branch atualizada a partir de `main`:
   - `feat/issue-<num>-<descricao-curta>`
   - `fix/issue-<num>-<descricao-curta>`
   - `docs/issue-<num>-<descricao-curta>`
   - `chore/issue-<num>-<descricao-curta>`
3. Desenvolva com foco na issue, escrevendo testes automatizados e respeitando a separação em camadas (`domain`, `application`, `infrastructure`, `presentation`).
4. Faça commits claros (ex.: `feat(geo): adiciona parser kml (#4)`).
5. Abra um Pull Request para `main` preenchendo o template e referenciando `Closes #<num>`.
6. Após CI verde e revisão, faça merge para `main` e remova a branch.
