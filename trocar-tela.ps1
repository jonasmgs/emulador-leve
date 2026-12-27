# Emulador Leve - trocar o tamanho da tela (simular outros celulares)
# So muda tamanho e densidade da tela. Continua leve: mesmos 2 GB de RAM.
# Uso: clica no atalho "Trocar Tela do Emulador" e escolhe o numero,
# ou roda:  powershell -File trocar-tela.ps1 -Perfil pequeno
param([string]$Perfil = '')

$Perfis = [ordered]@{
    'pequeno'    = @{ Nome = 'Pequeno (celular simples, 360x640)';      Tamanho = '720x1280';  Densidade = 320 }
    'medio'      = @{ Nome = 'Medio (celular comum)';                   Tamanho = '1080x1920'; Densidade = 420 }
    'poco'       = @{ Nome = 'POCO X7 Pro';                             Tamanho = '1220x2712'; Densidade = 480 }
    'grande'     = @{ Nome = 'Grande (topo de linha Android)';          Tamanho = '1440x3120'; Densidade = 560 }
    'tablet'     = @{ Nome = 'Tablet Android';                          Tamanho = '1600x2560'; Densidade = 320 }
    'iphone-se'  = @{ Nome = 'iPhone SE (so a tela; continua Android)'; Tamanho = '750x1334';  Densidade = 326 }
    'iphone'     = @{ Nome = 'iPhone 14/15 (so a tela)';                Tamanho = '1179x2556'; Densidade = 460 }
    'iphone-max' = @{ Nome = 'iPhone Pro Max (so a tela)';              Tamanho = '1290x2796'; Densidade = 460 }
    'ipad'       = @{ Nome = 'iPad (so a tela)';                        Tamanho = '1640x2360'; Densidade = 264 }
    'padrao'     = @{ Nome = 'Padrao (volta ao normal)';                Tamanho = 'reset';     Densidade = 0 }
}

# Acha o adb: ao lado deste script, na pasta do Emulador Leve ou no PC do Jonas
$Candidatos = @(
    (Join-Path $PSScriptRoot 'android-sdk\platform-tools\adb.exe'),
    (Join-Path $env:USERPROFILE 'EmuladorLeve\android-sdk\platform-tools\adb.exe'),
    'D:\ferramentas\platform-tools\adb.exe',
    'D:\ferramentas\android-sdk\platform-tools\adb.exe'
)
$adb = $Candidatos | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $adb) {
    Write-Host 'Nao achei o adb. Instala o Emulador Leve primeiro.' -ForegroundColor Red
    Read-Host 'Aperta Enter para fechar'; exit 1
}

$aparelhos = & $adb devices | Select-String 'device$'
if (-not $aparelhos) {
    Write-Host 'O emulador nao esta ligado. Abre o Emulador Leve, espera ligar e tenta de novo.' -ForegroundColor Yellow
    Read-Host 'Aperta Enter para fechar'; exit 1
}

if (-not $Perfil) {
    Write-Host '=== Trocar a tela do Emulador Leve ===' -ForegroundColor Cyan
    Write-Host 'Simula a tela de outro celular. So tamanho/densidade - continua leve.'
    Write-Host ''
    $i = 1
    foreach ($chave in $Perfis.Keys) {
        $p = $Perfis[$chave]
        if ($p.Tamanho -eq 'reset') { Write-Host (" {0,2}. {1}" -f $i, $p.Nome) }
        else { Write-Host (" {0,2}. {1} - {2} @{3}" -f $i, $p.Nome, $p.Tamanho, $p.Densidade) }
        $i++
    }
    Write-Host ''
    $escolha = Read-Host 'Digita o numero e aperta Enter'
    $chaves = @($Perfis.Keys)
    $n = 0
    if ([int]::TryParse($escolha, [ref]$n) -and $n -ge 1 -and $n -le $chaves.Count) {
        $Perfil = $chaves[$n - 1]
    } else {
        Write-Host 'Numero invalido.' -ForegroundColor Red
        Read-Host 'Aperta Enter para fechar'; exit 1
    }
}

$Perfil = $Perfil.ToLower()
if (-not $Perfis.Contains($Perfil)) {
    Write-Host "Perfil desconhecido: $Perfil" -ForegroundColor Red
    Write-Host ("Perfis: " + ($Perfis.Keys -join ', '))
    exit 1
}

$p = $Perfis[$Perfil]
if ($p.Tamanho -eq 'reset') {
    & $adb shell wm size reset | Out-Null
    & $adb shell wm density reset | Out-Null
} else {
    & $adb shell wm size $p.Tamanho | Out-Null
    & $adb shell wm density $p.Densidade | Out-Null
}

Write-Host ''
Write-Host ("Tela agora: " + $p.Nome) -ForegroundColor Green
& $adb shell wm size
& $adb shell wm density
Write-Host 'Para voltar ao normal, escolhe o perfil Padrao.'
if ($args -notcontains '-SemPausa') { Read-Host 'Aperta Enter para fechar' }
