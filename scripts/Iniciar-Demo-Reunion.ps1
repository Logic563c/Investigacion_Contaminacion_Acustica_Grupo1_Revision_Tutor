param([switch]$SoloConfigurar)

$ErrorActionPreference = 'Stop'
$Raiz = Split-Path -Parent $PSScriptRoot
$Proyecto = 'grupo1_tutor_reunion_20261210'
$Puerto = 18080
$Archivo = Join-Path $Raiz '.env.tutor.reunion-20261210'
$Origen = "http://127.0.0.1:$Puerto"
$Nombres = @(
    'POSTGRES_PASSWORD', 'DJANGO_SECRET_KEY', 'DJANGO_ALLOWED_HOSTS',
    'CSRF_TRUSTED_ORIGINS', 'PUERTO_WEB_DEMO', 'COOKIES_SEGURAS',
    'ENTORNO_RECOLECCION', 'RECOLECCION_PILOTO_HABILITADA',
    'CONSENTIMIENTO_PILOTO_VERSION', 'BANCO_INSTRUMENTAL_HABILITADO'
)

if (-not (Test-Path -LiteralPath $Archivo)) {
    $Generador = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $Claves = foreach ($Indice in 1..2) {
            $Bytes = New-Object byte[] 32
            $Generador.GetBytes($Bytes)
            [Convert]::ToBase64String($Bytes)
        }
    } finally {
        $Generador.Dispose()
    }
    @(
        "POSTGRES_PASSWORD=$($Claves[0])"
        "DJANGO_SECRET_KEY=$($Claves[1])"
        "PUERTO_WEB_DEMO=$Puerto"
        'DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost'
        "CSRF_TRUSTED_ORIGINS=$Origen,http://localhost:$Puerto"
        'COOKIES_SEGURAS=0'
        'ENTORNO_RECOLECCION=demo'
        'RECOLECCION_PILOTO_HABILITADA=0'
        'CONSENTIMIENTO_PILOTO_VERSION='
        'BANCO_INSTRUMENTAL_HABILITADO=0'
    ) | Set-Content -LiteralPath $Archivo -Encoding ASCII
}

$Previas = @{}
foreach ($Nombre in $Nombres) {
    $Previas[$Nombre] = [Environment]::GetEnvironmentVariable($Nombre, 'Process')
    [Environment]::SetEnvironmentVariable($Nombre, $null, 'Process')
}
try {
    $Compose = @('compose', '-p', $Proyecto, '--env-file', $Archivo,
                 '-f', (Join-Path $Raiz 'docker-compose.prod.yml'))
    docker @Compose config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose no pudo validar la configuracion.' }
    if ($SoloConfigurar) {
        Write-Output 'Configuracion validada para grupo1_tutor_reunion_20261210.'
        return
    }
    docker @Compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop no pudo arrancar la demostracion.' }
    docker @Compose ps
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar el estado del proyecto.' }
    Write-Output $Origen
} finally {
    foreach ($Nombre in $Nombres) {
        [Environment]::SetEnvironmentVariable($Nombre, $Previas[$Nombre], 'Process')
    }
}
