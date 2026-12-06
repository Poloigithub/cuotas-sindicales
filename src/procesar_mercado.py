"""Mercado de trabajo y pensiones en las fuentes tributarias (modelo 190) → formato largo.

Cuenta personas (no declaraciones): todas las que recibieron salarios, pensiones o
prestaciones por desempleo, declaren o no el IRPF. Régimen fiscal común.

Salida: data/processed/mercado_largo.parquet / .csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from fetch import RAW, fetch  # noqa: E402
from parse_jrubik import parse_tables, variantes  # noqa: E402
from territorio import ccaa_codigo  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"


def procesar():
    recs = [json.loads(l) for l in (RAW / "manifest_mercado.jsonl").open(encoding="utf-8")]
    rows = []
    for r in recs:
        html = fetch(r["url"])
        var = variantes(html)
        for c in parse_tables(html):
            if r["tabla"] == "grupos_poblacion":
                geo = var.get("Distribución geográfica", "Total")
                rows.append(dict(año=r["año"], tabla=r["tabla"],
                                 nivel_territorial="nacional" if geo == "Total" else "ccaa",
                                 codigo="00" if geo == "Total" else ccaa_codigo(geo), nombre=geo,
                                 desagregacion="tramo_renta_anual",
                                 categoria=var.get("Tramos de renta anual", "Total"),
                                 grupo=c["columna"], concepto=c["filas_cabecera"],
                                 valor=c["valor"], secreto=c["secreto"], fuente_url=r["url"]))
            else:
                geo = c["fila"]
                rows.append(dict(año=r["año"], tabla=r["tabla"],
                                 nivel_territorial="nacional" if geo == "Total" else "ccaa",
                                 codigo="00" if geo == "Total" else ccaa_codigo(geo), nombre=geo,
                                 desagregacion="tramo_salario_smi",
                                 categoria=var.get("Tramos de salario", "Total"),
                                 grupo="Asalariados", concepto=c["columna"],
                                 valor=c["valor"], secreto=c["secreto"], fuente_url=r["url"]))
    df = pd.DataFrame(rows).drop_duplicates(
        ["año", "tabla", "codigo", "nombre", "categoria", "grupo", "concepto"])
    df.to_parquet(OUT / "mercado_largo.parquet", index=False)
    df.to_csv(OUT / "mercado_largo.csv", index=False)
    return df


if __name__ == "__main__":
    d = procesar()
    print(d.shape)
    print(d[(d.tabla == "grupos_poblacion") & (d.codigo == "00") & (d.categoria == "Total")
            & (d.concepto.str.contains("Personas"))].pivot_table(
        index="año", columns="grupo", values="valor").to_string())
