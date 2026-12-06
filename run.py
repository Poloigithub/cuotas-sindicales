"""Regenera todo el proyecto: descargas (con caché), procesado, tests y análisis.

    python run.py              # todo
    python run.py procesar     # solo procesado + tests (usa la caché)

Las descargas de la AEAT son lentas (1–2 s por petición) pero reanudables: lo ya
descargado está en data/raw/ y no se vuelve a pedir.
"""
import subprocess
import sys

PY = sys.executable

DESCARGA = [
    ["src/contexto.py"],
    ["src/crawl.py", "irpf_total", "2013", "2024"],
    ["src/crawl.py", "irpf_ccaa", "2013", "2024"],
    ["src/crawl.py", "castello2023"],
    ["src/crawl.py", "codpostal_total", "2024"],
    ["src/crawl.py", "mercado", "2013", "2024"],
]
PROCESADO = [
    ["src/xlsx_municipios.py", "2023", "2024"],
    ["src/procesar_irpf.py"],
    ["src/procesar_locales.py"],
    ["src/procesar_mercado.py"],
    ["src/marco.py"],
    ["src/analisis.py"],
    ["src/web.py"],
    ["src/geo_cp.py"],
]
TESTS = [["-m", "pytest", "-q", "tests"]]


def run(steps):
    for s in steps:
        print("\n>>>", " ".join(s), flush=True)
        subprocess.run([PY, "-W", "ignore", *s], check=True)


if __name__ == "__main__":
    fase = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if fase == "todo":
        run(DESCARGA)
    run(PROCESADO)
    run(TESTS)
