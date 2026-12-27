# Emulador Leve - instalador
# Baixa as ferramentas oficiais do Google e cria o emulador Android "Leve".
# Pode rodar de novo: o que ja estiver instalado e reaproveitado.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Raiz = Join-Path $env:USERPROFILE 'EmuladorLeve'
$Sdk = Join-Path $Raiz 'android-sdk'
$AvdHome = Join-Path $env:USERPROFILE '.android\avd'
New-Item -ItemType Directory -Force -Path $Sdk, $AvdHome | Out-Null

Write-Host "=== Emulador Leve ===" -ForegroundColor Cyan
Write-Host "Instalando em: $Raiz"
Write-Host "Vai baixar cerca de 2 GB do Google (emulador + Android 11). Tenha paciencia."
Write-Host ""

# 1) Java (necessario para o sdkmanager do Google)
$java = Get-Command java -ErrorAction SilentlyContinue
if (-not $java) {
    $jdkDir = Join-Path $Raiz 'jdk'
    if (-not (Test-Path (Join-Path $jdkDir 'bin\java.exe'))) {
        Write-Host "Baixando Java portatil (Temurin 17)..."
        $jdkZip = Join-Path $env:TEMP 'temurin17.zip'
        Invoke-WebRequest 'https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jdk/hotspot/normal/eclipse' -OutFile $jdkZip
        $tmp = Join-Path $env:TEMP 'temurin17'
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        Expand-Archive $jdkZip -DestinationPath $tmp -Force
        $inner = Get-ChildItem $tmp -Directory | Select-Object -First 1
        if (Test-Path $jdkDir) { Remove-Item $jdkDir -Recurse -Force }
        Move-Item $inner.FullName $jdkDir
    }
    $env:JAVA_HOME = $jdkDir
    $env:Path = "$jdkDir\bin;$env:Path"
}

# 2) Ferramentas de linha de comando do Google
$sdkmanager = Join-Path $Sdk 'cmdline-tools\latest\bin\sdkmanager.bat'
if (-not (Test-Path $sdkmanager)) {
    Write-Host "Baixando ferramentas do Google..."
    $zip = Join-Path $env:TEMP 'commandlinetools-win.zip'
    Invoke-WebRequest 'https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip' -OutFile $zip
    $tmp = Join-Path $env:TEMP 'cmdline-tools-tmp'
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    Expand-Archive $zip -DestinationPath $tmp -Force
    $dest = Join-Path $Sdk 'cmdline-tools\latest'
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    Copy-Item (Join-Path $tmp 'cmdline-tools\*') $dest -Recurse -Force
}

# 3) Emulador + Android 11 (mesma imagem do Emulador Leve original)
Write-Host "Aceitando licencas do Google..."
1..20 | ForEach-Object { 'y' } | & $sdkmanager --sdk_root=$Sdk --licenses | Out-Null
Write-Host "Baixando emulador e Android 11 (parte demorada)..."
& $sdkmanager --sdk_root=$Sdk 'emulator' 'platform-tools' 'system-images;android-30;google_apis;x86_64'

# 4) Cria o aparelho virtual "Leve" (se ainda nao existir)
$avdmanager = Join-Path $Sdk 'cmdline-tools\latest\bin\avdmanager.bat'
$env:ANDROID_SDK_ROOT = $Sdk
$env:ANDROID_AVD_HOME = $AvdHome
if (-not (Test-Path (Join-Path $AvdHome 'Leve.ini'))) {
    Write-Host "Criando o aparelho virtual Leve..."
    'no' | & $avdmanager create avd -n Leve -k 'system-images;android-30;google_apis;x86_64' -d pixel_5 --force
    # Mesma tela do original: 1920x1080, densidade 320
    $config = Join-Path $AvdHome 'Leve.avd\config.ini'
    if (Test-Path $config) {
        $c = Get-Content $config
        $c = $c -replace '^hw\.lcd\.width.*', 'hw.lcd.width = 1920'
        $c = $c -replace '^hw\.lcd\.height.*', 'hw.lcd.height = 1080'
        $c = $c -replace '^hw\.lcd\.density.*', 'hw.lcd.density = 320'
        $c = $c -replace '^hw\.ramSize.*', 'hw.ramSize = 3072'
        Set-Content $config $c -Encoding ASCII
    }
}

# 5) Script de abrir + atalhos na area de trabalho
$abrir = Join-Path $Raiz 'abrir-emulador.ps1'
@"
`$env:ANDROID_SDK_ROOT = '$Sdk'
`$env:ANDROID_AVD_HOME = "`$env:USERPROFILE\.android\avd"
Start-Process '$Sdk\emulator\emulator.exe' -ArgumentList '-avd','Leve','-no-boot-anim','-no-snapshot','-gpu','host','-memory','2048','-cores','2'
"@ | Set-Content $abrir -Encoding ASCII

$desktop = [Environment]::GetFolderPath('Desktop')
$ws = New-Object -ComObject WScript.Shell
$atalho = $ws.CreateShortcut((Join-Path $desktop 'Emulador Leve.lnk'))
$atalho.TargetPath = 'powershell.exe'
$atalho.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$abrir`""
$atalho.WorkingDirectory = $Raiz
$atalho.Save()

$apks = Join-Path $Raiz 'APKs do Emulador'
New-Item -ItemType Directory -Force -Path $apks | Out-Null
$atalho2 = $ws.CreateShortcut((Join-Path $desktop 'APKs do Emulador.lnk'))
$atalho2.TargetPath = $apks
$atalho2.Save()

# Perfis de tela: simular outros celulares (so tamanho/densidade, continua leve)
$trocarOrigem = Join-Path $PSScriptRoot 'trocar-tela.ps1'
$trocar = Join-Path $Raiz 'trocar-tela.ps1'
if (Test-Path $trocarOrigem) {
    Copy-Item $trocarOrigem $trocar -Force
    $atalho3 = $ws.CreateShortcut((Join-Path $desktop 'Trocar Tela do Emulador.lnk'))
    $atalho3.TargetPath = 'powershell.exe'
    $atalho3.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$trocar`""
    $atalho3.WorkingDirectory = $Raiz
    $atalho3.Save()
}

# MCP: conectar a sua IA (Claude Code, Cursor etc.) para ela controlar o emulador
$mcpOrigem = Join-Path $PSScriptRoot 'mcp'
$mcp = Join-Path $Raiz 'mcp'
if (Test-Path $mcpOrigem) {
    New-Item -ItemType Directory -Force -Path $mcp | Out-Null
    Copy-Item (Join-Path $mcpOrigem '*') $mcp -Recurse -Force
}

Write-Host ""
Write-Host "PRONTO!" -ForegroundColor Green
Write-Host "Abre pelo atalho 'Emulador Leve' na area de trabalho."
Write-Host "Para instalar um APK: abre o emulador, espera ligar, e arrasta o arquivo .apk para dentro da janela dele."
Write-Host "Para conectar a sua IA (MCP): ve as instrucoes em $mcp\README.md (precisa de Python 3 no PC)."
Read-Host "Aperta Enter para fechar"
