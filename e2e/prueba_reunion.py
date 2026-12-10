"""Recorrido único sobre la copia local aislada de demostración."""
import argparse
import json
import os
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

from prueba_navegador import estado_local, flujo_hasta_tarea, responder
from prueba_sprint4 import Evidencias


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True)
    parser.add_argument('--usuario', default='demo_tutor')
    parser.add_argument('--chrome', help='Ruta a Chrome cuando Chromium de Playwright no está disponible.')
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()
    destino = urlsplit(args.url)
    if destino.hostname != '127.0.0.1' or destino.port in (None, 8080, 8000, 5173):
        parser.error('Utilice la URL de un proyecto de demostración aislado en otro puerto.')
    url = args.url.rstrip('/')
    clave = os.environ['CLAVE_INVESTIGADOR_E2E']
    args.salida.mkdir(parents=True, exist_ok=True)
    evidencia = Evidencias(args.salida, None)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chrome)
        contexto = browser.new_context(
            viewport={'width': 1280, 'height': 900}, locale='es-EC',
            timezone_id='America/Guayaquil', accept_downloads=True,
        )
        page = contexto.new_page()
        salud = page.request.get(f'{url}/api/health/')
        assert salud.ok, salud.status
        estado = salud.json()
        assert estado['ok'] and estado['db'] == 'postgresql' and estado['entorno'] == 'demo', estado
        privado = page.request.get(f'{url}/api/investigador/exportaciones/resultados.xlsx')
        assert privado.status == 403, privado.status

        codigo = flujo_hasta_tarea(page, url, evidencia)
        page.get_by_role('button', name='Comenzar la evaluación').click()
        responder(page, 20)
        page.get_by_role('heading', name='Cuestionario de percepción').wait_for(timeout=20000)
        for campo in ('molestia_ruido', 'concentracion_percibida', 'estado_animo'):
            page.locator(f'label[for="{campo}-3"]').click()
        page.get_by_role('button', name='Enviar respuestas').click()
        page.get_by_role('heading', name='Resultados del bloque').wait_for()
        evidencia.captura(page, '08_cierre')
        sesion = estado_local(page)['sesionId']
        bloque = estado_local(page)['bloqueId']

        page.goto(f'{url}/investigador')
        page.get_by_role('button', name='Entrar').wait_for()
        evidencia.captura(page, '09_acceso_investigador')
        page.get_by_label('Usuario').fill(args.usuario)
        page.get_by_label('Clave').fill(clave)
        page.get_by_role('button', name='Entrar').click()
        page.locator('tbody tr', has_text=codigo).get_by_role('button', name='Abrir').click()
        page.get_by_label('Ocupación (personas, opcional)').fill('14')
        page.get_by_role('button', name='Guardar nueva versión de la ficha').click()
        page.get_by_text('Ficha guardada como versión nueva').wait_for()
        page.get_by_text('2. Importar archivo acústico', exact=True).click()
        sintesis = page.request.get(f'{url}/api/bloques/{bloque}/excel-demo/')
        assert sintesis.ok, sintesis.status
        page.get_by_label('Archivo .xlsx').set_input_files({
            'name': 'SINTETICO_reunion.xlsx',
            'mimeType': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'buffer': sintesis.body(),
        })
        page.get_by_label('Desfase medido a sumar (s)').fill('2')
        page.get_by_label('Cómo se midió el desfase').fill('Desfase simulado para demostración')
        page.get_by_role('button', name='Importar a PostgreSQL').click()
        page.get_by_text('Importación guardada').wait_for()
        page.get_by_text('3. Vincular por fecha y hora', exact=True).click()
        page.get_by_role('button', name='Calcular y vincular').click()
        page.get_by_text('Vínculo guardado').wait_for()
        assert 'SINTÉTICO' in page.locator('.vinculo').inner_text()
        evidencia.captura(page, '11_vinculo_sintetico')

        page.get_by_role('button', name='Panel de resultados').click()
        page.get_by_label('Sesión seudónima').select_option(sesion)
        page.get_by_role('heading', name='Resultados de la sesión').wait_for()
        canvas = page.locator('canvas')
        canvas.nth(3).wait_for()
        page.wait_for_function("""() => document.querySelectorAll('canvas').length === 4 &&
          [...document.querySelectorAll('canvas')].every(c =>
            c.getContext('2d').getImageData(0, 0, c.width, c.height)
              .data.some((v, i) => i % 4 === 3 && v > 0))""")
        evidencia.captura(page, '12_panel_resultados')
        page.get_by_label('Exportar solo el bloque del detalle').check()
        with page.expect_download() as descarga:
            boton = page.get_by_role('button', name='Descargar Excel (.xlsx)', exact=True)
            boton.click()
        archivo = args.salida / 'resultados-reunion.xlsx'
        descarga.value.save_as(archivo)
        enlace = f'{url}/api/bloques/{bloque}/metricas/'
        api = page.request.get(enlace).json()['metricas']
        libro = load_workbook(archivo, read_only=True)
        try:
            dimensiones = {
                hoja.title: [len(filas) - 1, len(filas[0])]
                for hoja in libro if (filas := list(hoja.values))
            }
            assert len(dimensiones) == 6 and 'Metadatos' in dimensiones, dimensiones
            assert dimensiones['Bloques'] == [1, 70] and dimensiones['Ensayos'] == [20, 21]
            assert dimensiones['Intervalos acústicos'][0] > 0
            assert dimensiones['Vinculaciones'][0] == 1
            encabezado, fila = libro['Bloques'].values
            datos = dict(zip(encabezado, fila, strict=True))
            assert datos['bloque_id'] == bloque and datos['codigo_participante'] == codigo
            for metrica in ('exactitud', 'mediana_latencia_ms'):
                assert Decimal(str(datos[metrica])) == Decimal(str(api[metrica])), metrica
        finally:
            libro.close()
        boton.scroll_into_view_if_needed()
        evidencia.captura(page, '14_exportaciones')
        browser.close()

    reporte = {
        'salud': estado, 'participante_simulado': True, 'acceso_investigador': True,
        'vinculo_sintetico': True, 'graficos_dibujados': 4,
        'descarga_sin_autenticar': privado.status, 'xlsx': dimensiones,
        'metricas_cotejadas_con_api': ['exactitud', 'mediana_latencia_ms'],
    }
    texto = json.dumps(reporte, indent=2, ensure_ascii=False)
    (args.salida / 'resultado-selectivo.json').write_text(texto + '\n', encoding='utf-8')
    print(texto)


if __name__ == '__main__':
    main()
