"""
Crea dos tareas en el Programador de tareas de Windows:
  - FichadaEntrada: corre lunes a viernes a HORA_ENTRADA
  - FichadaSalida:  corre lunes a viernes a HORA_SALIDA

El script fichada.py verifica por sí mismo si hoy es día de trabajo remoto
según DIAS_TRABAJO en .env, así que las tareas corren todos los días hábiles
pero solo marcan cuando corresponde.

Ejecutar una vez como Administrador:
  python setup_tareas.py
"""
import subprocess
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SCRIPT_DIR = Path(__file__).resolve().parent
PYTHON = sys.executable
SCRIPT = SCRIPT_DIR / 'fichada.py'

HORA_ENTRADA = os.getenv('HORA_ENTRADA', '08:50')
HORA_SALIDA = os.getenv('HORA_SALIDA', '18:00')

TAREAS = [
    ('FichadaEntrada', 'entrada', HORA_ENTRADA),
    ('FichadaSalida', 'salida', HORA_SALIDA),
]


def crear_tarea(nombre: str, accion: str, hora: str) -> None:
    cmd = [
        'schtasks', '/create',
        '/tn', nombre,
        '/tr', f'"{PYTHON}" "{SCRIPT}" {accion}',
        '/sc', 'WEEKLY',
        '/d', 'MON,TUE,WED,THU,FRI',
        '/st', hora,
        '/f',
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, shell=False)
    if result.returncode == 0:
        print(f'[OK] Tarea "{nombre}" creada — se ejecuta L-V a las {hora}')
    else:
        print(f'[ERROR] No se pudo crear "{nombre}": {result.stderr.strip()}')


if __name__ == '__main__':
    print('Configurando tareas en el Programador de tareas de Windows...\n')
    for nombre, accion, hora in TAREAS:
        crear_tarea(nombre, accion, hora)
    print('\nListo.')
    print('Recordá editar el archivo .env antes de cada semana para actualizar DIAS_TRABAJO.')
