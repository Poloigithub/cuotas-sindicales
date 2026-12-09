"""Imagen para compartir la web (Open Graph y X): web/miniatura.png, 1200 × 630 px.

Muestra el titular, la cifra principal (declaraciones con cuota sindical en el último año) y un mapa
por provincias del % de declaraciones con rentas del trabajo que deducen cuota.
Mismo sistema visual que la web y que la miniatura del proyecto hermano «afiliacion-sindical».

Lee: web/datos.json (provincias), src/cifras.py, data/raw/geo/es_provincias.topojson.
Escribe: web/miniatura.png.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
from shapely.affinity import scale, translate  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from cifras import calcular  # noqa: E402
from web import CANARIAS, DX, DY, FUERA, GEO, W  # noqa: E402

FONDO, FONDO2, TEXTO, TEXTO2 = "#fcfcfb", "#f3f2ee", "#0b0b0b", "#52514e"
AZUL, SIN_DATO = "#2a78d6", "#d9d7d0"
RAMPA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1757ac", "#0e3d7e"]
CORTES = [7, 9, 11, 13, 15]  # % de declaraciones con cuota
FUENTE = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]


def _clase(v: float) -> str:
    return RAMPA[int(np.searchsorted(CORTES, v * 100, side="right"))]


def main():
    plt.rcParams["font.family"] = FUENTE
    c = calcular()
    dj = json.loads((W / "datos.json").read_text())
    y = max(r["año"] for r in dj["provincias"])
    tasa = {r["codigo"]: r["tasa"] for r in dj["provincias"] if r["año"] == y}

    g = gpd.read_file(GEO / "es_provincias.topojson", layer="provinces")
    can = g.id.isin(CANARIAS)
    g.loc[can, "geometry"] = g.loc[can, "geometry"].apply(lambda s: translate(s, DX, DY))
    k = np.cos(np.radians(40))
    g["geometry"] = g.geometry.apply(lambda s: scale(s, xfact=k, yfact=1, origin=(0, 0)))
    g["color"] = [SIN_DATO if i in FUERA or i not in tasa else _clase(tasa[i]) for i in g.id]

    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=FONDO)
    fig.add_artist(Rectangle((0, 0), 0.012, 1, color=AZUL, transform=fig.transFigure))
    fig.text(0.06, 0.86, "CUOTAS SINDICALES EN EL IRPF · 2013–" + c["año"], fontsize=15, color=AZUL, weight="bold")
    fig.text(0.06, 0.575, "¿Quién se desgrava\nla cuota sindical?", fontsize=42, color=TEXTO, weight="bold",
             linespacing=1.05, va="bottom")
    fig.text(0.06, 0.335, c["decl_cuota_mill"] + " millones", fontsize=54, color=AZUL, weight="bold", va="bottom")
    fig.text(0.06, 0.315, f"de declaraciones la deducen ({c['año']}): el {c['tasa_rc']}\n"
             "de las que tienen rentas del trabajo", fontsize=17, color=TEXTO2, va="top", linespacing=1.3)
    fig.text(0.06, 0.07, "poloigithub.github.io/cuotas-sindicales", fontsize=14, color=TEXTO, weight="bold")
    fig.text(0.06, 0.035, "AEAT, EPA y ESS · renta, sexo, edad y territorio, hasta el municipio · @poloi",
             fontsize=12, color=TEXTO2)

    ax = fig.add_axes((0.55, 0.13, 0.43, 0.72), facecolor=FONDO)
    g.plot(ax=ax, color=g.color, edgecolor=FONDO, linewidth=0.6)
    x0, y0 = (-18.4 + DX) * k, 27.5 + DY
    ax.add_patch(Rectangle((x0, y0), 5.3 * k, 2.0, fill=False, edgecolor="#c9c7c0", linewidth=0.8))
    ax.set_xlim(-12.1 * k, 4.4 * k)
    ax.set_ylim(34.9, 43.9)
    ax.set_axis_off()
    ax.set_title(f"% de declaraciones con cuota sindical, por provincia, {y}", fontsize=12.5, color=TEXTO2,
                 loc="left", pad=6)
    etq = [f"menos de {CORTES[0]}"] + [f"{a}–{b}" for a, b in zip(CORTES, CORTES[1:])] + [f"más de {CORTES[-1]}"]
    h = [Patch(facecolor=col, edgecolor="none", label=e) for col, e in zip(RAMPA, etq)]
    h.append(Patch(facecolor=SIN_DATO, edgecolor="none", label="régimen foral"))
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.765, 0.035), ncol=4, frameon=False, fontsize=10.5,
               labelcolor=TEXTO2, handlelength=1.2, columnspacing=1.0)
    fig.savefig(W / "miniatura.png", dpi=100, facecolor=FONDO)
    plt.close(fig)
    print("web/miniatura.png")


if __name__ == "__main__":
    main()
