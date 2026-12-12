# Projeto Curupira

Sistema de monitoramento inteligente para **silvicultura**, combinando sensoriamento remoto (**Sentinel-2 / Copernicus**) e **Inteligência Artificial** para transformar dados de satélite em decisões rápidas no campo.

> A documentação de negócios, planejamento e modelagem do projeto está em [`docs/README.md`](docs/README.md).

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

Na primeira inicialização e após alterações no esquema do banco, aplique as migrations:

```bash
docker compose exec backend alembic upgrade head
```

Serviços disponíveis:
- **Frontend:** `http://localhost:3001` (configurável via `FRONTEND_PORT`)
- **Backend (API / Docs):** `http://localhost:8000` (`http://localhost:8000/docs`)
- **PostgreSQL + PostGIS:** `localhost:5432`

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

## Deploy com Coolify

Para produção, use `docker-compose.production.yml` e configure as variáveis
descritas em `.env.coolify.example`.

O Compose de produção não publica a porta do PostgreSQL e executa as migrações
Alembic antes da inicialização do backend. Configure o frontend em uma porta
interna `80` e a API em `8000`, ambos atrás dos domínios HTTPS gerenciados pelo
Coolify.

O workflow [.github/workflows/ci.yml](/workspaces/curupira/.github/workflows/ci.yml)
dispara o deploy após testes aprovados em pushes na `main`. Configure no GitHub
Environment `production` os secrets `COOLIFY_WEBHOOK_URL`, `COOLIFY_APP_URL` e
`COOLIFY_API_URL`.

Consulte o [guia de segurança e deploy](docs/engenharia/07-seguranca-lgpd-deploy.md)
para operação, backups e requisitos de produção.

Para transformar um computador doméstico em servidor, siga o
[guia do servidor caseiro com Coolify](docs/engenharia/08-servidor-caseiro-coolify.md).

## Testes e Qualidade

### Backend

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

## Contribuição

Consulte o [Guia de Contribuição (`CONTRIBUTING.md`)](CONTRIBUTING.md) para detalhes sobre o fluxo de trabalho (GitHub Flow), criação de branches e abertura de Pull Requests.
