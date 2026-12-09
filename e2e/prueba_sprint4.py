"""Comprobaciones del panel, interfaz general y exportaciones del Sprint 4."""
import csv
import io
import json
from pathlib import Path


class Evidencias:
    def __init__(self, salida, axe):
        self.salida = salida
        self.axe = Path(axe).resolve() if axe else None
        self.resultados = []

    def captura(self, page, archivo, *, auditar=True):
        page.screenshot(path=self.salida / f'{archivo}.png', full_page=True, animations='disabled')
        if not auditar or not self.axe:
            return
        if not page.evaluate('Boolean(window.axe)'):
            page.add_script_tag(path=self.axe)
        resultado = page.evaluate("""async () => {
          const r = await axe.run({ runOnly: { type: 'tag',
            values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'] } });
          return { passes: r.passes.length, incomplete: r.incomplete.map(x=>({id:x.id, targets:x.nodes.map(n=>n.target)})),
            violations: r.violations.map(x=>({id:x.id, impact:x.impact, targets:x.nodes.map(n=>n.target)})) };
        }""")
        self.resultados.append({'pantalla': archivo, **resultado})

    def guardar(self):
        (self.salida / 'axe.json').write_text(json.dumps(self.resultados, indent=2, ensure_ascii=False), encoding='utf-8')


def filas(contenido):
    return list(csv.DictReader(io.StringIO(contenido.decode('utf-8-sig'))))


def comprobar_panel(page, navegador, url, salida, evidencia, registrar, codigo, sesion, bloque, sesion_nc, historico, usuario, clave):
    page.get_by_role('button', name='Panel de resultados').click()
    page.get_by_role('heading', name='Sesiones y resultados').wait_for()
    campo = page.get_by_label('Buscar por código o UUID')
    campo.fill('NINGUN-REGISTRO-99')
    page.get_by_role('button', name='Aplicar filtros').click()
    page.get_by_text('No hay sesiones con estos filtros').wait_for()
    registrar('8.1 filtros de sesiones sin resultados', True)
    evidencia.captura(page, '13_sin_resultados')

    campo.fill(codigo)
    page.get_by_role('button', name='Aplicar filtros').click()
    selector = page.get_by_label('Sesión seudónima')
    selector.select_option(sesion)
    page.get_by_role('heading', name='Resultados de la sesión').wait_for()
    page.locator('canvas').nth(3).wait_for()
    canvases = page.locator('canvas')
    dibujo = canvases.evaluate_all("""canvases => canvases.every(c =>
      c.width > 0 && c.height > 0 &&
      c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some((v,i)=>i%4===3 && v>0))""")
    registrar('8.2 cuatro visualizaciones Chart.js dibujadas con datos de API', canvases.count() == 4 and dibujo)
    evidencia.captura(page, '12_panel_resultados')
    page.get_by_text('Tabla de datos', exact=True).first.click()
    registrar('8.3 alternativa accesible de datos de Chart.js', page.get_by_role('table', name='Exactitud, omisiones y falsas alarmas').is_visible())

    page.get_by_label('Exportar solo el bloque del detalle').check()
    with page.expect_download() as captura:
        page.get_by_role('button', name='Resultados por bloque', exact=True).click()
    descarga = captura.value
    archivo = salida / descarga.suggested_filename
    descarga.save_as(archivo)
    exportado = filas(archivo.read_bytes())
    registro = page.request.get(f'{url}/api/bloques/{bloque}/metricas/').json()
    registrar('8.4 descarga real por bloque y equivalencia entre API y CSV', (
        archivo.read_bytes().startswith(b'\xef\xbb\xbf') and len(exportado) == 1
        and exportado[0]['bloque_id'] == bloque and exportado[0]['entorno'] == 'demo'
        and float(exportado[0]['exactitud']) == registro['metricas']['exactitud']
        and float(exportado[0]['mediana_latencia_ms']) == registro['metricas']['mediana_latencia_ms']
    ))

    for tipo in ('ensayos', 'intervalos', 'vinculos', 'diccionario'):
        query = f'?entorno=demo&sesion={sesion}&bloque={bloque}' if tipo != 'diccionario' else ''
        respuesta = page.request.get(f'{url}/api/investigador/exportaciones/{tipo}.csv{query}')
        assert respuesta.status == 200, respuesta.text()
        (salida / f'{tipo}-demo.csv').write_bytes(respuesta.body())
    ensayos = filas((salida / 'ensayos-demo.csv').read_bytes())
    intervalos = filas((salida / 'intervalos-demo.csv').read_bytes())
    vinculo, = filas((salida / 'vinculos-demo.csv').read_bytes())
    latencias_csv = [float(e['latencia_ms']) if e['latencia_ms'] else None for e in ensayos]
    latencias_api = [e['latencia_ms'] for e in registro['ensayos']]
    registrar('8.5 ensayos y solapamiento conservan precisión y procedencia', (
        latencias_csv == latencias_api and len(intervalos) == int(vinculo['n_intervalos'])
        and round(sum(float(f['solapamiento_s']) for f in intervalos), 6) == float(vinculo['cobertura_s'])
        and all(f['sintetico'] == 'true' and f['importacion_sha256'] == vinculo['importacion_sha256'] for f in intervalos)
    ))
    evidencia.captura(page, '14_exportaciones')

    campo.fill(sesion_nc)
    page.get_by_role('button', name='Aplicar filtros').click()
    selector.select_option(sesion_nc)
    page.get_by_role('heading', name='Resultados de la sesión').wait_for()
    page.get_by_text('Este bloque aún no tiene un vínculo acústico').wait_for()
    tabla = page.get_by_role('table', name='Métricas cognitivas').inner_text()
    registrar('8.6 bloque sin vínculo y nulos sin gráfica artificial', tabla.count('NC') == 4 and page.locator('canvas').count() == 0)

    campo.fill(sesion)
    page.get_by_role('button', name='Aplicar filtros').click()
    selector.select_option(sesion)
    page.locator('canvas').nth(3).wait_for()
    dimensiones = []
    for ancho, alto in [(1440, 900), (1024, 768), (768, 1024), (390, 844), (320, 760)]:
        page.set_viewport_size({'width': ancho, 'height': alto})
        medidas = page.evaluate("""async () => {
          await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))
          return [innerWidth, document.documentElement.scrollWidth]
        }""")
        dimensiones.append(medidas)
    registrar('8.7 reflow del panel en cinco resoluciones', all(visible >= total for visible, total in dimensiones), str(dimensiones))
    evidencia.captura(page, '15_panel_movil')
    page.set_viewport_size({'width': 1200, 'height': 900})

    if historico:
        campo.fill(historico)
        page.get_by_role('button', name='Aplicar filtros').click()
        selector.select_option(historico)
        page.get_by_text('Respuesta histórica de la sesión', exact=False).wait_for()
        page.locator('canvas').nth(3).wait_for()
        expectativas = page.get_by_role('table', name='Métricas cognitivas').inner_text()
        registrar('8.8a histórico explicado y decimales de presentación localizados',
                  '37,5 %' in expectativas and '354,4 ms' in expectativas
                  and page.get_by_text('La evaluación de calidad de piloto-v2-demo', exact=False).is_visible()
                  and page.get_by_text('eje dB(A) desde 0', exact=False).is_visible()
                  and page.get_by_role('definition').filter(has_text='60,306 dB(A)').is_visible())
        evidencia.captura(page, '16_panel_historico')
        for tipo in ('bloques', 'ensayos', 'intervalos', 'vinculos'):
            r = page.request.get(f'{url}/api/investigador/exportaciones/{tipo}.csv?entorno=demo&sesion={historico}')
            assert r.status == 200
            (salida / f'{tipo}-historico.csv').write_bytes(r.body())
        h, = filas((salida / 'bloques-historico.csv').read_bytes())
        registrar('8.8 conservación visible y en CSV del resultado histórico', (
            float(h['exactitud']) == .85 and float(h['mediana_latencia_ms']) == 354.4
            and float(h['tasa_omision']) == 0 and float(h['tasa_falsas_alarmas']) == .375
            and float(h['laeq_dba']) == 60.306 and float(h['lamax_dba']) == 65 and float(h['la90_dba']) == 50
            and float(h['cobertura_s']) == float(h['duracion_s']) == 31.533038 and int(h['n_intervalos']) == 32
            and h['metodo_ventana'] == 'ventana-servidor-v1'
        ))

    aislado = navegador.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    otra = aislado.new_page()
    otra.goto(url + '/')
    otra.get_by_role('link', name='Saltar al contenido').focus()
    otra.keyboard.press('Enter')
    registrar('9.1 salto de teclado y movimiento reducido', (
        otra.evaluate("document.activeElement.id === 'contenido' && matchMedia('(prefers-reduced-motion: reduce)').matches")
    ))
    otra.goto(url + '/consentimiento')
    otra.get_by_label('Acepto participar').wait_for()
    boton = otra.get_by_role('button', name='Continuar')
    incompleto = boton.is_disabled()
    otra.get_by_label('Acepto participar').focus()
    otra.keyboard.press('Space')
    registrar('9.2 validación y consentimiento con teclado', incompleto and boton.is_enabled())
    otra.goto(url + '/investigador')
    otra.get_by_role('button', name='Entrar').wait_for()
    protegidas = ('sesiones/', f'sesiones/{sesion}/resultados/', 'exportaciones/bloques.csv')
    registrar('9.3 panel y CSV requieren autenticación', all(
        otra.request.get(f'{url}/api/investigador/{ruta}').status == 403 for ruta in protegidas
    ))
    otra.get_by_label('Usuario').fill(usuario)
    otra.get_by_label('Clave').fill(clave)
    otra.get_by_role('button', name='Entrar').click()
    otra.get_by_role('button', name='Panel de resultados').click()
    otra.get_by_label('Sesión seudónima').wait_for()
    patron = '**/api/investigador/sesiones/?*'
    otra.route(patron, lambda ruta: ruta.abort())
    otra.get_by_role('button', name='Aplicar filtros').click()
    otra.get_by_text('Sin conexión con la aplicación').wait_for()
    evidencia.captura(otra, '17_sin_conexion')
    otra.unroute(patron)
    otra.get_by_role('button', name='Reintentar').click()
    otra.get_by_label('Sesión seudónima').wait_for()
    registrar('9.5 error de conexión recuperable sin recargar', True)
    aislado.clear_cookies()
    otra.get_by_role('button', name='Aplicar filtros').click()
    otra.get_by_text('La sesión del investigador expiró').wait_for()
    registrar('9.6 sesión caducada informa y retorna al acceso', otra.get_by_role('button', name='Entrar').is_visible())
    evidencia.captura(otra, '18_sesion_expirada')
    aislado.close()
