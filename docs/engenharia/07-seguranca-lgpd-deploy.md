# Revisão de Segurança, Checklist LGPD e Guia de Deploy (Issue #16)

## 1. Revisão de Segurança

- **Segredos e JWT (`settings.py`)**: fora de `development`/`test`, a aplicação bloqueia inicialização com `JWT_SECRET_KEY` padrão ou menor que 32 caracteres.
- **Isolamento por Proprietário (Multi-tenant)**: todos os endpoints de propriedades, talhões, alertas, dashboard e exportação PDF filtram explicitamente `PropertyModel.user_id == user_id`.
- **Trilha de Auditoria (`AUDIT_LOG`)**: ações sensíveis de autenticação, privacidade e gestão ficam registradas em `audit_logs`.
- **Zero PII em IA Externa**: `build_grounded_payload` e `DeterministicExecutiveTextGenerator` não enviam nem expõem `email`, `cpf`, `telefone`, `property_name` ou `alerts[].message` ao provedor LLM.
- **Headers de Segurança (Proxy Reverso em Produção)**: configurar `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` e `Referrer-Policy: strict-origin-when-cross-origin` com TLS 1.2+ (Let's Encrypt).

---

## 2. Checklist LGPD

- [x] **Coleta mínima e finalidade**: apenas dados cadastrais essenciais e geometrias das propriedades.
- [x] **Isolamento e controle de acesso**: cada usuário acessa apenas seus próprios recursos (e solicitações de acesso exigem aprovação administrativa).
- [x] **Exportação de dados do titular**: `GET /api/v1/privacy/export` retorna os dados do titular em formato portável.
- [x] **Exclusão completa da conta**: `DELETE /api/v1/privacy/account` remove a conta e cascateia propriedades, talhões, métricas, alertas e relatórios.
- [x] **Minimização em serviços externos**: zero PII enviado ao catálogo Copernicus STAC (apenas geometria/data) e ao adaptador LLM (apenas métricas numéricas).

---

## 3. Guia de Deploy em VPS Única de Baixo Custo (Open Source)

### Requisitos Mínimos
- **VPS**: 2 vCPU, 2–4 GB RAM, 20 GB SSD (ex.: Hetzner, DigitalOcean, Oracle Cloud ou Contabo).
- **SO**: Ubuntu 24.04 LTS com **Docker** e **Docker Compose** instalados.

### Passo a Passo
1. **Clonar repositório e configurar `.env`**:
   ```bash
   git clone https://github.com/igorlucas/curupira.git
   cd curupira
   cp .env.example .env
   ```
   Ajustar no `.env`:
   - `APP_ENV=production`
   - `POSTGRES_PASSWORD=<senha-forte-unica>` (e atualizar `DATABASE_URL` com a mesma senha)
   - `JWT_SECRET_KEY=<chave-aleatoria-min-32-chars>`
   - `CORS_ORIGINS=https://seu-dominio.com.br`
   - `VITE_API_BASE_URL=https://api.seu-dominio.com.br`

   > **Importante (Exposição do PostgreSQL):** em produção, remova `ports: ["5432:5432"]` do serviço `postgres` no `docker-compose.yml` (ou vincule apenas a `127.0.0.1:5432:5432` e bloqueie a porta `5432` no firewall UFW).

2. **Aplicar migrações explicitamente e subir a stack**:
   ```bash
   docker compose up -d --build postgres
   docker compose run --rm -e ALLOW_PRODUCTION_MIGRATIONS=true migrations
   ALLOW_PRODUCTION_MIGRATIONS=true docker compose up -d --build backend frontend
   ```

   O Compose local não aplica migrações automaticamente em produção: o serviço
   `migrations` exige `ALLOW_PRODUCTION_MIGRATIONS=true`. Use a variável apenas
   durante uma execução revisada e removível depois. Confirme o resultado antes de
   iniciar o backend.

3. **TLS/HTTPS automático e headers de segurança com Caddy**:
   ```caddyfile
   seu-dominio.com.br {
       header {
           Strict-Transport-Security "max-age=31536000; includeSubDomains"
           X-Content-Type-Options "nosniff"
           X-Frame-Options "DENY"
           Referrer-Policy "strict-origin-when-cross-origin"
       }
       reverse_proxy localhost:3001
   }
   api.seu-dominio.com.br {
       header {
           Strict-Transport-Security "max-age=31536000; includeSubDomains"
           X-Content-Type-Options "nosniff"
           X-Frame-Options "DENY"
           Referrer-Policy "strict-origin-when-cross-origin"
       }
       reverse_proxy localhost:8000
   }
   ```

### Deploy em produção

O ambiente público é o Render. Operação, URLs e variáveis estão em
[09 - Operações no Render](09-operacoes-render.md). Não mantenhas uma segunda
base de dados de produção no Coolify.

### Servidor próprio com Coolify

Esta opção fica documentada para uma troca futura. Não está ligada ao que o
Render publica. `docker-compose.production.yml` não publica PostgreSQL e faz a
API aguardar a conclusão das migrações Alembic.

1. Criar uma aplicação Docker Compose no Coolify apontando para o repositório.
2. Selecionar `docker-compose.production.yml` como arquivo de Compose.
3. Copiar `.env.coolify.example` para as variáveis de ambiente da aplicação.
4. Substituir todos os valores de exemplo por secrets reais.
5. Configurar os domínios:
   - `app.seu-dominio.com.br` apontando para a porta interna `80` do serviço `frontend`.
   - `api.seu-dominio.com.br` apontando para a porta interna `8000` do serviço `backend`.
6. Ativar TLS automático no Coolify.
7. Usar `/api/v1/health` como health check da API.

O nome de serviço `postgres` é resolvido pela rede interna do Docker Compose.
Não configure uma porta pública para PostgreSQL no Coolify.

#### CI/CD com GitHub Actions

O workflow `.github/workflows/ci.yml` executa lint e testes nos pull requests
e pushes. O job que chama o Coolify não corre na configuração atual: exige a
variable `COOLIFY_DEPLOY=true`. Deixa essa variable por criar enquanto a
produção estiver no Render.

Quando um servidor próprio passar a ser o único ambiente público, cria o
GitHub Environment `production` e os secrets:

- `COOLIFY_WEBHOOK_URL`: URL de deploy fornecida pelo serviço no Coolify.
- `COOLIFY_APP_URL`: URL HTTPS pública do frontend.
- `COOLIFY_API_URL`: URL HTTPS pública da API, sem barra final.

Só depois disso defines `COOLIFY_DEPLOY=true`. A autorização pode ser limitada
a revisores no GitHub Environment. O webhook é uma credencial e não deve
aparecer em logs ou commits.

Com a variable ligada, o job espera que `/version.txt` seja o SHA do commit
publicado e que `/api/v1/health` devolva `status: "ok"`.

#### Operação

Aplicar migrações manualmente, somente quando necessário:

```bash
docker compose -f docker-compose.production.yml run --rm migrations
```

Para instalar a aplicação em um computador doméstico com Ubuntu/Debian,
consulte o [guia do servidor caseiro com Coolify](08-servidor-caseiro-coolify.md).

Fazer backup do banco:

```bash
docker compose -f docker-compose.production.yml exec -T postgres \
  pg_dump -U curupira -d curupira -Fc > curupira-$(date +%F).dump
```

Restaurar em uma base vazia:

```bash
docker compose -f docker-compose.production.yml exec -T postgres \
  pg_restore -U curupira -d curupira --clean --if-exists --no-owner < curupira.dump
```

A restauração deve ser testada periodicamente em uma cópia separada. Backups,
certificados e o volume `curupira_pgdata` devem ser monitorados fora do VPS,
quando possível.
