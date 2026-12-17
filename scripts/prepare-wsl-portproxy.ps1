param(
    [string]$Distro = "Ubuntu",
    [string[]]$Ports = @(80, 443)
)

$ErrorActionPreference = "Stop"

$principal = New-Object Security.Principal.WindowsPrincipal(
    [Security.Principal.WindowsIdentity]::GetCurrent()
)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Execute este script no Windows como Administrador."
}

$wslIpOutput = wsl -d $Distro -e sh -lc "hostname -I | awk '{print `$1}'"
if ($LASTEXITCODE -ne 0) {
    throw "Nao foi possivel obter o IP da distribuicao WSL '$Distro'."
}

$wslIp = ($wslIpOutput | Select-Object -First 1).Trim()
if (-not $wslIp) {
    throw "A distribuicao WSL nao retornou um IP."
}

foreach ($port in $Ports) {
    netsh interface portproxy delete v4tov4 `
        listenaddress=0.0.0.0 listenport=$port *> $null

    netsh interface portproxy add v4tov4 `
        listenaddress=0.0.0.0 listenport=$port `
        connectaddress=$wslIp connectport=$port

    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao encaminhar a porta $port."
    }
}

$ruleName = "Curupira Coolify HTTP HTTPS"
$existingRule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
if ($existingRule) {
    Remove-NetFirewallRule -DisplayName $ruleName
}

New-NetFirewallRule `
    -DisplayName $ruleName `
    -Direction Inbound `
    -Protocol TCP `
    -LocalPort ($Ports -join ",") `
    -Action Allow | Out-Null

Write-Host "Port proxy configurado:"
netsh interface portproxy show v4tov4
Write-Host "IP atual do WSL: $wslIp"
