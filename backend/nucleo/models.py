"""Modelo de datos.

Migraciones 0001 y 0002 son históricas y no se modifican. Los campos añadidos en 0004 tienen valores por defecto
que identifican los registros previos como datos de demostración (`entorno='demo'`) sin reclasificarlos.
"""
import uuid

from django.db import models
from django.db.models import Q

ENTORNOS = [('demo', 'Demostración'), ('piloto', 'Piloto autorizado')]
NOMBRES_ENTORNOS = [e for e, _ in ENTORNOS]


class Participante(models.Model):
    """Código seudónimo; nunca nombres, cédulas ni correos."""
    codigo = models.CharField(primary_key=True, max_length=16)
    creado_utc = models.DateTimeField(auto_now_add=True)
    entorno = models.CharField(max_length=10, choices=ENTORNOS, default='demo')

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(entorno__in=NOMBRES_ENTORNOS), name='participante_entorno_valido')]


class Sesion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participante = models.ForeignKey(Participante, on_delete=models.PROTECT, related_name='sesiones')
    fecha_inicio_utc = models.DateTimeField(auto_now_add=True)
    zona_horaria = models.CharField(max_length=64)
    consentimiento_registrado = models.BooleanField(default=False)
    entorno = models.CharField(max_length=10, choices=ENTORNOS, default='demo')
    version_consentimiento = models.CharField(max_length=60, blank=True, default='')
    consentimiento_utc = models.DateTimeField(null=True, blank=True)
    token_hash = models.CharField(max_length=64, blank=True, default='')
    ultima_actividad_utc = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(entorno__in=NOMBRES_ENTORNOS), name='sesion_entorno_valido')]


class Bloque(models.Model):
    # Estado de EJECUCIÓN. 'interrumpido' es el valor histórico de piloto-v1 («finalizado con interrupciones»);
    # desde piloto-v2-demo un bloque completo queda 'finalizado' y su CALIDAD va en bloque_valido/calidad.
    ESTADOS = [('en_curso', 'En curso'), ('finalizado', 'Finalizado'),
               ('interrumpido', 'Finalizado con interrupciones (regla histórica piloto-v1)'),
               ('abandonado', 'Abandonado')]
    MOTIVOS_ABANDONO = [('recarga_pagina', 'Recarga o cierre de la página'), ('error_guardado', 'Error de guardado'),
                        ('decision_participante', 'Decisión del participante'),
                        ('interrupcion_prolongada', 'Interrupción prolongada'),
                        ('decision_investigador', 'Decisión del investigador'), ('otro', 'Otro')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sesion = models.ForeignKey(Sesion, on_delete=models.PROTECT, related_name='bloques')
    orden = models.PositiveSmallIntegerField()
    version_tarea = models.CharField(max_length=40)
    semilla = models.PositiveIntegerField()
    configuracion = models.JSONField()
    secuencia = models.JSONField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='en_curso')
    inicio_utc = models.DateTimeField(auto_now_add=True)
    fin_utc = models.DateTimeField(null=True, blank=True)
    metricas = models.JSONField(default=dict)
    exactitud = models.FloatField(null=True, blank=True)
    tasa_omision = models.FloatField(null=True, blank=True)
    tasa_falsas_alarmas = models.FloatField(null=True, blank=True)
    mediana_latencia_ms = models.FloatField(null=True, blank=True)
    # Abandono controlado (B1)
    motivo_abandono = models.CharField(max_length=30, choices=MOTIVOS_ABANDONO, blank=True, default='')
    detalle_abandono = models.CharField(max_length=200, blank=True, default='')
    abandono_utc = models.DateTimeField(null=True, blank=True)
    # Delimitación temporal por estímulos (B6): reloj del navegador corregido con el desfase servidor − cliente
    desfase_reloj_cliente_ms = models.FloatField(null=True, blank=True)
    primer_estimulo_utc = models.DateTimeField(null=True, blank=True)
    fin_ensayos_utc = models.DateTimeField(null=True, blank=True)
    # Calidad metodológica (B3, B5). None = no evaluado (bloques históricos piloto-v1).
    bloque_valido = models.BooleanField(null=True, blank=True)
    calidad = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['sesion', 'orden'], name='un_bloque_por_orden_sesion'),
            models.CheckConstraint(condition=Q(estado__in=['en_curso', 'finalizado', 'interrumpido', 'abandonado']),
                                   name='bloque_estado_valido'),
            models.CheckConstraint(condition=~Q(estado='abandonado') | Q(abandono_utc__isnull=False),
                                   name='bloque_abandono_con_fecha'),
            models.CheckConstraint(condition=Q(exactitud__isnull=True) | Q(exactitud__gte=0, exactitud__lte=1),
                                   name='bloque_exactitud_rango'),
        ]


CLASIFICACIONES = ['acierto', 'omision', 'falsa_alarma', 'rechazo_correcto', 'interrumpido', 'anticipada',
                   'fuera_de_ventana']


class Ensayo(models.Model):
    id = models.BigAutoField(primary_key=True)
    bloque = models.ForeignKey(Bloque, on_delete=models.CASCADE, related_name='ensayos')
    orden = models.PositiveSmallIntegerField()
    tipo_estimulo = models.CharField(max_length=20)
    solicitado_ms = models.FloatField()
    presentado_ms = models.FloatField(null=True, blank=True)
    instante_presentacion_utc = models.DateTimeField(null=True, blank=True)
    respondio = models.BooleanField()
    latencia_ms = models.FloatField(null=True, blank=True)
    interrumpido = models.BooleanField(default=False)
    motivo_interrupcion = models.CharField(max_length=30, blank=True)
    clasificacion = models.CharField(max_length=20)
    # Desde piloto-v2-demo (null en ensayos históricos): tiempos diferenciados y eventos fuera de ventana.
    pintado_ms = models.FloatField(null=True, blank=True)
    respuesta_ms = models.FloatField(null=True, blank=True)
    referencia_latencia = models.CharField(max_length=30, default='presentado_raf')
    pulsaciones_extra = models.JSONField(default=list, blank=True)
    recibido_utc = models.DateTimeField(null=True, blank=True)
    huella_payload = models.CharField(max_length=64, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['bloque', 'orden'], name='un_ensayo_por_orden_bloque'),
            models.CheckConstraint(condition=Q(tipo_estimulo__in=['objetivo', 'no_objetivo']), name='ensayo_tipo_valido'),
            models.CheckConstraint(condition=Q(clasificacion__in=CLASIFICACIONES), name='ensayo_clasificacion_valida'),
            models.CheckConstraint(condition=Q(latencia_ms__isnull=True) | Q(latencia_ms__gte=0), name='ensayo_latencia_no_negativa'),
            models.CheckConstraint(condition=Q(respondio=True) | Q(latencia_ms__isnull=True), name='ensayo_sin_respuesta_sin_latencia'),
        ]
        ordering = ['orden']


class FichaSala(models.Model):
    """Contexto de la sala, versionado por sesión (B12): cada cambio crea una versión nueva; la mayor es la vigente."""
    sesion = models.ForeignKey(Sesion, on_delete=models.CASCADE, related_name='fichas_sala')
    version = models.PositiveSmallIntegerField(default=1)
    registrado_utc = models.DateTimeField(null=True, blank=True)
    registrado_por = models.CharField(max_length=150, blank=True, default='')
    tipo_sala = models.CharField(max_length=100)
    ocupacion = models.PositiveSmallIntegerField(null=True, blank=True)
    fuente_sonora = models.CharField(max_length=120, blank=True)
    puertas_abiertas = models.BooleanField(null=True)
    ventanas_abiertas = models.BooleanField(null=True)
    temperatura_c = models.FloatField(null=True, blank=True)
    iluminacion_lux = models.FloatField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['sesion', 'version'], name='una_version_de_ficha_por_sesion'),
            models.CheckConstraint(condition=Q(temperatura_c__isnull=True) | Q(temperatura_c__gte=-10, temperatura_c__lte=60),
                                   name='ficha_temperatura_rango'),
            models.CheckConstraint(condition=Q(iluminacion_lux__isnull=True) | Q(iluminacion_lux__gte=0), name='ficha_lux_no_negativo'),
        ]
        ordering = ['sesion', 'version']


class ImportacionAcustica(models.Model):
    PONDERACIONES_TEMPORALES = [('F', 'Fast'), ('S', 'Slow'), ('I', 'Impulse'), ('desconocida', 'Desconocida')]
    sesion = models.ForeignKey(Sesion, on_delete=models.PROTECT, related_name='importaciones')
    archivo = models.CharField(max_length=160)
    sha256 = models.CharField(max_length=64)
    zona_horaria = models.CharField(max_length=64)
    desfase_s = models.FloatField()
    intervalo_s = models.PositiveSmallIntegerField()
    sintetico = models.BooleanField(default=True)
    creado_utc = models.DateTimeField(auto_now_add=True)
    # Documentación instrumental (B10). Vacío = no informado; nunca se presume.
    entorno = models.CharField(max_length=10, choices=ENTORNOS, default='demo')
    contrato_importacion = models.CharField(max_length=40, default='provisional-v1')
    equipo_modelo = models.CharField(max_length=80, default='WT1355A')
    equipo_serie = models.CharField(max_length=60, blank=True, default='')
    clase_iec = models.CharField(max_length=40, blank=True, default='')
    ponderacion_frecuencial = models.CharField(max_length=2, default='A')
    ponderacion_temporal = models.CharField(max_length=12, choices=PONDERACIONES_TEMPORALES, default='desconocida')
    posicion = models.CharField(max_length=160, blank=True, default='')
    altura_m = models.FloatField(null=True, blank=True)
    verificacion_realizada = models.BooleanField(null=True, blank=True)
    verificacion_detalle = models.CharField(max_length=200, blank=True, default='')
    metodo_desfase = models.CharField(max_length=200, blank=True, default='')
    registrado_por = models.CharField(max_length=150, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['sesion', 'sha256'], name='importacion_unica_por_archivo_y_sesion'),
            models.CheckConstraint(condition=Q(intervalo_s__gte=1, intervalo_s__lte=60), name='importacion_intervalo_rango'),
            models.CheckConstraint(condition=Q(desfase_s__gte=-86400, desfase_s__lte=86400), name='importacion_desfase_rango'),
            models.CheckConstraint(condition=Q(altura_m__isnull=True) | Q(altura_m__gte=0, altura_m__lte=5), name='importacion_altura_rango'),
            models.CheckConstraint(condition=Q(sintetico=True) | Q(entorno='piloto'), name='importacion_real_solo_en_piloto'),
        ]


class MedicionAcustica(models.Model):
    sesion = models.ForeignKey(Sesion, on_delete=models.CASCADE, related_name='mediciones')
    fecha_utc = models.DateTimeField()
    nivel_dba = models.FloatField()
    equipo = models.CharField(max_length=80, default='WT1355A')
    origen_archivo = models.CharField(max_length=160, blank=True)
    importacion = models.ForeignKey('ImportacionAcustica', null=True, blank=True, on_delete=models.PROTECT, related_name='muestras')

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(nivel_dba__gte=30, nivel_dba__lte=130), name='medicion_nivel_rango')]


class VinculoAcustico(models.Model):
    """Un vínculo por bloque y método: permite conservar el resultado v1 del Hito 3 y calcular v2 al lado."""
    bloque = models.ForeignKey(Bloque, on_delete=models.PROTECT, related_name='vinculos_acusticos')
    importacion = models.ForeignKey(ImportacionAcustica, on_delete=models.PROTECT)
    metodo_ventana = models.CharField(max_length=40, default='ventana-servidor-v1')
    version_indicadores = models.CharField(max_length=40, default='indicadores-v1')
    inicio_utc = models.DateTimeField()
    fin_utc = models.DateTimeField()
    indicadores = models.JSONField()
    creado_utc = models.DateTimeField(auto_now_add=True)
    registrado_por = models.CharField(max_length=150, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['bloque', 'metodo_ventana'], name='un_vinculo_por_bloque_y_metodo'),
            models.CheckConstraint(condition=Q(fin_utc__gt=models.F('inicio_utc')), name='vinculo_intervalo_positivo'),
        ]


class Percepcion(models.Model):
    """Autoinforme del participante. Desde el Sprint 3 corregido: uno por bloque, inmutable (B12).
    El registro histórico del Hito 3 queda asociado solo a la sesión (momento='historico_sin_bloque')."""
    sesion = models.ForeignKey(Sesion, on_delete=models.CASCADE, related_name='percepciones')
    bloque = models.ForeignKey(Bloque, null=True, blank=True, on_delete=models.PROTECT, related_name='percepciones')
    version = models.PositiveSmallIntegerField(default=1)
    momento = models.CharField(max_length=30, default='post_bloque')
    respondido_utc = models.DateTimeField(null=True, blank=True)
    molestia_ruido = models.PositiveSmallIntegerField()
    concentracion_percibida = models.PositiveSmallIntegerField()
    estado_animo = models.PositiveSmallIntegerField()
    version_escala = models.CharField(max_length=40, default='piloto-likert-v1')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['bloque', 'version'], condition=Q(bloque__isnull=False),
                                    name='una_percepcion_por_bloque_y_version'),
            models.CheckConstraint(condition=Q(molestia_ruido__gte=1, molestia_ruido__lte=5), name='percepcion_molestia_1_5'),
            models.CheckConstraint(condition=Q(concentracion_percibida__gte=1, concentracion_percibida__lte=5),
                                   name='percepcion_concentracion_1_5'),
            models.CheckConstraint(condition=Q(estado_animo__gte=1, estado_animo__lte=5), name='percepcion_animo_1_5'),
        ]


class TomaInstrumental(models.Model):
    """Serie técnica autónoma con reloj instrumental sin zona ni corrección."""

    inicio_reloj_instrumento = models.CharField(max_length=19)
    perfil_decodificador = models.CharField(max_length=40)
    sha256_csv = models.CharField(max_length=64, unique=True)
    sha256_manifiesto = models.CharField(max_length=64)
    sha256_intercambio = models.CharField(max_length=64, unique=True)
    sha256_entrada_windows = models.CharField(max_length=64, unique=True)
    sha256_entrada_normalizada = models.CharField(max_length=64)
    registrado_utc = models.DateTimeField(auto_now_add=True)
    registrado_por = models.CharField(max_length=150)


class NivelInstrumental(models.Model):
    toma = models.ForeignKey(TomaInstrumental, on_delete=models.PROTECT, related_name='niveles')
    registro = models.PositiveSmallIntegerField()
    nivel_indicado_db = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        ordering = ('registro',)
        constraints = [
            models.UniqueConstraint(fields=['toma', 'registro'], name='instrumental_registro_unico'),
            models.CheckConstraint(condition=Q(registro__gte=1, registro__lte=120), name='instrumental_registro_rango'),
            models.CheckConstraint(condition=Q(nivel_indicado_db__gte=0, nivel_indicado_db__lte=191.15),
                                   name='instrumental_nivel_codificable'),
        ]
