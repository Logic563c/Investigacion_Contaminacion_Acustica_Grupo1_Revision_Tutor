# Resultados y exportaciones reproducibles

Las rutas de esta guía requieren una sesión de Django con rol de investigador. El panel consulta PostgreSQL. Los archivos se generan bajo demanda y los ejemplos corresponden a una réplica sintética o a una prueba automatizada claramente identificada.

## Rutas de lectura

| Ruta GET bajo `/api/investigador/` | Respuesta |
| --- | --- |
| `sesiones/` | Listado paginado de 25 sesiones, con búsqueda por código parcial o UUID exacto y conteo total de bloques por sesión |
| `sesiones/{sesion}/resultados/` | Sesión, bloques únicos ordenados, métricas persistidas, calidad, ficha vigente, cuestionario y resumen de vínculos |
| `sesiones/{sesion}/importaciones/` | Importaciones persistidas de la sesión, con su procedencia y desfase |
| `bloques/{bloque}/intervalos/{metodo}/` | Intervalos con solapamiento positivo, en orden cronológico |
| `exportaciones/{tipo}.csv` | Archivo CSV como adjunto |

| Filtro | Valores y efecto |
| --- | --- |
| `entorno` | `demo` por defecto o `piloto`. No hay selección conjunta. |
| `sesion`, `bloque` | Un UUID por filtro. Los filtros se intersectan. |
| `version` | `piloto-v1` o `piloto-v2-demo`. |
| `estado` | `en_curso`, `finalizado`, `interrumpido` o `abandonado`. |
| `metodo` | `ventana-servidor-v1` o `ventana-estimulos-v2`. Limita los CSV de vínculos e intervalos y el resumen acústico del CSV de bloques. Los ensayos conservan su propia granularidad. |
| `buscar`, `pagina` | Disponibles en el listado de sesiones. |

Las consultas sin datos devuelven listas vacías o un CSV de solo encabezado. Un filtro inválido produce 400. Una consulta de detalle a otra clase de entorno devuelve 404. Una solicitud sin sesión autorizada devuelve 403. Las descargas incluyen `Cache-Control: no-store`.

## Archivos y claves de cruce

| Tipo | Una fila por | Regla de alcance |
| --- | --- | --- |
| `bloques` | `bloque_id` | Métricas originales y contexto vigente. Un vínculo por fila. En ausencia de filtro se elige v2 si existe y luego v1. El campo `n_vinculos` hace visible la multiplicidad. |
| `ensayos` | `bloque_id + orden` | Registros y latencias originales, sin reclasificación ni redondeo adicional. |
| `intervalos` | `bloque_id + metodo_ventana + medicion_id` | Todos los intervalos ligados por método o los de un método específico. Una medición compartida por dos ventanas aparece una vez por cada ventana. |
| `vinculos` | `bloque_id + metodo_ventana` | Tabla de resumen para conservar todos los métodos y facilitar el cruce. |
| `diccionario` | `archivo + columna` | Tipo, unidad, granularidad, regla y significado del vacío. Se genera con las mismas definiciones que los CSV de datos. |

UTF-8 con BOM, coma y finales CRLF. Las tasas se guardan como proporciones con punto decimal. Se conserva la precisión que quedó persistida en PostgreSQL. Una celda vacía representa ausencia o no aplicabilidad. Los campos de texto que Excel podría evaluar como fórmulas llevan un apóstrofo de protección. Los números negativos reales, como un desfase, conservan su tipo numérico. El contenido exportado usa seudónimos y excluye credenciales, tokens, cuentas y campos narrativos libres de ficha e importación.

Para automatizar, descargue desde el navegador ya autenticado o use un cliente que conserve la cookie de sesión y obtenga el CSRF según las rutas de acceso. Solicite con encabezado `Accept: */*` o `Accept: application/json`. La respuesta de descarga se identifica por `Content-Type: text/csv; charset=utf-8`.

## Reproducción

1. Separe filas por entorno, versión y método. Compare la clave y el SHA-256 de importación.
2. En ensayos, use las categorías válidas acierto, omisión, falsa alarma y rechazo correcto. Exactitud = (aciertos + rechazos) / válidos. Omisión = omisiones / objetivos válidos. Falsas alarmas = falsas alarmas / no objetivos válidos. Mediana = percentil 50 de las latencias de aciertos. Una división con denominador cero o la ausencia de aciertos con latencia da un valor nulo.
3. En v1 se excluyen ensayos interrumpidos y se mantienen las clasificaciones históricas. Anticipación y fuera de ventana aparecen vacíos cuando esa versión no las clasifica. En v2 se aplican las reglas versionadas de configuración. Los conteos observados en bloques no cerrados describen registros recibidos.
4. Para acústica use los pesos `solapamiento_s` dentro de cada vínculo. LAeq,T = 10 log10(Σ wᵢ·10^(Lᵢ/10) / Σ wᵢ), redondeado a tres decimales. LAmax proxy = máximo nivel de intervalo. LA90 estimado = primer nivel ordenado por magnitud para el que el peso acumulado alcanza 10 % de cobertura. La cobertura en segundos es Σ wᵢ.
5. `fecha_original_reconstruida` es la fecha UTC corregida menos el desfase, convertida a la zona declarada. El Sprint 3 persistía la fecha corregida. La representación textual original de cada celda Excel solo se puede consultar con el archivo correspondiente al SHA-256.
6. La ficha vigente es la versión máxima disponible al consultar. El cuestionario histórico de sesión no se asigna retroactivamente a un bloque. Los archivos descargados en momentos distintos pueden reflejar cambios de ficha o nuevos vínculos. Para repetir un contraste, use el mismo bloque cerrado y conserve juntos los archivos descargados.

Los datos sintéticos demuestran el cálculo, la persistencia y la exportación. Los gráficos y archivos son descriptivos y no respaldan inferencias científicas.

## Libro Excel integrado

En **Panel de resultados → Exportar resultados**, seleccione **Descargar Excel (.xlsx)** para abrir un libro con Bloques, Ensayos, Intervalos acústicos, Vinculaciones, Diccionario y Metadatos. Los CSV individuales conservan su formato de intercambio UTF-8 con BOM, coma y punto decimal.

Ruta autenticada `GET /api/investigador/exportaciones/resultados.xlsx`. Usa los mismos filtros validados de entorno, sesión, bloque, versión, estado y método que los CSV. El método limita Vinculaciones e Intervalos y el resumen acústico de Bloques. Los ensayos conservan su granularidad. Las hojas reúnen las consultas en una instantánea de PostgreSQL de solo lectura. Una consulta vacía entrega encabezados y metadatos. El libro emplea el esquema técnico común de CSV y su diccionario de campos.

Identificadores, fechas ISO 8601, hashes y texto se conservan como texto. Las magnitudes representables en Excel quedan numéricas. Las cifras que exceden su capacidad se conservan como texto sin redondeo silencioso. Un nulo queda como celda vacía. Los textos se escriben con tipo explícito, incluidas cadenas que empiezan con marcadores de fórmula. El archivo es XLSX sin macros, con encabezados inmovilizados y filtros en las seis hojas. Las tomas del banco técnico mantienen su CSV y su acceso separado. [Opciones de conversión de datos de Excel](https://support.microsoft.com/en-us/excel/data-import-and-analysis-options-in-excel).
