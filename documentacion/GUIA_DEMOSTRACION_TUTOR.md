# Guía de demostración para el tutor

Complete la [instalación limpia](INSTALACION_LIMPIA_TUTOR.md) y cree el usuario `demo_tutor`. Use un código de prueba y respuestas ficticias. El consentimiento visible corresponde a la demostración técnica. Las rutas de este recorrido se abren en la dirección local configurada en el manual, por ejemplo http://127.0.0.1:18080.

| Paso | Qué hacer y qué comprobar |
| --- | --- |
| 1. Participante | Abra la página de inicio en la dirección local de la demostración, acepte el consentimiento de demostración, genere un código y siga las instrucciones. La práctica indica cuándo responder con la barra espaciadora. |
| 2. Evaluación | Complete el bloque, conteste el cuestionario y abra el resultado. Compruebe exactitud, omisión, falsas alarmas y mediana de latencia. Un valor sin denominador se muestra como **NC**. |
| 3. Ficha e importación | Entre en la ruta de investigador `/investigador`, abra el bloque, registre una ficha ficticia y descargue el XLSX sintético que genera el aplicativo. Cárguelo con su zona `UTC`, intervalo de 1 s y desfase de +2 s. Seleccione el método de ventana disponible y vincule. |
| 4. Panel y exportación | Abra **Panel de resultados**, filtre la sesión recién creada, compare gráfica y tabla, y descargue el XLSX. Compruebe la etiqueta de procedencia sintética y el método de la ventana. [Esquema de exportación](EXPORTACION_CSV.md). |
| 5. Cierre | Cierre la sesión del investigador y detenga el proyecto de demostración según el manual. |

La demostración funciona a partir de una base vacía. El [resumen de aceptación](REVISION_TECNICA_TUTOR.md) documenta la comprobación anterior del histórico y del WT1355A. El piloto científico sigue bloqueado.

## Descargar los resultados para Excel

En **Panel de resultados**, seleccione la sesión o el bloque y use **Descargar Excel (.xlsx)**. El libro reúne resultados, ensayos, intervalos, vínculos, diccionario y metadatos. Los CSV individuales están disponibles para intercambio y análisis reproducible. [Formatos y filtros](EXPORTACION_CSV.md).

## Arranque preparado para la reunión

Con Docker Desktop en contenedores Linux, ejecute desde la raíz de la copia de revisión.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Iniciar-Demo-Reunion.ps1
docker compose -p grupo1_tutor_reunion_20261210 --env-file .env.tutor.reunion-20261210 -f docker-compose.prod.yml exec api python manage.py crear_investigador --usuario demo_tutor
Invoke-RestMethod 'http://127.0.0.1:18080/api/health/'
```

El perfil usa su propio proyecto y volumen de PostgreSQL. Para repetir solo el recorrido de la reunión, instale Playwright mediante el manual, añada la dependencia `openpyxl` de [requirements.txt](../backend/requirements.txt) a ese entorno y ejecute [prueba_reunion.py](../e2e/prueba_reunion.py) con `--url http://127.0.0.1:18080 --salida e2e/salida/reunion`. La contraseña se pasa mediante `CLAVE_INVESTIGADOR_E2E`, como indica el manual.
