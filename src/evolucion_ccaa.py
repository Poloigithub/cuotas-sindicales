"""Evolución 2013–último año por comunidad: dónde sube y dónde baja la cuota sindical,
y si eso va con la renta del trabajo, la población extranjera o el sexo.

Lee data/processed/irpf_largo.parquet (tablas por comunidad: «genero» y «nacionalidad»),
outputs/tablas/serie_ccaa.csv (lo escribe analisis.py) y el IPC. Escribe
outputs/tablas/evolucion_ccaa_*.csv, figura f20 y el bloque «evolucion_ccaa» de web/datos.json.

Unidad: declaración; tasa = declaraciones con cuota sindical / declaraciones con ingresos
íntegros del trabajo. 15 comunidades de régimen común (sin Ceuta y Melilla, que no tienen
tablas por comunidad). Con 15 comunidades, las correlaciones son orientativas; el modelo de
panel usa la variación de cada comunidad a lo largo del tiempo. Asociaciones, no causas.
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import estilo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
T = ROOT / "outputs" / "tablas"
F = ROOT / "outputs" / "figuras"
W = ROOT / "web"
estilo.aplicar()
warnings.filterwarnings("ignore")
CORTO = {"01": "Andalucía", "02": "Aragón", "03": "Asturias", "04": "Baleares", "05": "Canarias",
         "06": "Cantabria", "07": "Castilla y León", "08": "Castilla-La Mancha", "09": "Cataluña",
         "10": "C. Valenciana", "11": "Extremadura", "12": "Galicia", "13": "Madrid", "14": "Murcia",
         "17": "La Rioja"}
VARS = ["cuota_sindical", "ingresos_integros_trabajo"]


def _tabla(d: pd.DataFrame, tabla: str, cats: list[str]) -> pd.DataFrame:
    q = d[(d.nivel_territorial == "ccaa") & (d.tabla == tabla) & d.variable.isin(VARS) & d.categoria.isin(cats)]
    n = q.pivot_table(index=["codigo", "año", "categoria"], columns="variable", values="numero", aggfunc="first")
    i = q.pivot_table(index=["codigo", "año", "categoria"], columns="variable", values="importe", aggfunc="first")
    n["importe_trabajo"] = i["ingresos_integros_trabajo"]
    n["importe_cuota"] = i["cuota_sindical"]
    return n.reset_index()


def epa_ccaa() -> pd.DataFrame:
    """Asalariados (miles) y % en el sector público por comunidad (EPA, tabla 66039, media anual)."""
    from territorio import CCAA
    e = pd.read_csv(P / "contexto_epa.csv")
    e = e[(e.tabla == 66039) & e.serie.str.contains("Ambos sexos")]
    out = []
    for cod, nom in CCAA.items():
        q = e[e.serie.str.contains(nom.split(",")[0], regex=False)]
        tot = q[q.serie.str.contains(r"Asalariados ?: ?Total", regex=True)].groupby("año").miles.first()
        pub = q[q.serie.str.contains("sector público", case=False)].groupby("año").miles.first()
        if len(tot):
            out.append(pd.DataFrame({"codigo": cod, "año": tot.index, "asalariados_epa": tot.values * 1000,
                                     "pct_publico": (pub.reindex(tot.index) / tot).values}))
    return pd.concat(out)


def panel() -> pd.DataFrame:
    d = pd.read_parquet(P / "irpf_largo.parquet")
    ipc = pd.read_csv(P / "contexto_ipc.csv").set_index("año").ipc_medio
    s = pd.read_csv(T / "serie_ccaa.csv", dtype={"codigo": str})
    s = s[s.codigo != "00"].copy()
    y1 = int(s.año.max())
    g = _tabla(d, "genero", ["Total"]).set_index(["codigo", "año"])
    s = s.join(g[["ingresos_integros_trabajo", "importe_trabajo"]], on=["codigo", "año"])
    s["ingreso_medio_real"] = s.importe_trabajo / s.ingresos_integros_trabajo * ipc[y1] / s.año.map(ipc)
    na = _tabla(d, "nacionalidad", ["Extranjero", "Total"])
    na = na.pivot_table(index=["codigo", "año"], columns="categoria", values="ingresos_integros_trabajo")
    s = s.join((na.Extranjero / na.Total).rename("pct_extranjeros"), on=["codigo", "año"])
    s = s.merge(epa_ccaa(), on=["codigo", "año"], how="left")
    s["cuota_sobre_asalariados"] = s.declaraciones_cuota / s.asalariados_epa
    s["nombre"] = s.codigo.map(CORTO)
    return s


def cambio(s: pd.DataFrame) -> pd.DataFrame:
    y0, y1 = int(s.año.min()), int(s.año.max())
    a, b = s[s.año == y0].set_index("codigo"), s[s.año == y1].set_index("codigo")
    c = pd.DataFrame({"nombre": b.nombre, "tasa_ini": a.tasa, "tasa_fin": b.tasa,
                      "cuota_ini": a.declaraciones_cuota, "cuota_fin": b.declaraciones_cuota,
                      "trabajo_ini": a.declaraciones_trabajo, "trabajo_fin": b.declaraciones_trabajo,
                      "ingreso_ini": a.ingreso_medio_real, "ingreso_fin": b.ingreso_medio_real,
                      "extr_ini": a.pct_extranjeros, "extr_fin": b.pct_extranjeros,
                      "publico_ini": a.pct_publico, "publico_fin": b.pct_publico,
                      "asal_ini": a.asalariados_epa, "asal_fin": b.asalariados_epa,
                      "ratio_asal_ini": a.cuota_sobre_asalariados, "ratio_asal_fin": b.cuota_sobre_asalariados})
    c["dif_publico_pp"] = (c.publico_fin - c.publico_ini) * 100
    c["var_asal_pct"] = (c.asal_fin / c.asal_ini - 1) * 100
    c["dif_ratio_asal_pp"] = (c.ratio_asal_fin - c.ratio_asal_ini) * 100
    c["dif_tasa_pp"] = (c.tasa_fin - c.tasa_ini) * 100
    c["var_cuota_pct"] = (c.cuota_fin / c.cuota_ini - 1) * 100
    c["var_trabajo_pct"] = (c.trabajo_fin / c.trabajo_ini - 1) * 100
    c["var_ingreso_real_pct"] = (c.ingreso_fin / c.ingreso_ini - 1) * 100
    c["dif_extr_pp"] = (c.extr_fin - c.extr_ini) * 100
    # descomposición del cambio en número: por más declaraciones con trabajo y por la tasa
    c["efecto_trabajo"] = c.tasa_ini * (c.trabajo_fin - c.trabajo_ini)
    c["efecto_tasa"] = (c.tasa_fin - c.tasa_ini) * c.trabajo_fin
    c["peso_cuota_ini"] = c.cuota_ini / c.cuota_ini.sum()
    c["peso_cuota_fin"] = c.cuota_fin / c.cuota_fin.sum()
    # tendencia: pendiente de la tasa (pp por año) y año de máximo y mínimo
    for cod, q in s.groupby("codigo"):
        c.loc[cod, "pendiente_pp_año"] = np.polyfit(q.año, q.tasa * 100, 1)[0]
        c.loc[cod, "año_max"], c.loc[cod, "año_min"] = int(q.loc[q.tasa.idxmax(), "año"]), int(q.loc[q.tasa.idxmin(), "año"])
        q2 = q[q.año >= 2016]
        c.loc[cod, "dif_tasa_desde_2016_pp"] = (q2.tasa.iloc[-1] - q2.tasa.iloc[0]) * 100
    c = c.reset_index().sort_values("dif_tasa_pp")
    c.to_csv(T / "evolucion_ccaa_cambio.csv", index=False)
    return c


def correlaciones(c: pd.DataFrame) -> dict:
    out = {"n": int(len(c))}
    for k, x in {"tasa_inicial": c.tasa_ini * 100, "var_ingreso_real": c.var_ingreso_real_pct,
                 "dif_extranjeros": c.dif_extr_pp, "var_trabajo": c.var_trabajo_pct,
                 "publico_inicial": c.publico_ini * 100, "dif_publico": c.dif_publico_pp,
                 "var_asalariados": c.var_asal_pct}.items():
        out[k] = {"pearson": round(float(c.dif_tasa_pp.corr(x)), 2),
                  "spearman": round(float(c.dif_tasa_pp.corr(x, method="spearman")), 2)}
    return out


def modelo_panel(s: pd.DataFrame) -> dict:
    """Tasa (pp) ~ log ingreso medio real + % extranjeros + efectos fijos de comunidad y de año.
    Errores agrupados por comunidad (solo 15 grupos: intervalos orientativos)."""
    import statsmodels.formula.api as smf
    q = s.dropna(subset=["ingreso_medio_real", "pct_extranjeros", "pct_publico"]).copy()
    q["publico_pp"] = q.pct_publico * 100
    q["y"] = q.tasa * 100
    q["log_ingreso"] = np.log(q.ingreso_medio_real)
    q["extr_pp"] = q.pct_extranjeros * 100
    out = {"n": int(len(q)), "comunidades": int(q.codigo.nunique())}
    for nombre, f in [("solo_renta", "y ~ log_ingreso + C(codigo) + C(año)"),
                      ("renta_y_extranjeros", "y ~ log_ingreso + extr_pp + C(codigo) + C(año)"),
                      ("con_publico", "y ~ log_ingreso + extr_pp + publico_pp + C(codigo) + C(año)")]:
        m = smf.ols(f, q).fit(cov_type="cluster", cov_kwds={"groups": q.codigo})
        ci = m.conf_int()
        r = {"r2_within_aprox": None, "r2": round(float(m.rsquared), 3)}
        for v in ["log_ingreso", "extr_pp", "publico_pp"]:
            if v in m.params:
                k = np.log(1.1) if v == "log_ingreso" else 1.0  # +10 % de ingreso real / +1 punto de extranjeros
                r[v] = {"coef_pp": float(m.params[v] * k), "ic95_inf": float(ci.loc[v, 0] * k),
                        "ic95_sup": float(ci.loc[v, 1] * k), "p": float(m.pvalues[v])}
        out[nombre] = r
    return out


def sexo(d: pd.DataFrame) -> pd.DataFrame | None:
    g = _tabla(d, "genero", ["Mujer", "Varón"])
    if g.año.nunique() < 3:
        return None
    g["tasa"] = g.cuota_sindical / g.ingresos_integros_trabajo
    p = g.pivot_table(index=["codigo", "año"], columns="categoria", values="tasa").reset_index()
    p["brecha_pp"] = (p.Mujer - p.Varón) * 100
    p["nombre"] = p.codigo.map(CORTO)
    p.to_csv(T / "evolucion_ccaa_sexo.csv", index=False)
    return p


def fig(c: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 5))
    y = np.arange(len(c))
    ax.hlines(y, c.tasa_ini * 100, c.tasa_fin * 100, color="#c9cdd6", lw=3)
    ax.scatter(c.tasa_ini * 100, y, color="#9aa3b2", zorder=3, label=str(2013))
    ax.scatter(c.tasa_fin * 100, y, color=estilo.SERIES[0], zorder=3, label="último año")
    ax.set_yticks(y, c.nombre)
    ax.set_xlabel("% de declaraciones con rentas del trabajo que deducen cuota sindical")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Tasa por comunidad, principio y final de la serie")
    fig.tight_layout()
    fig.savefig(F / "f20_evolucion_ccaa.png", dpi=200)
    plt.close(fig)


def main():
    d = pd.read_parquet(P / "irpf_largo.parquet")
    s = panel()
    c = cambio(s)
    co = correlaciones(c)
    mp = modelo_panel(s)
    sx = sexo(d)
    fig(c)
    out = {"desde": int(s.año.min()), "hasta": int(s.año.max()),
           "cambio": c.round(5).replace({np.nan: None}).to_dict("records"),
           "correlaciones": co, "panel": mp,
           "serie": s[["codigo", "nombre", "año", "tasa", "declaraciones_cuota", "ingreso_medio_real",
                       "pct_extranjeros", "pct_publico", "cuota_sobre_asalariados"]].round(5).replace({np.nan: None}).to_dict("records")}
    if sx is not None:
        a, b = sx[sx.año == sx.año.min()].set_index("codigo"), sx[sx.año == sx.año.max()].set_index("codigo")
        out["sexo"] = {"serie": sx.round(5).replace({np.nan: None}).to_dict("records"),
                       "corr_dif_mujer_varon": round(float(((b.Mujer - a.Mujer)).corr(b.Varón - a.Varón)), 2),
                       "comunidades_mujer_por_encima_ini": int((a.brecha_pp > 0).sum()),
                       "comunidades_mujer_por_encima_fin": int((b.brecha_pp > 0).sum()),
                       "comunidades_varon_baja": int((b.Varón < a.Varón).sum()),
                       "comunidades_mujer_sube": int((b.Mujer > a.Mujer).sum()),
                       "corr_dif_total_mujer": round(float(c.set_index("codigo").dif_tasa_pp.corr((b.Mujer - a.Mujer) * 100)), 2),
                       "corr_dif_total_varon": round(float(c.set_index("codigo").dif_tasa_pp.corr((b.Varón - a.Varón) * 100)), 2),
                       "año_cruce": {cod: (int(q[q.brecha_pp > 0].año.min()) if (q.brecha_pp > 0).any() else None)
                                     for cod, q in sx.groupby("codigo")}}
    (T / "evolucion_ccaa_resumen.json").write_text(json.dumps({k: v for k, v in out.items() if k != "serie"},
                                                              ensure_ascii=False, indent=1, default=float))
    f = W / "datos.json"
    dj = json.loads(f.read_text())
    dj["evolucion_ccaa"] = out
    f.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    print(c[["nombre", "tasa_ini", "tasa_fin", "dif_tasa_pp", "dif_tasa_desde_2016_pp", "pendiente_pp_año",
             "var_cuota_pct", "var_trabajo_pct", "var_asal_pct", "var_ingreso_real_pct", "dif_extr_pp",
             "publico_ini", "dif_publico_pp", "ratio_asal_ini", "ratio_asal_fin"]].round(3).to_string())
    print(json.dumps(co, indent=1), json.dumps(mp, indent=1, default=float))
    if sx is not None:
        print(sx[sx.año.isin([sx.año.min(), sx.año.max()])].round(3).to_string())


if __name__ == "__main__":
    main()
