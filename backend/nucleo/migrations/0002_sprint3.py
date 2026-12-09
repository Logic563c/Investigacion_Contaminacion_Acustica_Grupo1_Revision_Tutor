from django.db import migrations, models
import django.db.models.deletion as d
class Migration(migrations.Migration):
    dependencies=[('nucleo','0001_initial')]
    operations=[
        migrations.CreateModel(name='ImportacionAcustica',fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
            ('archivo',models.CharField(max_length=160)),('sha256',models.CharField(max_length=64)),
            ('zona_horaria',models.CharField(max_length=64)),('desfase_s',models.FloatField()),
            ('intervalo_s',models.PositiveSmallIntegerField()),('sintetico',models.BooleanField(default=True)),
            ('creado_utc',models.DateTimeField(auto_now_add=True)),
            ('sesion',models.ForeignKey(on_delete=d.PROTECT,related_name='importaciones',to='nucleo.sesion'))]),
        migrations.AddField(model_name='medicionacustica',name='importacion',field=models.ForeignKey(blank=True,null=True,on_delete=d.PROTECT,related_name='muestras',to='nucleo.importacionacustica')),
        migrations.CreateModel(name='VinculoAcustico',fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
            ('inicio_utc',models.DateTimeField()),('fin_utc',models.DateTimeField()),('indicadores',models.JSONField()),
            ('creado_utc',models.DateTimeField(auto_now_add=True)),
            ('bloque',models.OneToOneField(on_delete=d.PROTECT,related_name='vinculo_acustico',to='nucleo.bloque')),
            ('importacion',models.ForeignKey(on_delete=d.PROTECT,to='nucleo.importacionacustica'))]),
        migrations.CreateModel(name='Percepcion',fields=[
            ('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),
            ('molestia_ruido',models.PositiveSmallIntegerField()),('concentracion_percibida',models.PositiveSmallIntegerField()),
            ('estado_animo',models.PositiveSmallIntegerField()),('version_escala',models.CharField(default='piloto-likert-v1',max_length=40)),
            ('sesion',models.OneToOneField(on_delete=d.CASCADE,related_name='percepcion',to='nucleo.sesion'))])]
