# Diccionario físico de PostgreSQL

Catálogo `public` reproducido en PostgreSQL 16.12 el 10/12/2026 en un clúster vacío aislado. Incluye 20 tablas y 165 columnas de la copia de revisión `cfa7149`, tras aplicar las seis migraciones del núcleo y las migraciones de Django 5.2.19.

Los tipos, nulabilidad, identidad, claves y restricciones proceden de `pg_catalog`. Las definiciones de la aplicación proceden de los modelos y las migraciones. La última columna identifica las migraciones que crearon o alteraron el campo. Las unidades se anotan cuando corresponden. `—` indica que el atributo no aplica.

La FK describe la restricción de PostgreSQL. Django aplica `PROTECT` o `CASCADE` en su ORM. Los valores por defecto exclusivamente de Python se definen en los modelos. `0005` identifica datos históricos y conserva sus métricas, sin cambios estructurales.

El banco `nucleo_tomainstrumental` → `nucleo_nivelinstrumental` tiene una FK interna y carece de FK a sesión, bloque o importación acústica. `registrado_por` guarda texto. El tiempo de inicio instrumental queda como marca de reloj local. El diccionario de exportación describe columnas del informe y se consulta aparte.

[Modelos Django](../backend/nucleo/models.py) · [Migraciones](../backend/nucleo/migrations/) · [Diccionario de exportación](EXPORTACION_CSV.md)

## Tablas

- [nucleo_bloque](#nucleo_bloque)
- [nucleo_ensayo](#nucleo_ensayo)
- [nucleo_fichasala](#nucleo_fichasala)
- [nucleo_importacionacustica](#nucleo_importacionacustica)
- [nucleo_medicionacustica](#nucleo_medicionacustica)
- [nucleo_nivelinstrumental](#nucleo_nivelinstrumental)
- [nucleo_participante](#nucleo_participante)
- [nucleo_percepcion](#nucleo_percepcion)
- [nucleo_sesion](#nucleo_sesion)
- [nucleo_tomainstrumental](#nucleo_tomainstrumental)
- [nucleo_vinculoacustico](#nucleo_vinculoacustico)
- [auth_group](#auth_group)
- [auth_group_permissions](#auth_group_permissions)
- [auth_permission](#auth_permission)
- [auth_user](#auth_user)
- [auth_user_groups](#auth_user_groups)
- [auth_user_user_permissions](#auth_user_user_permissions)
- [django_content_type](#django_content_type)
- [django_migrations](#django_migrations)
- [django_session](#django_session)

### nucleo_bloque

Tarea Go/No-Go, reloj cliente/servidor, métricas y calidad calculadas.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `uuid` | Sí | — | No | — | — | Identificador de la fila. | Contexto / núcleo 0001 |
| `orden` | `smallint` | — | — | No | `nucleo_bloque_orden_check`, `un_bloque_por_orden_sesion` | índice | Posición dentro del padre. | Contexto / núcleo 0001 |
| `version_tarea` | `character varying(40)` | — | — | No | — | — | Versión de las reglas y parámetros Go/No-Go. | Contexto / núcleo 0001 |
| `semilla` | `integer` | — | — | No | `nucleo_bloque_semilla_check` | — | Semilla para reproducir la secuencia. | Contexto / núcleo 0001 |
| `configuracion` | `jsonb` | — | — | No | — | JSON | Parámetros de tarea congelados para el bloque. | Contexto / núcleo 0001 |
| `secuencia` | `jsonb` | — | — | No | — | JSON | Secuencia ordenada de tipos de estímulo. | Contexto / núcleo 0001 |
| `estado` | `character varying(20)` | — | — | No | `bloque_abandono_con_fecha`, `bloque_estado_valido` | — | Estado de ejecución del bloque. | Contexto / núcleo 0001/0004 |
| `inicio_utc` | `timestamp with time zone` | — | — | No | — | UTC | Inicio de bloque o inicio de la ventana del vínculo, según la tabla. | Contexto / núcleo 0001 |
| `fin_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Cierre de bloque o fin de la ventana del vínculo, según la tabla. | Contexto / núcleo 0001 |
| `metricas` | `jsonb` | — | — | No | — | JSON | Resumen y denominadores de desempeño calculados. | Contexto / núcleo 0001 |
| `exactitud` | `double precision` | — | — | Sí | `bloque_exactitud_rango` | proporción | Aciertos más rechazos correctos sobre ensayos válidos. | Contexto / núcleo 0001 |
| `tasa_omision` | `double precision` | — | — | Sí | — | proporción | Omisiones sobre objetivos válidos. | Contexto / núcleo 0001 |
| `tasa_falsas_alarmas` | `double precision` | — | — | Sí | — | proporción | Falsas alarmas sobre ensayos no objetivo válidos. | Contexto / núcleo 0001 |
| `mediana_latencia_ms` | `double precision` | — | — | Sí | — | ms | Mediana de latencias de aciertos válidos. | Contexto / núcleo 0001 |
| `sesion_id` | `uuid` | — | `nucleo_sesion.id` | No | `un_bloque_por_orden_sesion`, `nucleo_bloque_sesion_id_3b8f8d18` | — | Referencia a nucleo_sesion.id. | Contexto / núcleo 0001 |
| `abandono_utc` | `timestamp with time zone` | — | — | Sí | `bloque_abandono_con_fecha` | UTC | Marca de abandono controlado del bloque. | Contexto / núcleo 0004 |
| `bloque_valido` | `boolean` | — | — | Sí | — | — | Resultado del control de calidad. Nulo cuando no fue evaluado. | Contexto / núcleo 0004 |
| `calidad` | `jsonb` | — | — | No | — | JSON | Motivos y criterios del control de calidad. | Contexto / núcleo 0004 |
| `desfase_reloj_cliente_ms` | `double precision` | — | — | Sí | — | ms | Desfase estimado servidor menos navegador. | Contexto / núcleo 0004 |
| `detalle_abandono` | `character varying(200)` | — | — | No | — | — | Detalle añadido al registrar un abandono. | Contexto / núcleo 0004 |
| `fin_ensayos_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Estimación corregida del final de los ensayos. | Contexto / núcleo 0004 |
| `motivo_abandono` | `character varying(30)` | — | — | No | — | — | Clave del motivo de abandono. | Contexto / núcleo 0004 |
| `primer_estimulo_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Estimación corregida del primer estímulo. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `bloque_abandono_con_fecha` · `CHECK (((NOT ((estado)::text = 'abandonado'::text)) OR (abandono_utc IS NOT NULL)))`
- `bloque_estado_valido` · `CHECK (((estado)::text = ANY ((ARRAY['en_curso'::character varying, 'finalizado'::character varying, 'interrumpido'::character varying, 'abandonado'::character varying])::text[])))`
- `bloque_exactitud_rango` · `CHECK (((exactitud IS NULL) OR ((exactitud >= (0.0)::double precision) AND (exactitud <= (1.0)::double precision))))`
- `nucleo_bloque_orden_check` · `CHECK ((orden >= 0))`
- `nucleo_bloque_pkey` · `PRIMARY KEY (id)`
- `nucleo_bloque_semilla_check` · `CHECK ((semilla >= 0))`
- `nucleo_bloque_sesion_id_3b8f8d18_fk_nucleo_sesion_id` · `FOREIGN KEY (sesion_id) REFERENCES nucleo_sesion(id) DEFERRABLE INITIALLY DEFERRED`
- `un_bloque_por_orden_sesion` · `UNIQUE (sesion_id, orden)`
- `CREATE INDEX nucleo_bloque_sesion_id_3b8f8d18 ON public.nucleo_bloque USING btree (sesion_id)`

</details>

### nucleo_ensayo

Eventos del navegador validados y clasificados por la API.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0001 |
| `orden` | `smallint` | — | — | No | `nucleo_ensayo_orden_check`, `un_ensayo_por_orden_bloque` | índice | Posición dentro del padre. | Contexto / núcleo 0001 |
| `tipo_estimulo` | `character varying(20)` | — | — | No | `ensayo_tipo_valido` | — | Objetivo o no objetivo. | Contexto / núcleo 0001 |
| `solicitado_ms` | `double precision` | — | — | No | — | ms | Marca monotónica de solicitud del estímulo. | Contexto / núcleo 0001 |
| `presentado_ms` | `double precision` | — | — | Sí | — | ms | Marca monotónica estimada de presentación por el navegador. | Contexto / núcleo 0001 |
| `instante_presentacion_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Marca de presentación estimada, corregida al reloj servidor. | Contexto / núcleo 0001 |
| `respondio` | `boolean` | — | — | No | `ensayo_sin_respuesta_sin_latencia` | — | Indica si se registró respuesta. | Contexto / núcleo 0001 |
| `latencia_ms` | `double precision` | — | — | Sí | `ensayo_latencia_no_negativa`, `ensayo_sin_respuesta_sin_latencia` | ms | Latencia estimada de software con la referencia del ensayo. | Contexto / núcleo 0001 |
| `interrumpido` | `boolean` | — | — | No | — | — | Marca de interrupción durante el ensayo. | Contexto / núcleo 0001 |
| `motivo_interrupcion` | `character varying(30)` | — | — | No | — | — | Causa de interrupción registrada por el flujo. | Contexto / núcleo 0001 |
| `clasificacion` | `character varying(20)` | — | — | No | `ensayo_clasificacion_valida` | — | Categoría de ensayo calculada. | Contexto / núcleo 0001 |
| `bloque_id` | `uuid` | — | `nucleo_bloque.id` | No | `un_ensayo_por_orden_bloque`, `nucleo_ensayo_bloque_id_b51cdc31` | — | Referencia a nucleo_bloque.id. | Contexto / núcleo 0001 |
| `huella_payload` | `character varying(64)` | — | — | No | — | SHA-256 | Huella del contenido validado para comprobar reenvíos. | Contexto / núcleo 0004 |
| `pintado_ms` | `double precision` | — | — | Sí | — | ms | Estimación monotónica del pintado del estímulo. | Contexto / núcleo 0004 |
| `pulsaciones_extra` | `jsonb` | — | — | No | — | JSON | Eventos de teclado adicionales durante el ensayo. | Contexto / núcleo 0004 |
| `recibido_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Recepción del ensayo en el servidor. | Contexto / núcleo 0004 |
| `referencia_latencia` | `character varying(30)` | — | — | No | — | — | Referencia de presentación usada en la latencia. | Contexto / núcleo 0004 |
| `respuesta_ms` | `double precision` | — | — | Sí | — | ms | Marca monotónica de respuesta. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `ensayo_clasificacion_valida` · `CHECK (((clasificacion)::text = ANY ((ARRAY['acierto'::character varying, 'omision'::character varying, 'falsa_alarma'::character varying, 'rechazo_correcto'::character varying, 'interrumpido'::character varying, 'anticipada'::character varying, 'fuera_de_ventana'::character varying])::text[])))`
- `ensayo_latencia_no_negativa` · `CHECK (((latencia_ms IS NULL) OR (latencia_ms >= (0.0)::double precision)))`
- `ensayo_sin_respuesta_sin_latencia` · `CHECK ((respondio OR (latencia_ms IS NULL)))`
- `ensayo_tipo_valido` · `CHECK (((tipo_estimulo)::text = ANY ((ARRAY['objetivo'::character varying, 'no_objetivo'::character varying])::text[])))`
- `nucleo_ensayo_bloque_id_b51cdc31_fk_nucleo_bloque_id` · `FOREIGN KEY (bloque_id) REFERENCES nucleo_bloque(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_ensayo_orden_check` · `CHECK ((orden >= 0))`
- `nucleo_ensayo_pkey` · `PRIMARY KEY (id)`
- `un_ensayo_por_orden_bloque` · `UNIQUE (bloque_id, orden)`
- `CREATE INDEX nucleo_ensayo_bloque_id_b51cdc31 ON public.nucleo_ensayo USING btree (bloque_id)`

</details>

### nucleo_fichasala

Contexto introducido por el investigador, versionado por sesión.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0001/0003 |
| `tipo_sala` | `character varying(100)` | — | — | No | — | — | Tipo de espacio declarado. | Contexto / núcleo 0001 |
| `ocupacion` | `smallint` | — | — | Sí | `nucleo_fichasala_ocupacion_check` | personas | Ocupación declarada de la sala. | Contexto / núcleo 0001 |
| `fuente_sonora` | `character varying(120)` | — | — | No | — | — | Fuente sonora descrita por el investigador. | Contexto / núcleo 0001 |
| `puertas_abiertas` | `boolean` | — | — | Sí | — | — | Estado observado de puertas. | Contexto / núcleo 0001 |
| `ventanas_abiertas` | `boolean` | — | — | Sí | — | — | Estado observado de ventanas. | Contexto / núcleo 0001 |
| `temperatura_c` | `double precision` | — | — | Sí | `ficha_temperatura_rango` | °C | Temperatura declarada de la sala. | Contexto / núcleo 0001 |
| `iluminacion_lux` | `double precision` | — | — | Sí | `ficha_lux_no_negativo` | lx | Iluminación declarada de la sala. | Contexto / núcleo 0001 |
| `sesion_id` | `uuid` | — | `nucleo_sesion.id` | No | `una_version_de_ficha_por_sesion`, `nucleo_fichasala_sesion_id_b1e4b304` | — | Referencia a nucleo_sesion.id. | Contexto / núcleo 0001/0004 |
| `registrado_por` | `character varying(150)` | — | — | No | — | — | Cuenta registrada como texto para trazabilidad. | Contexto / núcleo 0004 |
| `registrado_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Hora del registro de la ficha o la toma en la API. | Contexto / núcleo 0004 |
| `version` | `smallint` | — | — | No | `nucleo_fichasala_version_check`, `una_version_de_ficha_por_sesion` | índice | Versión de la ficha o de la respuesta. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `ficha_lux_no_negativo` · `CHECK (((iluminacion_lux IS NULL) OR (iluminacion_lux >= (0.0)::double precision)))`
- `ficha_temperatura_rango` · `CHECK (((temperatura_c IS NULL) OR ((temperatura_c >= ('-10.0'::numeric)::double precision) AND (temperatura_c <= (60.0)::double precision))))`
- `nucleo_fichasala_ocupacion_check` · `CHECK ((ocupacion >= 0))`
- `nucleo_fichasala_pkey` · `PRIMARY KEY (id)`
- `nucleo_fichasala_sesion_id_b1e4b304_fk_nucleo_sesion_id` · `FOREIGN KEY (sesion_id) REFERENCES nucleo_sesion(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_fichasala_version_check` · `CHECK ((version >= 0))`
- `una_version_de_ficha_por_sesion` · `UNIQUE (sesion_id, version)`
- `CREATE INDEX nucleo_fichasala_sesion_id_b1e4b304 ON public.nucleo_fichasala USING btree (sesion_id)`

</details>

### nucleo_importacionacustica

Archivo acústico, parámetros y metadatos declarados en la importación.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0002 |
| `archivo` | `character varying(160)` | — | — | No | — | — | Nombre del archivo importado. | Contexto / núcleo 0002 |
| `sha256` | `character varying(64)` | — | — | No | `importacion_unica_por_archivo_y_sesion` | SHA-256 | Huella del archivo importado. | Contexto / núcleo 0002 |
| `zona_horaria` | `character varying(64)` | — | — | No | — | IANA | Zona declarada para la sesión o los tiempos de importación. | Contexto / núcleo 0002 |
| `desfase_s` | `double precision` | — | — | No | `importacion_desfase_rango` | s | Corrección con signo que se suma a la marca de origen. | Contexto / núcleo 0002 |
| `intervalo_s` | `smallint` | — | — | No | `importacion_intervalo_rango`, `nucleo_importacionacustica_intervalo_s_check` | s | Duración declarada de cada intervalo. | Contexto / núcleo 0002 |
| `sintetico` | `boolean` | — | — | No | `importacion_real_solo_en_piloto` | — | Identifica el origen sintético de la importación. | Contexto / núcleo 0002 |
| `creado_utc` | `timestamp with time zone` | — | — | No | — | UTC | Creación del registro por el servidor. | Contexto / núcleo 0002 |
| `sesion_id` | `uuid` | — | `nucleo_sesion.id` | No | `importacion_unica_por_archivo_y_sesion`, `nucleo_importacionacustica_sesion_id_818cc2d9` | — | Referencia a nucleo_sesion.id. | Contexto / núcleo 0002 |
| `altura_m` | `double precision` | — | — | Sí | `importacion_altura_rango` | m | Altura declarada de colocación del equipo. | Contexto / núcleo 0004 |
| `clase_iec` | `character varying(40)` | — | — | No | — | — | Clase reportada en la ficha de importación. | Contexto / núcleo 0004 |
| `contrato_importacion` | `character varying(40)` | — | — | No | — | — | Versión del contrato aplicado al archivo. | Contexto / núcleo 0004 |
| `entorno` | `character varying(10)` | — | — | No | `importacion_real_solo_en_piloto` | — | Clasificación demo o piloto de los datos. | Contexto / núcleo 0004 |
| `equipo_modelo` | `character varying(80)` | — | — | No | — | — | Modelo de equipo declarado. | Contexto / núcleo 0004 |
| `equipo_serie` | `character varying(60)` | — | — | No | — | — | Número de serie declarado. | Contexto / núcleo 0004 |
| `metodo_desfase` | `character varying(200)` | — | — | No | — | — | Método o procedencia del desfase declarado. | Contexto / núcleo 0004 |
| `ponderacion_frecuencial` | `character varying(2)` | — | — | No | — | — | Ponderación en frecuencia declarada, por ejemplo A. | Contexto / núcleo 0004 |
| `ponderacion_temporal` | `character varying(12)` | — | — | No | — | — | Ponderación temporal declarada, por ejemplo Slow. | Contexto / núcleo 0004 |
| `posicion` | `character varying(160)` | — | — | No | — | — | Ubicación declarada del instrumento. | Contexto / núcleo 0004 |
| `registrado_por` | `character varying(150)` | — | — | No | — | — | Cuenta registrada como texto para trazabilidad. | Contexto / núcleo 0004 |
| `verificacion_detalle` | `character varying(200)` | — | — | No | — | — | Descripción de la comprobación instrumental declarada. | Contexto / núcleo 0004 |
| `verificacion_realizada` | `boolean` | — | — | Sí | — | — | Estado declarado de comprobación del instrumento. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `importacion_altura_rango` · `CHECK (((altura_m IS NULL) OR ((altura_m >= (0.0)::double precision) AND (altura_m <= (5.0)::double precision))))`
- `importacion_desfase_rango` · `CHECK (((desfase_s >= ('-86400.0'::numeric)::double precision) AND (desfase_s <= (86400.0)::double precision)))`
- `importacion_intervalo_rango` · `CHECK (((intervalo_s >= 1) AND (intervalo_s <= 60)))`
- `importacion_real_solo_en_piloto` · `CHECK ((sintetico OR ((entorno)::text = 'piloto'::text)))`
- `importacion_unica_por_archivo_y_sesion` · `UNIQUE (sesion_id, sha256)`
- `nucleo_importacionac_sesion_id_818cc2d9_fk_nucleo_se` · `FOREIGN KEY (sesion_id) REFERENCES nucleo_sesion(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_importacionacustica_intervalo_s_check` · `CHECK ((intervalo_s >= 0))`
- `nucleo_importacionacustica_pkey` · `PRIMARY KEY (id)`
- `CREATE INDEX nucleo_importacionacustica_sesion_id_818cc2d9 ON public.nucleo_importacionacustica USING btree (sesion_id)`

</details>

### nucleo_medicionacustica

Niveles leídos por el importador con marcas temporalmente normalizadas.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0001/0003 |
| `fecha_utc` | `timestamp with time zone` | — | — | No | — | UTC | Inicio de intervalo normalizado a UTC tras aplicar el desfase. | Contexto / núcleo 0001 |
| `nivel_dba` | `double precision` | — | — | No | `medicion_nivel_rango` | dB(A) | Nivel leído para el intervalo de la importación acústica. | Contexto / núcleo 0001 |
| `equipo` | `character varying(80)` | — | — | No | — | — | Modelo asociado al nivel importado. | Contexto / núcleo 0001 |
| `origen_archivo` | `character varying(160)` | — | — | No | — | — | Nombre de archivo asociado al intervalo. | Contexto / núcleo 0001 |
| `sesion_id` | `uuid` | — | `nucleo_sesion.id` | No | `nucleo_medicionacustica_sesion_id_90ddeec6` | — | Referencia a nucleo_sesion.id. | Contexto / núcleo 0001 |
| `importacion_id` | `bigint` | — | `nucleo_importacionacustica.id` | Sí | `nucleo_medicionacustica_importacion_id_87c19a63` | — | Referencia a nucleo_importacionacustica.id. | Contexto / núcleo 0002 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `medicion_nivel_rango` · `CHECK (((nivel_dba >= (30.0)::double precision) AND (nivel_dba <= (130.0)::double precision)))`
- `nucleo_medicionacust_importacion_id_87c19a63_fk_nucleo_im` · `FOREIGN KEY (importacion_id) REFERENCES nucleo_importacionacustica(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_medicionacustica_pkey` · `PRIMARY KEY (id)`
- `nucleo_medicionacustica_sesion_id_90ddeec6_fk_nucleo_sesion_id` · `FOREIGN KEY (sesion_id) REFERENCES nucleo_sesion(id) DEFERRABLE INITIALLY DEFERRED`
- `CREATE INDEX nucleo_medicionacustica_importacion_id_87c19a63 ON public.nucleo_medicionacustica USING btree (importacion_id)`
- `CREATE INDEX nucleo_medicionacustica_sesion_id_90ddeec6 ON public.nucleo_medicionacustica USING btree (sesion_id)`

</details>

### nucleo_nivelinstrumental

Nivel indicado recuperado del historial USB HID y validado por el importador del banco.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0006 |
| `registro` | `smallint` | — | — | No | `instrumental_registro_rango`, `instrumental_registro_unico`, `nucleo_nivelinstrumental_registro_check` | índice | Posición del nivel dentro de la toma autónoma. | Contexto / núcleo 0006 |
| `nivel_indicado_db` | `numeric(5,2)` | — | — | No | `instrumental_nivel_codificable` | dB | Nivel indicado decodificado por USB HID. Su semántica temporal queda abierta. | Contexto / núcleo 0006 |
| `toma_id` | `bigint` | — | `nucleo_tomainstrumental.id` | No | `instrumental_registro_unico`, `nucleo_nivelinstrumental_toma_id_ae4271e8` | — | Referencia a nucleo_tomainstrumental.id. | Contexto / núcleo 0006 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `instrumental_nivel_codificable` · `CHECK (((nivel_indicado_db >= (0)::numeric) AND (nivel_indicado_db <= 191.15)))`
- `instrumental_registro_rango` · `CHECK (((registro >= 1) AND (registro <= 120)))`
- `instrumental_registro_unico` · `UNIQUE (toma_id, registro)`
- `nucleo_nivelinstrume_toma_id_ae4271e8_fk_nucleo_to` · `FOREIGN KEY (toma_id) REFERENCES nucleo_tomainstrumental(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_nivelinstrumental_pkey` · `PRIMARY KEY (id)`
- `nucleo_nivelinstrumental_registro_check` · `CHECK ((registro >= 0))`
- `CREATE INDEX nucleo_nivelinstrumental_toma_id_ae4271e8 ON public.nucleo_nivelinstrumental USING btree (toma_id)`

</details>

### nucleo_participante

Código seudónimo emitido o recuperado por la API de registro.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `codigo` | `character varying(16)` | Sí | — | No | `nucleo_participante_codigo_660c9072_like` | — | Código seudónimo sin nombre, documento ni correo. | Contexto / núcleo 0001 |
| `creado_utc` | `timestamp with time zone` | — | — | No | — | UTC | Creación del registro por el servidor. | Contexto / núcleo 0001 |
| `entorno` | `character varying(10)` | — | — | No | `participante_entorno_valido` | — | Clasificación demo o piloto de los datos. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `nucleo_participante_pkey` · `PRIMARY KEY (codigo)`
- `participante_entorno_valido` · `CHECK (((entorno)::text = ANY ((ARRAY['demo'::character varying, 'piloto'::character varying])::text[])))`
- `CREATE INDEX nucleo_participante_codigo_660c9072_like ON public.nucleo_participante USING btree (codigo varchar_pattern_ops)`

</details>

### nucleo_percepcion

Respuestas del cuestionario o registro histórico asociado a sesión.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0002 |
| `molestia_ruido` | `smallint` | — | — | No | `nucleo_percepcion_molestia_ruido_check`, `percepcion_molestia_1_5` | Likert 1–5 | Molestia por ruido autoinformada. | Contexto / núcleo 0002 |
| `concentracion_percibida` | `smallint` | — | — | No | `nucleo_percepcion_concentracion_percibida_check`, `percepcion_concentracion_1_5` | Likert 1–5 | Concentración autoinformada. | Contexto / núcleo 0002 |
| `estado_animo` | `smallint` | — | — | No | `nucleo_percepcion_estado_animo_check`, `percepcion_animo_1_5` | Likert 1–5 | Estado de ánimo autoinformado. | Contexto / núcleo 0002 |
| `version_escala` | `character varying(40)` | — | — | No | — | — | Versión de los ítems y sus anclajes. | Contexto / núcleo 0002 |
| `sesion_id` | `uuid` | — | `nucleo_sesion.id` | No | `nucleo_percepcion_sesion_id_bd061528` | — | Referencia a nucleo_sesion.id. | Contexto / núcleo 0002/0004 |
| `bloque_id` | `uuid` | — | `nucleo_bloque.id` | Sí | `nucleo_percepcion_bloque_id_f1fa096c`, `una_percepcion_por_bloque_y_version` | — | Referencia a nucleo_bloque.id. | Contexto / núcleo 0004 |
| `momento` | `character varying(30)` | — | — | No | — | — | Momento de aplicación, incluido el caso histórico sin bloque. | Contexto / núcleo 0004 |
| `respondido_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Momento de registro de la respuesta. | Contexto / núcleo 0004 |
| `version` | `smallint` | — | — | No | `nucleo_percepcion_version_check`, `una_percepcion_por_bloque_y_version` | índice | Versión de la ficha o de la respuesta. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `nucleo_percepcion_bloque_id_f1fa096c_fk_nucleo_bloque_id` · `FOREIGN KEY (bloque_id) REFERENCES nucleo_bloque(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_percepcion_concentracion_percibida_check` · `CHECK ((concentracion_percibida >= 0))`
- `nucleo_percepcion_estado_animo_check` · `CHECK ((estado_animo >= 0))`
- `nucleo_percepcion_molestia_ruido_check` · `CHECK ((molestia_ruido >= 0))`
- `nucleo_percepcion_pkey` · `PRIMARY KEY (id)`
- `nucleo_percepcion_sesion_id_bd061528_fk_nucleo_sesion_id` · `FOREIGN KEY (sesion_id) REFERENCES nucleo_sesion(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_percepcion_version_check` · `CHECK ((version >= 0))`
- `percepcion_animo_1_5` · `CHECK (((estado_animo >= 1) AND (estado_animo <= 5)))`
- `percepcion_concentracion_1_5` · `CHECK (((concentracion_percibida >= 1) AND (concentracion_percibida <= 5)))`
- `percepcion_molestia_1_5` · `CHECK (((molestia_ruido >= 1) AND (molestia_ruido <= 5)))`
- `CREATE INDEX nucleo_percepcion_bloque_id_f1fa096c ON public.nucleo_percepcion USING btree (bloque_id)`
- `CREATE INDEX nucleo_percepcion_sesion_id_bd061528 ON public.nucleo_percepcion USING btree (sesion_id)`
- `CREATE UNIQUE INDEX una_percepcion_por_bloque_y_version ON public.nucleo_percepcion USING btree (bloque_id, version) WHERE (bloque_id IS NOT NULL)`

</details>

### nucleo_sesion

Registro de sesión, consentimiento y control de actividad de la API.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `uuid` | Sí | — | No | — | — | Identificador de la fila. | Contexto / núcleo 0001 |
| `fecha_inicio_utc` | `timestamp with time zone` | — | — | No | — | UTC | Inicio de sesión en el servidor. | Contexto / núcleo 0001 |
| `zona_horaria` | `character varying(64)` | — | — | No | — | IANA | Zona declarada para la sesión o los tiempos de importación. | Contexto / núcleo 0001 |
| `consentimiento_registrado` | `boolean` | — | — | No | — | — | Aceptación del consentimiento para el entorno de la sesión. | Contexto / núcleo 0001 |
| `participante_id` | `character varying(16)` | — | `nucleo_participante.codigo` | No | `nucleo_sesion_participante_id_b98df1e5`, `nucleo_sesion_participante_id_b98df1e5_like` | — | Referencia a nucleo_participante.codigo. | Contexto / núcleo 0001 |
| `consentimiento_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Momento de aceptación cuando está disponible. | Contexto / núcleo 0004 |
| `entorno` | `character varying(10)` | — | — | No | `sesion_entorno_valido` | — | Clasificación demo o piloto de los datos. | Contexto / núcleo 0004 |
| `token_hash` | `character varying(64)` | — | — | No | — | SHA-256 | Huella del token de la sesión de participante. | Contexto / núcleo 0004 |
| `ultima_actividad_utc` | `timestamp with time zone` | — | — | Sí | — | UTC | Última actividad registrada para control de sesión. | Contexto / núcleo 0004 |
| `version_consentimiento` | `character varying(60)` | — | — | No | — | — | Versión del consentimiento en el momento de aceptar. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `nucleo_sesion_participante_id_b98df1e5_fk_nucleo_pa` · `FOREIGN KEY (participante_id) REFERENCES nucleo_participante(codigo) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_sesion_pkey` · `PRIMARY KEY (id)`
- `sesion_entorno_valido` · `CHECK (((entorno)::text = ANY ((ARRAY['demo'::character varying, 'piloto'::character varying])::text[])))`
- `CREATE INDEX nucleo_sesion_participante_id_b98df1e5 ON public.nucleo_sesion USING btree (participante_id)`
- `CREATE INDEX nucleo_sesion_participante_id_b98df1e5_like ON public.nucleo_sesion USING btree (participante_id varchar_pattern_ops)`

</details>

### nucleo_tomainstrumental

Manifiesto, CSV derivado y huellas de una toma USB HID técnica.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0006 |
| `inicio_reloj_instrumento` | `character varying(19)` | — | — | No | — | reloj local | Marca textual original del instrumento, sin zona ni corrección. | Contexto / núcleo 0006 |
| `perfil_decodificador` | `character varying(40)` | — | — | No | — | — | Identificador del perfil que interpretó la captura USB HID. | Contexto / núcleo 0006 |
| `sha256_csv` | `character varying(64)` | — | — | No | `nucleo_tomainstrumental_sha256_csv_key`, `nucleo_tomainstrumental_sha256_csv_468b92ef_like` | SHA-256 | Huella del CSV técnico derivado. | Contexto / núcleo 0006 |
| `sha256_manifiesto` | `character varying(64)` | — | — | No | — | SHA-256 | Huella del manifiesto técnico de la captura. | Contexto / núcleo 0006 |
| `sha256_intercambio` | `character varying(64)` | — | — | No | `nucleo_tomainstrumental_sha256_intercambio_key`, `nucleo_tomainstrumental_sha256_intercambio_bcbda31d_like` | SHA-256 | Huella de la bitácora completa de intercambio. | Contexto / núcleo 0006 |
| `sha256_entrada_windows` | `character varying(64)` | — | — | No | `nucleo_tomainstrumental_sha256_entrada_windows_key`, `nucleo_tomainstrumental_sha256_entrada_windows_25bdc12d_like` | SHA-256 | Huella de los reportes de entrada tal como los entregó Windows. | Contexto / núcleo 0006 |
| `sha256_entrada_normalizada` | `character varying(64)` | — | — | No | — | SHA-256 | Huella de los reportes de entrada con el encuadre normalizado. | Contexto / núcleo 0006 |
| `registrado_utc` | `timestamp with time zone` | — | — | No | — | UTC | Hora del registro de la ficha o la toma en la API. | Contexto / núcleo 0006 |
| `registrado_por` | `character varying(150)` | — | — | No | — | — | Cuenta registrada como texto para trazabilidad. | Contexto / núcleo 0006 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `nucleo_tomainstrumental_pkey` · `PRIMARY KEY (id)`
- `nucleo_tomainstrumental_sha256_csv_key` · `UNIQUE (sha256_csv)`
- `nucleo_tomainstrumental_sha256_entrada_windows_key` · `UNIQUE (sha256_entrada_windows)`
- `nucleo_tomainstrumental_sha256_intercambio_key` · `UNIQUE (sha256_intercambio)`
- `CREATE INDEX nucleo_tomainstrumental_sha256_csv_468b92ef_like ON public.nucleo_tomainstrumental USING btree (sha256_csv varchar_pattern_ops)`
- `CREATE INDEX nucleo_tomainstrumental_sha256_entrada_windows_25bdc12d_like ON public.nucleo_tomainstrumental USING btree (sha256_entrada_windows varchar_pattern_ops)`
- `CREATE INDEX nucleo_tomainstrumental_sha256_intercambio_bcbda31d_like ON public.nucleo_tomainstrumental USING btree (sha256_intercambio varchar_pattern_ops)`

</details>

### nucleo_vinculoacustico

Solapamiento por ventana y agregados calculados por el servicio acústico.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Contexto / núcleo 0002 |
| `inicio_utc` | `timestamp with time zone` | — | — | No | `vinculo_intervalo_positivo` | UTC | Inicio de bloque o inicio de la ventana del vínculo, según la tabla. | Contexto / núcleo 0002 |
| `fin_utc` | `timestamp with time zone` | — | — | No | `vinculo_intervalo_positivo` | UTC | Cierre de bloque o fin de la ventana del vínculo, según la tabla. | Contexto / núcleo 0002 |
| `indicadores` | `jsonb` | — | — | No | — | JSON | Agregados acústicos, procedencia y cobertura de la ventana. | Contexto / núcleo 0002 |
| `creado_utc` | `timestamp with time zone` | — | — | No | — | UTC | Creación del registro por el servidor. | Contexto / núcleo 0002 |
| `bloque_id` | `uuid` | — | `nucleo_bloque.id` | No | `un_vinculo_por_bloque_y_metodo`, `nucleo_vinculoacustico_bloque_id_96e99f0d` | — | Referencia a nucleo_bloque.id. | Contexto / núcleo 0002/0004 |
| `importacion_id` | `bigint` | — | `nucleo_importacionacustica.id` | No | `nucleo_vinculoacustico_importacion_id_1de87d4b` | — | Referencia a nucleo_importacionacustica.id. | Contexto / núcleo 0002 |
| `metodo_ventana` | `character varying(40)` | — | — | No | `un_vinculo_por_bloque_y_metodo` | — | Método versionado de delimitación y solapamiento. | Contexto / núcleo 0004 |
| `registrado_por` | `character varying(150)` | — | — | No | — | — | Cuenta registrada como texto para trazabilidad. | Contexto / núcleo 0004 |
| `version_indicadores` | `character varying(40)` | — | — | No | — | — | Versión del cálculo de indicadores y la cobertura. | Contexto / núcleo 0004 |

<details>
<summary>Restricciones e índices efectivos</summary>

- `nucleo_vinculoacusti_importacion_id_1de87d4b_fk_nucleo_im` · `FOREIGN KEY (importacion_id) REFERENCES nucleo_importacionacustica(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_vinculoacustico_bloque_id_96e99f0d_fk_nucleo_bloque_id` · `FOREIGN KEY (bloque_id) REFERENCES nucleo_bloque(id) DEFERRABLE INITIALLY DEFERRED`
- `nucleo_vinculoacustico_pkey` · `PRIMARY KEY (id)`
- `un_vinculo_por_bloque_y_metodo` · `UNIQUE (bloque_id, metodo_ventana)`
- `vinculo_intervalo_positivo` · `CHECK ((fin_utc > inicio_utc))`
- `CREATE INDEX nucleo_vinculoacustico_bloque_id_96e99f0d ON public.nucleo_vinculoacustico USING btree (bloque_id)`
- `CREATE INDEX nucleo_vinculoacustico_importacion_id_1de87d4b ON public.nucleo_vinculoacustico USING btree (importacion_id)`

</details>

### auth_group

Grupos internos de autenticación Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `integer` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `name` | `character varying(150)` | — | — | No | `auth_group_name_key`, `auth_group_name_a6ea08ec_like` | — | Nombre del grupo, permiso o migración según la tabla. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_group_name_key` · `UNIQUE (name)`
- `auth_group_pkey` · `PRIMARY KEY (id)`
- `CREATE INDEX auth_group_name_a6ea08ec_like ON public.auth_group USING btree (name varchar_pattern_ops)`

</details>

### auth_group_permissions

Asignación de permisos a grupos de autenticación.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `group_id` | `integer` | — | `auth_group.id` | No | `auth_group_permissions_group_id_permission_id_0cd325b0_uniq`, `auth_group_permissions_group_id_b120cbf9` | — | Referencia a auth_group.id. | Django / auth |
| `permission_id` | `integer` | — | `auth_permission.id` | No | `auth_group_permissions_group_id_permission_id_0cd325b0_uniq`, `auth_group_permissions_permission_id_84c5c92e` | — | Referencia a auth_permission.id. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` · `FOREIGN KEY (permission_id) REFERENCES auth_permission(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` · `FOREIGN KEY (group_id) REFERENCES auth_group(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` · `UNIQUE (group_id, permission_id)`
- `auth_group_permissions_pkey` · `PRIMARY KEY (id)`
- `CREATE INDEX auth_group_permissions_group_id_b120cbf9 ON public.auth_group_permissions USING btree (group_id)`
- `CREATE INDEX auth_group_permissions_permission_id_84c5c92e ON public.auth_group_permissions USING btree (permission_id)`

</details>

### auth_permission

Permisos de modelo gestionados por Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `integer` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `name` | `character varying(255)` | — | — | No | — | — | Nombre del grupo, permiso o migración según la tabla. | Django / auth |
| `content_type_id` | `integer` | — | `django_content_type.id` | No | `auth_permission_content_type_id_codename_01ab375a_uniq`, `auth_permission_content_type_id_2f476e4b` | — | Referencia a django_content_type.id. | Django / auth |
| `codename` | `character varying(100)` | — | — | No | `auth_permission_content_type_id_codename_01ab375a_uniq` | — | Código de permiso asociado al tipo de modelo. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_permission_content_type_id_2f476e4b_fk_django_co` · `FOREIGN KEY (content_type_id) REFERENCES django_content_type(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_permission_content_type_id_codename_01ab375a_uniq` · `UNIQUE (content_type_id, codename)`
- `auth_permission_pkey` · `PRIMARY KEY (id)`
- `CREATE INDEX auth_permission_content_type_id_2f476e4b ON public.auth_permission USING btree (content_type_id)`

</details>

### auth_user

Cuentas de acceso Django. El investigador accede con capacidad de personal.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `integer` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `password` | `character varying(128)` | — | — | No | — | — | Verificador de contraseña Django, con algoritmo y sal. | Django / auth |
| `last_login` | `timestamp with time zone` | — | — | Sí | — | UTC | Último inicio de sesión de la cuenta. | Django / auth |
| `is_superuser` | `boolean` | — | — | No | — | — | Marca de acceso con privilegios completos de Django. | Django / auth |
| `username` | `character varying(150)` | — | — | No | `auth_user_username_key`, `auth_user_username_6821ab7c_like` | — | Identificador de inicio de sesión, único. | Django / auth |
| `first_name` | `character varying(150)` | — | — | No | — | — | Nombre opcional del usuario de autenticación. | Django / auth |
| `last_name` | `character varying(150)` | — | — | No | — | — | Apellido opcional del usuario de autenticación. | Django / auth |
| `email` | `character varying(254)` | — | — | No | — | — | Correo opcional del usuario de autenticación. | Django / auth |
| `is_staff` | `boolean` | — | — | No | — | — | Marca de personal que habilita el acceso del investigador. | Django / auth |
| `is_active` | `boolean` | — | — | No | — | — | Indica si la cuenta de autenticación está activa. | Django / auth |
| `date_joined` | `timestamp with time zone` | — | — | No | — | UTC | Fecha de alta de la cuenta. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_user_pkey` · `PRIMARY KEY (id)`
- `auth_user_username_key` · `UNIQUE (username)`
- `CREATE INDEX auth_user_username_6821ab7c_like ON public.auth_user USING btree (username varchar_pattern_ops)`

</details>

### auth_user_groups

Pertenencia de cuentas Django a grupos.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `user_id` | `integer` | — | `auth_user.id` | No | `auth_user_groups_user_id_group_id_94350c0c_uniq`, `auth_user_groups_user_id_6a12ed8b` | — | Referencia a auth_user.id. | Django / auth |
| `group_id` | `integer` | — | `auth_group.id` | No | `auth_user_groups_user_id_group_id_94350c0c_uniq`, `auth_user_groups_group_id_97559544` | — | Referencia a auth_group.id. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_user_groups_group_id_97559544_fk_auth_group_id` · `FOREIGN KEY (group_id) REFERENCES auth_group(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_user_groups_pkey` · `PRIMARY KEY (id)`
- `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` · `FOREIGN KEY (user_id) REFERENCES auth_user(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_user_groups_user_id_group_id_94350c0c_uniq` · `UNIQUE (user_id, group_id)`
- `CREATE INDEX auth_user_groups_group_id_97559544 ON public.auth_user_groups USING btree (group_id)`
- `CREATE INDEX auth_user_groups_user_id_6a12ed8b ON public.auth_user_groups USING btree (user_id)`

</details>

### auth_user_user_permissions

Permisos directos de las cuentas Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / auth |
| `user_id` | `integer` | — | `auth_user.id` | No | `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq`, `auth_user_user_permissions_user_id_a95ead1b` | — | Referencia a auth_user.id. | Django / auth |
| `permission_id` | `integer` | — | `auth_permission.id` | No | `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq`, `auth_user_user_permissions_permission_id_1fbb5f2c` | — | Referencia a auth_permission.id. | Django / auth |

<details>
<summary>Restricciones e índices efectivos</summary>

- `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` · `FOREIGN KEY (permission_id) REFERENCES auth_permission(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_user_user_permissions_pkey` · `PRIMARY KEY (id)`
- `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` · `FOREIGN KEY (user_id) REFERENCES auth_user(id) DEFERRABLE INITIALLY DEFERRED`
- `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` · `UNIQUE (user_id, permission_id)`
- `CREATE INDEX auth_user_user_permissions_permission_id_1fbb5f2c ON public.auth_user_user_permissions USING btree (permission_id)`
- `CREATE INDEX auth_user_user_permissions_user_id_a95ead1b ON public.auth_user_user_permissions USING btree (user_id)`

</details>

### django_content_type

Catálogo de tipos de modelo gestionado por Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `integer` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / django_content_type |
| `app_label` | `character varying(100)` | — | — | No | `django_content_type_app_label_model_76bd3d3b_uniq` | — | Etiqueta de la aplicación Django del modelo. | Django / django_content_type |
| `model` | `character varying(100)` | — | — | No | `django_content_type_app_label_model_76bd3d3b_uniq` | — | Nombre del modelo en el catálogo Django. | Django / django_content_type |

<details>
<summary>Restricciones e índices efectivos</summary>

- `django_content_type_app_label_model_76bd3d3b_uniq` · `UNIQUE (app_label, model)`
- `django_content_type_pkey` · `PRIMARY KEY (id)`

</details>

### django_migrations

Registro de migraciones aplicadas por Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | `bigint` | Sí | — | No | `IDENTITY BY DEFAULT` | — | Identificador de la fila. | Django / django_migrations |
| `app` | `character varying(255)` | — | — | No | — | — | Aplicación a la que pertenece la migración aplicada. | Django / django_migrations |
| `name` | `character varying(255)` | — | — | No | — | — | Nombre del grupo, permiso o migración según la tabla. | Django / django_migrations |
| `applied` | `timestamp with time zone` | — | — | No | — | UTC | Instante de aplicación de la migración. | Django / django_migrations |

<details>
<summary>Restricciones e índices efectivos</summary>

- `django_migrations_pkey` · `PRIMARY KEY (id)`

</details>

### django_session

Sesiones de autenticación de Django.

| Columna | Tipo PostgreSQL | PK | FK destino | Admite NULL | Restricciones o índices | Unidad | Descripción | Procedencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `session_key` | `character varying(40)` | Sí | — | No | `django_session_session_key_c0390e0f_like` | — | Clave de la sesión web del investigador. | Django / django_session |
| `session_data` | `text` | — | — | No | — | — | Contenido serializado y firmado de la sesión Django. | Django / django_session |
| `expire_date` | `timestamp with time zone` | — | — | No | `django_session_expire_date_a5c62663` | UTC | Fecha de expiración de la sesión Django. | Django / django_session |

<details>
<summary>Restricciones e índices efectivos</summary>

- `django_session_pkey` · `PRIMARY KEY (session_key)`
- `CREATE INDEX django_session_expire_date_a5c62663 ON public.django_session USING btree (expire_date)`
- `CREATE INDEX django_session_session_key_c0390e0f_like ON public.django_session USING btree (session_key varchar_pattern_ops)`

</details>

## Cotejo de esquema

- PostgreSQL informó estas definiciones con `pg_catalog` y `pg_dump --schema-only`.
- `makemigrations nucleo --check --dry-run` no detectó diferencias entre modelos y migraciones.
- Se cotejó el conjunto de columnas del catálogo con el modelo Django de cada tabla gestionada.
