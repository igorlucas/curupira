# Servidor doméstico com Coolify

Este guia é uma alternativa futura. A produção atual é o Render, descrita em
[09 - Operações no Render](09-operacoes-render.md). Não publiques os mesmos
dados nos dois sítios. Enquanto o endereço público for o do Render, não cries
a variable `COOLIFY_DEPLOY` no GitHub.

O guia usa um computador com Ubuntu ou Debian como servidor próprio. A
primeira etapa mantém os testes na rede local; a exposição pública acontece
somente depois da aplicação e do Coolify estarem funcionando, e somente se
este passar a ser o único ambiente de produção.

## 1. Preparar o computador

### WSL2 no Windows 11

Como o Ubuntu está rodando via WSL2, não instale Docker Engine separadamente.
Use Docker Desktop no Windows com integração habilitada para a distribuição
`Ubuntu`.

Opcionalmente, copie `%USERPROFILE%\\.wslconfig.curupira.example` para
`%USERPROFILE%\\.wslconfig` e reinicie o WSL para usar rede espelhada:

```powershell
wsl --shutdown
wsl
```

O modo espelhado melhora o acesso da rede local, mas ainda pode exigir regras
do firewall do Windows. O encaminhamento das portas 80 e 443 pode ser feito
com o script deste repositório:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\prepare-wsl-portproxy.ps1 -Distro "Ubuntu"
```

O script deve ser executado como Administrador no Windows. Ele obtém o IP atual
do WSL e escuta só no IPv4 local da máquina, não em todas as interfaces. A regra
de firewall aceita tráfego apenas de `LocalSubnet`. Para outro endereço, use
`-ListenAddress` e `-RemoteAddress`. O IP do WSL pode mudar depois de
reinicialização ou suspensão. Execute o script novamente quando isso acontecer.

Não encaminhe a porta 22 publicamente. A porta SSH pode ser usada apenas pela
rede local enquanto o servidor estiver em configuração.

Valide a integração no Ubuntu:

```bash
docker info
docker compose version
```

No computador servidor:

```bash
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/igorlucas/curupira.git
cd curupira
sudo bash scripts/prepare-home-server.sh
```

Depois, reinicie a sessão SSH ou execute `newgrp docker`.

Valide o Docker:

```bash
docker info
docker compose version
```

## 2. Configurar acesso remoto seguro

O acesso administrativo deve começar pela rede local. Gere uma chave SSH no
computador usado para administração e copie a chave pública para o servidor:

```bash
ssh-keygen -t ed25519
ssh-copy-id usuario@IP_LOCAL_DO_SERVIDOR
```

No servidor, mantenha o SSH habilitado apenas com chave e desative a senha:

```bash
sudoedit /etc/ssh/sshd_config.d/99-curupira.conf
```

Conteúdo:

```text
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```

Valide e recarregue:

```bash
sudo sshd -t
sudo systemctl reload ssh
```

Não abra a porta SSH 22 no roteador. Ela não precisa ser pública para instalar
e operar o Coolify inicialmente.

## 3. Instalar o Coolify

Instale na rede local antes de publicar a aplicação:

```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash
```

O instalador pode solicitar reinicialização do sistema ou das regras de rede.
Após concluir, acesse o painel localmente usando o endereço informado pelo
instalador. Para evitar acesso direto pela rede, use um túnel SSH:

```bash
ssh -L 8000:127.0.0.1:8000 usuario@IP_LOCAL_DO_SERVIDOR
```

Depois acesse `http://127.0.0.1:8000` no computador administrador.

## 4. Testar a aplicação no servidor

Para o primeiro teste na rede local ou no WSL, use o override que publica
somente para loopback:

```bash
cp .env.coolify.example .env.home
openssl rand -hex 32
```

Substitua `replace-with-a-random-secret-of-at-least-32-characters` e
`replace-with-a-strong-unique-password` no `.env.home`, mantenha a URL da API
como `http://127.0.0.1:8000` e o CORS como `http://127.0.0.1:3001`, depois:

```bash
docker compose \
  -f docker-compose.production.yml \
  -f docker-compose.home.yml \
  --env-file .env.home \
  up -d --build
```

No Coolify:

1. Crie uma aplicação Docker Compose.
2. Conecte o repositório `igorlucas/curupira`.
3. Selecione `docker-compose.production.yml`.
4. Use uma cópia de `.env.coolify.example` como base das variáveis.
   O build de produção grava `git rev-parse HEAD` em `/version.txt`.
5. Gere uma chave JWT com pelo menos 32 caracteres.
6. Gere uma senha forte e única para o PostgreSQL.
7. Configure temporariamente nomes locais ou IPs internos antes de criar
   domínios públicos.

Não exponha a porta `5432`. Ela permanece somente na rede interna do Compose.

Teste diretamente no servidor:

```bash
curl http://127.0.0.1:8000/api/v1/health
docker compose -f docker-compose.production.yml ps
```

O health check deve retornar `"status":"ok"`.

## 5. Preparar domínio e publicação

Quando o teste local estiver aprovado:

1. Contrate ou registre um domínio.
2. Crie `app.seu-dominio` apontando para o IP público fixo.
3. Crie `api.seu-dominio` apontando para o mesmo IP público.
4. Configure os clientes de administração como registros DNS do tipo A.
5. No roteador, encaminhe somente TCP 80 e 443 para o servidor.
6. Configure reserva DHCP ou IP estático na rede local.
7. Configure os domínios no Coolify:
   - Frontend: serviço `frontend`, porta interna `80`.
   - Backend: serviço `backend`, porta interna `8000`.
8. Ative HTTPS automático e teste os dois domínios.

Se o provedor de internet bloquear portas 80/443 ou SMTP, outro tipo de
conectividade poderá ser necessário. O endereço público e o DNS não devem ser
atribuídos apenas por suposição: confirme ambos no roteador e pelo provedor.

## 6. Publicar pelo GitHub Actions

Não executes esta secção enquanto a produção estiver no Render. Ela substitui
o Render; não corre em paralelo.

Quando este servidor for o único ambiente público:

1. Crie o GitHub Environment `production`.
2. Cadastre `COOLIFY_WEBHOOK_URL`, `COOLIFY_APP_URL` e `COOLIFY_API_URL`.
3. Crie a variable `COOLIFY_DEPLOY` com o valor `true`.
4. Faça push na `dev`. O job de deploy só dispara nessa branch.
5. Confirme que backend, frontend e Compose passaram no CI.
6. Confirme que o webhook acionou o deploy no Coolify e que `/version.txt`
   devolve o SHA do checkout que o Coolify construiu.
7. Teste `/api/v1/health` e o frontend no domínio público.

## 7. Operação mínima

Backups:

```bash
docker compose -f docker-compose.production.yml exec -T postgres \
  pg_dump -U curupira -d curupira -Fc > curupira-$(date +%F).dump
```

Guarde cópias fora do servidor e teste a restauração periodicamente.

Manutenção:

```bash
sudo apt-get update
sudo apt-get upgrade -y
docker system prune
```

Antes de executar `docker system prune`, confirme quais volumes e imagens são
necessários. Não use `docker system prune --volumes`.
