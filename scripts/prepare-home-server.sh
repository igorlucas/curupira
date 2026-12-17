#!/usr/bin/env bash

set -euo pipefail

run_privileged() {
  if [[ "${EUID}" -eq 0 ]]; then
    "$@"
  else
    sudo "$@"
  fi
}

if [[ ! -r /etc/os-release ]]; then
  echo "Nao foi possivel identificar o sistema operacional." >&2
  exit 1
fi

source /etc/os-release
if [[ "${ID}" != "ubuntu" && "${ID}" != "debian" ]]; then
  echo "Este script suporta Ubuntu ou Debian. Sistema detectado: ${PRETTY_NAME:-$ID}" >&2
  exit 1
fi

echo "Atualizando o sistema..."
run_privileged apt-get update
run_privileged apt-get upgrade -y
run_privileged apt-get install -y ca-certificates curl gnupg git

IS_WSL=false
if grep -qiE "(microsoft|wsl)" /proc/sys/kernel/osrelease 2>/dev/null; then
  IS_WSL=true
fi

if [[ "${IS_WSL}" == "true" ]]; then
  echo "Ambiente WSL detectado."
  echo "Docker Engine nao sera instalado dentro do WSL."
  echo "Use Docker Desktop no Windows e confirme com: docker info"
else
  run_privileged apt-get install -y openssh-server ufw fail2ban

  echo "Configurando firewall..."
  run_privileged ufw allow OpenSSH
  run_privileged ufw allow 80/tcp
  run_privileged ufw allow 443/tcp
  run_privileged ufw --force enable

  echo "Configurando o fail2ban..."
  run_privileged systemctl enable --now fail2ban

  if ! command -v docker >/dev/null 2>&1; then
    echo "Instalando Docker..."
    DISTRO_ID="${ID}"
    if [[ "${DISTRO_ID}" == "ubuntu" || "${DISTRO_ID}" == "debian" ]]; then
      run_privileged install -m 0755 -d /etc/apt/keyrings
      curl -fsSL "https://download.docker.com/linux/${DISTRO_ID}/gpg" |
        run_privileged gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg
      run_privileged chmod a+r /etc/apt/keyrings/docker.gpg

      . /etc/os-release
      echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/${DISTRO_ID} ${VERSION_CODENAME} stable" |
        run_privileged tee /etc/apt/sources.list.d/docker.list >/dev/null

      run_privileged apt-get update
      run_privileged apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    fi
  fi

  run_privileged systemctl enable --now docker

  if [[ "${EUID}" -ne 0 ]]; then
    run_privileged usermod -aG docker "${USER}"
  fi

  echo
  echo "Preparacao concluida."
  echo "Reinicie a sessao ou execute 'newgrp docker' antes de usar Docker sem sudo."
  echo "O firewall permite SSH, HTTP (80) e HTTPS (443)."
fi
