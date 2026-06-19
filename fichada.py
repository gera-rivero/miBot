import argparse
import sys
import os
import logging
from datetime import datetime

import pytz
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('fichada.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger(__name__)

URL = 'https://app.ecom.com.ar/legajo/servlet/com.ecom.gamexamplelogin'
TZ = pytz.timezone('America/Argentina/Buenos_Aires')

DIAS_MAP = {
    'lunes': 0,
    'martes': 1,
    'miercoles': 2,
    'miércoles': 2,
    'jueves': 3,
    'viernes': 4,
    'sabado': 5,
    'sábado': 5,
    'domingo': 6,
}


def es_dia_trabajo() -> bool:
    hoy = datetime.now(TZ).weekday()
    dias_raw = os.getenv('DIAS_TRABAJO', '')
    dias = [d.strip().lower() for d in dias_raw.split(',') if d.strip()]
    dias_num = [DIAS_MAP[d] for d in dias if d in DIAS_MAP]
    return hoy in dias_num


def marcar(accion: str) -> None:
    email = os.getenv('ECOM_EMAIL')
    password = os.getenv('ECOM_PASSWORD')

    if not email or not password:
        log.error('Faltan credenciales. Verificá ECOM_EMAIL y ECOM_PASSWORD en .env')
        sys.exit(1)

    log.info(f'Iniciando fichada de {accion.upper()}...')

    # User-Agent de Chrome desktop: los botones de fichada solo se habilitan
    # cuando el sitio detecta un navegador de PC (no móvil ni headless genérico)
    UA_DESKTOP = (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/125.0.0.0 Safari/537.36'
    )

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(user_agent=UA_DESKTOP)
        page = context.new_page()

        try:
            page.goto(URL, wait_until='networkidle')
            log.info('Página de login cargada')

            # Seleccionar "AD Ecom" en el desplegable
            page.select_option('select', label='AD Ecom')
            log.info('Seleccionado "AD Ecom"')

            # Esperar que aparezcan los campos de credenciales
            page.wait_for_selector('input[type="password"]', timeout=5000)

            # Completar email (prueba selectores comunes)
            for selector in [
                'input[type="email"]',
                'input[name*="email"]',
                'input[name*="Email"]',
                'input[name*="user"]',
                'input[name*="User"]',
            ]:
                if page.locator(selector).count() > 0:
                    page.fill(selector, email)
                    log.info(f'Email ingresado via selector: {selector}')
                    break

            page.fill('input[type="password"]', password)
            log.info('Password ingresado')

            # Enviar formulario de login
            for selector in ['button[type="submit"]', 'input[type="submit"]', 'button:has-text("Ingresar")', 'button:has-text("Login")']:
                if page.locator(selector).count() > 0:
                    page.click(selector)
                    break

            page.wait_for_load_state('networkidle')
            log.info('Login exitoso, cargando dashboard...')

            # Manejar dialogs de browser (alert/confirm) automáticamente
            page.on('dialog', lambda d: d.accept())

            # Hacer clic en el botón de fichada
            texto_boton = 'Marcar Entrada' if accion == 'entrada' else 'Marcar Salida'
            page.get_by_text(texto_boton, exact=True).click()
            log.info(f'Clic en "{texto_boton}"')

            # Confirmar en el popup (modal HTML con botón "Sí")
            try:
                page.get_by_role('button', name='Sí').click(timeout=4000)
                log.info('Confirmado con "Sí" (modal)')
            except PlaywrightTimeout:
                # El popup era un dialog de browser, ya fue aceptado arriba
                log.info('Confirmado via dialog de browser')

            page.wait_for_load_state('networkidle')
            log.info(f'Fichada de {accion.upper()} completada exitosamente.')

        except PlaywrightTimeout as e:
            timestamp = datetime.now(TZ).strftime('%Y%m%d_%H%M%S')
            screenshot = f'error_{accion}_{timestamp}.png'
            page.screenshot(path=screenshot)
            log.error(f'Timeout esperando elemento: {e}')
            log.error(f'Screenshot guardado en: {screenshot}')
            sys.exit(1)

        except Exception as e:
            timestamp = datetime.now(TZ).strftime('%Y%m%d_%H%M%S')
            screenshot = f'error_{accion}_{timestamp}.png'
            page.screenshot(path=screenshot)
            log.error(f'Error inesperado: {e}')
            log.error(f'Screenshot guardado en: {screenshot}')
            sys.exit(1)

        finally:
            context.close()
            browser.close()


def main():
    parser = argparse.ArgumentParser(description='Fichada remota automática ECOM')
    parser.add_argument('accion', choices=['entrada', 'salida'], help='Acción a marcar')
    args = parser.parse_args()

    if not es_dia_trabajo():
        log.info('Hoy no es día de trabajo remoto configurado. No se marca fichada.')
        sys.exit(0)

    marcar(args.accion)


if __name__ == '__main__':
    main()
