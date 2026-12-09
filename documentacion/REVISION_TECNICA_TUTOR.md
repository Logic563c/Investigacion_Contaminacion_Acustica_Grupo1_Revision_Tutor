# Aceptación técnica para revisión del tutor

El cierre del 9 de diciembre de 2026 corresponde a la versión tecnológica `63818cf7560d7e844077e31e5d842d7d3822065b`. El informe de trabajo registra pruebas de un candidato anterior de esa rama y el cierre con su documentación final. El piloto científico sigue bloqueado.

| Comprobación registrada | Alcance |
| --- | --- |
| Backend y herramientas instrumentales | 101 pruebas de backend sobre PostgreSQL y 44 de herramientas instrumentales en el entorno aislado. |
| Navegador y compilación | 37 comprobaciones en la réplica nativa, 22 pantallas inspeccionadas automáticamente con axe-core y 64 módulos compilados por Vite. |
| Docker Desktop en 8080 | Arranque del perfil independiente, seis migraciones, PostgreSQL saludable y servicio web local. La comprobación Docker cubrió el flujo de participante y la denegación de acceso no autenticado. Los recorridos autenticados se comprobaron en la réplica nativa. |
| Conservación del histórico | Se cotejaron nueve proyecciones históricas en la réplica y se verificó la integridad de la instancia original en lectura durante el cierre. |

[Cómo instalar y repetir las comprobaciones públicas](INSTALACION_LIMPIA_TUTOR.md) · [recorrido de demostración](GUIA_DEMOSTRACION_TUTOR.md) · [fuente de las pruebas de navegador](../e2e/prueba_navegador.py).

## Instrumentación WT1355A

La comprobación previa recuperó 120 registros vía USB HID y verificó el flujo de importación aislado, la serie, la duplicación y la exportación. La instancia de demostración pública permite repetir la ruta de importación acústica y vinculación con el XLSX sintético generado por el prototipo. El banco instrumental queda desactivado en esa instalación. El formato nativo de SoundLab, la semántica temporal de las lecturas, la sincronización y la aptitud metrológica siguen pendientes.

La evaluación de usabilidad con personas, la apertura de CSV en Excel de escritorio, la autorización científica y la revisión cruzada del equipo están pendientes.

[Captura del inicio de demostración](evidencias_sprint4/pantallas/00_inicio.png) · [pantalla de práctica](evidencias_sprint4/pantallas/05_practica.png).

En la copia de revisión se repitió la prueba con PostgreSQL vacío. Pasaron las 101 pruebas de backend y 35 de 35 comprobaciones de navegador, con 21 pantallas verificadas por axe-core. El recorrido cubrió participante, investigador, XLSX sintético, panel y exportaciones. La configuración Compose se validó para el perfil aislado. El arranque Docker de esta copia queda pendiente de confirmar en el equipo del tutor. [Guía para repetir la prueba](INSTALACION_LIMPIA_TUTOR.md#recorrido-automatizado-de-navegador).
