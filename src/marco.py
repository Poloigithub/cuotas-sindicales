"""Marco: cuántas personas trabajan, cuántas declaran, cuántas desgravan cuota sindical,
y cómo se compara con la afiliación sindical de la OCDE.

Todo en **régimen fiscal común**: a la EPA se le restan el País Vasco y Navarra.

Salida: outputs/tablas/marco_nacional.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
T = ROOT / "outputs" / "tablas"


def epa_regimen_comun() -> pd.DataFrame:
    e = pd.read_csv(P / "contexto_epa.csv")
    c = e[e.tabla == 66039].copy()
    partes = c.serie.str.split(". ", regex=False)
    nac = partes.str[1] == "Total Nacional"
    c["sexo"] = np.where(nac, partes.str[2], partes.str[1])
    c["territorio"] = np.where(nac, partes.str[1], partes.str[2])
    c["situacion"] = partes.str[3]
    c = c[c.sexo == "Ambos sexos"]
    piv = c.pivot_table(index=["año", "situacion"], columns="territorio", values="miles")
    fuera = [k for k in piv.columns if k.startswith(("País Vasco", "Navarra"))]
    tot = [k for k in piv.columns if k.startswith("Total Nacional")][0]
    rc = (piv[tot] - piv[fuera].sum(axis=1)).unstack("situacion")
    out = pd.DataFrame({
        "ocupados_epa_rc": rc["Total"] * 1000,
        "asalariados_epa_rc": rc["Asalariados : Total"] * 1000,
        "asalariados_publico_epa_rc": rc["Asalariado sector público"] * 1000,
    })
    nac = piv[tot].unstack("situacion")
    out["asalariados_epa_espana"] = nac["Asalariados : Total"] * 1000
    return out


def ocde_esp() -> pd.Series:
    o = pd.read_csv(P / "contexto_ocde.csv")
    s = o[(o.pais == "ESP") & (o.medida == "TUD")].set_index("año").valor
    return s.rename("afiliacion_ocde_pct")


def irpf_nacional() -> pd.DataFrame:
    d = pd.read_parquet(P / "irpf_largo.parquet")
    q = d[(d.nivel_territorial == "nacional") & (d.categoria == "Total")
          & (d.desagregacion == "tramo_rendimiento|tipo_declaracion=Total")]
    num = q.pivot_table(index="año", columns="variable", values="numero", aggfunc="first")
    imp = q.pivot_table(index="año", columns="variable", values="importe", aggfunc="first")
    out = pd.DataFrame({
        "declaraciones_total": num["liquidaciones_tramo"],
        "declaraciones_con_trabajo": num["ingresos_computables_trabajo"],
        "declaraciones_cuota_sindical": num["cuota_sindical"],
        "declaraciones_cuota_colegios": num["cuota_colegios"],
        "importe_cuota_sindical": imp["cuota_sindical"],
        "declaraciones_defensa_juridica": num["defensa_juridica"],
    })
    # personas (2018+): declarante principal + cónyuge en la tabla por declarante
    dd = d[(d.nivel_territorial == "nacional") & (d.desagregacion == "declarante")
           & (d.variable == "cuota_sindical") & d.categoria.str.startswith("Total|")]
    if len(dd):
        out["personas_cuota_sindical"] = dd.groupby("año").numero.sum()
    return out


def mercado_190() -> pd.DataFrame:
    f = P / "mercado_largo.parquet"
    if not f.exists():
        return pd.DataFrame()
    d = pd.read_parquet(f)
    g = d[(d.tabla == "grupos_poblacion") & (d.codigo == "00") & (d.categoria == "Total")
          & (d.grupo == "Total") & d.concepto.str.endswith("Personas")]
    piv = g.pivot_table(index="año", columns="concepto", values="valor", aggfunc="first")
    ren = {}
    for c in piv.columns:
        cu = c.upper()
        if cu.startswith("SALARIOS"):
            ren[c] = "perceptores_salario_190"
        elif cu.startswith("PENSIONES"):
            ren[c] = "perceptores_pension_190"
        elif cu.startswith("DESEMPLEO"):
            ren[c] = "perceptores_desempleo_190"
        elif cu.startswith("TOTAL"):
            ren[c] = "perceptores_trabajo_190"
    return piv.rename(columns=ren)[list(ren.values())]


def construir():
    m = irpf_nacional().join(epa_regimen_comun(), how="left").join(ocde_esp(), how="left")
    m = m.join(mercado_190(), how="left")
    m["tasa_desgravacion_sobre_trabajo"] = m.declaraciones_cuota_sindical / m.declaraciones_con_trabajo
    m["declaraciones_cuota_sobre_asalariados"] = m.declaraciones_cuota_sindical / m.asalariados_epa_rc
    m["afiliados_estimados_ocde_rc"] = m.afiliacion_ocde_pct / 100 * m.asalariados_epa_rc
    m["cobertura_irpf_sobre_afiliados_ocde"] = (
        m.get("personas_cuota_sindical", m.declaraciones_cuota_sindical).fillna(m.declaraciones_cuota_sindical)
        / m.afiliados_estimados_ocde_rc)
    m["declaraciones_trabajo_sobre_asalariados"] = m.declaraciones_con_trabajo / m.asalariados_epa_rc
    if "perceptores_salario_190" in m:
        m["declaraciones_cuota_sobre_perceptores_salario"] = (
            m.declaraciones_cuota_sindical / m.perceptores_salario_190)
        m["declaraciones_trabajo_sobre_perceptores_trabajo"] = (
            m.declaraciones_con_trabajo / m.perceptores_trabajo_190)
    T.mkdir(parents=True, exist_ok=True)
    m.to_csv(T / "marco_nacional.csv")
    return m


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(construir().round(3).T.to_string())
