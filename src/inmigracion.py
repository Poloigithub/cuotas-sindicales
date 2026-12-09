"""¿Explica la inmigración la tasa baja de Madrid y Cataluña? Con lugar de nacimiento, no con nacionalidad.

La estadística del IRPF clasifica por nacionalidad. Quien nació fuera y tiene la nacionalidad española cuenta como
«español». Aquí se usa el lugar de nacimiento, en tres niveles:

  1. Comunidades (15, 2013-2024): % de población de 16 a 64 años nacida en el extranjero (INE, Estadística
     Continua de Población, tabla 59588) y % de nacidos fuera con nacionalidad española (tabla 79274).
     Corte de 2024 y panel con efectos fijos, junto con la edad de los asalariados (EPA, de epa_cruce.py).
  2. Municipios (≥ 500 habitantes, 2024): % de ocupados nacidos en el extranjero (Censo anual, tabla 70000) y
     % de ocupados de menos de 35 años (tabla 69995). Modelo ponderado con los controles del modelo de
     concentración. Se mide cuánto se reduce la distancia de los municipios de Madrid y de Cataluña con el resto.
  3. Personas (ESS, rondas 7-11, 2014-2023): afiliación de los nacidos en España y fuera, y afiliación por
     comunidad solo entre los nacidos en España. Lee los microdatos del proyecto hermano ~/Documents/sindicacion
     (no se copian aquí: solo se guardan agregados). Si no está, se omite.

Escribe: outputs/tablas/inmigracion_*.csv, inmigracion_resumen.json y el bloque «inmigracion» de web/datos.json.
Asociaciones, no causas.
"""
from __future__ import annotations

import json
import os
import sys
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from contexto import CENSO_CSV, RAW, _get, ine_tabla  # noqa: E402
from evolucion_ccaa import CORTO  # noqa: E402
from territorio import CCAA  # noqa: E402

T = ROOT / "outputs" / "tablas"
W = ROOT / "web"
ESS = Path(os.environ.get("ESS_REPO", Path.home() / "Documents" / "sindicacion"))
EDADES_16_64 = ["De 15 a 19", "De 20 a 24", "De 25 a 29", "De 30 a 34", "De 35 a 39", "De 40 a 44", "De 45 a 49",
                "De 50 a 54", "De 55 a 59", "De 60 a 64"]
JOVENES = ["De 16 a 19 años", "De 20 a 24 años", "De 25 a 29 años", "De 30 a 34 años"]
N2C = {"ES61": "01", "ES24": "02", "ES12": "03", "ES53": "04", "ES70": "05", "ES13": "06", "ES41": "07", "ES42": "08",
       "ES51": "09", "ES52": "10", "ES43": "11", "ES11": "12", "ES30": "13", "ES62": "14", "ES23": "17"}


def _corr(x, y) -> dict:
    from scipy import stats
    m = pd.notna(x) & pd.notna(y)
    r, p = stats.pearsonr(x[m], y[m])
    return {"r": round(float(r), 2), "p": round(float(p), 3), "rho": round(float(stats.spearmanr(x[m], y[m])[0]), 2),
            "n": int(m.sum())}


# ---------------------------------------------------------------- 1. comunidades
def ccaa_nacidos() -> pd.DataFrame:
    """% de población de 16 a 64 años nacida en el extranjero y % de nacidos fuera con nacionalidad española."""
    d = ine_tabla(59588)
    d = d[d.serie.str.contains(". Total. Población", regex=False)]  # ambos sexos
    partes = d.serie.str.split(". ", regex=False)
    d = d.assign(ccaa=partes.str[0], edad=partes.str[1], lugar=partes.str[2])
    d = d[d.edad.str.startswith(tuple(EDADES_16_64))]
    d = d.groupby(["ccaa", "año", "lugar", "periodo"]).valor.sum().reset_index()
    d = d.groupby(["ccaa", "año", "lugar"]).valor.mean().unstack("lugar")  # media de las fechas del año
    d["pct_nacidos_fuera"] = d.Extranjero / d.Total
    n = ine_tabla(79274)
    n = n[n.serie.str.startswith("Total. ")]
    p = n.serie.str.split(". ", regex=False)
    n = n.assign(ccaa=p.str[1], nac=p.str[2], lugar=p.str[3])
    n = n.groupby(["ccaa", "año", "nac", "lugar"]).valor.mean().unstack(["nac", "lugar"])
    nat = (n[("Española", "Extranjero")] / n[("Total", "Extranjero")]).rename("pct_fuera_con_nac_espanola")
    fuera_pob = (n[("Total", "Extranjero")] / n[("Total", "Total")]).rename("pct_nacidos_fuera_total")
    extr_pob = (n[("Extranjera", "Total")] / n[("Total", "Total")]).rename("pct_extranjeros_total")
    out = d[["pct_nacidos_fuera"]].join([nat, fuera_pob, extr_pob]).reset_index()
    inv = {v: k for k, v in CCAA.items()}
    out["codigo"] = out.ccaa.map(inv)
    return out[out.codigo.isin(CORTO)].drop(columns="ccaa")


def comunidades() -> tuple[pd.DataFrame, dict]:
    import statsmodels.formula.api as smf
    s = pd.read_csv(T / "epa_cruce_panel.csv", dtype={"codigo": str})[["codigo", "año", "tasa", "pct_menos_35",
                                                                         "pct_55_mas", "nombre"]]
    s = s.merge(ccaa_nacidos(), on=["codigo", "año"], how="left")
    y1 = int(s.año.max())
    u = s[s.año == y1].set_index("codigo").copy()
    res = {"año": y1}
    res["corr_nacidos_fuera"] = _corr(u.pct_nacidos_fuera, u.tasa)
    res["corr_menos_35"] = _corr(u.pct_menos_35, u.tasa)
    res["corr_fuera_35"] = _corr(u.pct_nacidos_fuera, u.pct_menos_35)
    q = u.assign(Y=u.tasa * 100, F=u.pct_nacidos_fuera * 100, J=u.pct_menos_35 * 100)
    media = float(q.Y.mean())
    for nombre, f in [("solo_fuera", "Y ~ F"), ("solo_edad", "Y ~ J"), ("fuera_y_edad", "Y ~ F + J")]:
        m = smf.ols(f, q).fit()
        ci = m.conf_int()
        res[nombre] = {"r2": round(float(m.rsquared), 2),
                       "coef": {k: [float(m.params[k]), float(ci.loc[k, 0]), float(ci.loc[k, 1]), float(m.pvalues[k])]
                                for k in m.params.index if k != "Intercept"},
                       "esperada_madrid": float(m.fittedvalues["13"]), "esperada_cataluna": float(m.fittedvalues["09"]),
                       "parte_madrid": float((media - m.fittedvalues["13"]) / (media - q.Y["13"])),
                       "parte_cataluna": float((media - m.fittedvalues["09"]) / (media - q.Y["09"]))}
    res["media_ccaa"] = media
    res["real_madrid"], res["real_cataluna"] = float(q.Y["13"]), float(q.Y["09"])
    for k, cod in {"madrid": "13", "cataluna": "09"}.items():
        res[f"fuera_{k}"] = float(u.pct_nacidos_fuera[cod])
        res[f"nat_{k}"] = float(u.pct_fuera_con_nac_espanola[cod])
        res[f"fuera_total_{k}"] = float(u.pct_nacidos_fuera_total[cod])
        res[f"extr_total_{k}"] = float(u.pct_extranjeros_total[cod])
        res[f"rango_fuera_{k}"] = int(u.pct_nacidos_fuera.rank(ascending=False)[cod])
    res["fuera_media"] = float(u.pct_nacidos_fuera.mean())
    res["nat_media"] = float(u.pct_fuera_con_nac_espanola.mean())
    # panel con efectos fijos de comunidad y año
    pq = s.dropna(subset=["pct_nacidos_fuera"]).assign(Y=lambda x: x.tasa * 100, F=lambda x: x.pct_nacidos_fuera * 100,
                                                       E=lambda x: x.pct_55_mas * 100)
    for nombre, f in [("panel_fuera", "Y ~ F + C(codigo) + C(año)"), ("panel_fuera_edad", "Y ~ F + E + C(codigo) + C(año)")]:
        m = smf.ols(f, pq).fit(cov_type="cluster", cov_kwds={"groups": pq.codigo})
        ci = m.conf_int()
        res[nombre] = {v: [float(m.params[v]), float(ci.loc[v, 0]), float(ci.loc[v, 1]), float(m.pvalues[v])]
                       for v in ["F", "E"] if v in m.params} | {"n": int(len(pq))}
    a, b = s[s.año == s.año.min()].set_index("codigo"), u
    res["corr_cambios"] = _corr((b.pct_nacidos_fuera - a.pct_nacidos_fuera) * 100, (b.tasa - a.tasa) * 100)
    res["fuera_media_ini"] = float(a.pct_nacidos_fuera.mean())
    res["corte"] = u.reset_index()[["codigo", "nombre", "tasa", "pct_nacidos_fuera", "pct_fuera_con_nac_espanola",
                                    "pct_menos_35"]].round(4).to_dict("records")
    s.to_csv(T / "inmigracion_ccaa.csv", index=False)
    return s, res


# ---------------------------------------------------------------- 2. municipios
def _censo(tid: int) -> pd.DataFrame:
    txt = _get(CENSO_CSV.format(id=tid), RAW / "ine" / f"censo_{tid}.csv")
    d = pd.read_csv(StringIO(txt.lstrip("﻿")), sep=";", dtype=str)
    d = d.rename(columns={d.columns[0]: "municipio", "Total": "valor"})
    d = d[(d.Sexo == "Total") & (d["Actividad económica"] == "Total CNAE")]
    d = d[d.Periodo == d.Periodo.max()]
    d["codigo"] = d.municipio.str[:5]
    d["valor"] = pd.to_numeric(d.valor.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                               errors="coerce")
    return d


def municipios() -> dict:
    import statsmodels.api as sm
    from concentracion import preparar
    p, _ = preparar()
    nac = _censo(70000).pivot_table(index="codigo", columns="País nacimiento", values="valor", aggfunc="first")
    ed = _censo(69995)
    tot = ed[ed.Edad == "16 y más años"].set_index("codigo").valor
    jov = ed[ed.Edad.isin(JOVENES)].groupby("codigo").valor.sum()
    x = pd.DataFrame({"pct_ocup_fuera": nac.Extranjero / nac.Total, "pct_ocup_jovenes": jov / tot})
    q = p.merge(x, left_on="codigo", right_index=True, how="inner")
    q = q.dropna(subset=["tasa", "pct_ocup_fuera", "pct_ocup_jovenes", "ingreso_medio_trabajo", "pct_industria",
                         "pct_agricultura"])
    q["log_ingreso"] = np.log(q.ingreso_medio_trabajo)
    q["ccaa"] = q.codigo.str[:2].map(lambda pv: None)
    from territorio import PROV_CCAA
    q["ccaa"] = q.codigo.str[:2].map(PROV_CCAA)
    q["d_madrid"] = (q.ccaa == "13").astype(float)
    q["d_cataluna"] = (q.ccaa == "09").astype(float)
    C = ["log_ingreso", "pct_industria", "pct_agricultura"]
    z = q.copy()
    for c in C + ["pct_ocup_fuera", "pct_ocup_jovenes"]:
        z[c] = (z[c] - z[c].mean()) / z[c].std()
    res = {"n": int(len(q)), "año_censo": int(_censo(70000).Periodo.max())}
    especs = [("sin_controles", ["d_madrid", "d_cataluna"]),
              ("renta_sector", ["d_madrid", "d_cataluna"] + C),
              ("mas_nacidos_fuera", ["d_madrid", "d_cataluna"] + C + ["pct_ocup_fuera"]),
              ("mas_edad", ["d_madrid", "d_cataluna"] + C + ["pct_ocup_jovenes"]),
              ("mas_fuera_y_edad", ["d_madrid", "d_cataluna"] + C + ["pct_ocup_fuera", "pct_ocup_jovenes"])]
    for nombre, X in especs:
        f = sm.WLS(q.tasa * 100, sm.add_constant(z[X]), weights=q.trabajo_declarantes).fit(cov_type="HC1")
        ci = f.conf_int()
        res[nombre] = {v: [float(f.params[v]), float(ci.loc[v, 0]), float(ci.loc[v, 1]), float(f.pvalues[v])] for v in X} \
            | {"r2": round(float(f.rsquared), 3)}
    w = q.trabajo_declarantes
    res["fuera_mun_madrid"] = float(np.average(q[q.ccaa == "13"].pct_ocup_fuera, weights=w[q.ccaa == "13"]))
    res["fuera_mun_cataluna"] = float(np.average(q[q.ccaa == "09"].pct_ocup_fuera, weights=w[q.ccaa == "09"]))
    res["fuera_mun_resto"] = float(np.average(q[~q.ccaa.isin(["13", "09"])].pct_ocup_fuera,
                                              weights=w[~q.ccaa.isin(["13", "09"])]))
    res["corr_fuera_jovenes"] = _corr(q.pct_ocup_fuera, q.pct_ocup_jovenes)
    q[["codigo", "ccaa", "tasa", "pct_ocup_fuera", "pct_ocup_jovenes", "trabajo_declarantes"]].to_csv(
        T / "inmigracion_municipios.csv", index=False)
    return res


# ---------------------------------------------------------------- 3. personas (ESS)
def _wilson(g: pd.DataFrame) -> dict:
    w = g.pspwght
    p = float((w * g.afiliado).sum() / w.sum())
    ne = float(w.sum() ** 2 / (w ** 2).sum())
    z = 1.96
    c = (p + z * z / (2 * ne)) / (1 + z * z / ne)
    h = z * np.sqrt(p * (1 - p) / ne + z * z / (4 * ne * ne)) / (1 + z * z / ne)
    return {"tasa": p, "inf": c - h, "sup": c + h, "n": int(len(g))}


def personas() -> dict | None:
    fi = ESS / "data" / "interim" / "ess_es.parquet"
    if not fi.exists():
        return None
    import pyreadstat
    import statsmodels.formula.api as smf
    d = pd.read_parquet(fi)
    nac = []
    for f in sorted((ESS / "data" / "raw" / "ess" / "sav").glob("ESS*.sav")):
        if f.name.startswith("ESS10e"):  # España solo está en el autocumplimentado de la ronda 10
            continue
        x, _ = pyreadstat.read_sav(str(f), usecols=["cntry", "essround", "idno", "brncntr"], apply_value_formats=False)
        x = x[x.cntry == "ES"]
        nac.append(x.rename(columns={"essround": "ronda"})[["ronda", "idno", "brncntr"]])
    nac = pd.concat(nac)
    d = d.merge(nac, on=["ronda", "idno"], how="left")
    u = d[d.asalariado_ocupado & d.edad_16_64 & d.afiliado.notna() & d.brncntr.isin([1, 2]) & (d.ronda >= 7)].copy()
    u["nacido_fuera"] = (u.brncntr == 2).astype(int)
    res = {"n": int(len(u)), "años": [int(u.anio.min()), int(u.anio.max())]}
    res["nacidos_espana"] = _wilson(u[u.nacido_fuera == 0])
    res["nacidos_fuera"] = _wilson(u[u.nacido_fuera == 1])
    res["pct_fuera_muestra"] = float(np.average(u.nacido_fuera, weights=u.pspwght))
    # modelo: nacer fuera, a igualdad de edad, sexo, contrato, sector, tamaño y ronda (rondas 7-11)
    m_ = u.dropna(subset=["grupo_edad", "sexo", "contrato", "sector", "tamano"])
    m_ = m_[m_.sector != "Otro"].copy()
    for c in ["grupo_edad", "sexo", "contrato", "sector", "tamano"]:  # categorías vacías → matriz singular
        m_[c] = m_[c].astype(str)
    m_ = m_.assign(w=m_.pspwght / m_.pspwght.mean())
    import statsmodels.api as sm
    for nombre, f in [("bruto", "afiliado ~ nacido_fuera + C(ronda)"),
                      ("ajustado", "afiliado ~ nacido_fuera + C(grupo_edad, Treatment('35-44')) + C(sexo) "
                                   "+ C(contrato, Treatment('Indefinido')) + C(sector, Treatment('Privado')) "
                                   "+ C(tamano, Treatment('25-99')) + C(ronda)")]:
        fit = smf.glm(f, m_, family=sm.families.Binomial(), freq_weights=m_.w).fit(cov_type="HC1")
        ci = fit.conf_int()
        res[f"or_{nombre}"] = [float(np.exp(fit.params["nacido_fuera"])), float(np.exp(ci.loc["nacido_fuera", 0])),
                               float(np.exp(ci.loc["nacido_fuera", 1])), float(fit.pvalues["nacido_fuera"])]
    res["n_modelo"] = int(len(m_))
    # por comunidad: todos y solo nacidos en España
    r = u.assign(codigo=u.nuts2.astype(str).map(N2C)).dropna(subset=["codigo"])
    filas = []
    for cod, g in r.groupby("codigo"):
        a, e = _wilson(g), _wilson(g[g.nacido_fuera == 0])
        filas.append({"codigo": cod, "nombre": CORTO[cod], "todos": a["tasa"], "n": a["n"], "nacidos_espana": e["tasa"],
                      "nacidos_espana_inf": e["inf"], "nacidos_espana_sup": e["sup"], "n_espana": e["n"],
                      "pct_fuera": float(np.average(g.nacido_fuera, weights=g.pspwght))})
    cc = pd.DataFrame(filas)
    nac_esp = _wilson(r[r.nacido_fuera == 0])["tasa"]
    res["ccaa"] = cc.round(5).to_dict("records")
    res["nacional_nacidos_espana_regiones"] = nac_esp
    cc.round(5).to_csv(T / "inmigracion_ess_ccaa.csv", index=False)
    return res


def main():
    s, res = comunidades()
    res = {"comunidades": res, "municipios": municipios()}
    try:
        res["personas"] = personas()
    except Exception as ex:  # la parte de la ESS es opcional
        res["personas"] = None
        print("ESS omitida:", ex)
    (T / "inmigracion_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    fj = W / "datos.json"
    dj = json.loads(fj.read_text())
    dj["inmigracion"] = res
    fj.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    print(json.dumps({k: (v if k != "comunidades" else {kk: vv for kk, vv in v.items() if kk != "corte"})
                      for k, v in res.items() if k != "personas"}, ensure_ascii=False, indent=1, default=float)[:7000])
    if res["personas"]:
        print(json.dumps({k: v for k, v in res["personas"].items() if k != "ccaa"}, ensure_ascii=False, default=float))
        print(pd.DataFrame(res["personas"]["ccaa"]).round(3).sort_values("nacidos_espana").to_string())


if __name__ == "__main__":
    main()
