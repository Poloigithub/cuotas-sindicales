"""Análisis de profundización: denominador alternativo, explicaciones territoriales,
modelo municipal con autocorrelación espacial, efecto 2020, convergencia y secreto.

Lee data/processed/*.parquet, data/manual/*.csv y outputs/tablas/serie_ccaa.csv y
marco_nacional.csv (los escriben marco.py y analisis.py: ejecutar antes).
Escribe outputs/tablas/*.csv, outputs/figuras/f14–f17 y añade el bloque «profundizar»
a web/datos.json.

Todo lo que sale de aquí son ASOCIACIONES descriptivas entre territorios, no efectos
causales. La unidad sigue siendo la declaración (salvo en el modelo 190, que cuenta
personas). Régimen fiscal común.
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
from territorio import CCAA, ccaa_codigo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
MAN = ROOT / "data" / "manual"
T = ROOT / "outputs" / "tablas"
F = ROOT / "outputs" / "figuras"
W = ROOT / "web"
TRAMOS = ["Negativo y Cero", "(0 - 1,5]", "(1,5 - 6]", "(6 - 12]", "(12 - 21]", "(21 - 30]",
          "(30 - 60]", "(60 - 150]", "(150 - 601]", "Mayor de 601"]
CORTO = {"01": "Andalucía", "02": "Aragón", "03": "Asturias", "04": "Baleares", "05": "Canarias",
         "06": "Cantabria", "07": "Castilla y León", "08": "Castilla-La Mancha", "09": "Cataluña",
         "10": "C. Valenciana", "11": "Extremadura", "12": "Galicia", "13": "Madrid", "14": "Murcia",
         "17": "La Rioja", "18": "Ceuta", "19": "Melilla", "00": "Régimen común"}

estilo.aplicar()
warnings.filterwarnings("ignore")


def serie() -> pd.DataFrame:
    return pd.read_csv(T / "serie_ccaa.csv", dtype={"codigo": str})


# ------------------------------------------------------- 1. denominador modelo 190
def denominador() -> pd.DataFrame:
    """Declaraciones con cuota frente a personas (modelo 190) por comunidad, 2019–2024."""
    m = pd.read_parquet(P / "mercado_largo.parquet")
    g = m[(m.tabla == "grupos_poblacion") & (m.grupo == "Total")
          & m.concepto.isin(["SALARIOS > Personas", "PENSIONES > Personas", "TOTAL > Personas"])]
    p = g.pivot_table(index=["año", "codigo"], columns="concepto", values="valor", aggfunc="first")
    p.columns = ["perceptores_pension", "perceptores_salario", "perceptores_total"]
    s = m[(m.tabla != "grupos_poblacion") & (m.concepto == "Asalariados") & (m.sexo == "Total")].copy()
    s["codigo"] = np.where(s.nombre == "Total", "00", s.nombre.map(ccaa_codigo))
    s = s.pivot_table(index=["año", "codigo"], columns="categoria", values="valor", aggfunc="first")
    bajo = s[["De 0 a 0,5 SMI", "De 0,5 a 1 SMI"]].sum(axis=1)
    p = p.join((bajo / s["Total"]).rename("pct_asalariados_menos_1smi"), how="left")
    sc = serie().set_index(["año", "codigo"])[["nombre", "declaraciones_cuota", "declaraciones_trabajo",
                                              "tasa"]]
    d = sc.join(p, how="inner").reset_index()
    d["tasa_sobre_asalariados"] = d.declaraciones_cuota / d.perceptores_salario
    d["declaraciones_trabajo_sobre_perceptores"] = d.declaraciones_trabajo / d.perceptores_total
    d["nombre"] = d.codigo.map(CORTO)
    d.to_csv(T / "denominador_190_ccaa.csv", index=False)
    return d


def fig_denominador(d: pd.DataFrame):
    u = d[(d.año == d.año.max()) & (d.codigo != "00")].sort_values("tasa_sobre_asalariados")
    fig, ax = plt.subplots(figsize=(8, 5.4))
    y = np.arange(len(u))
    ax.scatter(u.tasa * 100, y, s=46, color=estilo.SERIES[0], label="Sobre declaraciones con rentas del trabajo",
               zorder=3)
    ax.scatter(u.tasa_sobre_asalariados * 100, y, s=46, color=estilo.SERIES[1],
               label="Sobre personas asalariadas (modelo 190)", zorder=3)
    for yi, a, b in zip(y, u.tasa * 100, u.tasa_sobre_asalariados * 100):
        ax.plot([a, b], [yi, yi], color="#c9c7c0", lw=2, zorder=2)
    ax.set_yticks(y, u.nombre)
    ax.set_xlabel("%")
    ax.legend(loc="lower right", fontsize=9)
    ax.set_title(f"Cuota sindical: dos denominadores, {int(u.año.max())}")
    estilo.pie(fig, "Fuente: AEAT (IRPF y Mercado de trabajo y pensiones en las fuentes tributarias). "
                    "Numerador: declaraciones con cuota. Régimen común.")
    estilo.guardar(fig, F / "f14_dos_denominadores")


# --------------------------------------------------------------- 2. delegados
def delegados(den: pd.DataFrame) -> pd.DataFrame:
    """Delegados sindicales (mandatos vigentes a 31/12/2024) por 1.000 personas asalariadas."""
    dl = pd.read_csv(MAN / "delegados_ccaa.csv", dtype={"codigo": str})
    pob = pd.read_csv(P / "contexto_poblacion_ccaa.csv")
    pob = pob[pob.año == 2025].copy()  # 1 de enero de 2025 ≈ 31 de diciembre de 2024
    pob["codigo"] = np.where(pob.nombre == "Total Nacional", "00", pob.nombre.map(ccaa_codigo))
    pob = pob.set_index("codigo").poblacion
    total = dl.set_index("codigo").delegados["00"]
    est = dl.indice_delegados_poblacion * dl.codigo.map(pob) / pob["00"] * total
    dl["delegados_usados"] = dl.delegados.fillna(est.round())
    u = den[den.año == 2024].set_index("codigo")
    dl = dl[dl.codigo != "00"].copy()
    dl["perceptores_salario_2024"] = dl.codigo.map(u.perceptores_salario)
    dl["tasa_2024"] = dl.codigo.map(u.tasa)
    dl["tasa_sobre_asalariados_2024"] = dl.codigo.map(u.tasa_sobre_asalariados)
    dl["delegados_por_mil_asalariados"] = dl.delegados_usados / dl.perceptores_salario_2024 * 1000
    dl["nombre"] = dl.codigo.map(CORTO)
    dl.to_csv(T / "delegados_ccaa.csv", index=False)
    return dl


def correlaciones(dl: pd.DataFrame) -> dict:
    out = {}
    for col in ["tasa_2024", "tasa_sobre_asalariados_2024"]:
        q = dl.dropna(subset=["delegados_por_mil_asalariados", col])
        out[col] = {"n": int(len(q)),
                    "pearson": round(float(q[col].corr(q.delegados_por_mil_asalariados)), 2),
                    "spearman": round(float(q[col].corr(q.delegados_por_mil_asalariados, method="spearman")), 2)}
    return out


def fig_delegados(dl: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for est, mk in [("publicado", "o"), ("indice", "^")]:
        q = dl[dl.tipo == est]
        ax.scatter(q.delegados_por_mil_asalariados, q.tasa_2024 * 100, s=55, marker=mk,
                   color=estilo.SERIES[0] if est == "publicado" else estilo.SERIES[1],
                   label="Recuento publicado" if est == "publicado" else "Estimado con el índice publicado")
        for r in q.itertuples():
            ax.annotate(r.nombre, (r.delegados_por_mil_asalariados, r.tasa_2024 * 100), fontsize=8.5,
                        xytext=(5, 3), textcoords="offset points")
    ax.set_xlabel("Delegados sindicales por 1.000 personas asalariadas")
    ax.set_ylabel("% de declaraciones con cuota sindical (2024)")
    ax.legend(fontsize=9, loc="lower right")
    ax.set_title("Representación unitaria y cuota sindical por comunidad")
    estilo.pie(fig, "Fuente: AEAT; Ministerio de Trabajo vía Portal de Transparencia (The Objective, 20/04/2025). "
                    "Faltan Asturias, Baleares, Castilla y León y Galicia.")
    estilo.guardar(fig, F / "f15_delegados")


# ----------------------------------------------------------- 3. descomposición
def _tasas_por(d: pd.DataFrame, desag: str, cats: list[str], num: str, den: str) -> pd.DataFrame:
    q = d[(d.nivel_territorial.isin(["ccaa", "nacional"])) & (d.desagregacion == desag)
          & d.variable.isin([num, den]) & d.categoria.isin(cats)].copy()
    q.loc[q.nivel_territorial == "nacional", "codigo"] = "00"
    p = q.pivot_table(index=["año", "codigo", "categoria"], columns="variable", values="numero",
                      aggfunc="first")
    return p.rename(columns={num: "num", den: "den"}).reset_index()


def descomposicion(d: pd.DataFrame) -> pd.DataFrame:
    """Tasa esperada de cada comunidad si tuviera las tasas nacionales de cada grupo
    (tramo de rendimientos o nacionalidad) con su propia composición."""
    filas = []
    for nombre, desag, cats, num, den in [
        ("tramo", "tramo_rendimiento|tipo_declaracion=Total", TRAMOS, "cuota_sindical",
         "ingresos_computables_trabajo"),
        ("nacionalidad", "nacionalidad", ["Nacional", "Extranjero"], "cuota_sindical",
         "ingresos_integros_trabajo"),
    ]:
        p = _tasas_por(d, desag, cats, num, den)
        nac = p[p.codigo == "00"].set_index(["año", "categoria"])
        nac_t = nac.num / nac.den
        for (año, cod), g in p[p.codigo != "00"].groupby(["año", "codigo"]):
            if año not in nac_t.index.get_level_values(0):
                continue
            g = g.set_index("categoria")
            peso = g.den / g.den.sum()
            esperada = float((peso * nac_t.loc[año].reindex(peso.index)).sum())
            real = g.num.sum() / g.den.sum()
            fila = dict(año=año, codigo=cod, desagregacion=nombre, tasa_real=real,
                        tasa_esperada=esperada, nacional=float(nac.num.loc[año].sum() / nac.den.loc[año].sum()))
            if nombre == "nacionalidad":
                fila["pct_extranjeros"] = float(peso.get("Extranjero", np.nan))
                for c in ["Nacional", "Extranjero"]:
                    fila[f"tasa_{c.lower()}"] = float(g.num.get(c, np.nan) / g.den.get(c, np.nan))
                    fila[f"tasa_{c.lower()}_nacional"] = float(nac_t.loc[año].get(c, np.nan))
            filas.append(fila)
    r = pd.DataFrame(filas)
    r["nombre"] = r.codigo.map(CORTO)
    r["brecha"] = r.tasa_real - r.nacional
    r["explicada"] = r.tasa_esperada - r.nacional  # parte de la brecha debida a la composición
    r.to_csv(T / "descomposicion_ccaa.csv", index=False)
    return r


def sector_publico() -> pd.DataFrame:
    """% de asalariados del sector público por comunidad (EPA, media anual)."""
    e = pd.read_csv(P / "contexto_epa.csv")
    e = e[(e.tabla == 66039) & e.serie.str.contains("Ambos sexos")]
    out = []
    for cod, nom in CCAA.items():
        q = e[e.serie.str.contains(nom.split(",")[0], regex=False)]
        tot = q[q.serie.str.contains(r"Asalariados ?: ?Total", regex=True)]
        pub = q[q.serie.str.contains("sector público", case=False)]
        if len(tot) and len(pub):
            t = tot.groupby("año").miles.first()
            pu = pub.groupby("año").miles.first()
            out.append(pd.DataFrame({"codigo": cod, "año": t.index, "pct_publico": (pu / t).values}))
    return pd.concat(out) if out else pd.DataFrame(columns=["codigo", "año", "pct_publico"])


# ------------------------------------------------- 4. modelo municipal y espacio
def municipios() -> pd.DataFrame:
    x = pd.read_parquet(P / "xlsx_municipios_largo.parquet")
    año = int(x.año.max())
    from xlsx_municipios import casilla_sindicatos, casilla_trabajo
    cs, ct = str(casilla_sindicatos(año)), str(casilla_trabajo(año))
    m = x[(x.año == año) & (x.nivel_territorial == "municipio") & x.casilla.isin([cs, ct])].copy()
    m.loc[m.secreto, "valor"] = np.nan
    m["col"] = np.where(m.casilla == cs, "cuota_", "trabajo_") + m.medida
    p = m.groupby(["codigo", "col"]).valor.first().unstack()
    p = m.drop_duplicates("codigo").set_index("codigo")[["nombre", "provincia", "ccaa"]].join(p).reset_index()
    p["tasa"] = p.cuota_declarantes / p.trabajo_declarantes
    p["ingreso_medio_trabajo"] = p.trabajo_importe / p.trabajo_declarantes
    c = pd.read_parquet(P / "contexto_censo_municipios.parquet")
    tot = c[(c.actividad == "Total CNAE")].pivot_table(index="codigo_ine", columns="nacionalidad", values="valor")
    act = c[c.nacionalidad == "Total"].pivot_table(index="codigo_ine", columns="actividad", values="valor")
    cen = pd.DataFrame({
        "ocupados_censo": tot["Total"],
        "pct_extranjeros": tot["Extranjera"] / tot["Total"],
        "pct_industria": act["Industria"] / act["Total CNAE"],
        "pct_agricultura": act["Agricultura, ganadería y pesca"] / act["Total CNAE"],
        "pct_construccion": act["Construcción"] / act["Total CNAE"],
    })
    p = p.merge(cen, left_on="codigo", right_index=True, how="left")
    p["año"] = año
    p["codigo_ccaa"] = p.ccaa.map(ccaa_codigo)
    p.to_csv(T / "municipios_explicativo.csv", index=False)
    return p


def secreto(p: pd.DataFrame) -> dict:
    se = p.cuota_declarantes.isna()
    tr = p.trabajo_declarantes
    return {"año": int(p.año.iloc[0]), "municipios": int(len(p)), "municipios_se": int(se.sum()),
            "pct_municipios_se": round(float(se.mean()) * 100, 1),
            "declaraciones_trabajo_en_se": int(tr[se].sum()),
            "pct_declaraciones_trabajo_en_se": round(float(tr[se].sum() / tr.sum()) * 100, 2),
            "mediana_declaraciones_se": int(tr[se].median()),
            "mediana_declaraciones_con_dato": int(tr[~se].median())}


def modelo(p: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """MCO ponderado por declaraciones con rentas del trabajo, variables estandarizadas.
    Municipios con dato de cuota y censo (≥500 habitantes)."""
    import statsmodels.api as sm
    q = p.dropna(subset=["tasa", "ingreso_medio_trabajo", "pct_extranjeros", "pct_industria"]).copy()
    q["log_ingreso"] = np.log(q.ingreso_medio_trabajo)
    q["log_tamaño"] = np.log(q.trabajo_declarantes)
    X = ["log_ingreso", "pct_extranjeros", "pct_industria", "pct_agricultura", "log_tamaño"]
    z = q[X].apply(lambda s: (s - s.mean()) / s.std())
    y = q.tasa * 100
    res = []
    info = {"n": int(len(q))}
    for nombre, Xm in [("sin_efectos_ccaa", z),
                       ("con_efectos_ccaa", z.join(pd.get_dummies(q.codigo_ccaa, prefix="cc", drop_first=True,
                                                                  dtype=float)))]:
        f = sm.WLS(y, sm.add_constant(Xm), weights=q.trabajo_declarantes).fit(cov_type="HC1")
        info[nombre] = {"r2": round(float(f.rsquared), 3)}
        for v in X:
            res.append(dict(modelo=nombre, variable=v, coef_pp_por_1de=f.params[v], ic95_inf=f.conf_int().loc[v, 0],
                            ic95_sup=f.conf_int().loc[v, 1], p=f.pvalues[v]))
        if nombre == "con_efectos_ccaa":
            q["residuo"] = f.resid
    r = pd.DataFrame(res)
    r.to_csv(T / "modelo_municipal.csv", index=False)
    q[["codigo", "residuo"]].to_csv(T / "modelo_municipal_residuos.csv", index=False)
    return r, info, q


def espacial(p: pd.DataFrame, q: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """I de Moran y LISA (vecindad reina, pesos estandarizados por filas).
    La tasa de un municipio pequeño es muy ruidosa: se usa la versión de Bayes empírico
    (Assunção-Reis) de esda (Moran_Rate, Moran_Local_Rate); se da también la tasa bruta
    y el residuo del modelo con efectos de comunidad."""
    import geopandas as gpd
    from esda.moran import Moran, Moran_Local_Rate, Moran_Rate
    from libpysal.weights import Queen

    def pesos(g):
        w = Queen.from_dataframe(g, use_index=False, silence_warnings=True)
        g = g[~g.index.isin(set(w.islands))].reset_index(drop=True)
        w = Queen.from_dataframe(g, use_index=False, silence_warnings=True)
        w.transform = "r"
        return g, w

    geo = gpd.read_file(ROOT / "data" / "raw" / "geo" / "es_municipios.topojson", layer="municipalities")
    g = geo.merge(p[["codigo", "tasa", "cuota_declarantes", "trabajo_declarantes"]], left_on="id",
                  right_on="codigo")
    g, w = pesos(g[g.tasa.notna()].reset_index(drop=True))
    e, b = g.cuota_declarantes.values, g.trabajo_declarantes.values
    bruto = Moran(g.tasa.values, w, permutations=999, )
    eb = Moran_Rate(e, b, w, permutations=999)
    out = {"n": int(len(g)), "vecinos_medios": round(float(w.mean_neighbors), 1),
           "moran_i_tasa_bruta": round(float(bruto.I), 3), "p_sim_tasa_bruta": float(bruto.p_sim),
           "moran_i_tasa_eb": round(float(eb.I), 3), "p_sim_tasa_eb": float(eb.p_sim)}
    gr, wr = pesos(geo.merge(q[["codigo", "residuo"]], left_on="id", right_on="codigo").reset_index(drop=True))
    mr = Moran(gr.residuo.values, wr, permutations=999)
    out.update({"n_residuo": int(len(gr)), "moran_i_residuo": round(float(mr.I), 3),
                "p_sim_residuo": float(mr.p_sim)})
    lo = Moran_Local_Rate(e, b, w, permutations=999, seed=2024)
    tipo = np.array(["", "AA", "BA", "BB", "AB"])[lo.q]  # 1 alto-alto, 2 bajo-alto, 3 bajo-bajo, 4 alto-bajo
    g["lisa"] = np.where(lo.p_sim < 0.05, tipo, "ns")
    lisa = g[["codigo", "lisa"]]
    lisa.to_csv(T / "lisa_municipios.csv", index=False)
    out["lisa"] = {k: int(v) for k, v in g.lisa.value_counts().items()}
    pv = p.set_index("codigo").provincia
    out["lisa_aa_provincias"] = {k: int(v) for k, v in g[g.lisa == "AA"].codigo.map(pv).value_counts().head(8).items()}
    out["lisa_bb_provincias"] = {k: int(v) for k, v in g[g.lisa == "BB"].codigo.map(pv).value_counts().head(8).items()}
    return out, lisa


# --------------------------------------------------- 5. serie: 2020 y convergencia
def efecto_2020() -> dict:
    m = pd.read_csv(T / "marco_nacional.csv", index_col=0)
    a, b = m.loc[2019], m.loc[2020]
    t19 = a.declaraciones_cuota_sindical / a.declaraciones_con_trabajo
    t20 = b.declaraciones_cuota_sindical / b.declaraciones_con_trabajo
    t20_den19 = b.declaraciones_cuota_sindical / a.declaraciones_con_trabajo
    out = {"tasa_2019": t19, "tasa_2020": t20, "tasa_2020_con_denominador_2019": t20_den19,
           "var_cuota_pct": (b.declaraciones_cuota_sindical / a.declaraciones_cuota_sindical - 1) * 100,
           "var_trabajo_pct": (b.declaraciones_con_trabajo / a.declaraciones_con_trabajo - 1) * 100,
           "declaraciones_trabajo_2019": a.declaraciones_con_trabajo,
           "declaraciones_trabajo_2020": b.declaraciones_con_trabajo,
           "declaraciones_cuota_2019": a.declaraciones_cuota_sindical,
           "declaraciones_cuota_2020": b.declaraciones_cuota_sindical}
    out["caida_pp"] = (t20 - t19) * 100
    out["caida_por_denominador_pp"] = (t20 - t20_den19) * 100
    mk = pd.read_parquet(P / "mercado_largo.parquet")
    g = mk[(mk.tabla == "grupos_poblacion") & (mk.codigo == "00")]
    erte = g[(g.grupo == "Total") & (g.concepto == "DESEMPLEO ERTE > Personas")].set_index("año").valor
    out["perceptores_erte_190"] = {int(k): float(v) for k, v in erte.items()}
    ad = g[(g.grupo == "Asalariados y Desempleados") & (g.concepto == "TOTAL > Personas")].set_index("año").valor
    out["asalariados_y_desempleados_190"] = {int(k): float(v) for k, v in ad.sort_index().items()}
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def convergencia(sc: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    q = sc[(sc.codigo != "00") & ~sc.codigo.isin(["18", "19"])]
    s = q.groupby("año").tasa.agg(["std", "mean", "min", "max", "count"])
    s["cv"] = s["std"] / s["mean"]
    s.to_csv(T / "convergencia_ccaa.csv")
    a0, a1 = int(q.año.min()), int(q.año.max())
    w = q.pivot_table(index="codigo", columns="año", values="tasa")
    cambio = (w[a1] - w[a0]) * 100
    beta = np.polyfit(w[a0] * 100, cambio, 1)[0]
    return s, {"desde": a0, "hasta": a1, "sd_inicio_pp": round(float(s["std"].iloc[0] * 100), 2),
               "sd_fin_pp": round(float(s["std"].iloc[-1] * 100), 2), "cv_inicio": round(float(s.cv.iloc[0]), 3),
               "cv_fin": round(float(s.cv.iloc[-1]), 3), "beta": round(float(beta), 3),
               "corr_nivel_cambio": round(float(np.corrcoef(w[a0], cambio)[0, 1]), 2), "n": int(len(w))}


def fig_convergencia(s: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(s.index, s["std"] * 100, color=estilo.SERIES[0], lw=2, marker="o", ms=4)
    ax.set_ylim(0, None)
    ax.set_ylabel("Desviación típica (puntos)")
    ax.set_title("Dispersión de la tasa entre comunidades (convergencia sigma)")
    estilo.pie(fig, "Fuente: AEAT, Estadística de los declarantes del IRPF. 15 comunidades de régimen común "
                    "(sin Ceuta y Melilla), sin ponderar.")
    estilo.guardar(fig, F / "f16_convergencia")


def fig_2020(e: dict):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    vals = [e["tasa_2019"] * 100, e["tasa_2020_con_denominador_2019"] * 100, e["tasa_2020"] * 100]
    etq = ["2019", "2020 con el denominador\nde 2019", "2020 (publicado)"]
    ax.bar(etq, vals, color=[estilo.SERIES[0], "#9dc8f7", estilo.SERIES[0]], width=0.55)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.1, f"{v:.1f} %".replace(".", ","), ha="center", fontsize=10)
    ax.set_ylim(0, max(vals) * 1.2)
    ax.set_title("2020: ¿menos cuotas o más declaraciones?")
    estilo.pie(fig, "Fuente: AEAT, Estadística de los declarantes del IRPF. Tasa = declaraciones con cuota / "
                    "declaraciones con rentas del trabajo.")
    estilo.guardar(fig, F / "f17_efecto_2020")


# ------------------------------------------------------------------- principal
def main():
    T.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(P / "irpf_largo.parquet")
    den = denominador()
    fig_denominador(den)
    dl = delegados(den)
    fig_delegados(dl)
    corr = correlaciones(dl)
    desc = descomposicion(d)
    sp = sector_publico()
    mun = municipios()
    se = secreto(mun)
    coef, info, q = modelo(mun)
    esp, lisa = espacial(mun, q)
    e20 = efecto_2020()
    fig_2020(e20)
    s, conv = convergencia(serie())
    fig_convergencia(s)

    ult = int(den.año.max())
    spu = sp[sp.año == ult].set_index("codigo").pct_publico
    t24 = den[(den.año == ult) & (den.codigo != "00")].set_index("codigo").tasa
    corr_pub = {"n": int(len(t24)), "pearson": round(float(t24.corr(spu.reindex(t24.index))), 2),
                "spearman": round(float(t24.corr(spu.reindex(t24.index), method="spearman")), 2)}
    u = den[den.año == ult]
    ud = desc[desc.año == desc.año.max()]
    res = {
        "denominador": {"año": ult, "filas": u[["codigo", "nombre", "tasa", "tasa_sobre_asalariados",
                                                "declaraciones_trabajo_sobre_perceptores",
                                                "pct_asalariados_menos_1smi", "perceptores_salario"]]
                        .round(4).to_dict("records")},
        "delegados": {"filas": dl[["codigo", "nombre", "tipo", "delegados_usados", "delegados_por_mil_asalariados",
                                   "tasa_2024"]].round(4).to_dict("records"), "correlacion": corr},
        "descomposicion": ud[["codigo", "nombre", "desagregacion", "tasa_real", "tasa_esperada", "nacional",
                              "pct_extranjeros", "tasa_nacional", "tasa_extranjero",
                              "tasa_nacional_nacional", "tasa_extranjero_nacional"]].round(4)
        .replace({np.nan: None}).to_dict("records"),
        "sector_publico": {"filas": sp[sp.año == ult].round(4).to_dict("records"), "correlacion": corr_pub},
        "modelo": {"info": info, "coef": coef.round(4).to_dict("records")},
        "espacial": esp,
        "lisa": dict(zip(lisa.codigo, lisa.lisa)),
        "secreto": se,
        "efecto_2020": e20,
        "convergencia": {"resumen": conv, "serie": [{"año": int(a), "sd": round(float(r["std"]), 5),
                                                     "cv": round(float(r.cv), 4)} for a, r in s.iterrows()]},
    }
    f = W / "datos.json"
    dj = json.loads(f.read_text())
    dj["profundizar"] = res
    f.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    (T / "profundizar_resumen.json").write_text(json.dumps(
        {k: v for k, v in res.items() if k != "lisa"}, ensure_ascii=False, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k not in ("lisa", "denominador", "delegados")},
                     ensure_ascii=False, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
