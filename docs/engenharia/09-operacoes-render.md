# Operações no Render

Este é o ambiente de produção. O Compose do Coolify e o job de deploy no
GitHub Actions não publicam aqui e ficam desligados.

O Render não executa `docker-compose.yml`. O deploy usa três recursos no mesmo ambiente: PostgreSQL, um Web Service para a API e um Static Site para o frontend.

Nesta subida os endereços ficaram:

| Recurso | URL |
| --- | --- |
| API | `https://curupira-1kei.onrender.com` |
| Frontend | `https://curupira-1.onrender.com` |

Os hostnames mudam se os serviços forem recriados. No procedimento abaixo, troca-os pelos endereços que o Render mostrar.

## 1. PostgreSQL

Cria uma base PostgreSQL no Render. Guarda duas URLs do painel:

- **Internal Database URL**, para o Web Service.
- **External Database URL**, para o PC. O hostname externo termina em `-a.<região>-postgres.render.com`.

A app usa o driver `psycopg` e SSL. A URL do painel vem como `postgresql://`. Grava-a assim:

```text
postgresql+psycopg://UTILIZADOR:SENHA@HOST:5432/curupira?sslmode=require
```

No DBeaver, liga por host com a URL externa:

| Campo | Valor |
| --- | --- |
| Host | hostname externo |
| Port | `5432` |
| Database | `curupira` |
| Username | utilizador da URL externa |
| SSL mode | `require` |

Não uses túnel SSH.

## 2. Web Service da API

Repositório `igorlucas/curupira`, branch `dev`, runtime Docker. O Web Service e o Static Site usam essa branch. A troca é feita no painel do Render; o repositório não altera a branch do serviço.

| Campo | Valor |
| --- | --- |
| Dockerfile Path | `backend/Dockerfile` |
| Docker Build Context Directory | `backend` |

Variáveis neste passo:

| Variável | Valor |
| --- | --- |
| `APP_ENV` | `development` |
| `DATABASE_URL` | URL interna, no formato `postgresql+psycopg://…?sslmode=require` |
| `JWT_SECRET_KEY` | segredo próprio |

Fora de `development` e `test`, a API recusa uma `JWT_SECRET_KEY` padrão ou com menos de 32 caracteres.

Copia o URL público do serviço. É o valor de `VITE_API_BASE_URL` no passo seguinte. `CORS_ORIGINS` fica para depois do site existir.

No plano gratuito a API adormece sem pedidos. O primeiro pedido seguinte espera o processo acordar.

## 3. Static Site do frontend

| Campo | Valor |
| --- | --- |
| Root Directory | `frontend` |
| Build Command | `npm install && npm run build` |
| Publish Directory | `dist` |
| `VITE_API_BASE_URL` | URL público da API, sem barra no fim |

`VITE_API_BASE_URL` entra no JavaScript no build. Se a mudares, faz um novo deploy do site.

O bundle publicado, em `/assets/index-*.js`, contém o hostname da API. Copia o URL público do site. É a origem do passo seguinte.

## 4. CORS

No Web Service, define `CORS_ORIGINS` com o URL que o Render atribuiu ao Static Site, sem barra no fim. Nesta subida:

```text
https://curupira-1.onrender.com
```

Guardar a variável reinicia a API.

## 5. Migrações

O plano gratuito não abre o Shell do serviço. As migrações correm no PC, na imagem do backend, contra a URL externa.

Na raiz do repositório, define a URL na sessão e passa só o nome da variável. A senha não entra no argumento do `docker compose`.

```powershell
$env:DATABASE_URL = "postgresql+psycopg://UTILIZADOR:SENHA@HOST-EXTERNO:5432/curupira?sslmode=require"
docker compose run --rm --no-deps -e DATABASE_URL backend python -m alembic upgrade head
```

`-e DATABASE_URL` sem valor entrega ao contentor a variável da sessão. `--no-deps` não sobe o Postgres do Compose.

A revisão `0002` cria a extensão PostGIS. No fim, o schema `public` tem `alembic_version`, `users`, `access_requests`, `properties`, `plots` e as restantes tabelas.

Confirmação, depois deste passo: `GET /health` devolve `status: ok`, `database.connected: true` e `postgis_enabled: true`.

## 6. Primeiro administrador

Não há seed de administrador. A solicitação de acesso não cria utilizador.

Cria a conta na API pública. A senha tem pelo menos 8 caracteres.

```powershell
$body = @{
  name = "Curupira"
  email = "admin@curupira.com"
  password = "SENHA-COM-8-OU-MAIS"
  lgpd_consent = $true
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri "https://curupira-1kei.onrender.com/api/v1/auth/register" -ContentType "application/json" -Body $body
```

A resposta traz `role: user`. Promove o email com a mesma `$env:DATABASE_URL` das migrações:

```powershell
docker compose run --rm --no-deps -e DATABASE_URL backend python -m app.cli promote-admin admin@curupira.com
```

A saída é `Usuário admin@curupira.com promovido a admin.` O login no site usa o email e a senha do `register`.

## Plano gratuito

- A API adormece sem tráfego. O site estático não adormece.
- A base gratuita expira cerca de 30 dias após a criação.
- Não há Shell. Migrações e `promote-admin` correm a partir do PC, como acima.
