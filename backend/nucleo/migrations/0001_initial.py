# Migración inicial elaborada para el Sprint 1 y 2.
import uuid
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name='Participante', fields=[
            ('codigo',models.CharField(max_length=16,primary_key=True,serialize=False)),
            ('creado_utc',models.DateTimeField(auto_now_add=True)),
        ]),
        migrations.CreateModel(name='Sesion', fields=[
            ('id',models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
            ('fecha_inicio_utc',models.DateTimeField(auto_now_add=True)),
            ('zona_horaria',models.CharField(max_length=64)),
            ('consentimiento_registrado',models.BooleanField(default=False)),
            ('participante',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='sesiones',to='nucleo.participante')),
        ]),
        migrations.CreateModel(name='Bloque', fields=[
            ('id',models.UUIDField(default=uuid.uuid4,editable=False,primary_key=True,serialize=False)),
            ('orden',models.PositiveSmallIntegerField()),
            ('version_tarea',models.CharField(max_length=40)),
            ('semilla',models.PositiveIntegerField()),
            ('configuracion',models.JSONField()),
            ('secuencia',models.JSONField()),
            ('estado',models.CharField(choices=[('en_curso','En curso'),('finalizado','Finalizado'),('interrumpido','Interrumpido')],default='en_curso',max_length=20)),
            ('inicio_utc',models.DateTimeField(auto_now_add=True)),
            ('fin_utc',models.DateTimeField(blank=True,null=True)),
            ('metricas',models.JSONField(default=dict)),
            ('exactitud',models.FloatField(blank=True,null=True)),
            ('tasa_omision',models.FloatField(blank=True,null=True)),
            ('tasa_falsas_alarmas',models.FloatField(blank=True,null=True)),
            ('mediana_latencia_ms',models.FloatField(blank=True,null=True)),
            ('sesion',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='bloques',to='nucleo.sesion')),
        ]),
        migrations.CreateModel(name='Ensayo', fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False)),
            ('orden',models.PositiveSmallIntegerField()),
            ('tipo_estimulo',models.CharField(max_length=20)),
            ('solicitado_ms',models.FloatField()),
            ('presentado_ms',models.FloatField(blank=True,null=True)),
            ('instante_presentacion_utc',models.DateTimeField(blank=True,null=True)),
            ('respondio',models.BooleanField()),
            ('latencia_ms',models.FloatField(blank=True,null=True)),
            ('interrumpido',models.BooleanField(default=False)),
            ('motivo_interrupcion',models.CharField(blank=True,max_length=30)),
            ('clasificacion',models.CharField(max_length=20)),
            ('bloque',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='ensayos',to='nucleo.bloque')),
        ], options={'ordering':['orden']}),
        migrations.CreateModel(name='FichaSala',fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False)),
            ('tipo_sala',models.CharField(max_length=100)),
            ('ocupacion',models.PositiveSmallIntegerField(blank=True,null=True)),
            ('fuente_sonora',models.CharField(blank=True,max_length=120)),
            ('puertas_abiertas',models.BooleanField(null=True)),
            ('ventanas_abiertas',models.BooleanField(null=True)),
            ('temperatura_c',models.FloatField(blank=True,null=True)),
            ('iluminacion_lux',models.FloatField(blank=True,null=True)),
            ('sesion',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,related_name='ficha_sala',to='nucleo.sesion')),
        ]),
        migrations.CreateModel(name='MedicionAcustica',fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False)),
            ('fecha_utc',models.DateTimeField()),
            ('nivel_dba',models.FloatField()),
            ('equipo',models.CharField(default='WT1355A',max_length=80)),
            ('origen_archivo',models.CharField(blank=True,max_length=160)),
            ('sesion',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='mediciones',to='nucleo.sesion')),
        ]),
        migrations.AddConstraint(model_name='bloque',constraint=models.UniqueConstraint(fields=('sesion','orden'),name='un_bloque_por_orden_sesion')),
        migrations.AddConstraint(model_name='ensayo',constraint=models.UniqueConstraint(fields=('bloque','orden'),name='un_ensayo_por_orden_bloque')),
    ]
