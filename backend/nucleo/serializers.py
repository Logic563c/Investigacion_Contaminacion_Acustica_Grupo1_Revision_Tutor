from rest_framework import serializers

from .acustica import validar_zona
from .configuracion_tarea import VERSIONES_ACTIVAS, VERSION_ACTIVA
from .escalas import ESCALAS, ESCALA_ACTIVA
from .models import Bloque


def _zona(value):
    if not validar_zona(value):
        raise serializers.ValidationError('Zona horaria IANA no reconocida (p. ej. America/Guayaquil).')
    return value


class SesionCrearSerializer(serializers.Serializer):
    zona_horaria = serializers.CharField(max_length=64)
    consentimiento = serializers.BooleanField()
    version_consentimiento = serializers.CharField(max_length=60)
    codigo_participante = serializers.RegexField(r'^[0-9A-F]{12}$', required=False, allow_blank=True,
                                                 error_messages={'invalid': 'Código seudónimo con formato inválido.'})

    validate_zona_horaria = staticmethod(_zona)

    def validate_consentimiento(self, value):
        if not value:
            raise serializers.ValidationError('Se requiere consentimiento para iniciar una sesión.')
        return value


class BloqueCrearSerializer(serializers.Serializer):
    version_tarea = serializers.ChoiceField(choices=VERSIONES_ACTIVAS, default=VERSION_ACTIVA)
    reloj_cliente_utc = serializers.DateTimeField(required=False, allow_null=True)


class PulsacionExtraSerializer(serializers.Serializer):
    fase = serializers.ChoiceField(choices=['fijacion', 'estimulo', 'intervalo'])
    t_ms = serializers.FloatField(min_value=0, max_value=10_000_000)


class EnsayoCrearSerializer(serializers.Serializer):
    orden = serializers.IntegerField(min_value=1, max_value=1000)
    tipo_estimulo = serializers.ChoiceField(choices=['objetivo', 'no_objetivo'])
    solicitado_ms = serializers.FloatField(min_value=0, max_value=10_000_000)
    presentado_ms = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=10_000_000)
    pintado_ms = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=10_000_000)
    instante_presentacion_utc = serializers.DateTimeField(required=False, allow_null=True)
    respondio = serializers.BooleanField()
    respuesta_ms = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=10_000_000)
    latencia_ms = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=60_000)
    interrumpido = serializers.BooleanField(default=False)
    motivo_interrupcion = serializers.ChoiceField(
        choices=['', 'pestana_oculta', 'perdida_foco'], default='', required=False, allow_blank=True)
    pulsaciones_extra = PulsacionExtraSerializer(many=True, required=False, default=list, max_length=50)

    def validate(self, attrs):
        interrumpido = attrs.get('interrumpido', False)
        respondio = attrs['respondio']
        latencia = attrs.get('latencia_ms')
        presentacion = attrs.get('presentado_ms')
        instante = attrs.get('instante_presentacion_utc')
        if interrumpido:
            if respondio or latencia is not None:
                raise serializers.ValidationError('Ensayo interrumpido: sin respuesta ni latencia.')
            if not attrs.get('motivo_interrupcion'):
                raise serializers.ValidationError('Falta motivo de interrupción.')
        elif presentacion is None or instante is None:
            raise serializers.ValidationError('Ensayo válido: requieren momento presentado e instante UTC.')
        if respondio and latencia is None:
            raise serializers.ValidationError('Respuesta registrada sin latencia.')
        if not respondio and latencia is not None:
            raise serializers.ValidationError('No hay respuesta pero se recibió latencia.')
        if presentacion is not None and presentacion < attrs['solicitado_ms']:
            raise serializers.ValidationError('La presentación precede a la solicitud.')
        pintado = attrs.get('pintado_ms')
        if pintado is not None and presentacion is not None and pintado < presentacion:
            raise serializers.ValidationError('El pintado estimado no puede preceder a la presentación.')
        return attrs


class AbandonoSerializer(serializers.Serializer):
    motivo = serializers.ChoiceField(choices=[m for m, _ in Bloque.MOTIVOS_ABANDONO])
    detalle = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')


class PercepcionSerializer(serializers.Serializer):
    version_escala = serializers.ChoiceField(choices=[ESCALA_ACTIVA])
    molestia_ruido = serializers.IntegerField(min_value=1, max_value=5)
    concentracion_percibida = serializers.IntegerField(min_value=1, max_value=5)
    estado_animo = serializers.IntegerField(min_value=1, max_value=5)

    def validate(self, attrs):
        items = {i['clave'] for i in ESCALAS[attrs['version_escala']]['items']}
        if items != {'molestia_ruido', 'concentracion_percibida', 'estado_animo'}:
            raise serializers.ValidationError('La escala no coincide con los campos registrados.')
        return attrs


CAMPOS_FICHA = ('tipo_sala', 'ocupacion', 'fuente_sonora', 'puertas_abiertas', 'ventanas_abiertas',
                'temperatura_c', 'iluminacion_lux')


class FichaSerializer(serializers.Serializer):
    tipo_sala = serializers.ChoiceField(choices=['aula', 'biblioteca', 'otra'])
    ocupacion = serializers.IntegerField(min_value=0, max_value=1000, allow_null=True)
    fuente_sonora = serializers.CharField(max_length=120, allow_blank=True)
    puertas_abiertas = serializers.BooleanField(allow_null=True)
    ventanas_abiertas = serializers.BooleanField(allow_null=True)
    temperatura_c = serializers.FloatField(min_value=-10, max_value=60, allow_null=True)
    iluminacion_lux = serializers.FloatField(min_value=0, max_value=200000, allow_null=True)


class ImportacionSerializer(serializers.Serializer):
    archivo = serializers.FileField()
    zona_horaria = serializers.CharField(max_length=64)
    desfase_s = serializers.FloatField(min_value=-86400, max_value=86400)
    intervalo_s = serializers.IntegerField(min_value=1, max_value=60)
    sintetico = serializers.BooleanField()
    metodo_desfase = serializers.CharField(max_length=200)
    equipo_modelo = serializers.CharField(max_length=80, default='WT1355A')
    equipo_serie = serializers.CharField(max_length=60, required=False, allow_blank=True, default='')
    clase_iec = serializers.CharField(max_length=40, required=False, allow_blank=True, default='')
    ponderacion_frecuencial = serializers.ChoiceField(choices=['A', 'C', 'Z'], default='A')
    ponderacion_temporal = serializers.ChoiceField(choices=['F', 'S', 'I', 'desconocida'], default='desconocida')
    posicion = serializers.CharField(max_length=160, required=False, allow_blank=True, default='')
    altura_m = serializers.FloatField(min_value=0, max_value=5, required=False, allow_null=True, default=None)
    verificacion_realizada = serializers.BooleanField(required=False, allow_null=True, default=None)
    verificacion_detalle = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')

    validate_zona_horaria = staticmethod(_zona)


class VinculoSerializer(serializers.Serializer):
    importacion_id = serializers.IntegerField(min_value=1)
    metodo_ventana = serializers.ChoiceField(choices=['ventana-servidor-v1', 'ventana-estimulos-v2'],
                                             default='ventana-estimulos-v2')
