# Evaluación de la contaminación acústica y su efecto sobre la concentración en ambientes universitarios

**Universidad de las Fuerzas Armadas ESPE · Ingeniería en Tecnologías de la Información**

**Lectura y Escritura de Textos Académicos · NRC 36676 · Grupo 1**

**Integrantes** · Amaro Benjamín Caiza Sandoval y Jeremy Alexander Vilaña Guamán

**Tutor** · Ing. César Chiliquinga, Mgtr. · **Docente** · Ing. Graciela Guerrero

## Problema y objetivo

El proyecto estudia la relación entre el ruido ambiental y la concentración en aulas y bibliotecas universitarias. El diseño combina medidas acústicas de un sonómetro externo, desempeño en una tarea visual Go/No-Go y un cuestionario de percepción. El objetivo técnico es registrar, vincular y exportar esos datos con procedencia y reglas de cálculo reproducibles.

## Estado de la revisión

El avance académico U1–U2 acompaña un prototipo técnico de cuatro sprints. La demostración local usa sesiones de prueba e intervalos acústicos sintéticos. El banco instrumental autónomo está desactivado en la copia de revisión. El piloto científico sigue bloqueado.

El PDF del artículo se incorporará cuando exista una versión autorizada para publicación. [Estado académico](documentacion/ESTADO_ACADEMICO_TUTOR.md) · [Fuente LNCS](articulo/main.tex) · [Cribado bibliográfico](investigacion/bibliografia/ESTADO_CRIBADO.md).

## Arquitectura general

React/Vite y Chart.js presentan la tarea y el panel. Django REST Framework valida el acceso, calcula resultados y genera exportaciones. PostgreSQL conserva los registros. Docker Compose arranca la demostración local.

![Arquitectura general del prototipo Grupo 1](arquitectura/svg/A_Arquitectura_General.svg)

[Vista de despliegue](arquitectura/svg/C_Despliegue.svg) · [Fuentes de los diagramas](arquitectura/editables/).

## Modelo entidad–relación

El diagrama de referencia presenta el flujo de participante seudónimo, sesión, bloque y ensayo. La ficha, la percepción y las importaciones aportan contexto. El esquema vigente añade la toma instrumental y sus niveles, con una FK interna que mantiene el banco separado de sesiones y bloques. [Diccionario físico PostgreSQL](documentacion/DICCIONARIO_FISICO_POSTGRESQL.md) · [Migraciones](backend/nucleo/migrations/).

![Modelo entidad–relación del flujo de evaluación y acústica](arquitectura/svg/F_ER_Simplificado.svg)

## Avance por sprint

| Sprint | Actividades originales | Incremento verificable |
| --- | --- | --- |
| 1 · 15–17 nov. | **ACT-01** configuración base · **ACT-02** arquitectura y navegación · **ACT-03** entidades, persistencia y registro | Sesión seudónima registrada desde el navegador en PostgreSQL. |
| 2 · 18–24 nov. | **ACT-04** secuencias versionadas · **ACT-05** estímulos y latencias · **ACT-06** clasificación y práctica · **ACT-07** interrupciones y denominadores · **ACT-08** integración de API y métricas | Go/No-Go con métricas por bloque y estimación de latencia por software. |
| 3 · 25 nov.–1 dic. | **ACT-09** importación acústica · **ACT-10** indicadores y desfase · **ACT-11** ficha y percepción · **ACT-12** pruebas automatizadas · **ACT-13** vinculación | Ventana acústica reproducible con fuente sintética, ficha versionada y cuestionario. |
| 4 · 2–8 dic. | **ACT-14** panel · **ACT-15** CSV · **ACT-16** integración · **ACT-17** correcciones y etiqueta · **ACT-18** despliegue local | Panel con gráficos y tablas, CSV y perfil Docker. El cierre posterior añadió el XLSX integrado. |

[Planificación del tutor](documentacion/PLANIFICACION_SPRINTS_TUTOR.md).

## Instrumentación WT1355A

La comprobación técnica privada recuperó por USB HID 120 niveles indicados A/Slow a 1 s en una toma autónoma. El banco conserva la marca instrumental original y las huellas de origen. [Evidencia y alcance instrumental](documentacion/REVISION_TECNICA_TUTOR.md#instrumentación-wt1355a).

## Evidencias y pruebas

El candidato público `8132e7b` completó 35/35 comprobaciones en Docker con 21 pantallas examinadas con axe-core. Excel 16.0 abrió el libro XLSX y cotejó sus cinco hojas de datos. El libro incluye Metadatos. [Aceptación técnica por entorno y versión](documentacion/REVISION_TECNICA_TUTOR.md) · [Validación de escritorio](documentacion/VALIDACION_XLSX.md).

## Instalación y demostración

El aplicativo se ejecuta en localhost con un proyecto Docker y una base de demostración propios. El recorrido cubre participante, investigador, importación sintética, vinculación, panel y descarga. [Instalación en Windows](documentacion/INSTALACION_LIMPIA_TUTOR.md) · [Guía de demostración](documentacion/GUIA_DEMOSTRACION_TUTOR.md) · [Prueba selectiva](e2e/prueba_reunion.py).

## Exportaciones

En **Panel de resultados**, seleccione una sesión o un bloque y pulse **Descargar Excel (.xlsx)**. El libro incluye bloques, ensayos, intervalos acústicos, vinculaciones, diccionario y metadatos. Los CSV individuales conservan el contrato de intercambio. La importación controlada de CSV en Excel sigue pendiente. [Formatos, filtros y unidades](documentacion/EXPORTACION_CSV.md).

## Limitaciones científicas

La latencia es una estimación del software. El flujo sintético presenta LAeq,T y LA90 estimados y un máximo proxy. Quedan pendientes la semántica acústica de la toma USB HID, la aptitud metrológica en el sitio, la sincronización, las pruebas con personas y la revisión metodológica del tutor. [Alcance de aceptación](documentacion/REVISION_TECNICA_TUTOR.md).
