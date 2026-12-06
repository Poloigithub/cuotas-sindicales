"""Parser genérico de las tablas «jrubik» de la AEAT.

Cada <td> lleva un atributo `headers` con los id de sus cabeceras de columna
(<th id="table01_cN">) y de fila (<th id="table01_fN">). Con eso se reconstruye
cada celda como (fila, ruta_fila, columna, valor) sin depender de la maquetación.

Valores: «S.E.» (secreto estadístico) y vacíos → NaN, nunca 0.
"""
from __future__ import annotations

import re
import warnings

import numpy as np
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

SECRETO = {"S.E.", "S.E", "s.e.", "SE"}


def to_number(txt: str):
    """'1.270.127' → 1270127 ; '5,30' → 5.3 ; 'S.E.' → nan ; '' → nan."""
    t = (txt or "").strip().replace("\xa0", "")
    if not t or t in SECRETO or t in {"-", "--", "..", "n.d."}:
        return np.nan
    t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def _clean(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("\xa0", " ")).strip()


def filtros(titulo: str) -> dict[str, str]:
    """Extrae «Clave: valor» del título de la página (p. ej. 'Género: Mujer')."""
    out = {}
    partes = titulo.split(":")
    # el título es 'Estadística …: 2023: Tabla Clave: Valor , Clave2: Valor2'
    for m in re.finditer(r"([A-ZÁÉÍÓÚ][\wáéíóúñ ]+?):\s*([^,:]+?)(?=\s*,|\s*$|\s+[A-ZÁÉÍÓÚ][\wáéíóúñ ]+?:)", titulo):
        k, v = _clean(m.group(1)), _clean(m.group(2))
        if not k.startswith("Estadística") and not k.isdigit():
            out[k] = v
    return out


def parse_tables(html: str):
    """Devuelve una lista de celdas (dict) de todas las tablas de la página."""
    s = BeautifulSoup(html, "lxml")
    cells = []
    for ti, table in enumerate(s.find_all("table")):
        heads = {}
        for th in table.find_all("th"):
            if th.get("id"):
                heads[th["id"]] = th
        # jerarquía de filas por profundidad (depth_div_N)
        path = {}
        row_path = {}
        for th in table.find_all("th"):
            hid = th.get("id", "")
            if not re.search(r"_f\d+$", hid):
                continue
            div = th.find("div", class_=re.compile(r"depth_div_\d+"))
            depth = int(re.search(r"\d+", div["class"][0]).group()) if div else 1
            label = _clean(th.get_text(" "))
            path[depth] = label
            for d in [d for d in path if d > depth]:
                del path[d]
            row_path[hid] = " > ".join(path[d] for d in sorted(path))
        for td in table.find_all("td"):
            ids = (td.get("headers") or "")
            ids = ids.split() if isinstance(ids, str) else ids
            cols = [_clean(heads[i].get_text(" ")) for i in ids
                    if i in heads and re.search(r"_c\d+$", i)]
            rows = [i for i in ids if re.search(r"_f\d+$", i)]
            if not rows:
                continue
            rid = rows[-1]
            raw = _clean(td.get_text(" "))
            cells.append({
                "tabla_html": ti,
                "fila_id": rid,
                "filas_cabecera": " > ".join(_clean(heads[i].get_text(" ")) for i in rows if i in heads),
                "fila": _clean(heads[rid].get_text(" ")) if rid in heads else rid,
                "ruta_fila": row_path.get(rid, ""),
                "columna": " | ".join(cols),
                "texto": raw,
                "valor": to_number(raw),
                "secreto": raw in SECRETO,
            })
    return cells


_KEYS = r"(Tipo de [Dd]eclaración|Género|Nacionalidad|Municipio|Código Postal|Tramos de Base Imponible|Tamaño de población|Distribución geográfica|Comunidad Autónoma|CCAA|Inicial)"


def variantes(html: str) -> dict[str, str]:
    """Filtros activos de la página («Género: Mujer», «Tipo de declaración: Total»...)."""
    s = BeautifulSoup(html, "lxml")
    body = s.find("body") or s
    out = {}
    for t in body.find_all(string=True):
        if t.parent.name in ("script", "style", "a"):
            continue
        # una línea puede traer varios filtros separados por « , »
        for parte in _clean(t).split(" , "):
            m = re.match(_KEYS + r"\s*:\s*(.+)$", parte.strip())
            if m:
                k = m.group(1)
                k = "Tipo de declaración" if k.lower() == "tipo de declaración" else k
                out.setdefault(k, _clean(m.group(2)))
    return out
