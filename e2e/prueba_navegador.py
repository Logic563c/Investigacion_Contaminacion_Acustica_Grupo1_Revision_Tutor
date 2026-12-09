"""Prueba de navegador (Playwright + Chrome) de los recorridos del participante y del investigador.

Requisitos: backend en 127.0.0.1:8000 y `npx vite preview` (compilación de producción) en 127.0.0.1:4173,
un investigador creado con `crear_investigador`. Uso:
    python e2e/prueba_navegador.py --url http://127.0.0.1:4173 --usuario investigadora --clave '...' [--chrome RUTA]
Escribe un resumen JSON y capturas en la carpeta indicada por --salida.
"""
import argparse
import getpass
import json
import os
import random
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from prueba_sprint4 import Evidencias, comprobar_panel

ESTIMULO = '.estimulo'
resultados = []


def registrar(nombre, ok, detalle=''):
    resultados.append({'prueba': nombre, 'ok': bool(ok), 'detalle': detalle})
    print(('OK   ' if ok else 'FALLA') + f' {nombre} {detalle}', flush=True)


def esperar_letra(page, timeout=8000):
    page.wait_for_function("['X','O'].includes(document.querySelector('.estimulo')?.textContent)", timeout=timeout)
    return page.eval_on_selector(ESTIMULO, 'e => e.textContent')


def esperar_fin_letra(page):
    page.wait_for_function("!['X','O'].includes(document.querySelector('.estimulo')?.textContent)", timeout=8000)


def responder(page, n, politica=lambda i, letra: 'normal'):
    """Responde n ensayos. Políticas: normal | anticipada | tardia | fijacion | interrumpir | omitir."""
    page.wait_for_selector(ESTIMULO, timeout=15000)
    for i in range(n):
        p = politica(i, None)
        if p == 'fijacion':
            page.wait_for_function("document.querySelector('.estimulo')?.textContent === '+'", timeout=8000)
            page.keyboard.press('Space')
        if p == 'interrumpir':
            page.wait_for_function("document.querySelector('.estimulo')?.textContent === '+'", timeout=8000)
            page.evaluate("window.dispatchEvent(new Event('blur'))")
            # El ensayo interrumpido no muestra estímulo: pasa de la cruz al intervalo vacío.
            page.wait_for_function("document.querySelector('.estimulo')?.textContent === ''", timeout=8000)
            continue
        if p == 'anticipada':
            # Pulsación sintética en el mismo instante en que la letra entra al DOM (< 100 ms).
            page.evaluate("""() => new Promise(ok => {
                const el = document.querySelector('.estimulo');
                const obs = new MutationObserver(() => {
                  if (['X','O'].includes(el.textContent)) { obs.disconnect();
                    window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Space', key: ' '})); ok(); } });
                obs.observe(el, {childList: true, characterData: true, subtree: true}); })""")
            esperar_fin_letra(page)
            continue
        letra = esperar_letra(page)
        if p == 'tardia' and letra == 'X':
            page.wait_for_timeout(1000)
            page.keyboard.press('Space')
        elif p == 'normal' and letra == 'X':
            page.wait_for_timeout(random.randint(220, 380))
            page.keyboard.press('Space')
        esperar_fin_letra(page)


def api_json(page, ruta, token=None):
    cabeceras = {'X-Sesion-Token': token} if token else {}
    r = page.request.get(ruta, headers=cabeceras)
    return r.status, (r.json() if 'json' in (r.headers.get('content-type') or '') else None)


def estado_local(page):
    return page.evaluate("JSON.parse(sessionStorage.getItem('g1_participante_v2') || '{}')")


def flujo_hasta_tarea(page, url, evidencia=None):
    page.goto(url + '/')
    if evidencia:
        page.get_by_role('link', name='Comenzar').wait_for()
        evidencia.captura(page, '00_inicio')
    page.get_by_role('link', name='Comenzar').click()
    if evidencia:
        page.get_by_label('Acepto participar').wait_for()
        evidencia.captura(page, '01_consentimiento')
    page.get_by_label('Acepto participar').check()
    page.get_by_role('button', name='Continuar').click()
    if evidencia:
        page.get_by_role('button', name='Registrar sesión').wait_for()
        evidencia.captura(page, '02_identificacion')
    page.get_by_role('button', name='Registrar sesión').click()
    codigo = page.locator('.codigo-grande code').inner_text()
    if evidencia:
        evidencia.captura(page, '03_codigo_seudonimo')
    page.get_by_role('button', name='Continuar a las instrucciones').click()
    if evidencia:
        page.get_by_role('button', name='Ir a la práctica').wait_for()
        evidencia.captura(page, '04_instrucciones')
    page.get_by_role('button', name='Ir a la práctica').click()
    if evidencia:
        page.get_by_role('button', name='Iniciar práctica').wait_for()
        evidencia.captura(page, '05_practica')
    page.get_by_role('button', name='Iniciar práctica').click()
    responder(page, 6)
    page.get_by_text('Puede pasar a la evaluación').wait_for(timeout=15000)
    page.get_by_role('button', name='Ir a la evaluación').click()
    if evidencia:
        page.get_by_role('button', name='Comenzar la evaluación').wait_for()
        evidencia.captura(page, '06_evaluacion_preparada')
    return codigo


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:4173')
    ap.add_argument('--usuario', required=True)
    ap.add_argument('--clave', default=os.environ.get('CLAVE_INVESTIGADOR_E2E'))
    ap.add_argument('--axe', default=None, help='Ruta local a axe.min.js')
    ap.add_argument('--historico', default=None, help='UUID de la sesión de ejemplo con el vínculo histórico')
    ap.add_argument('--chrome', default=None)
    ap.add_argument('--salida', default='e2e/salida')
    a = ap.parse_args()
    salida = Path(a.salida); salida.mkdir(parents=True, exist_ok=True)
    a.clave = a.clave or getpass.getpass('Clave del investigador: ')
    evidencia = Evidencias(salida, a.axe)
    errores_consola = []
    respuestas_error = []
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=a.chrome, headless=True) if a.chrome else pw.chromium.launch()
        contexto = navegador.new_context(viewport={'width': 1200, 'height': 900}, locale='es-EC',
                                         timezone_id='America/Guayaquil')
        page = contexto.new_page()
        page.on('console', lambda m: m.type == 'error' and errores_consola.append(m.text))
        page.on('pageerror', lambda e: errores_consola.append(f'pageerror: {e}'))
        page.on('response', lambda r: r.status >= 400 and respuestas_error.append(f'{r.status} {r.request.method} {r.url}'))

        # ---- 1. Recorrido completo con anticipada, pulsación en la cruz, tardía e interrupción
        codigo = flujo_hasta_tarea(page, a.url, evidencia)
        registrar('1.1 práctica con retroalimentación superada', True, f'código {codigo}')
        page.get_by_role('button', name='Comenzar la evaluación').click()

        def politica(i, _):
            return {0: 'anticipada', 1: 'fijacion', 3: 'interrumpir'}.get(i, 'tardia' if i in (2, 4, 5, 6) else 'normal')
        responder(page, 20, politica)
        page.get_by_role('heading', name='Cuestionario de percepción').wait_for(timeout=20000)
        texto = page.locator('main').inner_text()
        registrar('1.2 cuestionario antes del desempeño (F1)', 'Exactitud' not in texto and 'Omisión' not in texto)
        for clave in ('molestia_ruido', 'concentracion_percibida', 'estado_animo'):
            page.locator(f'label[for="{clave}-3"]').click()
        evidencia.captura(page, '07_cuestionario')
        page.get_by_role('button', name='Enviar respuestas').click()
        page.get_by_role('heading', name='Resultados del bloque').wait_for()
        page.get_by_role('button', name='Finalizar').wait_for()
        evidencia.captura(page, '08_cierre')
        cierre = page.locator('main').inner_text()
        registrar('1.3 cierre muestra métricas tras el cuestionario', 'Exactitud' in cierre and 'Anticipados: 1' in cierre,
                  cierre.split('Ensayos válidos')[1].split('.')[0] if 'Ensayos válidos' in cierre else cierre[:200])
        est = estado_local(page)
        bloque1 = est['bloqueId']
        registrar('1.4 sesión seudónima sin datos personales en el almacenamiento',
                  set(est) <= {'consentimiento', 'sesionId', 'token', 'codigo', 'entorno', 'participanteNuevo',
                               'practicaSuperada', 'bloqueId'}, str(sorted(est)))
        page.get_by_role('button', name='Finalizar').click()
        registrar('1.5 finalizar borra la sesión del navegador', estado_local(page) == {})

        # ---- 2. Recarga en medio del bloque → abandono controlado → bloque nuevo
        codigo2 = flujo_hasta_tarea(page, a.url)
        page.get_by_role('button', name='Comenzar la evaluación').click()
        esperar_letra(page)
        evidencia.captura(page, '06a_evaluacion_activa', auditar=False)
        responder(page, 3)
        page.reload()  # recarga en /tarea a mitad del bloque
        aviso = page.get_by_text('El bloque anterior quedó incompleto')
        aviso.wait_for(timeout=10000)
        registrar('2.1 tras recargar se detecta el bloque incompleto', aviso.is_visible())
        evidencia.captura(page, '06b_recuperacion')
        page.get_by_role('button', name='Registrar abandono y continuar').click()
        page.get_by_role('button', name='Comenzar la evaluación').click()
        responder(page, 20)
        page.get_by_role('heading', name='Cuestionario de percepción').wait_for(timeout=20000)
        st, datos = api_json(page, f"{a.url}/api/sesiones/{estado_local(page)['sesionId']}/estado/", estado_local(page)['token'])
        estados = [b['estado'] for b in datos['bloques']]
        registrar('2.2 bloque abandonado (motivo recarga) y bloque nuevo completo', estados == ['abandonado', 'finalizado'],
                  str([(b['estado'], b['motivo_abandono']) for b in datos['bloques']]))
        # Recarga en el cuestionario → vuelve al cuestionario
        page.reload()
        page.goto(a.url + '/')
        page.get_by_role('button', name='Continuar la sesión').click()
        page.get_by_role('heading', name='Cuestionario de percepción').wait_for(timeout=10000)
        registrar('2.3 recuperación lleva al cuestionario pendiente', True)
        token2, sesion2 = estado_local(page)['token'], estado_local(page)['sesionId']

        # ---- 3. Acceso indebido: el token de la sesión 2 no sirve para el bloque 1
        st, _ = api_json(page, f'{a.url}/api/bloques/{bloque1}/resultado/', token2)
        registrar('3.1 token ajeno → 404 en resultado de otro participante', st == 404, f'HTTP {st}')
        st, _ = api_json(page, f'{a.url}/api/bloques/{bloque1}/metricas/')
        registrar('3.2 métricas del investigador sin autenticación → 403', st == 403, f'HTTP {st}')

        # ---- 4. Reutilización del código seudónimo
        contexto2 = navegador.new_context(locale='es-EC')
        p2 = contexto2.new_page()
        p2.on('console', lambda m: m.type == 'error' and errores_consola.append(m.text))
        p2.goto(a.url + '/consentimiento')
        p2.get_by_label('Acepto participar').check()
        p2.get_by_role('button', name='Continuar').click()
        p2.get_by_label('No, ya tengo un código').check()
        p2.get_by_label('Código seudónimo').fill(codigo2)
        p2.get_by_role('button', name='Registrar sesión').click()
        p2.get_by_text('Sesión nueva registrada con su código existente').wait_for()
        registrar('4.1 mismo código en una segunda sesión', p2.locator('.codigo-grande code').inner_text() == codigo2)
        contexto2.close()

        # ---- 5. Investigador: login, ficha, importación sintética, vínculo v2, NC
        page.goto(a.url + '/investigador')
        page.get_by_role('button', name='Entrar').wait_for()
        evidencia.captura(page, '09_acceso_investigador')
        page.get_by_label('Usuario').fill(a.usuario)
        page.get_by_label('Clave').fill('incorrecta-123456')
        page.get_by_role('button', name='Entrar').click()
        page.get_by_text('Credenciales inválidas').wait_for()
        registrar('5.1 credenciales incorrectas rechazadas', True)
        page.get_by_label('Clave').fill(a.clave)
        page.get_by_role('button', name='Entrar').click()
        page.get_by_role('table').wait_for()
        evidencia.captura(page, '10_listado_bloques')
        filas = page.locator('tbody tr')
        registrar('5.2 login y listado de bloques', filas.count() >= 2, f'{filas.count()} bloques')
        page.locator('tbody tr', has_text=codigo).get_by_role('button', name='Abrir').click()
        page.get_by_role('heading', name='1. Ficha de sala (por sesión, versionada)').wait_for()
        page.get_by_label('Ocupación (personas, opcional)').fill('14')
        page.get_by_role('button', name='Guardar nueva versión de la ficha').click()
        page.get_by_text('Ficha guardada como versión nueva').wait_for()
        page.reload()
        page.locator('tbody tr', has_text=codigo).get_by_role('button', name='Abrir').click()
        ocupacion = page.get_by_label('Ocupación (personas, opcional)')
        ocupacion.wait_for()
        precargada = ocupacion.input_value() == '14'
        guardar_ficha = page.get_by_role('button', name='Guardar nueva versión de la ficha')
        for cantidad in ('15', '16'):
            ocupacion.fill(cantidad)
            with page.expect_response(lambda respuesta: respuesta.url.endswith('/ficha/') and respuesta.request.method == 'POST'):
                guardar_ficha.click()
            page.get_by_text('Ficha guardada como versión nueva').wait_for()
        page.get_by_text('Versiones registradas', exact=True).click()
        versiones = page.locator('.detalle form li').all_text_contents()
        registrar('5.2a ficha recuperada e historial completo al guardar nuevas versiones',
                  precargada and len(versiones) == 3 and 'Versión 3' in versiones[0]
                  and 'ocupación 15' in versiones[1] and 'ocupación 14' in versiones[2], str(versiones))
        evidencia.captura(page, '11_ficha_sala')
        page.get_by_text('2. Importar archivo acústico', exact=True).click()
        descarga = page.request.get(f'{a.url}/api/bloques/{bloque1}/excel-demo/')
        archivo = salida / 'SINTETICO_e2e.xlsx'; archivo.write_bytes(descarga.body())
        page.get_by_label('Archivo .xlsx').set_input_files(str(archivo))
        page.get_by_label('Desfase medido a sumar (s)').fill('2')
        page.get_by_label('Cómo se midió el desfase').fill('Desfase simulado del archivo sintético (demo)')
        page.get_by_role('button', name='Importar a PostgreSQL').click()
        page.get_by_text('Importación guardada').wait_for()
        evidencia.captura(page, '11b_importacion_acustica')
        page.get_by_text('3. Vincular por fecha y hora', exact=True).click()
        page.get_by_role('button', name='Calcular y vincular').click()
        page.get_by_text('Vínculo guardado').wait_for()
        vinculo = page.locator('.vinculo').inner_text()
        registrar('5.3 vínculo v2 con etiquetas estimado/proxy', 'ventana-estimulos-v2' in vinculo and 'proxy' in vinculo
                  and 'SINTÉTICO' in vinculo)
        evidencia.captura(page, '11c_vinculacion')
        page.get_by_role('button', name='Importar a PostgreSQL').click()
        page.get_by_text('ya fue importado').wait_for()
        registrar('5.4 importación duplicada rechazada en la interfaz', True)

        # Bloque con todos los ensayos interrumpidos → métricas nulas → NC (F7)
        t = page.request.post(f'{a.url}/api/sesiones/', data={'zona_horaria': 'America/Guayaquil', 'consentimiento': True,
                              'version_consentimiento': 'demo-tecnica-v1'}).json()
        cab = {'X-Sesion-Token': t['token_sesion']}
        b = page.request.post(f"{a.url}/api/sesiones/{t['id']}/bloques/", headers=cab, data={}).json()
        for e in b['secuencia']:
            page.request.post(f"{a.url}/api/bloques/{b['bloque_id']}/ensayos/", headers=cab, data={
                'orden': e['orden'], 'tipo_estimulo': e['tipo_estimulo'], 'solicitado_ms': 1, 'respondio': False,
                'interrumpido': True, 'motivo_interrupcion': 'pestana_oculta'})
        page.request.post(f"{a.url}/api/bloques/{b['bloque_id']}/cerrar/", headers=cab, data={})
        page.reload()
        page.get_by_role('table').wait_for()
        page.locator('tbody tr', has_text=t['codigo_participante']).get_by_role('button', name='Abrir').click()
        page.get_by_text('No válido:').wait_for()
        metricas = page.locator('.detalle .metricas').first.inner_text()
        registrar('5.5 valores nulos se muestran como NC, nunca 0 % (F7)', metricas.count('NC') == 4 and '0,0 %' not in metricas,
                  metricas.replace('\n', ' '))
        page.get_by_role('button', name='Cerrar sesión').click()
        page.get_by_role('button', name='Entrar').wait_for()
        st, _ = api_json(page, f'{a.url}/api/investigador/bloques/')
        registrar('5.6 tras cerrar sesión el listado vuelve a 403', st == 403, f'HTTP {st}')

        # ---- 6. Datos del primer bloque en el servidor (vista del investigador vía API autenticada)
        page.get_by_label('Usuario').fill(a.usuario); page.get_by_label('Clave').fill(a.clave)
        page.get_by_role('button', name='Entrar').click(); page.get_by_role('table').wait_for()
        st, m = api_json(page, f'{a.url}/api/bloques/{bloque1}/metricas/')
        clases = [e['clasificacion'] for e in m['ensayos']]
        extras = [x['fase'] for e in m['ensayos'] for x in e['pulsaciones_extra']]
        registrar('6.1 anticipada, interrupción y pulsaciones fuera de ventana registradas',
                  m['ensayos'][0]['clasificacion'] == 'anticipada' and m['ensayos'][3]['clasificacion'] == 'interrumpido'
                  and 'fijacion' in extras and 'intervalo' in extras,
                  f'clasificaciones={clases[:5]} extras={extras}')
        tiempos = [(e['solicitado_ms'], e['presentado_ms'], e['pintado_ms']) for e in m['ensayos'] if e['pintado_ms']]
        registrar('6.2 tiempos solicitado ≤ presentado ≤ pintado', all(s <= p <= q for s, p, q in tiempos),
                  f'ejemplo {tiempos[5]} · pintado−presentado medio '
                  f'{sum(q - p for _, p, q in tiempos) / len(tiempos):.1f} ms')
        comprobar_panel(page, navegador, a.url, salida, evidencia, registrar, codigo, est['sesionId'], bloque1,
                        t['id'], a.historico, a.usuario, a.clave)
        navegador.close()
    evidencia.guardar()

    # Chrome registra en consola toda respuesta HTTP 4xx. Solo se admiten las provocadas a propósito por la prueba.
    if a.axe:
        violaciones = sum(len(x['violations']) for x in evidencia.resultados)
        registrar('9.4 comprobaciones automáticas de accesibilidad axe-core', violaciones == 0,
                  f'{len(evidencia.resultados)} pantallas, {violaciones} reglas con incidencias')
    inesperadas = [r for r in respuestas_error if not (r.startswith('400 POST') and r.endswith('/api/investigador/login/'))
                   and not (r.startswith('409 POST') and '/importaciones/' in r)]
    otros = [e for e in errores_consola if not e.startswith('Failed to load resource')]
    registrar('7.1 respuestas HTTP con error solo donde la prueba las provoca', not inesperadas, '; '.join(respuestas_error))
    registrar('7.2 sin errores de JavaScript ni otros errores de consola', not otros, '; '.join(otros[:5]))
    (salida / 'resultado.json').write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding='utf-8')
    fallas = [r for r in resultados if not r['ok']]
    print(f'\n{len(resultados) - len(fallas)} de {len(resultados)} comprobaciones aprobadas')
    sys.exit(1 if fallas else 0)


if __name__ == '__main__':
    main()
