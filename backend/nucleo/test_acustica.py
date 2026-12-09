from datetime import datetime,timedelta,timezone
from io import BytesIO
import pytest
from openpyxl import Workbook
from .acustica import leer_excel, indicadores, excel_demo
from .metricas import calcular_metricas

T=datetime(2026,12,1,13,tzinfo=timezone.utc)
def xlsx(rows,cols=('fecha','hora','nivel_dba','unidad')):
    w=Workbook(); s=w.active; s.append(cols)
    for r in rows: s.append(r)
    b=BytesIO();w.save(b);return b.getvalue()

def test_importacion_desfase():
    f=xlsx([('2026-12-01','08:00:00',60,'dB(A)')])
    assert leer_excel(f,'America/Guayaquil',2,1)==[(T+timedelta(seconds=2),60)]
@pytest.mark.parametrize('fila',[('mal','08:00:00',60,'dB(A)'),('2026-12-01','mal',60,'dB(A)'),('2026-12-01','08:00:00',60,'dB'),('2026-12-01','08:00:00',140,'dB(A)')])
def test_rechaza_fila(fila):
    with pytest.raises(ValueError): leer_excel(xlsx([fila]),'UTC',0,1)
def test_rechaza_columnas():
    with pytest.raises(ValueError): leer_excel(xlsx([(1,2,3,4)],('a','b','c','d')),'UTC',0,1)
def test_rechaza_duplicado():
    r=('2026-12-01','08:00:00',60,'dB(A)')
    with pytest.raises(ValueError): leer_excel(xlsx([r,r]),'UTC',0,1)
def test_indicadores():
    r=indicadores([(T,60),(T+timedelta(seconds=1),70)],T,T+timedelta(seconds=2),1)
    assert r['laeq_dba']==pytest.approx(67.404,abs=.001)
    assert r['lamax_dba']==70 and r['la90_dba']==60

def test_solapamiento_parcial():
    r=indicadores([(T,60),(T+timedelta(seconds=1),70)],T+timedelta(seconds=.5),T+timedelta(seconds=2),1)
    assert r['laeq_dba']==pytest.approx(68.451,abs=.001)
    assert r['cobertura_s']==1.5

def test_hueco():
    with pytest.raises(ValueError): indicadores([(T,60)],T,T+timedelta(seconds=2),1)
def test_demo():
    ini=T+timedelta(seconds=.2); fin=T+timedelta(seconds=32.7)
    r=indicadores(leer_excel(excel_demo(ini,fin),'UTC',0,1),ini,fin,1)
    assert r['cobertura_s']==32.5 and r['n_intervalos']==33

def test_metricas_denominador_nulo():
    m=calcular_metricas([{'clasificacion':'interrumpido','latencia_ms':None}]);assert m['exactitud'] is None

def test_demo_reloj_atrasado():
    ini=T+timedelta(seconds=.2);fin=T+timedelta(seconds=5.7)
    archivo=excel_demo(ini,fin,desfase_s=2)
    assert indicadores(leer_excel(archivo,'UTC',2,1),ini,fin,1)['cobertura_s']==5.5
    with pytest.raises(ValueError): indicadores(leer_excel(archivo,'UTC',0,1),ini,fin,1)


@pytest.mark.parametrize('fecha,hora', [('2026-03-08', '02:30:00'), ('2026-11-01', '01:30:00')])
def test_excel_rechaza_hora_local_indeterminada(fecha, hora):
    filas = [(fecha, hora, 60, 'dB(A)')]
    with pytest.raises(ValueError, match='hora local ambigua o inexistente'):
        leer_excel(xlsx(filas), 'America/New_York', 0, 1)


@pytest.mark.parametrize('desfase,esperado', [(-2, '2026-12-08T16:19:58+00:00'),
                                            (2, '2026-12-08T16:20:02+00:00')])
def test_excel_aplica_desfase_a_utc_en_ambos_sentidos(desfase, esperado):
    ((instante, nivel),) = leer_excel(xlsx([('2026-12-08', '11:20:00', 60, 'dB(A)')]),
                                    'America/Guayaquil', desfase, 1)
    assert instante.isoformat() == esperado
    assert nivel == 60
