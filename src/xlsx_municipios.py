"""Excel «Datos estadísticos base» de la estadística municipal (irpfmunicipios_ccaa).

Un XLSX por comunidad y año. Hojas usadas:
  1.1 «Declaraciones por municipios»: número de declarantes por casilla.
  1.2 «Importes de las partidas»: importe por casilla.
(La hoja 1.3, por tramos de base, no incluye las casillas de sindicatos: no se usa.
 El número total de declaraciones viene como columna en 1.1.)
Cada hoja tiene bloques (resumen de la CCAA y uno por provincia) que empiezan con una
fila de cabecera que contiene «Distribución Geográfica».

Salida: data/processed/xlsx_municipios_largo.parquet (todas las casillas) con columnas
año, nivel_territorial, codigo, nombre, ccaa, provincia, casilla, medida, valor, secreto,
fuente_url.
"""
from __future__ import annotations

import io
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).parent))
from fetch import BASE, fetch  # noqa: E402

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"


def lista_ficheros(year: int) -> list[str]:
    base = BASE + f"irpfmunicipios_ccaa/{year}/"
    home = BeautifulSoup(fetch(base + "home.html"), "lxml")
    anexo = next((a["href"] for a in home.find_all("a", href=True)
                  if "Excel" in a.get_text() and a["href"].startswith("docs_mapa")), None)
    if anexo is None:  # los anexos Excel solo existen desde el ejercicio 2023
        return []
    s = BeautifulSoup(fetch(base + anexo), "lxml")
    doc = next(a["href"] for a in s.find_all("a", href=True)
               if re.match(r"doc[0-9a-f]{20,}\.html$", a["href"]))
    s2 = BeautifulSoup(fetch(base + doc), "lxml")
    return [base + a["href"] for a in s2.find_all("a", href=True)
            if a["href"].lower().endswith((".xlsx", ".xls"))]


def _num(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan, False
    if isinstance(v, (int, float)):
        return float(v), False
    t = str(v).strip()
    if t in {"S.E.", "S.E"}:
        return np.nan, True
    try:
        return float(t), False
    except ValueError:
        return np.nan, False


def _clean(v) -> str:
    return re.sub(r"\s+", " ", str(v).replace("\xa0", " ")).strip() if pd.notna(v) else ""


def _casilla(header: str):
    """'Declarantes\\n14' → ('declarantes', '14'); 'Importe\\nPartida  14' → ('importe', '14')."""
    h = _clean(header)
    m = re.match(r"Declarantes\s+(?:[Pp]artida\s+)?(\d+)$", h)
    if m:
        return "declarantes", m.group(1)
    m = re.match(r"Importe Partida\s+(\d+)$", h)
    if m:
        return "importe", m.group(1)
    return "otra", h


def parse_hoja(d: pd.DataFrame, year: int, url: str, hoja: str):
    rows = []
    hdr_rows = [i for i in range(len(d))
                if any(_clean(v) == "Distribución Geográfica" for v in d.iloc[i])]
    ccaa = prov = ""
    for k, h in enumerate(hdr_rows):
        end = hdr_rows[k + 1] if k + 1 < len(hdr_rows) else len(d)
        header = {j: _clean(v) for j, v in enumerate(d.iloc[h]) if pd.notna(v)}
        codcol = next((j for j, lab in header.items() if lab.startswith("Código")), None)
        valcols = [j for j, lab in header.items()
                   if lab not in ("Distribución Geográfica", "Código Municipio", "Código\nMunicipio")
                   and not lab.startswith("Código")]
        for i in range(h + 1, end):
            r = d.iloc[i]
            c4, c5, c6 = _clean(r.get(4)), _clean(r.get(5)), _clean(r.get(6))
            if c4 in ("Indice", "Índice") or (not c4 and not c5 and not c6):
                if c4 in ("Indice", "Índice"):
                    break
                continue
            m = re.match(r"^(.*)-(\d{5})$", c6)
            cc = _clean(r.get(codcol)) if codcol is not None else ""
            if cc.endswith(".0"):
                cc = cc[:-2]
            if m:
                nivel, nombre, codigo = "municipio", m.group(1), m.group(2)
            elif c6 and re.fullmatch(r"\d{4,5}", cc):  # formato 2024: código en columna aparte
                nivel, nombre, codigo = "municipio", c6, cc.zfill(5)
            elif c5:
                nivel, nombre, codigo = "provincia", c5, ""
                prov = c5
            elif c4:
                nivel, nombre, codigo = "ccaa", c4, ""
                ccaa = c4
            else:
                continue
            if c4:
                ccaa = c4
            for j in valcols:
                medida, cas = _casilla(header[j])
                val, sec = _num(r.get(j))
                rows.append((year, nivel, codigo, nombre, ccaa, prov if nivel != "ccaa" else "",
                             hoja, cas, medida, val, sec, url))
    return rows


def parse_fichero(url: str, year: int):
    b = fetch(url, binary=True)
    x = pd.read_excel(io.BytesIO(b), sheet_name=None, header=None)
    rows = []
    for hoja in ("1.1", "1.2"):
        if hoja in x:
            rows += parse_hoja(x[hoja], year, url, hoja)
    return rows


def casilla_sindicatos(year: int) -> int:
    """Casilla de «cuotas satisfechas a sindicatos» en el modelo 100 de cada ejercicio."""
    return 11 if year <= 2013 else 12 if year <= 2016 else 13 if year == 2017 else 14


def casilla_trabajo(year: int) -> int:
    """Casilla de «total ingresos computables» del trabajo (dos antes de sindicatos)."""
    return casilla_sindicatos(year) - 2


COLS = ["año", "nivel_territorial", "codigo", "nombre", "ccaa", "provincia", "hoja",
        "casilla", "medida", "valor", "secreto", "fuente_url"]


def marcar_entidades(df: pd.DataFrame) -> pd.DataFrame:
    """Desde 2024 el anexo lista, con el código INE del municipio, algunas entidades menores
    (p. ej. ALEAS, TORREBELEÑA y VEGUILLAS con el 19092 de Cogolludo). Se conserva una fila
    por código como «municipio» y las demás pasan a nivel «entidad_menor».
    Criterio: el nombre que ese código tiene otro año; si no, el que no está en mayúsculas;
    si no, el de más declarantes con rentas del trabajo."""
    from territorio import norm
    m = df[df.nivel_territorial == "municipio"]
    nombres = m.drop_duplicates(["año", "codigo", "nombre"])[["año", "codigo", "nombre"]]
    dup = nombres.groupby(["año", "codigo"]).nombre.transform("nunique") > 1
    if not dup.any():
        return df
    otros = nombres[~dup].assign(n=lambda d: d.nombre.map(norm)).groupby("codigo").n.apply(set)
    tam = (m[(m.medida == "declarantes")].groupby(["año", "codigo", "nombre"]).valor.max())
    df = df.copy()
    for (y, cod), g in nombres[dup].groupby(["año", "codigo"]):
        cand = list(g.nombre)
        conocido = [n for n in cand if norm(n) in otros.get(cod, set())]
        minus = [n for n in cand if not n.isupper()]
        elegido = (conocido or minus or [max(cand, key=lambda n: tam.get((y, cod, n), 0))])[0]
        resto = (df.año == y) & (df.codigo == cod) & (df.nivel_territorial == "municipio") & (df.nombre != elegido)
        df.loc[resto, "nivel_territorial"] = "entidad_menor"
    return df


def main(y0=2023, y1=2024):
    allrows = []
    for y in range(y0, y1 + 1):
        files = lista_ficheros(y)
        print(y, len(files), "ficheros", flush=True)
        for u in files:
            try:
                allrows += parse_fichero(u, y)
            except Exception as e:  # noqa: BLE001
                print("  ERROR", u, e, flush=True)
    df = marcar_entidades(pd.DataFrame(allrows, columns=COLS))
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "xlsx_municipios_largo.parquet", index=False)
    print(df.groupby(["año", "nivel_territorial"]).codigo.nunique())
    return df


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[1:]] or [2023, 2024]
    main(a[0], a[-1])
