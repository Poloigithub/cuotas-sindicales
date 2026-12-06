"""Estadística general del IRPF → formato largo (tidy).

Entrada: data/raw/manifest_irpf.jsonl + caché HTML.
Salida:  data/processed/irpf_largo.parquet / .csv con el esquema común:
  año, nivel_territorial, codigo, nombre, desagregacion, categoria, variable,
  numero, importe, media, fuente_url
(+ columnas auxiliares: subcategoria, partida_original, secreto)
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
from territorio import ccaa_codigo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"

# Variables canónicas: se identifican por el texto de la partida, no por su número
# (la casilla de sindicatos fue la 011 en 2013, 012 en 2014-16, 013 en 2017 y 014 desde 2018).
CANON = [
    (r"cuotas satisfechas a sindicatos", "cuota_sindical"),
    (r"cuotas satisfechas a colegios", "cuota_colegios"),
    (r"(gastos? (en|de) defensa jur[ií]dica)(?!.*inmueble)", "defensa_juridica"),
    (r"cotizaciones a la seguridad social", "cotizaciones_ss"),
    (r"total ingresos computables", "ingresos_computables_trabajo"),
    (r"^(\d+\.\s*)?retribuciones dinerarias$|> retribuciones dinerarias$", "retribuciones_dinerarias"),
    (r"^rendimientos del trabajo[^>]* > ingresos íntegros$", "ingresos_integros_trabajo"),
    (r"^rendimientos del trabajo[^>]*$", "rendimiento_neto_reducido_trabajo"),
    (r"rendimiento neto reducido$", "rendimiento_neto_reducido_trabajo"),
]
TRAMO_VAR = {
    "tramos_sindicatos": "cuota_sindical",
    "tramos_colegios": "cuota_colegios",
    "tramos_defensa_juridica": "defensa_juridica",
    "tramos_cotizaciones_ss": "cotizaciones_ss",
    "tramos_ingresos_computables": "ingresos_computables_trabajo",
}


def canon(text: str) -> str:
    t = text.lower().strip()
    for pat, name in CANON:
        if re.search(pat, t):
            return name
    t = re.sub(r"^\d+\s*[a-z]?\)?\.?\s*", "", t)
    return re.sub(r"[^a-z0-9áéíóúñ]+", "_", t).strip("_")[:60]


def _ambito(name: str):
    if name == "Total":
        return "nacional", "00", "Total régimen común"
    return "ccaa", ccaa_codigo(name), name


def _tramos(rec, cells, var):
    df = pd.DataFrame(cells)
    out = []
    for _fid, g in df.groupby(["tabla_html", "fila_id"], sort=False):
        fila = g.ruta_fila.iloc[0]
        get = lambda pat: g.loc[g.columna.str.contains(pat, regex=True), "valor"]
        num = get(r"LIQUIDACIONES PARTIDA \| Número$")
        imp = get(r"IMPORTE PARTIDA \| Importe$")
        med = get(r"IMPORTE PARTIDA \| Media$")
        tot = get(r"DATOS GENERALES \| Liquidaciones Número Total")
        sec = g.loc[g.columna.str.contains(r"LIQUIDACIONES PARTIDA \| Número$"), "secreto"]
        out.append(dict(categoria=fila, variable=var,
                        numero=num.iloc[0] if len(num) else np.nan,
                        importe=imp.iloc[0] if len(imp) else np.nan,
                        media=med.iloc[0] if len(med) else np.nan,
                        secreto=bool(sec.iloc[0]) if len(sec) else False))
        out.append(dict(categoria=fila, variable="liquidaciones_tramo",
                        numero=tot.iloc[0] if len(tot) else np.nan,
                        importe=np.nan, media=np.nan, secreto=False))
    return out


def _filas_nim(cells, prefijo_col=""):
    """Tablas con columnas Número/Importe/Media (opcionalmente agrupadas)."""
    df = pd.DataFrame(cells)
    out = []
    df["grupo"] = df.columna.str.rsplit(" | ", n=1).str[0].where(df.columna.str.contains(r" \| "), "")
    df["medida"] = df.columna.str.rsplit(" | ", n=1).str[-1].str.strip().str.lower()
    epig = ""
    for (grupo, _t, _fid), g in df.groupby(["grupo", "tabla_html", "fila_id"], sort=False):
        fila = g.ruta_fila.iloc[0]
        letras = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", fila.split("(")[0])
        if letras and letras.upper() == letras:
            epig = fila
        elif epig and not re.match(r"^\d", fila):
            fila = f"{epig} > {fila}"
        d = {m: v for m, v in zip(g.medida, g.valor)}
        sec = bool(g.secreto.any())
        out.append(dict(subcategoria=grupo, partida_original=fila, variable=canon(fila),
                        numero=d.get("número", np.nan), importe=d.get("importe", np.nan),
                        media=d.get("media", np.nan), secreto=sec))
    return out


def procesar():
    recs = [json.loads(l) for l in (RAW / "manifest_irpf.jsonl").open(encoding="utf-8")]
    rows = []
    for r in recs:
        html = fetch(r["url"])
        cells = parse_tables(html)
        if not cells:
            continue
        var = variantes(html)
        nivel, cod, nom = _ambito(r["ambito"])
        base = dict(año=r["año"], nivel_territorial=nivel, codigo=cod, nombre=nom,
                    fuente_url=r["url"], tabla=r["tabla"])
        t = r["tabla"]
        if t in TRAMO_VAR:
            tipo = var.get("Tipo de declaración", "Total")
            for x in _tramos(r, cells, TRAMO_VAR[t]):
                rows.append({**base, "desagregacion": f"tramo_rendimiento|tipo_declaracion={tipo}", **x})
        elif t in ("detalle_trabajo", "genero", "nacionalidad", "declarante"):
            if t == "genero":
                des, cat = "sexo", var.get("Género", "Total")
            elif t == "nacionalidad" or (t == "detalle_trabajo" and "Nacionalidad" in var):
                des, cat = "nacionalidad", var.get("Nacionalidad", "Total")
                if t == "detalle_trabajo":
                    des = "nacionalidad_detalle_trabajo"
            elif t == "declarante":
                des, cat = "declarante", var.get("Tipo de declaración", "Total")
            else:
                des, cat = "total", "Total"
            for x in _filas_nim(cells):
                c = cat
                if t == "declarante":
                    c = f"{cat}|{x['subcategoria']}"
                rows.append({**base, "desagregacion": des, "categoria": c, **x})
        elif t == "distribucion_ccaa_prov" and r["ambito"] == "Total":
            df = pd.DataFrame(cells)
            for (fila, col), g in df.groupby(["ruta_fila", "columna"], sort=False):
                if "%" in col:
                    continue
                rows.append({**base, "nivel_territorial": "ccaa_o_provincia", "codigo": "",
                             "nombre": fila, "desagregacion": "tipo_declaracion",
                             "categoria": col.split(" | ")[-1].title(),
                             "variable": "liquidaciones", "numero": g.valor.iloc[0],
                             "importe": np.nan, "media": np.nan, "secreto": bool(g.secreto.iloc[0])})
        elif t == "conceptos_generales" and r["ambito"] == "Total":
            df = pd.DataFrame(cells)
            for (fila, col), g in df.groupby(["ruta_fila", "columna"], sort=False):
                m = re.search(r"(TOTALES|MEDIAS) \| EJER (\d)\.?(\d{3})", col)
                if not m or int(m.group(2) + m.group(3)) != r["año"]:
                    continue
                rows.append({**base, "desagregacion": "conceptos_generales", "categoria": "Total",
                             "variable": canon(fila), "partida_original": fila,
                             "numero": g.valor.iloc[0] if m.group(1) == "TOTALES" else np.nan,
                             "importe": np.nan,
                             "media": g.valor.iloc[0] if m.group(1) == "MEDIAS" else np.nan,
                             "secreto": False})
    df = pd.DataFrame(rows)
    # La variante «Total» se alcanza por dos URL (la de partida y la del menú): duplicados.
    key = ["año", "nivel_territorial", "codigo", "nombre", "desagregacion", "categoria",
           "variable", "partida_original", "subcategoria"]
    key = [k for k in key if k in df.columns]
    df = (df.sort_values("fuente_url")
            .groupby(key, dropna=False, sort=False)
            .agg({**{c: "first" for c in df.columns if c not in key}})
            .reset_index())
    cols =["año", "nivel_territorial", "codigo", "nombre", "desagregacion", "categoria",
            "variable", "numero", "importe", "media", "fuente_url"]
    extra = [c for c in df.columns if c not in cols]
    df = df[cols + extra]
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "irpf_largo.parquet", index=False)
    df.to_csv(OUT / "irpf_largo.csv", index=False)
    return df


if __name__ == "__main__":
    d = procesar()
    print(d.shape)
    print(d.groupby(["año", "desagregacion"]).size().unstack(fill_value=0))
