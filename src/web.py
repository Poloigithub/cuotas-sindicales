"""Prepara los datos de la web (carpeta web/, publicada en GitHub Pages).

    web/datos.js          window.DATOS = {...}  (desde web/datos.json, que escribe analisis.py)
    web/geo_provincias.js window.GEO_PROV = {codigo: "d del path SVG"}
    web/geo_municipios.js window.GEO_MUN  = {codigo: "d"}  (carga diferida en la web)

Las geometrías (es-atlas, INE) se proyectan aquí a coordenadas SVG (equirectangular
corregida a 40° N) y Canarias se traslada junto a la península, en un recuadro.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.affinity import translate

sys.path.insert(0, str(Path(__file__).parent))
from cifras import calcular  # noqa: E402
from territorio import PROV_CCAA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
GEO = ROOT / "data" / "raw" / "geo"
W = ROOT / "web"
ANCHO = 600
CANARIAS = {"35", "38"}
DX, DY = 6.5, 7.6           # traslado de Canarias (grados)
FUERA = {"01", "20", "48", "31"}  # País Vasco y Navarra: régimen foral (se dibujan en gris)


def _proyectar(g: gpd.GeoDataFrame, tol: float, trasladar=True):
    g = g.copy()
    if trasladar:
        can = g.id.str[:2].isin(CANARIAS)
        g.loc[can, "geometry"] = g.loc[can, "geometry"].apply(lambda s: translate(s, DX, DY))
    g["geometry"] = g.geometry.simplify(tol, preserve_topology=True)
    k = np.cos(np.radians(40))
    x0, y0, x1, y1 = -9.6, 34.9, 4.4, 43.9
    esc = ANCHO / ((x1 - x0) * k)
    alto = (y1 - y0) * esc

    def path(geom):
        polys = getattr(geom, "geoms", [geom])
        out = []
        for p in polys:
            for ring in [p.exterior, *p.interiors]:
                if len(ring.coords) < 3:
                    continue
                pts = [f"{(x - x0) * k * esc:.1f},{(y1 - y) * esc:.1f}" for x, y in ring.coords]
                out.append("M" + "L".join(pts) + "Z")
        return "".join(out)

    caja = [(-18.3 + DX - x0) * k * esc, (y1 - (29.5 + DY)) * esc,
            (-13.2 + DX - x0) * k * esc, (y1 - (27.5 + DY)) * esc]
    out = {r.id: path(r.geometry) for r in g.itertuples() if r.geometry is not None and not r.geometry.is_empty}
    return {k: v for k, v in out.items() if v}, alto, caja


def rellenar_cifras(html: str, c: dict[str, str]) -> str:
    """Sustituye el texto de cada <span data-c="clave">…</span> por la cifra calculada."""
    def rep(m):
        if m.group(2) not in c:
            raise KeyError(f"index.html usa data-c={m.group(2)!r}, que no está en src/cifras.py")
        return m.group(1) + c[m.group(2)].replace(" %", "\u00a0%") + m.group(3)  # «10,2 %» sin partir
    html = re.sub(r'(<span data-c="([^"]+)">)[^<]*(</span>)', rep, html)
    return re.sub(r"\?v=\d+", f"?v={int(time.time())}", html)  # evita la caché del navegador


def main():
    idx = W / "index.html"
    idx.write_text(rellenar_cifras(idx.read_text(encoding="utf-8"), calcular()), encoding="utf-8")
    d = json.loads((W / "datos.json").read_text())
    prov = gpd.read_file(GEO / "es_provincias.topojson", layer="provinces")
    gp, alto, caja = _proyectar(prov, 0.01)
    d["mapa"] = {"ancho": ANCHO, "alto": round(alto, 1), "caja_canarias": [round(max(v, 1), 1) for v in caja],
                 "fuera": sorted(FUERA)}
    (W / "datos.js").write_text("window.DATOS = " + json.dumps(d, ensure_ascii=False) + ";\n")
    (W / "geo_provincias.js").write_text("window.GEO_PROV = " + json.dumps(gp) + ";\n")
    # comunidades: provincias unidas (Canarias ya trasladada antes de unir)
    cc = prov.copy()
    can = cc.id.isin(CANARIAS)
    cc.loc[can, "geometry"] = cc.loc[can, "geometry"].apply(lambda s: translate(s, DX, DY))
    cc["id"] = cc.id.map(PROV_CCAA)
    cc = cc.dissolve("id").reset_index()
    gc, _, _ = _proyectar(cc, 0.01, trasladar=False)
    (W / "geo_ccaa.js").write_text("window.GEO_CCAA = " + json.dumps(gc) + ";\n")
    mun = gpd.read_file(GEO / "es_municipios.topojson", layer="municipalities")
    gm, _, _ = _proyectar(mun, 0.004)
    (W / "geo_municipios.js").write_text("window.GEO_MUN = " + json.dumps(gm) + ";\n")
    for f in ["datos.js", "geo_provincias.js", "geo_ccaa.js", "geo_municipios.js"]:
        print(f, round((W / f).stat().st_size / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
