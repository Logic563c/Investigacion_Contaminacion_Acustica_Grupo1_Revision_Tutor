# Aceptación técnica para revisión del tutor

El prototipo del Grupo 1 registra una tarea visual Go/No-Go y permite vincular bloques con intervalos acústicos sintéticos. La demostración se ejecuta localmente. Este repositorio publica el código y la documentación. El aplicativo carece de un despliegue web público.

## Instalación limpia desde GitHub

El 9 de diciembre de 2026, Amaro clonó desde GitHub el commit de revisión `8132e7bdc06223aeb4ec962a4d72cd5e42939d08` y ejecutó el perfil Docker en su computadora con una base PostgreSQL independiente. El equipo del tutor queda por comprobar.

| Comprobación | Resultado |
| --- | --- |
| Integridad inicial | Los 155 archivos del clon coincidieron con el manifiesto SHA-256 de la revisión. |
| Construcción y arranque | 29/29 etapas de compilación. PostgreSQL 16.14 saludable, DRF 3.18.3, React servido por nginx 1.30.8, seis migraciones y API de salud en modo demo. |
| Navegador en Docker | 35 de 35 comprobaciones aprobadas. Recorridos de participante e investigador, autenticación y autorización, importación XLSX sintética, rechazo de duplicados, vinculación, cuatro visualizaciones Chart.js, equivalencia API–CSV y recuperación de sesión. |
| Accesibilidad y adaptación | axe-core 4.11.1 examinó 21 pantallas con cero reglas con incidencias en esa ejecución. El panel se comprobó a 1440, 1024, 768, 390 y 320 px. El registro no mostró errores inesperados de JavaScript. |
| Incidente de preparación | El primer intento de navegador se detuvo antes de abrir Chromium por falta de `libatomic.so.1` en la imagen temporal de Playwright. El segundo instaló `libatomic1` y completó el recorrido. |
| Backend en la copia de revisión | 101 pruebas aprobadas en la comprobación nativa limpia anterior. Este resultado corresponde a una ejecución distinta de la comprobación Docker. |

[Instalación limpia](INSTALACION_LIMPIA_TUTOR.md) · [Recorrido de demostración](GUIA_DEMOSTRACION_TUTOR.md) · [Prueba de navegador](../e2e/prueba_navegador.py) · [Formato y procedencia CSV](EXPORTACION_CSV.md).

## Antecedente del desarrollo tecnológico

La aceptación de la línea de desarrollo `63818cf7560d7e844077e31e5d842d7d3822065b` registró 101 pruebas de backend, 44 instrumentales y 37 comprobaciones en la réplica nativa, con 22 pantallas examinadas por axe-core. Esas cifras describen ese alcance, incluido el historial de demostración. Los recuentos de las distintas ejecuciones se informan por separado.

## Instrumentación WT1355A

La comprobación privada recuperó 120 registros por USB HID y verificó importación autenticada, rechazo de duplicados, gráfica y exportación con procedencia en una réplica nativa. Los niveles se describen como **niveles indicados**. La semántica temporal, sincronización, formato nativo SoundLab y aptitud metrológica siguen pendientes.

La copia de revisión usa datos sintéticos o de demostración y mantiene desactivado el banco instrumental por defecto. **El piloto científico sigue bloqueado.** Permanecen pendientes la usabilidad con personas y la aprobación científica.

[Inicio de demostración](evidencias_sprint4/pantallas/00_inicio.png) · [Pantalla de práctica](evidencias_sprint4/pantallas/05_practica.png).

## Seguimiento de exportaciones

La consulta del investigador incorpora un XLSX integrado con datos y metadatos del alcance seleccionado. La exportación reutiliza los datos, permisos y filtros del CSV. La prueba selectiva verificó equivalencia API–CSV–XLSX y la descarga autenticada en navegador a 1440, 390 y 320 px. Excel de escritorio abrió y cotejó el libro XLSX. La importación controlada de CSV sigue pendiente. En el entorno privado también se completó el recorrido autenticado del banco en Docker con 120 niveles y control de duplicados. [Formato y uso](EXPORTACION_CSV.md) · [Cotejo en Excel](VALIDACION_XLSX.md).

## Recorrido selectivo del 10 de diciembre

El candidato `cfa7149` se verificó en Windows con PostgreSQL 16.12 aislado, seis migraciones, Django 5.2.19, el frontend compilado con Vite 7.3.8 y Chrome automatizado. El recorrido completó práctica, 20 ensayos simulados, cuestionario, login de investigador, ficha, importación y vínculo sintéticos. Se dibujaron cuatro gráficos y se descargó un XLSX por bloque con seis hojas. El libro coincide con la API en exactitud y mediana de latencia. La solicitud anónima obtuvo HTTP 403. Compose validó la configuración. Docker Desktop no expuso el motor Linux en esta sesión y su arranque queda pendiente. [Prueba reproducible](../e2e/prueba_reunion.py).
