"""Cruce de la tasa de cuota sindical por comunidad (2013-2024) con la estructura del empleo de la EPA.

Cinco preguntas:
  1. ¿Sube la tasa de las mujeres donde crece el peso de las mujeres en los servicios públicos
     (administración, educación, sanidad y servicios sociales)?
  2. ¿Baja la de los hombres donde pierden peso la industria y la construcción en el empleo masculino?
  3. Reforma laboral de 2022: ¿sube más la tasa donde más baja la temporalidad?
  4. Madrid y Cataluña: ¿los explican la temporalidad, la parcialidad, el tamaño del establecimiento o los
     servicios privados?
  5. Edad: ¿tienen más cuota las comunidades con asalariados de más edad?

Comprobación por provincia (46, solo 2024): tasa del IRPF por municipios frente al peso de cada sector
económico en la EPA provincial (tabla 65354).

Lee: data/processed/irpf_largo.parquet, outputs/tablas/serie_ccaa.csv, outputs/tablas/evolucion_ccaa_sexo.csv,
     data/processed/xlsx_municipios_largo.parquet (provincias), tablas INE (caché en data/raw/ine/).
Escribe: outputs/tablas/epa_cruce_panel.csv, epa_cruce_resumen.json, figura f21 y el bloque «epa_cruce»
de web/datos.json.

Todo son asociaciones entre territorios (datos agregados), no comportamientos de personas: la EPA no pregunta
por la afiliación sindical. Solo 15 comunidades: los intervalos de confianza son orientativos.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from contexto import ine_tabla  # noqa: E402
from territorio import CCAA  # noqa: E402
from evolucion_ccaa import CORTO  # noqa: E402

P = ROOT / "data" / "processed"
T = ROOT / "outputs" / "tablas"
F = ROOT / "outputs" / "figuras"
W = ROOT / "web"

TABLAS = {
    66042: "Ocupados por rama de actividad, sexo y comunidad autónoma (anual)",
    66050: "Asalariados por tipo de contrato, sexo y comunidad autónoma (anual)",
    66041: "Ocupados por tipo de jornada, sexo y comunidad autónoma (anual)",
    66047: "Asalariados por grupo de edad, sexo y comunidad autónoma (anual)",
    65832: "Asalariados por tamaño del establecimiento, sexo y comunidad autónoma (anual, 2006-2020)",
    65803: "Asalariados por tamaño del establecimiento, sexo y comunidad autónoma (anual, 2021-)",
    65354: "Ocupados por sector económico y provincia (trimestral)",
}
PUBLICOS = "Administración pública y defensa"
INDUSTRIA = ["Total industria", "Construcción"]
SERV_PRIV = ["Comercio al por mayor", "Información y comunicaciones", "Actividades financieras",
             "Actividades inmobiliarias", "Actividades profesionales", "Actividades artísticas"]
CORTES_REFORMA = (2021, 2023)  # temporalidad antes y después de la reforma laboral (RDL 32/2021)


def _ccaa(df: pd.DataFrame) -> pd.DataFrame:
    """Añade el código de comunidad a partir del nombre en la serie; se queda con las 15 de régimen común."""
    out = []
    for cod in CORTO:
        nom = CCAA[cod]
        q = df[df.serie.str.contains(f". {nom}.", regex=False)].copy()
        q["codigo"] = cod
        out.append(q)
    return pd.concat(out)


def _sexo(serie: pd.Series) -> pd.Series:
    return np.select([serie.str.contains("Ambos sexos"), serie.str.contains("Mujeres"), serie.str.contains("Hombres")],
                     ["Total", "Mujer", "Varón"], "?")


def _cat(df: pd.DataFrame, texto: str | list[str]) -> pd.Series:
    """Suma por comunidad, año y sexo de las series que contienen el texto (o alguno de los textos)."""
    textos = [texto] if isinstance(texto, str) else texto
    m = np.zeros(len(df), bool)
    for t in textos:
        m |= df.serie.str.contains(t, regex=False).values
    return df[m].groupby(["codigo", "año", "sexo"]).valor.sum()


def epa() -> pd.DataFrame:
    """Panel comunidad × año × sexo con los indicadores de la EPA (proporciones, 0-1)."""
    def leer(t):
        d = ine_tabla(t)
        d = d[~d.serie.str.contains("Porcentaje")]
        d = _ccaa(d)
        d["sexo"] = _sexo(d.serie)
        return d
    r = leer(66042)
    tot = _cat(r, "Total CNAE")
    ind = {
        "pct_publicos": _cat(r, PUBLICOS) / tot,
        "pct_industria_constr": _cat(r, INDUSTRIA) / tot,
        "pct_serv_privados": _cat(r, SERV_PRIV) / tot,
    }
    c = leer(66050)
    # tabla de contrato: el total es la serie «... . Total. Personas»
    tot_c = c[c.serie.str.endswith(". Total. Personas")].groupby(["codigo", "año", "sexo"]).valor.sum()
    ind["pct_temporal"] = _cat(c, "Temporal: Total") / tot_c
    j = leer(66041)
    tot_j = j[j.serie.str.endswith(". Total. Personas")].groupby(["codigo", "año", "sexo"]).valor.sum()
    ind["pct_parcial"] = _cat(j, "tiempo parcial") / tot_j
    e = leer(66047)
    tot_e = _cat(e, "16 y más años")
    ind["pct_menos_35"] = _cat(e, ["De 16 a 19", "De 20 a 24", "De 25 a 34"]) / tot_e
    ind["pct_55_mas"] = _cat(e, "55 y más años") / tot_e
    ta = pd.concat([leer(65832), leer(65803)])
    tot_t = ta[ta.serie.str.endswith("Asalariados. Total")].groupby(["codigo", "año", "sexo"]).valor.sum()
    ind["pct_50_mas"] = _cat(ta, ["De 50 a 249", "250 o más"]) / tot_t
    out = pd.DataFrame(ind).reset_index()
    return out[out.sexo != "?"]


def panel() -> pd.DataFrame:
    s = pd.read_csv(T / "serie_ccaa.csv", dtype={"codigo": str})
    s = s[s.codigo.isin(CORTO)][["codigo", "año", "tasa"]]
    sx = pd.read_csv(T / "evolucion_ccaa_sexo.csv", dtype={"codigo": str})
    s = s.merge(sx[["codigo", "año", "Mujer", "Varón"]].rename(columns={"Mujer": "tasa_mujer", "Varón": "tasa_varon"}),
                on=["codigo", "año"], how="left")
    e = epa()
    wide = e.pivot_table(index=["codigo", "año"], columns="sexo").sort_index(axis=1)
    wide.columns = [f"{a}" if b == "Total" else f"{a}_{'m' if b == 'Mujer' else 'v'}" for a, b in wide.columns]
    s = s.merge(wide.reset_index(), on=["codigo", "año"], how="left")
    s["nombre"] = s.codigo.map(CORTO)
    return s


def _fe(q: pd.DataFrame, y: str, xs: list[str]) -> dict:
    """y (pp) ~ x (pp) + efectos fijos de comunidad y año; errores agrupados por comunidad."""
    import statsmodels.formula.api as smf
    q = q.dropna(subset=[y] + xs).copy()
    q["Y"] = q[y] * 100
    for x in xs:
        q[x + "_pp"] = q[x] * 100
    f = "Y ~ " + " + ".join(x + "_pp" for x in xs) + " + C(codigo) + C(año)"
    m = smf.ols(f, q).fit(cov_type="cluster", cov_kwds={"groups": q.codigo})
    ci = m.conf_int()
    return {x: {"coef": float(m.params[x + "_pp"]), "inf": float(ci.loc[x + "_pp", 0]),
                "sup": float(ci.loc[x + "_pp", 1]), "p": float(m.pvalues[x + "_pp"])} for x in xs} | {"n": int(len(q))}


def _dif(s: pd.DataFrame, cols: list[str], y0: int, y1: int) -> pd.DataFrame:
    a, b = s[s.año == y0].set_index("codigo"), s[s.año == y1].set_index("codigo")
    out = (b[cols] - a[cols]) * 100
    out["nombre"] = b.nombre
    return out


def _corr(x: pd.Series, y: pd.Series) -> dict:
    from scipy import stats
    m = x.notna() & y.notna()
    r, p = stats.pearsonr(x[m], y[m])
    rho, _ = stats.spearmanr(x[m], y[m])
    return {"r": round(float(r), 2), "p": round(float(p), 3), "rho": round(float(rho), 2), "n": int(m.sum())}


def d2(s: pd.DataFrame, col: str, y0: int, y1: int) -> pd.Series:
    return (s[s.año == y1].set_index("codigo")[col] - s[s.año == y0].set_index("codigo")[col]) * 100


def provincias() -> dict:
    """Corte de 2024 por provincia: tasa del IRPF por municipios frente a los sectores de la EPA."""
    from territorio import PROVINCIAS, PROV_CCAA
    tp = pd.read_csv(T / "provincias_ultimo.csv", dtype={"codigo": str}) if (T / "provincias_ultimo.csv").exists() else None
    if tp is None:
        dj = json.loads((W / "datos.json").read_text())
        tp = pd.DataFrame(dj["provincias"])
    tp = tp[tp["año"] == tp["año"].max()] if "año" in tp else tp
    d = ine_tabla(65354)
    d = d[~d.serie.str.contains("Porcentaje|Errores", regex=True)]
    y1 = int(tp["año"].max()) if "año" in tp else 2024
    d = d[d.año == y1]
    filas = []
    for cod, nom in PROVINCIAS.items():
        if PROV_CCAA.get(cod) not in CORTO:
            continue
        q = d[d.serie.str.contains(f" {nom}.", regex=False) | d.serie.str.startswith(f"{nom}.")]
        if q.empty:
            continue
        m = q.groupby("serie").valor.mean()
        def g(t):
            v = m[m.index.str.contains(t, regex=False)]
            return float(v.iloc[0]) if len(v) else np.nan
        tot = g("Total")
        filas.append({"codigo": cod, "pct_agricultura": g("Agricultura") / tot, "pct_industria": g("Industria") / tot,
                      "pct_construccion": g("Construcción") / tot, "pct_servicios": g("Servicios") / tot})
    e = pd.DataFrame(filas)
    ed = ine_tabla(65351)
    ed = ed[(ed.año == y1) & ~ed.serie.str.contains("Porcentaje")]
    edad = []
    for cod in e.codigo:
        nom = PROVINCIAS[cod]
        q = ed[ed.serie.str.startswith(f"{nom}.")].groupby("serie").valor.mean()
        edad.append(q[q.index.str.contains("55 y más")].sum() / q.sum() if len(q) else np.nan)
    e["pct_55_activos"] = edad
    tp = tp.rename(columns={"cod": "codigo"})
    q = tp[["codigo", "tasa"]].merge(e, on="codigo")
    res = {"n": int(len(q)), "año": y1}
    for v in ["pct_agricultura", "pct_industria", "pct_construccion", "pct_servicios", "pct_55_activos"]:
        res[v] = _corr(q[v], q.tasa)
    q.to_csv(T / "epa_cruce_provincias.csv", index=False)
    return res


def fig(res: dict):
    """f21: tasa de 2024 frente al % de asalariados de menos de 35 años, por comunidad."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from estilo import aplicar
    aplicar()
    c = pd.DataFrame(res["corte"])
    fg, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(c.pct_menos_35 * 100, c.tasa * 100, s=40, color="#2a78d6")
    for _, r in c.iterrows():
        ax.annotate(r.nombre, (r.pct_menos_35 * 100, r.tasa * 100), fontsize=8, xytext=(4, 2), textcoords="offset points")
    ax.set_xlabel("% de asalariados de menos de 35 años (EPA)")
    ax.set_ylabel("% de declaraciones con cuota sindical")
    ax.set_title(f"Edad de los asalariados y cuota sindical, {res['hasta']}", loc="left")
    fg.savefig(F / "f21_edad_cuota.svg", bbox_inches="tight")
    plt.close(fg)


def main():
    s = panel()
    s.to_csv(T / "epa_cruce_panel.csv", index=False)
    y0, y1 = int(s.año.min()), int(s.año.max())
    res = {"desde": y0, "hasta": y1, "tablas_ine": {str(k): v for k, v in TABLAS.items()}}

    # 1. mujeres y servicios públicos
    d = _dif(s, ["tasa_mujer", "pct_publicos_m", "tasa_varon", "pct_industria_constr_v", "tasa",
                 "pct_temporal", "pct_parcial", "pct_55_mas", "pct_50_mas", "pct_serv_privados"], y0, y1)
    res["p1_mujeres"] = {"corr_cambios": _corr(d.pct_publicos_m, d.tasa_mujer),
                         "panel": _fe(s, "tasa_mujer", ["pct_publicos_m"]),
                         "cambio_publicos_m_medio": float(d.pct_publicos_m.mean())}
    # 2. hombres e industria
    res["p2_hombres"] = {"corr_cambios": _corr(d.pct_industria_constr_v, d.tasa_varon),
                         "panel": _fe(s, "tasa_varon", ["pct_industria_constr_v"]),
                         "cambio_industria_v_medio": float(d.pct_industria_constr_v.mean())}
    # 3. reforma laboral
    a, b = CORTES_REFORMA
    dt = _dif(s, ["pct_temporal"], a, b).join(_dif(s, ["tasa"], a, y1)[["tasa"]])
    res["p3_reforma"] = {"antes": a, "despues": b, "corr_cambios": _corr(dt.pct_temporal, dt.tasa),
                         "panel": _fe(s, "tasa", ["pct_temporal"]),
                         "temporal_antes": float(s[s.año == a].pct_temporal.mean()),
                         "temporal_despues": float(s[s.año == b].pct_temporal.mean()),
                         "tasa_antes": float(s[s.año == a].tasa.mean()), "tasa_fin": float(s[s.año == y1].tasa.mean()),
                         "comunidades": dt.reset_index().round(3).to_dict("records")}
    nac = ine_tabla(66050)
    nac = nac[nac.serie.str.contains("Ambos sexos. Total Nacional.", regex=False) & ~nac.serie.str.contains("Porcentaje")]
    tn = nac[nac.serie.str.contains("Temporal: Total")].set_index("año").valor / \
        nac[nac.serie.str.endswith(". Total. Personas")].set_index("año").valor
    rc = pd.read_csv(T / "serie_ccaa.csv", dtype={"codigo": str})
    rc = rc[rc.codigo == "00"].set_index("año").tasa
    res["p3_reforma"] |= {"temporal_nac_antes": float(tn[a]), "temporal_nac_despues": float(tn[b]),
                          "temporal_nac_fin": float(tn[y1]), "tasa_rc_antes": float(rc[a]), "tasa_rc_fin": float(rc[y1])}
    # 4. Madrid y Cataluña: nivel de 2024 y posición en cada indicador
    u = s[s.año == y1].set_index("codigo")
    niv = {}
    for v in ["pct_temporal", "pct_parcial", "pct_50_mas", "pct_serv_privados", "pct_publicos", "pct_industria_constr",
              "pct_55_mas", "pct_menos_35"]:
        rk = u[v].rank(ascending=False)
        niv[v] = {"corr_nivel": _corr(u[v], u.tasa), "madrid": float(u.loc["13", v]), "cataluna": float(u.loc["09", v]),
                  "media": float(u[v].mean()), "rango_madrid": int(rk["13"]), "rango_cataluna": int(rk["09"]),
                  "panel": _fe(s, "tasa", [v])[v]}
    res["p4_niveles"] = niv
    # modelo conjunto en el corte de 2024: ¿cuánto queda de Madrid y Cataluña?
    import statsmodels.formula.api as smf
    q = u.copy()
    q["Y"] = q.tasa * 100
    for v in ["pct_temporal", "pct_50_mas", "pct_publicos", "pct_industria_constr"]:
        q[v] = q[v] * 100
    m = smf.ols("Y ~ pct_publicos + pct_industria_constr + pct_temporal + pct_50_mas", q).fit()
    res["p4_modelo"] = {"r2": round(float(m.rsquared), 2), "n": int(len(q)),
                        "residuo_madrid": float(m.resid["13"]), "residuo_cataluna": float(m.resid["09"]),
                        "esperada_madrid": float(m.fittedvalues["13"]), "esperada_cataluna": float(m.fittedvalues["09"]),
                        "coef": {k: float(v) for k, v in m.params.items() if k != "Intercept"},
                        "p": {k: float(v) for k, v in m.pvalues.items() if k != "Intercept"}}
    # 5. edad
    res["p5_edad"] = {"corr_nivel_55": _corr(u.pct_55_mas, u.tasa), "corr_nivel_35": _corr(u.pct_menos_35, u.tasa),
                      "corr_cambios_55": _corr(d.pct_55_mas, d.tasa),
                      "panel": _fe(s, "tasa", ["pct_55_mas"]),
                      "pct_55_ini": float(s[s.año == y0].pct_55_mas.mean()),
                      "pct_55_fin": float(s[s.año == y1].pct_55_mas.mean())}
    import statsmodels.formula.api as smf
    q = u.copy()
    q["Y"], q["X"] = q.tasa * 100, q.pct_menos_35 * 100
    m = smf.ols("Y ~ X", q).fit()
    media = float(q.Y.mean())
    res["p5_edad"] |= {"r2_menos_35": round(float(m.rsquared), 2), "coef_menos_35": float(m.params["X"]),
                       "esperada_madrid": float(m.fittedvalues["13"]), "esperada_cataluna": float(m.fittedvalues["09"]),
                       "real_madrid": float(q.Y["13"]), "real_cataluna": float(q.Y["09"]), "media_ccaa": media,
                       "corr_cambios_55_mujer": _corr(d2(s, "pct_55_mas_m", y0, y1), d2(s, "tasa_mujer", y0, y1)),
                       "corr_cambios_55_varon": _corr(d2(s, "pct_55_mas_v", y0, y1), d2(s, "tasa_varon", y0, y1))}
    res["corte"] = u.reset_index()[["codigo", "nombre", "tasa", "pct_menos_35", "pct_55_mas", "pct_temporal", "pct_parcial",
                                    "pct_50_mas", "pct_serv_privados", "pct_publicos", "pct_industria_constr"]].round(4).to_dict("records")
    res["cambios"] = d.reset_index().round(3).to_dict("records")
    try:
        res["provincias"] = provincias()
    except Exception as ex:  # la comprobación provincial es secundaria
        res["provincias"] = {"error": str(ex)}
    d.round(4).to_csv(T / "epa_cruce_cambios.csv")
    fig(res)
    fj = W / "datos.json"
    dj = json.loads(fj.read_text())
    dj["epa_cruce"] = {k: v for k, v in res.items() if k != "tablas_ine"}
    fj.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    (T / "epa_cruce_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k not in ("tablas_ine",)}, ensure_ascii=False, indent=1,
                     default=float)[:9000])


if __name__ == "__main__":
    main()
