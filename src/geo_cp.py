"""Contornos de códigos postales (inigoflores/ds-codigos-postales, 2017) para la web.

Descarga solo las provincias con datos de la AEAT por código postal (y Castellón entera),
con pausa de 1–2 s y caché en data/raw/geo/cp/. Escribe:
    web/geo_cp.js   window.GEO_CP = {municipio_ine: {"vb": viewBox, "cp": {codigo: d}}}
                    + "prov12": todos los CP de la provincia de Castellón
Cada municipio se proyecta en su propio marco (equirectangular local), para dibujarlo solo.
"""
from __future__ import annotations

import json
import random
import time
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "raw" / "geo" / "cp"
URL = "https://raw.githubusercontent.com/inigoflores/ds-codigos-postales/master/data/{}.geojson"
FICHERO = {
    "02": "ALBACETE", "03": "ALICANTE", "04": "ALMERIA", "06": "BADAJOZ", "07": "BALEARES",
    "08": "BARCELONA", "09": "BURGOS", "11": "CADIZ", "12": "CASTELLON", "14": "CORDOBA",
    "15": "A_CORUNA", "17": "GIRONA", "18": "GRANADA", "21": "HUELVA", "23": "JAEN", "24": "LEON",
    "25": "LLEIDA", "26": "LA_RIOJA", "27": "LUGO", "28": "MADRID", "29": "MALAGA", "30": "MURCIA",
    "32": "OURENSE", "33": "ASTURIAS", "35": "LAS_PALMAS", "36": "PONTEVEDRA", "37": "SALAMANCA",
    "38": "TENERIFE", "39": "CANTABRIA", "41": "SEVILLA", "43": "TARRAGONA", "46": "VALENCIA",
    "47": "VALLADOLID", "50": "ZARAGOZA",
}
ANCHO = 600


def descargar(prov: str) -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    f = DIR / f"{FICHERO[prov]}.geojson"
    if not f.exists():
        req = urllib.request.Request(URL.format(FICHERO[prov]), headers={"User-Agent": "cuotas-sindicales"})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        time.sleep(random.uniform(1, 2))
    return f


def proyectar(g: gpd.GeoDataFrame, tol: float):
    """Paths SVG de las geometrías de g, en un marco ajustado a su extensión."""
    g = g.copy()
    g["geometry"] = g.geometry.simplify(tol, preserve_topology=True)
    x0, y0, x1, y1 = g.total_bounds
    k = np.cos(np.radians((y0 + y1) / 2))
    esc = ANCHO / max((x1 - x0) * k, 1e-9)
    alto = (y1 - y0) * esc

    def path(geom):
        out = []
        for p in getattr(geom, "geoms", [geom]):
            for ring in [p.exterior, *p.interiors]:
                if len(ring.coords) < 3:
                    continue
                out.append("M" + "L".join(f"{(x - x0) * k * esc:.1f},{(y1 - y) * esc:.1f}" for x, y in ring.coords) + "Z")
        return "".join(out)

    return {"vb": [0, 0, ANCHO, round(alto, 1)],
            "cp": {r.COD_POSTAL: path(r.geometry) for r in g.itertuples() if not r.geometry.is_empty}}


def main():
    c = pd.read_parquet(ROOT / "data" / "processed" / "codpostal_largo.parquet")
    c = c[(c.año == c.año.max()) & (c.nivel_territorial == "codigo_postal")]
    munis = sorted(m for m in c.codigo_municipio.dropna().unique() if len(m) == 5)
    out = {}
    for prov in sorted({m[:2] for m in munis}):
        if prov not in FICHERO:
            print("sin contornos:", prov)
            continue
        g = gpd.read_file(descargar(prov)).to_crs(4326)
        g["COD_POSTAL"] = g.COD_POSTAL.astype(str).str.zfill(5)
        for m in [m for m in munis if m[:2] == prov]:
            cps = set(c[c.codigo_municipio == m].codigo)
            sub = g[g.COD_POSTAL.isin(cps)].dissolve("COD_POSTAL").reset_index()
            if len(sub):
                out[m] = proyectar(sub, 0.0003)
        if prov == "12":  # provincia de Castellón entera
            out["prov12"] = proyectar(g.dissolve("COD_POSTAL").reset_index(), 0.001)
        print(prov, FICHERO[prov], "ok", flush=True)
    f = ROOT / "web" / "geo_cp.js"
    f.write_text("window.GEO_CP = " + json.dumps(out) + ";\n")
    print("geo_cp.js", round(f.stat().st_size / 1e6, 2), "MB,", len(out), "municipios")


if __name__ == "__main__":
    main()
