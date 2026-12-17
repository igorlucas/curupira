# Projeto Curupira

Sistema de monitoramento inteligente para **silvicultura**, combinando sensoriamento remoto (**Sentinel-2 / Copernicus**) e **Inteligência Artificial** para transformar dados de satélite em decisões rápidas no campo.

> A documentação de negócios, planejamento e modelagem do projeto está em [`docs/README.md`](docs/README.md). O deploy no Render está em [`docs/engenharia/09-operacoes-render.md`](docs/engenharia/09-operacoes-render.md).

## Stack Tecnológica

- **Backend:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL + PostGIS
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Leaflet
- **Qualidade:** `ruff`, `pytest` (unitário, integração e BDD), `vitest`, `tsc`
- **Infraestrutura:** Docker & Docker Compose

## Estrutura do Repositório

```text
curupira/
├── backend/          # API FastAPI, casos de uso, modelos e migrações Alembic
├── frontend/         # Aplicação web React + Vite + Leaflet
├── docs/             # Documentação de negócios, planejamento e engenharia
├── docker-compose.yml
├── .env.example
└── CONTRIBUTING.md
```

## Configuração do Ambiente

### 1. Variáveis de Ambiente

Copie o arquivo de exemplo na raiz do projeto:

```bash
cp .env.example .env
```

> **Nota:** O arquivo `.env` é necessário apenas na sua máquina local e **não deve ser comitado** (ele já está listado no `.gitignore`). O `.env.example` contém apenas valores fictícios de exemplo para referência.

Principais variáveis (já preenchidas com valores padrão para desenvolvimento local em `.env.example`):

- `DATABASE_URL`: string de conexão PostgreSQL/PostGIS
- `JWT_SECRET_KEY`: chave para assinatura de tokens JWT (mínimo recomendado de 32 caracteres)
- `CORS_ORIGINS`: origens permitidas pelo backend
- `VITE_API_BASE_URL`: URL base da API consumida pelo frontend

---

### 2. Executar com Docker Compose (Recomendado)

Suba toda a stack (PostgreSQL/PostGIS, Backend e Frontend):

```bash
docker compose up -d --build
```

Na primeira inicialização e depois de alterações no esquema, o Compose executa
`alembic upgrade head` em um serviço one-shot antes de iniciar o backend. O backend
só inicia após a migration terminar com sucesso. Reinicializações são seguras: o
Alembic ignora revisions já aplicadas.

```bash
docker compose ps
docker compose logs migrations
```

Se uma migration falhar, o serviço `migrations` termina com erro e o backend não
entra em execução. Consulte a causa com `docker compose logs migrations` e corrija
a migration antes de tentar novamente.

Serviços disponíveis:
- **Frontend:** `http://localhost:3001` (configurável via `FRONTEND_PORT`)
- **Backend (API / Docs):** `http://localhost:8000` (`http://localhost:8000/docs`)
- **PostgreSQL + PostGIS:** `localhost:5432`

#### Migrations em produção

O serviço de migration não assume que migrations podem ser aplicadas automaticamente
em produção. Com `APP_ENV=production`, ele falha de forma visível, a menos que
`ALLOW_PRODUCTION_MIGRATIONS=true` seja informado explicitamente após revisão da
alteração. Para aplicar manualmente e registrar a mudança operacional:

```bash
docker compose run --rm -e ALLOW_PRODUCTION_MIGRATIONS=true migrations
ALLOW_PRODUCTION_MIGRATIONS=true docker compose up -d --build backend frontend
```

Não mantenha `ALLOW_PRODUCTION_MIGRATIONS=true` como padrão no `.env` de produção.

Para criar o primeiro administrador em desenvolvimento, configure no `.env` local (não versionado):

```bash
BOOTSTRAP_ADMIN_EMAIL=seu-email@exemplo.com
BOOTSTRAP_ADMIN_PASSWORD=uma-senha-local
BOOTSTRAP_ADMIN_NAME=Administrador Curupira
```

Com a stack em execução, rode o seed explicitamente:

```bash
docker compose run --rm admin-seed
```

O comando cria a conta com senha armazenada em Argon2; se o e-mail já existir, apenas promove a conta e preserva a senha. Ele só funciona com `APP_ENV=development` e não roda automaticamente ao iniciar a API. Não use credenciais de desenvolvimento em ambientes compartilhados ou de produção.

Para encerrar os containers:

```bash
docker compose down
```

---

### 3. Executar Localmente (Sem Docker para App)

Você ainda pode subir apenas o banco via Docker:

```bash
docker compose up -d postgres
```

#### Backend

Use Python 3.12, a mesma versão usada pela CI e pela imagem Docker.

```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

As migrations devem ser aplicadas antes de iniciar a API. Para criar o primeiro administrador
nesse fluxo local, configure `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` e,
opcionalmente, `BOOTSTRAP_ADMIN_NAME` no `.env` da raiz do projeto e execute explicitamente,
a partir de `backend/`:

```bash
python -m app.cli seed-admin
```

O comando só é permitido com `APP_ENV=development`; ele não é executado ao iniciar a API.
Uma nova execução não altera uma conta que já seja administradora e, se o e-mail pertencer
a um usuário existente, promove a conta sem substituir a senha.

#### Frontend

```bash
cd frontend
npm ci
npm run dev
```

O servidor de desenvolvimento Vite ficará disponível em `http://localhost:5173`.

## Deploy

A produção está no Render: PostgreSQL, Web Service da API e Static Site do
frontend. O procedimento e os endereços desta subida estão em
[Operações no Render](docs/engenharia/09-operacoes-render.md).

O GitHub Actions corre lint e testes. Não publica no Coolify. O job de deploy
só existe para um servidor próprio futuro e fica inativo enquanto a variable
`COOLIFY_DEPLOY` não for `true`. Não cries essa variable enquanto o endereço
público for o do Render.

`docker-compose.production.yml` e `.env.coolify.example` servem a esse servidor
próprio. Não são o ambiente que está no ar. O Compose não publica a porta do
PostgreSQL e corre as migrations Alembic antes da API.

Requisitos de segurança e backup estão no
[guia de segurança e deploy](docs/engenharia/07-seguranca-lgpd-deploy.md).
O passo a passo do computador doméstico está no
[guia do servidor caseiro com Coolify](docs/engenharia/08-servidor-caseiro-coolify.md).

## Testes e Qualidade

### Backend

Para validar migrations e PostGIS com o mesmo banco usado pela CI:

```bash
docker compose up -d postgres
cd backend
DATABASE_URL=postgresql+psycopg://curupira:curupira@localhost:5432/curupira alembic upgrade head
pytest -v
```

```bash
cd backend
ruff check .
pytest -v
```

### Frontend

```bash
cd frontend
npm run lint
npm test
npm run build
```

A CI usa Node 22. Se o `npm` falhar com `Invalid Version:` numa versão mais recente, use Node 22 e volte a correr `npm ci` em `frontend/`.

## Contribuição

Consulte o [Guia de Contribuição (`CONTRIBUTING.md`)](CONTRIBUTING.md) para detalhes sobre o fluxo de trabalho (GitHub Flow), criação de branches e abertura de Pull Requests.
