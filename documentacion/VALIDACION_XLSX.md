# Validación en Excel de escritorio

El 9 de diciembre de 2026 a las 18:48, hora de Ecuador, el verificador exclusivo de XLSX abrió el libro de demostración en Microsoft Excel 16.0. El proceso devolvió código de salida 0 y `error: null`. Cotejó cinco hojas con los CSV de la misma ejecución sintética. El verificador confirmó la presencia de **Metadatos**.

| Hoja | Filas de datos | Columnas | Coincidencia |
| --- | ---: | ---: | --- |
| Bloques | 1 | 70 | Sí |
| Ensayos | 20 | 21 | Sí |
| Intervalos acústicos | 62 | 17 | Sí |
| Vinculaciones | 2 | 27 | Sí |
| Diccionario | 135 | 7 | Sí |

Excel 16.0 usó punto y coma como separador de listas, coma decimal y separadores del sistema. La ejecución anterior falló en `COM OpenText`. La importación controlada de CSV en Excel queda pendiente. Las dimensiones corresponden al libro de cotejo de escritorio y su conjunto sintético.

La comprobación selectiva anterior del candidato XLSX registró 20 pruebas en PostgreSQL aislado, 4 casos de formato en una corrida posterior con solapamiento y una descarga autenticada en Chromium a 1440, 390 y 320 px. [Contrato de exportación](EXPORTACION_CSV.md).
