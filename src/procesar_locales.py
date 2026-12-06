"""Código postal (irpfCodPostal) y EDM municipal (irpfmunicipios) → formato largo.

Las tablas «Datos económicos y tributarios» tienen filas jerárquicas: un epígrafe en
mayúsculas (RENDIMIENTOS DEL TRABAJO, RENDIMIENTOS DEL CAPITAL MOBILIARIO…) y debajo
sus partidas («Ingresos íntegros»…). La misma partida aparece en varios epígrafes,
así que la variable se nombra «epígrafe > partida».

Salidas: data/processed/codpostal_largo.parquet y municipios_edm_largo.parquet
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch import RAW, fetch  # noqa: E402
from parse_jrubik import parse_tables, variantes  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"

CANON = {
    "RENDIMIENTOS DEL TRABAJO (neto reducido)": "rendimiento_neto_reducido_trabajo",
    "RENDIMIENTOS DEL TRABAJO (neto reducido) > Ingresos íntegros": "ingresos_integros_trabajo",
    "RENDIMIENTOS DEL TRABAJO (neto reducido) > Cuotas satisfechas a sindicatos y colegios profesionales":
        "cuota_sindical_y_colegios",
    "RENDIMIENTOS DEL TRABAJO (neto reducido) > Cotizaciones a la Seguridad Social u otras":
        "cotizaciones_ss",
    "RENDIMIENTOS DEL TRABAJO (neto reducido) > Gastos deducibles": "gastos_deducibles_trabajo",
}


def slug(t: str) -> str:
    t = t.lower()
    return re.sub(r"[^a-z0-9áéíóúñ]+", "_", t).strip("_")[:80]


def _es_epigrafe(t: str) -> bool:
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", t.split("(")[0])
    return bool(letras) and letras.upper() == letras


def filas(cells):
    """Agrupa celdas por fila con su epígrafe → [(variable, {medida: valor}, secreto)]."""
    out, epig, orden = [], "", []
    df = pd.DataFrame(cells)
    for (ti, _fid), g in df.groupby(["tabla_html", "fila_id"], sort=False):
        fila = g.fila.iloc[0]
        if _es_epigrafe(fila):
            epig = fila
            nombre = fila
        else:
            nombre = f"{epig} > {fila}" if epig else fila
        medidas = {}
        for col, v in zip(g.columna, g.valor):
            m = col.split(" | ")[-1].strip().lower() or "valor"
            medidas[m] = v
        out.append((ti, nombre, medidas, bool(g.secreto.any())))
    return out


def _registro(base, ti, nombre, med, sec):
    var = CANON.get(nombre, slug(nombre))
    num = med.get("número", med.get("numero"))
    if num is None and len(med) == 1:  # tablas de una sola columna (Total)
        num = next(iter(med.values()))
    return {**base, "variable": var, "partida_original": nombre, "tabla_html": ti,
            "numero": num if num is not None else np.nan,
            "importe": med.get("importe", np.nan), "media": med.get("media", np.nan),
            "secreto": sec}


def _cod(label: str, n: int):
    m = re.search(r"-(\d{%d})$" % n, label or "")
    return m.group(1) if m else ""


TABLAS_ANCHAS = ("Renta bruta y Renta disponible inframunicipal", "Composición Renta Bruta")


def _valor_en(var: str, v):
    """Coloca el valor en numero / importe / media según el tipo de variable."""
    vl = var.lower()
    if vl.startswith("número"):
        return {"numero": v, "importe": np.nan, "media": np.nan}
    if "media" in vl or vl.startswith("peso"):
        return {"numero": np.nan, "importe": np.nan, "media": v}
    return {"numero": np.nan, "importe": v, "media": np.nan}


def _ancha(r, html, var):
    """Filas = municipio (Nombre-12345) o CP (12001-Barrio, dentro de su municipio)."""
    tramo = var.get("Tramos de Base Imponible", "Total")
    out = []
    df = pd.DataFrame(parse_tables(html))
    for _fid, g in df.groupby("fila_id", sort=False):
        ruta = g.ruta_fila.iloc[0]
        partes = [p.strip() for p in ruta.split(" > ")]
        mun = partes[0]
        if len(partes) > 1:
            cpl = partes[-1]
            m = re.match(r"^(\d{5})", cpl)
            nivel, codigo, nombre = "codigo_postal", (m.group(1) if m else f"{_cod(mun, 5)}-resto"), cpl
        elif re.search(r"-\d{5}$", mun):
            nivel, codigo, nombre = "municipio", _cod(mun, 5), re.sub(r"-\d{5}$", "", mun)
        else:
            nivel, codigo, nombre = "total_mayores_municipios", "", mun
        for col, v, sec in zip(g.columna, g.valor, g.secreto):
            out.append(dict(año=r["año"], nivel_territorial=nivel, codigo=codigo, nombre=nombre,
                            municipio=re.sub(r"-\d{5}$", "", mun), codigo_municipio=_cod(mun, 5),
                            desagregacion="tramo_base_imponible", categoria=tramo,
                            tabla=r["tabla"], fuente_url=r["url"], variable=slug(col),
                            partida_original=col, tabla_html=0, secreto=bool(sec),
                            **_valor_en(col, v)))
    return out


def procesar_codpostal():
    recs = [json.loads(l) for l in (RAW / "manifest_codpostal.jsonl").open(encoding="utf-8")]
    rows = []
    for r in recs:
        html = fetch(r["url"])
        var = variantes(html)
        if r["tabla"] in TABLAS_ANCHAS:
            rows += _ancha(r, html, var)
            continue
        mun = var.get("Municipio", "Total")
        cpl = var.get("Código Postal", "Total")
        tramo = var.get("Tramos de Base Imponible", "Total")
        if cpl not in ("Total", "") and not cpl.startswith("Total"):
            nivel = "codigo_postal"
            m = re.match(r"^(\d{5})", cpl)
            codigo = m.group(1) if m else f"{_cod(mun, 5)}-resto"
            nombre = cpl
        elif mun != "Total":
            nivel, codigo, nombre = "municipio", _cod(mun, 5), re.sub(r"-\d{5}$", "", mun)
        else:
            nivel, codigo, nombre = "total_mayores_municipios", "", "Total mayores municipios"
        base = dict(año=r["año"], nivel_territorial=nivel, codigo=codigo, nombre=nombre,
                    municipio=re.sub(r"-\d{5}$", "", mun), codigo_municipio=_cod(mun, 5),
                    desagregacion="tramo_base_imponible", categoria=tramo,
                    tabla=r["tabla"], fuente_url=r["url"])
        if r["tabla"] == "Situación familiar":  # filas = variables, columnas = tramos
            df = pd.DataFrame(parse_tables(html))
            for (fid, col), g in df.groupby(["fila_id", "columna"], sort=False):
                rows.append({**base, "categoria": col, "variable": slug(g.fila.iloc[0]),
                             "partida_original": g.fila.iloc[0], "tabla_html": 0,
                             "numero": g.valor.iloc[0], "importe": np.nan, "media": np.nan,
                             "secreto": bool(g.secreto.iloc[0])})
            continue
        for ti, nombre_f, med, sec in filas(parse_tables(html)):
            rows.append(_registro(base, ti, nombre_f, med, sec))
    df = pd.DataFrame(rows).drop_duplicates(
        ["año", "nivel_territorial", "codigo", "categoria", "tabla", "variable", "tabla_html"])
    df.to_parquet(OUT / "codpostal_largo.parquet", index=False)
    df.to_csv(OUT / "codpostal_largo.csv", index=False)
    return df


def procesar_municipios():
    recs = [json.loads(l) for l in (RAW / "manifest_municipios.jsonl").open(encoding="utf-8")]
    rows = []
    for r in recs:
        html = fetch(r["url"])
        var = variantes(html)
        if r["tabla"].startswith("Datos municipales por orden alfabético"):
            mun = var.get("Municipio", "Total")
            if mun == "Total":
                continue
            base = dict(año=r["año"], nivel_territorial="municipio", codigo=_cod(mun, 5),
                        nombre=re.sub(r"-\d{5}$", "", mun), desagregacion="total",
                        categoria="Total", tabla=r["tabla"], fuente_url=r["url"])
        else:  # agregados: CCAA/provincia × tamaño de población
            geo = var.get("Distribución geográfica", var.get("CCAA", "Total"))
            tam = var.get("Tamaño de población", "Total")
            base = dict(año=r["año"], nivel_territorial="agregado", codigo="", nombre=geo,
                        desagregacion="tamaño_poblacion", categoria=tam, tabla=r["tabla"],
                        fuente_url=r["url"])
        for ti, nombre_f, med, sec in filas(parse_tables(html)):
            rows.append(_registro(base, ti, nombre_f, med, sec))
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / "municipios_edm_largo.parquet", index=False)
    df.to_csv(OUT / "municipios_edm_largo.csv", index=False)
    return df


if __name__ == "__main__":
    which = sys.argv[1:] or ["codpostal", "municipios"]
    if "codpostal" in which and (RAW / "manifest_codpostal.jsonl").exists():
        d = procesar_codpostal(); print("CP", d.shape, d.groupby(["año", "nivel_territorial"]).codigo.nunique())
    if "municipios" in which and (RAW / "manifest_municipios.jsonl").exists():
        d = procesar_municipios(); print("EDM", d.shape)
