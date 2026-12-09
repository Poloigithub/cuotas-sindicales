"""Regenera todo el proyecto: descargas (con caché), procesado, tests y análisis.

    python run.py                    # todo, 2013-2024
    python run.py procesar           # solo procesado + tests (usa la caché)
    python run.py --hasta 2025       # cuando la AEAT publique un ejercicio nuevo

Las descargas de la AEAT son lentas (1–2 s por petición) pero reanudables: lo ya
descargado está en data/raw/ y no se vuelve a pedir. Con --hasta solo se descarga lo
que falta del año nuevo. Si la AEAT cambia el número de la casilla de cuotas sindicales,
hay que añadirlo en src/xlsx_municipios.py (casilla_sindicatos) y lo detectan los tests.
"""
import subprocess
import sys

PY = sys.executable
args = sys.argv[1:]
HASTA = "2024"
if "--hasta" in args:
    i = args.index("--hasta")
    HASTA = args[i + 1]
    del args[i:i + 2]

DESCARGA = [
    ["src/contexto.py"],
    ["src/crawl.py", "irpf_total", "2013", HASTA],
    ["src/crawl.py", "irpf_ccaa", "2013", HASTA],
    ["src/crawl.py", "irpf_ccaa_perfil", "2013", HASTA],
    ["src/crawl.py", "castello2023"],
    ["src/crawl.py", "codpostal_total", HASTA],   # código postal: solo el último año
    ["src/crawl.py", "mercado", "2013", HASTA],
]
PROCESADO = [
    ["src/xlsx_municipios.py", "2023", HASTA],     # los anexos en Excel existen desde 2023
    ["src/procesar_irpf.py"],
    ["src/procesar_locales.py"],
    ["src/procesar_mercado.py"],
    ["src/marco.py"],
    ["src/analisis.py"],
    ["src/profundizar.py"],
    ["src/concentracion.py"],
    ["src/evolucion_ccaa.py"],
    ["src/perfil.py"],
    ["src/epa_cruce.py"],
    ["src/ess_contraste.py"],  # necesita el proyecto hermano ~/Documents/sindicacion; si no está, no hace nada
    ["src/inmigracion.py"],  # la parte ESS necesita el proyecto hermano; si no está, la omite
    ["src/cifras.py"],
    ["src/web.py"],
    ["src/miniatura.py"],
    ["src/geo_cp.py"],
]
TESTS = [["-m", "pytest", "-q", "tests"]]


def run(steps):
    for s in steps:
        print("\n>>>", " ".join(s), flush=True)
        subprocess.run([PY, "-W", "ignore", *s], check=True)


if __name__ == "__main__":
    fase = args[0] if args else "todo"
    if fase == "todo":
        run(DESCARGA)
    run(PROCESADO)
    run(TESTS)
