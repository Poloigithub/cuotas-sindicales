"""Descarga educada con caché en disco para las publicaciones de la AEAT.

- Una petición cada 1–2 s (aleatorio) como máximo.
- Caché en data/raw/<host>/<ruta> : si existe, no se vuelve a pedir.
- Reintentos con espera creciente; si sede. falla, se prueba el espejo www3.
"""
from __future__ import annotations

import random
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
BASE = ("https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/"
        "La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/")
MIRRORS = ("sede.agenciatributaria.gob.es", "www3.agenciatributaria.gob.es")

_session = requests.Session()
_session.headers.update({"User-Agent": UA, "Accept-Language": "es-ES,es;q=0.9"})
_last = 0.0


def cache_path(url: str) -> Path:
    p = urlparse(url)
    path = p.path.lstrip("/")
    if path.endswith("/") or not path:
        path += "index.html"
    if p.query:
        path += "__" + p.query.replace("/", "_").replace("&", "_")
    # normalizamos el host para que sede y www3 compartan caché
    return RAW / "aeat" / path


def _throttle():
    global _last
    wait = random.uniform(1.0, 2.0) - (time.time() - _last)
    if wait > 0:
        time.sleep(wait)
    _last = time.time()


def fetch(url: str, retries: int = 4, binary: bool = False):
    """Devuelve el contenido (str o bytes) usando la caché si existe."""
    cp = cache_path(url)
    if cp.exists() and cp.stat().st_size > 0:
        data = cp.read_bytes()
        return data if binary else data.decode("utf-8", errors="replace")
    p = urlparse(url)
    hosts = [p.netloc] + [h for h in MIRRORS if h != p.netloc and p.netloc in MIRRORS]
    last_err = None
    for host in hosts:
        u = p._replace(netloc=host).geturl()
        for i in range(retries):
            _throttle()
            try:
                r = _session.get(u, timeout=60)
                if r.status_code == 200:
                    cp.parent.mkdir(parents=True, exist_ok=True)
                    cp.write_bytes(r.content)
                    return r.content if binary else r.content.decode("utf-8", errors="replace")
                if r.status_code == 404:
                    last_err = f"404 {u}"
                    break
                last_err = f"{r.status_code} {u}"
            except requests.RequestException as e:  # red
                last_err = f"{e} {u}"
            time.sleep(2 ** (i + 1))
    raise RuntimeError(last_err)


def absolute(base_url: str, href: str) -> str:
    return urljoin(base_url, href)
