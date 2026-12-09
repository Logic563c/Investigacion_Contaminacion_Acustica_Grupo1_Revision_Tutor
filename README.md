# Contaminación acústica y concentración en ambientes universitarios

**Universidad de las Fuerzas Armadas ESPE · Lectura y Escritura de Textos Académicos · NRC 36676 · Grupo 1**

**Integrantes.** Amaro Benjamin Caiza Sandoval y Jeremy Alexander Vilaña Guamán. **Tutor.** Ing. César Chiliquinga, Mgtr.

**Tema.** Evaluación de la contaminación acústica y su efecto sobre la concentración en ambientes universitarios.

El proyecto plantea estudiar la relación entre el ruido ambiental y la concentración en aulas y bibliotecas universitarias. Reúne la revisión bibliográfica, el diseño del estudio y un aplicativo de demostración que registra respuestas a una tarea visual Go/No-Go y las vincula con intervalos acústicos sintéticos.

El objetivo de investigación es evaluar esa relación mediante medidas acústicas, indicadores de desempeño y percepción. El objetivo técnico es comprobar que el aplicativo registra, vincula y exporta esos datos con su procedencia y reglas de cálculo.

**Estado.** Avance académico U1–U2 y prototipo Go/No-Go de cuatro sprints. El **piloto científico sigue bloqueado**. La demostración usa sesiones de prueba e intervalos acústicos sintéticos.

## Revisión académica

| Material | Dónde empezar |
| --- | --- |
| Artículo científico y avance U2 | [Estado académico](documentacion/ESTADO_ACADEMICO_TUTOR.md) · [manuscrito LNCS](articulo/main.tex) · [sección de arquitectura e implementación](articulo/seccion3.tex) |
| Correcciones de primera unidad | [Estado de las 22 observaciones y versiones de referencia](documentacion/ESTADO_ACADEMICO_TUTOR.md#primera-unidad) |
| Revisión bibliográfica y PRISMA | [Estado del cribado](investigacion/bibliografia/ESTADO_CRIBADO.md) · [diagrama histórico de octubre](arquitectura/pdf/L_PRISMA_Historico_Octubre.pdf) · [fuente editable](arquitectura/editables/L_PRISMA_Historico_Octubre.dot) |
| Planificación de los cuatro sprints | [Actividades ACT-01 a ACT-18](documentacion/PLANIFICACION_SPRINTS_TUTOR.md) |
| Arquitectura y diagramas | [Arquitectura general](arquitectura/svg/A_Arquitectura_General.svg) · [modelo de datos](arquitectura/svg/F_ER_Simplificado.svg) · [despliegue](arquitectura/svg/C_Despliegue.svg) · [diagramas editables](arquitectura/editables/) |

La versión U1–U2 es un borrador de revisión. Quedan pendientes el contraste académico de la sección de implementación con el cierre técnico, la revisión de las observaciones U1 y la comprobación de la compilación en Overleaf. La integración del nuevo cribado bibliográfico continúa pendiente.

## Ejecutar y comprobar el prototipo

| Material | Dónde empezar |
| --- | --- |
| Instalación desde cero | [Manual para Windows y Docker Desktop](documentacion/INSTALACION_LIMPIA_TUTOR.md) |
| Recorrido de demostración | [Guía para el tutor](documentacion/GUIA_DEMOSTRACION_TUTOR.md) |
| Código fuente | [Backend Django/DRF](backend/) · [frontend React/Vite](frontend/) · [migraciones de PostgreSQL](backend/nucleo/migrations/) |
| Docker y PostgreSQL | [Compose de demostración local](docker-compose.prod.yml) · [Compose de desarrollo](docker-compose.yml) · [plantilla de variables](.env.example) |
| Instrumentación WT1355A | [Alcance de la integración y límites](documentacion/REVISION_TECNICA_TUTOR.md#instrumentación-wt1355a) · [adaptador de importación](backend/nucleo/instrumental.py) |
| Pruebas, evidencias y aceptación técnica | [Resumen de aceptación y evidencias reproducibles](documentacion/REVISION_TECNICA_TUTOR.md) · [pruebas del backend](backend/nucleo/) · [recorrido automatizado](e2e/prueba_navegador.py) · [formato CSV](documentacion/EXPORTACION_CSV.md) |

## Versiones de referencia

- Cierre de Sprint 4 del 7 de diciembre de 2026. Etiqueta `v0.5.0-sprint4` en `9d85f6f`.
- Base académica U1–U2 en `ccc84ad`. La base compartida añadía coordinación y revalidación en `a02a58a`.
- Cierre técnico e integración WT1355A del 9 de diciembre de 2026 en `63818cf7560d7e844077e31e5d842d7d3822065b`.

Las referencias identifican la procedencia en el repositorio de trabajo. Esta copia de revisión reúne los archivos destinados a consulta y demostración.
