"""Pruebas sin base de datos (Sprint 2). Ejecutar desde backend/: python -m pytest pruebas -q"""
from nucleo.configuracion_tarea import VERSIONES, generar_secuencia
from nucleo.metricas import clasificar, calcular_metricas

def test_generador_reproducible_y_proporcion():
    x=generar_secuencia('piloto-v1',42)
    assert x==generar_secuencia('piloto-v1',42)
    assert len(x)==20
    assert sum(e['tipo_estimulo']=='objetivo' for e in x)==12
    assert x!=generar_secuencia('piloto-v1',44)

def test_clasificaciones_mutuamente_excluyentes():
    assert clasificar('objetivo',True)=='acierto'
    assert clasificar('objetivo',False)=='omision'
    assert clasificar('no_objetivo',True)=='falsa_alarma'
    assert clasificar('no_objetivo',False)=='rechazo_correcto'
    assert clasificar('objetivo',True,True)=='interrumpido'

def test_metricas_con_mediana_y_exclusiones():
    d=[{'clasificacion':x,'latencia_ms':t} for x,t in [
        ('acierto',220),('acierto',320),('omision',None),
        ('falsa_alarma',150),('rechazo_correcto',None),('interrumpido',None)]]
    m=calcular_metricas(d)
    assert m['n_ensayos_validos']==5
    assert m['n_interrumpidos']==1
    assert m['exactitud']==3/5
    assert m['tasa_omision']==1/3
    assert m['tasa_falsas_alarmas']==1/2
    assert m['mediana_latencia_ms']==270

def test_denominadores_nulos_no_son_cero():
    m=calcular_metricas([{'clasificacion':'interrumpido','latencia_ms':None}])
    assert m['exactitud'] is None
    assert m['tasa_omision'] is None
    assert m['tasa_falsas_alarmas'] is None
    assert m['mediana_latencia_ms'] is None
    x=calcular_metricas([{'clasificacion':'acierto','latencia_ms':100}])
    assert x['tasa_falsas_alarmas'] is None
