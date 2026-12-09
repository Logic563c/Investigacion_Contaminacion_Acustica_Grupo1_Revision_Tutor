# Instalación limpia para el tutor

## Requisitos

Windows con PowerShell 5.1 o superior, Git y Docker Desktop iniciado en modo contenedores Linux. La primera compilación descarga imágenes y dependencias públicas. Use un puerto local libre para este proyecto de demostración. El ejemplo usa 18080. Desde un clon o ZIP de la versión de revisión, abra PowerShell en la carpeta que contiene `docker-compose.prod.yml`.

```powershell
docker context show
docker info --format '{{.OSType}} {{.ServerVersion}}'
docker compose version
```

La primera línea de información del motor debe indicar `linux`. Si usa Windows y el contexto activo apunta a otro motor, seleccione `desktop-linux` en Docker Desktop o con `docker context use desktop-linux`.

## Arrancar con PostgreSQL nuevo

Ejecute el bloque en la raíz de la copia de revisión. Utiliza un proyecto Compose con nombre aleatorio y un archivo de variables propio, ignorado por Git. Use el mismo terminal para los comandos siguientes.

```powershell
$PuertoDemo = 18080
$PuertoEnUso = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $PuertoDemo)
$PuertoEnUso.ExclusiveAddressUse = $true
try { $PuertoEnUso.Start() } catch { throw "El puerto $PuertoDemo está ocupado. Elija otro distinto de 8080." } finally { $PuertoEnUso.Stop() }
$UrlDemo = "http://127.0.0.1:$PuertoDemo"
$SufijoDemo = [Guid]::NewGuid().ToString('N').Substring(0, 12)
$ProyectoDemo = "grupo1_tutor_$SufijoDemo"
$ArchivoDemo = Join-Path (Get-Location) ".env.tutor.$SufijoDemo"
$GeneradorDemo = [Security.Cryptography.RandomNumberGenerator]::Create()
$ClavesDemo = foreach ($IndiceDemo in 1..2) {
    $BytesDemo = New-Object byte[] 32
    $GeneradorDemo.GetBytes($BytesDemo)
    [Convert]::ToBase64String($BytesDemo)
}
$GeneradorDemo.Dispose()
@(
    "POSTGRES_PASSWORD=$($ClavesDemo[0])"
    "DJANGO_SECRET_KEY=$($ClavesDemo[1])"
    'DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1'
    "CSRF_TRUSTED_ORIGINS=http://localhost:$PuertoDemo,$UrlDemo"
    "PUERTO_WEB_DEMO=$PuertoDemo"
    'COOKIES_SEGURAS=0'
    'ENTORNO_RECOLECCION=demo'
    'RECOLECCION_PILOTO_HABILITADA=0'
    'CONSENTIMIENTO_PILOTO_VERSION='
    'BANCO_INSTRUMENTAL_HABILITADO=0'
) | Set-Content -LiteralPath $ArchivoDemo -Encoding ASCII

$VariablesDemo = @(
    'POSTGRES_PASSWORD', 'DJANGO_SECRET_KEY', 'DJANGO_ALLOWED_HOSTS',
    'CSRF_TRUSTED_ORIGINS', 'COOKIES_SEGURAS', 'ENTORNO_RECOLECCION',
    'RECOLECCION_PILOTO_HABILITADA', 'CONSENTIMIENTO_PILOTO_VERSION',
    'BANCO_INSTRUMENTAL_HABILITADO', 'PUERTO_WEB_DEMO'
)
$ComposeDemo = @('compose', '-p', $ProyectoDemo, '--env-file', $ArchivoDemo, '-f', 'docker-compose.prod.yml')
$EntornoPrevio = @{}
foreach ($NombreDemo in $VariablesDemo) {
    $EntornoPrevio[$NombreDemo] = [Environment]::GetEnvironmentVariable($NombreDemo, 'Process')
    [Environment]::SetEnvironmentVariable($NombreDemo, $null, 'Process')
}
try {
    docker @ComposeDemo up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'Compose no pudo arrancar la demostración.' }
} finally {
    foreach ($NombreDemo in $VariablesDemo) {
        [Environment]::SetEnvironmentVariable($NombreDemo, $EntornoPrevio[$NombreDemo], 'Process')
    }
}
```

Docker prepara PostgreSQL y Django aplica las seis migraciones al arrancar. Si otro servicio toma el puerto antes del arranque, cambie el valor de $PuertoDemo y repita el bloque. El nombre aleatorio deja la base de demostración separada de los proyectos existentes.

## Verificar y crear el acceso de demostración

```powershell
docker @ComposeDemo ps
docker @ComposeDemo logs --tail 25 api
Invoke-RestMethod "$UrlDemo/api/health/"
docker @ComposeDemo exec api python manage.py showmigrations nucleo
docker @ComposeDemo exec api python manage.py crear_investigador --usuario demo_tutor
```

Espere a que la API termine de migrar si recibe HTTP 502 al iniciar. La API de salud debe mostrar `ok: true`, PostgreSQL y entorno `demo`. Las seis migraciones de `nucleo` deben aparecer marcadas con `[X]`. Django solicita y valida la contraseña de la cuenta de demostración de forma interactiva.

Abra en el navegador la dirección de $UrlDemo que acaba de configurar y siga el [recorrido de demostración](GUIA_DEMOSTRACION_TUTOR.md). El panel parte vacío. El prototipo genera el XLSX de ejemplo desde un bloque nuevo y conserva la sesión en el volumen de ese proyecto.

## Recorrido automatizado de navegador

Con el sitio en ejecución y Python 3.12 disponible en PowerShell, instale Playwright en un entorno local y use el mismo usuario de demostración. El escenario crea sus propios registros y solicita al aplicativo su XLSX sintético.

~~~powershell
py -3.12 -m venv .venv-e2e
.\.venv-e2e\Scripts\python.exe -m pip install -r e2e/requirements.txt
.\.venv-e2e\Scripts\python.exe -m playwright install chromium
$ClaveDemo = Read-Host 'Clave de demo_tutor' -AsSecureString
$env:CLAVE_INVESTIGADOR_E2E = [PSCredential]::new('demo_tutor', $ClaveDemo).GetNetworkCredential().Password
try {
    .\.venv-e2e\Scripts\python.exe e2e/prueba_navegador.py --url $UrlDemo --usuario demo_tutor
} finally {
    Remove-Item Env:CLAVE_INVESTIGADOR_E2E -ErrorAction SilentlyContinue
}
~~~

Las capturas y CSV de la ejecución se guardan en e2e/salida, excluida de Git. Para ejecutar también axe-core, instale las dependencias del frontend con Node 22 y npm ci en frontend y añada la opción --axe frontend/node_modules/axe-core/axe.min.js.

## Detener la demostración

```powershell
docker @ComposeDemo stop
```

Guarde el nombre en `$ProyectoDemo` y la ruta en `$ArchivoDemo` si quiere reabrir la misma base. Para arrancarla de nuevo puede repetir el bloque de verificación usando el mismo proyecto y ejecutar `docker @ComposeDemo start` antes de consultar la API.
