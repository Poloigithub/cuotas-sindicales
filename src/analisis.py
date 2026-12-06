"""Análisis: evolución nacional, perfil (tramo, sexo, nacionalidad) y foto territorial.

Lee data/processed/*.parquet y outputs/tablas/marco_nacional.csv (src/marco.py).
Escribe:
    outputs/tablas/*.csv          tablas del informe
    outputs/figuras/*.png|svg     figuras estáticas (fuente y año al pie)
    web/datos.json                datos para la web (GitHub Pages)

Toda tasa = declaraciones con cuota sindical / declaraciones con rendimientos del trabajo
(misma tabla, mismo año). Unidad: declaración. Régimen fiscal común.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import estilo  # noqa: E402
from territorio import CCAA, ccaa_codigo, provincia_codigo  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
T = ROOT / "outputs" / "tablas"
F = ROOT / "outputs" / "figuras"
W = ROOT / "web"
FUENTE_IRPF = "Fuente: AEAT, Estadística de los declarantes del IRPF"
TRAMOS = ["Negativo y Cero", "(0 - 1,5]", "(1,5 - 6]", "(6 - 12]", "(12 - 21]", "(21 - 30]",
          "(30 - 60]", "(60 - 150]", "(150 - 601]", "Mayor de 601"]

estilo.aplicar()


def irpf() -> pd.DataFrame:
    return pd.read_parquet(P / "irpf_largo.parquet")


def ipc() -> pd.Series:
    return pd.read_csv(P / "contexto_ipc.csv").set_index("año").ipc_medio


# ------------------------------------------------------------------ evolución
def evolucion(d: pd.DataFrame) -> pd.DataFrame:
    m = pd.read_csv(T / "marco_nacional.csv", index_col=0)
    e = m[["declaraciones_cuota_sindical", "declaraciones_cuota_colegios", "importe_cuota_sindical",
           "declaraciones_con_trabajo", "tasa_desgravacion_sobre_trabajo",
           "declaraciones_cuota_sobre_asalariados", "afiliacion_ocde_pct"]].copy()
    e["media_cuota"] = e.importe_cuota_sindical / e.declaraciones_cuota_sindical
    base = ipc()
    ult = int(e.index.max())
    e["media_cuota_real"] = e.media_cuota * base.loc[ult] / base.reindex(e.index)
    e["importe_real"] = e.importe_cuota_sindical * base.loc[ult] / base.reindex(e.index)
    e["var_anual_pct"] = e.declaraciones_cuota_sindical.pct_change() * 100
    e.to_csv(T / "evolucion_nacional.csv")
    return e


def fig_evolucion(e: pd.DataFrame):
    y0, y1 = int(e.index.min()), int(e.index.max())
    fig, ax = plt.subplots(figsize=(8, 4.2))
    s = e.declaraciones_cuota_sindical / 1e6
    ax.plot(s.index, s.values, color=estilo.SERIES[0], marker="o", ms=4)
    for x in (y0, 2016, y1):
        if x in s.index:
            ax.annotate(f"{s[x]:.2f} M", (x, s[x]), textcoords="offset points", xytext=(0, 8),
                        ha="center", fontsize=9, color=estilo.TEXT)
    ax.set_ylim(0, s.max() * 1.15)
    ax.set_title(f"Declaraciones con cuota sindical deducida, {y0}–{y1} (millones)")
    estilo.pie(fig, f"{FUENTE_IRPF}, {y0}–{y1}. {estilo.NOTA_RC} Unidad: declaración. Es un mínimo.")
    fig.subplots_adjust(bottom=0.16)
    estilo.guardar(fig, F / "f01_evolucion_declaraciones")

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(e.index, e.media_cuota, color=estilo.SERIES[0], label="Euros corrientes")
    ax.plot(e.index, e.media_cuota_real, color=estilo.SERIES[1], label=f"Euros de {y1} (IPC)")
    ax.set_ylim(0, e[["media_cuota", "media_cuota_real"]].max().max() * 1.2)
    ax.legend(loc="lower right")
    ax.set_title("Cuota sindical media deducida por declaración (€)")
    estilo.pie(fig, f"{FUENTE_IRPF}; INE, IPC. {y0}–{y1}. {estilo.NOTA_RC}")
    fig.subplots_adjust(bottom=0.16)
    estilo.guardar(fig, F / "f02_cuota_media")


def fig_marco(e: pd.DataFrame):
    m = pd.read_csv(T / "marco_nacional.csv", index_col=0)
    y = int(m.dropna(subset=["afiliacion_ocde_pct", "declaraciones_cuota_sindical"]).index.max())
    fig, ax = plt.subplots(figsize=(8, 4.2))
    a = m.declaraciones_cuota_sobre_asalariados * 100
    ax.plot(a.index, a.values, color=estilo.SERIES[0], label="IRPF: declaraciones con cuota / asalariados EPA")
    ax.plot(m.index, m.afiliacion_ocde_pct, color=estilo.SERIES[1], label="OCDE: afiliación sindical (% asalariados)")
    ax.set_ylim(0, 20)
    ax.legend(loc="lower left")
    ax.set_title("IRPF y OCDE: dos medidas de la afiliación (% de asalariados)")
    estilo.pie(fig, "Fuente: AEAT (IRPF); INE (EPA, sin País Vasco ni Navarra); OCDE/AIAS ICTWSS (DF_TUD, España). "
               "El IRPF incluye pensionistas y parados que deducen cuota: no es una tasa de afiliación.")
    fig.subplots_adjust(bottom=0.18)
    estilo.guardar(fig, F / "f03_irpf_vs_ocde")

    r = m.loc[y]
    filas = [("Ocupados (EPA)", r.ocupados_epa_rc), ("Asalariados (EPA)", r.asalariados_epa_rc),
             ("Declaraciones con rentas del trabajo*", r.declaraciones_con_trabajo),
             ("Afiliados estimados (OCDE × EPA)", r.afiliados_estimados_ocde_rc),
             ("Declaraciones con cuota sindical", r.declaraciones_cuota_sindical)]
    if "perceptores_salario_190" in m and not np.isnan(r.get("perceptores_salario_190", np.nan)):
        filas.insert(2, ("Perceptores de salarios (modelo 190)", r.perceptores_salario_190))
    fig, ax = plt.subplots(figsize=(8, 3.8))
    lab, val = zip(*filas)
    ax.barh(range(len(val))[::-1], np.array(val) / 1e6, color=estilo.SERIES[0], height=0.6)
    for i, v in enumerate(val):
        ax.text(v / 1e6 + 0.2, len(val) - 1 - i, f"{v/1e6:.2f} M", va="center", fontsize=9)
    ax.set_yticks(range(len(val))[::-1], lab)
    ax.set_xlim(0, max(val) / 1e6 * 1.18)
    ax.grid(axis="y", visible=False)
    ax.set_title(f"Del empleo a la cuota deducida, {y} (millones)")
    estilo.pie(fig, f"Fuente: AEAT; INE; OCDE. {y}. {estilo.NOTA_RC} *Incluye pensiones y prestaciones por desempleo.")
    fig.subplots_adjust(bottom=0.2)
    estilo.guardar(fig, F / "f04_embudo")
    return y


# --------------------------------------------------------------------- perfil
def tramos(d: pd.DataFrame) -> pd.DataFrame:
    q = d[(d.nivel_territorial == "nacional") & (d.desagregacion == "tramo_rendimiento|tipo_declaracion=Total")]
    p = q.pivot_table(index=["año", "categoria"], columns="variable", values="numero", aggfunc="first")
    imp = q[q.variable == "cuota_sindical"].set_index(["año", "categoria"]).media
    t = pd.DataFrame({"declaraciones_trabajo": p.ingresos_computables_trabajo,
                      "declaraciones_cuota": p.cuota_sindical, "media_cuota": imp}).reset_index()
    t["tasa"] = t.declaraciones_cuota / t.declaraciones_trabajo
    t = t[t.categoria.isin(TRAMOS)]
    t["orden"] = t.categoria.map({k: i for i, k in enumerate(TRAMOS)})
    t = t.sort_values(["año", "orden"]).drop(columns="orden")
    t.to_csv(T / "tasa_por_tramo.csv", index=False)
    return t


def fig_tramos(t: pd.DataFrame):
    y = int(t.año.max())
    q = t[(t.año == y) & ~t.categoria.isin(["Mayor de 601"])]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(range(len(q)), q.tasa * 100, color=estilo.SERIES[0], width=0.6)
    for i, v in enumerate(q.tasa * 100):
        ax.text(i, v + 0.3, f"{v:.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(q)), q.categoria.replace({"Negativo y Cero": "≤ 0"}), fontsize=8)
    ax.set_xlabel("Rendimientos e imputaciones de la declaración (miles de €)")
    ax.grid(axis="x", visible=False)
    ax.set_title(f"% que deduce cuota sindical, por nivel de renta, {y}")
    estilo.pie(fig, f"{FUENTE_IRPF}, {y}. {estilo.NOTA_RC} Tramo de más de 601.000 € omitido.")
    fig.subplots_adjust(bottom=0.2)
    estilo.guardar(fig, F / "f05_tasa_por_tramo")


# --------------------------------------------- evolución del perfil por renta
BANDAS = [(0, .3), (.3, .5), (.5, .7), (.7, .9), (.9, 1)]


def tramos_evolucion(t: pd.DataFrame) -> dict:
    """Serie 2013–último año del perfil por renta, de dos formas:
    1) por tramo nominal (euros corrientes: con la subida de salarios hay deriva de tramo);
    2) por posición en la distribución (percentiles de declaraciones con rentas del trabajo),
       repartiendo cada tramo de forma uniforme entre los percentiles que cubre (aproximación).
    Y una descomposición del cambio de la tasa total en composición y tasas dentro de tramo."""
    w = t.pivot(index="año", columns="categoria", values="declaraciones_trabajo")[TRAMOS]
    c = t.pivot(index="año", columns="categoria", values="declaraciones_cuota")[TRAMOS]
    filas = []
    for y in w.index:
        n, k = w.loc[y].values, c.loc[y].values
        F = np.concatenate([[0], np.cumsum(n) / n.sum()])
        for a, b in BANDAS:
            ov = np.clip(np.minimum(F[1:], b) - np.maximum(F[:-1], a), 0, None) / (F[1:] - F[:-1])
            filas.append(dict(año=int(y), banda=f"P{int(a * 100)}–{int(b * 100)}",
                              tasa=float((ov * k).sum() / (ov * n).sum())))
    pc = pd.DataFrame(filas)
    pc.to_csv(T / "tasa_por_percentil.csv", index=False)
    y0, y1 = int(w.index.min()), int(w.index.max())
    W, r = w.div(w.sum(axis=1), axis=0), c / w
    comp = {"desde": y0, "hasta": y1,
            "tasa_inicio": float(c.loc[y0].sum() / w.loc[y0].sum()),
            "tasa_fin": float(c.loc[y1].sum() / w.loc[y1].sum()),
            "fin_con_tasas_inicio": float((W.loc[y1] * r.loc[y0]).sum()),   # solo cambia la composición
            "fin_con_pesos_inicio": float((W.loc[y0] * r.loc[y1]).sum()),   # solo cambian las tasas
            "pct_cuota_30_60_inicio": float(c.loc[y0, "(30 - 60]"] / c.loc[y0].sum()),
            "pct_cuota_30_60_fin": float(c.loc[y1, "(30 - 60]"] / c.loc[y1].sum()),
            "pct_cuota_12_21_inicio": float(c.loc[y0, "(12 - 21]"] / c.loc[y0].sum()),
            "pct_cuota_12_21_fin": float(c.loc[y1, "(12 - 21]"] / c.loc[y1].sum())}
    (T / "tramos_composicion.json").write_text(json.dumps(comp, indent=1))
    return {"percentiles": pc, "composicion": comp}


def fig_tramos_evolucion(t: pd.DataFrame, ev: dict):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    for i, k in enumerate(["(12 - 21]", "(21 - 30]", "(30 - 60]", "(60 - 150]"]):
        q = t[t.categoria == k]
        a1.plot(q.año, q.tasa * 100, color=estilo.SERIES[i], label=k.replace("(", "").replace("]", "") + " mil €")
    a1.set_title("Por tramo (euros corrientes)")
    a1.legend(fontsize=8)
    pc = ev["percentiles"]
    for i, (bnd, q) in enumerate(pc.groupby("banda", sort=False)):
        a2.plot(q.año, q.tasa * 100, color=estilo.SERIES[i], label=bnd)
    a2.set_title("Por posición en la distribución de rentas")
    a2.legend(fontsize=8)
    a1.set_ylim(0, None)
    a1.set_ylabel("% con cuota sindical")
    estilo.pie(fig, f"{FUENTE_IRPF}. Percentiles de declaraciones con rentas del trabajo; cada tramo se reparte "
                    f"de forma uniforme entre los percentiles que cubre (aproximación). {estilo.NOTA_RC}")
    fig.subplots_adjust(bottom=0.18)
    estilo.guardar(fig, F / "f18_renta_evolucion")


def grupo(d: pd.DataFrame, desag: str, cats: list[str]) -> pd.DataFrame:
    q = d[(d.nivel_territorial == "nacional") & (d.desagregacion == desag)
          & d.variable.isin(["cuota_sindical", "ingresos_integros_trabajo"]) & d.categoria.isin(cats)]
    p = q.pivot_table(index=["año", "categoria"], columns="variable", values="numero", aggfunc="first")
    imp = q[q.variable == "cuota_sindical"].pivot_table(index=["año", "categoria"], values="importe")
    p["tasa"] = p.cuota_sindical / p.ingresos_integros_trabajo
    p["media_cuota"] = imp.importe / p.cuota_sindical
    p = p.reset_index()
    p.to_csv(T / f"tasa_por_{desag}.csv", index=False)
    return p


def fig_grupo(p: pd.DataFrame, nombre: str, titulo: str, nota: str):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    grupos = list(p.groupby("categoria", sort=False))
    finales = sorted(((g.tasa.iloc[-1], c) for c, g in grupos), reverse=True)
    dy = {c: (7 if k == 0 else -9) for k, (_, c) in enumerate(finales)}
    for i, (c, g) in enumerate(grupos):
        ax.plot(g.año, g.tasa * 100, color=estilo.SERIES[i], label=c)
        ax.annotate(f"{g.tasa.iloc[-1]*100:.1f} %", (g.año.iloc[-1], g.tasa.iloc[-1] * 100),
                    textcoords="offset points", xytext=(6, dy[c]), va="center", fontsize=9)
    ax.set_ylim(0, p.tasa.max() * 100 * 1.25)
    ax.set_xlim(p.año.min() - 0.3, p.año.max() + 1)
    ax.legend(loc="lower left")
    ax.set_title(titulo)
    estilo.pie(fig, f"{FUENTE_IRPF}, {p.año.min()}–{p.año.max()}. {estilo.NOTA_RC} {nota}")
    fig.subplots_adjust(bottom=0.16)
    estilo.guardar(fig, F / nombre)


# ----------------------------------------------------------------- territorio
def territorio_xlsx() -> pd.DataFrame | None:
    f = P / "xlsx_municipios_largo.parquet"
    if not f.exists():
        return None
    x = pd.read_parquet(f)
    return x


def tasas_territoriales(x: pd.DataFrame) -> pd.DataFrame:
    """Tasa por territorio: declarantes con cuota sindical / declarantes con rentas del trabajo."""
    from xlsx_municipios import casilla_sindicatos, casilla_trabajo  # noqa: PLC0415
    out = []
    x = x.assign(casilla=pd.to_numeric(x.casilla, errors="coerce"))
    # el bloque resumen y los bloques provinciales repiten CCAA y provincias
    x = x.drop_duplicates(["año", "nivel_territorial", "codigo", "nombre", "ccaa", "casilla", "medida"])
    x.loc[x.nivel_territorial != "municipio", "provincia"] = ""
    for y, g in x[x.medida.isin(["declarantes", "importe"])].groupby("año"):
        cs, ct = casilla_sindicatos(y), casilla_trabajo(y)
        k = ["nivel_territorial", "codigo", "nombre", "ccaa", "provincia"]
        a = g[(g.casilla == cs)].pivot_table(index=k, columns="medida", values="valor", aggfunc="first")
        b = g[(g.casilla == ct) & (g.medida == "declarantes")].set_index(k).valor
        r = a.rename(columns={"declarantes": "declaraciones_cuota", "importe": "importe_cuota"})
        r["declaraciones_trabajo"] = b
        r["año"] = y
        out.append(r.reset_index())
    t = pd.concat(out, ignore_index=True)
    t["tasa"] = t.declaraciones_cuota / t.declaraciones_trabajo
    t["media_cuota"] = t.importe_cuota / t.declaraciones_cuota
    sin = t.codigo.fillna("") == ""
    t.loc[sin & (t.nivel_territorial == "ccaa"), "codigo"] = t.nombre.map(ccaa_codigo)
    t.loc[sin & (t.nivel_territorial == "provincia"), "codigo"] = t.nombre.map(provincia_codigo)
    t.to_csv(T / "tasa_territorial.csv", index=False)
    return t


def fig_ccaa(t: pd.DataFrame):
    y = int(t.año.max())
    q = t[(t.año == y) & (t.nivel_territorial == "ccaa")].sort_values("tasa")
    nac = q.declaraciones_cuota.sum() / q.declaraciones_trabajo.sum()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(q.nombre, q.tasa * 100, color=estilo.SERIES[0], height=0.6)
    ax.axvline(nac * 100, color=estilo.TEXT2, lw=1, ls="--")
    ax.text(nac * 100, len(q) - 0.4, f" media {nac*100:.1f} %", fontsize=8.5, color=estilo.TEXT2)
    for i, v in enumerate(q.tasa * 100):
        ax.text(v + 0.15, i, f"{v:.1f}", va="center", fontsize=8.5)
    ax.grid(axis="y", visible=False)
    ax.set_title(f"% que deduce cuota sindical, por comunidad autónoma, {y}")
    estilo.pie(fig, f"Fuente: AEAT, Estadística de los declarantes del IRPF por municipios, {y}. "
               f"{estilo.NOTA_RC} Ceuta y Melilla incluidas en régimen común.")
    fig.subplots_adjust(bottom=0.12)
    estilo.guardar(fig, F / "f08_tasa_ccaa")


# ----------------------------------------------------------------------- web
def _j(df: pd.DataFrame, cols) -> list[dict]:
    return json.loads(df[cols].to_json(orient="records", force_ascii=False))


def exportar_web(e, t_tramo, sexo, nac, terr, sc=None, cp=None, ev_renta=None):
    m = pd.read_csv(T / "marco_nacional.csv", index_col=0)
    datos = {
        "evolucion": _j(e.reset_index().rename(columns={"index": "año"}),
                        ["año", "declaraciones_cuota_sindical", "declaraciones_cuota_colegios",
                         "importe_cuota_sindical", "media_cuota", "media_cuota_real",
                         "tasa_desgravacion_sobre_trabajo", "declaraciones_cuota_sobre_asalariados",
                         "afiliacion_ocde_pct"]),
        "marco": json.loads(m.reset_index().rename(columns={"index": "año"}).to_json(orient="records")),
        "tramos": _j(t_tramo, ["año", "categoria", "tasa", "media_cuota", "declaraciones_cuota"]),
        "renta_percentiles": _j(ev_renta["percentiles"], ["año", "banda", "tasa"]) if ev_renta else None,
        "renta_composicion": ev_renta["composicion"] if ev_renta else None,
        "sexo": _j(sexo, ["año", "categoria", "tasa", "media_cuota", "cuota_sindical"]),
        "nacionalidad": _j(nac, ["año", "categoria", "tasa", "media_cuota", "cuota_sindical"]),
    }
    if terr is not None:
        k = ["año", "nivel_territorial", "codigo", "nombre", "tasa", "media_cuota",
             "declaraciones_cuota", "declaraciones_trabajo"]
        datos["ccaa"] = _j(terr[terr.nivel_territorial == "ccaa"], k)
        datos["provincias"] = _j(terr[terr.nivel_territorial == "provincia"], k)
        y = int(terr.año.max())
        datos["municipios_ultimo"] = _j(terr[(terr.nivel_territorial == "municipio") & (terr.año == y)], k)
    if sc is not None:
        datos["serie_ccaa"] = _j(sc, ["año", "codigo", "nombre", "tasa", "media_cuota", "declaraciones_cuota"])
    if cp is not None:
        y = int(cp.año.max())
        datos["cp_ultimo"] = _j(cp[(cp.año == y) & (cp.nivel_territorial == "codigo_postal")],
                                ["año", "codigo", "nombre", "municipio", "codigo_municipio", "tasa_combinada",
                                 "declaraciones_cuotas", "declaraciones_trabajo"])
    W.mkdir(parents=True, exist_ok=True)
    (W / "datos.json").write_text(json.dumps(datos, ensure_ascii=False, allow_nan=False,
                                             default=lambda o: None).replace("NaN", "null"))


def main():
    d = irpf()
    e = evolucion(d)
    fig_evolucion(e)
    fig_marco(e)
    t = tramos(d)
    fig_tramos(t)
    ev_renta = tramos_evolucion(t)
    fig_tramos_evolucion(t, ev_renta)
    sexo = grupo(d, "sexo", ["Varón", "Mujer"])
    fig_grupo(sexo, "f06_tasa_sexo", "% de declaraciones individuales con cuota sindical, por sexo",
              "Solo declaraciones individuales (las conjuntas, aparte).")
    nac = grupo(d, "nacionalidad", ["Nacional", "Extranjero"])
    fig_grupo(nac, "f07_tasa_nacionalidad", "% de declaraciones con cuota sindical, por nacionalidad",
              "Nacionalidad del declarante principal.")
    x = territorio_xlsx()
    terr = None
    if x is not None:
        terr = tasas_territoriales(x)
        fig_ccaa(terr)
        mapas(terr)
    sc = serie_ccaa(d)
    if sc is not None:
        fig_serie_ccaa(sc)
    cp = codigos_postales()
    if cp is not None:
        fig_castello(cp)
    if terr is not None:
        mapas_castellon(terr, cp)
    exportar_web(e, t, sexo, nac, terr, sc, cp, ev_renta)
    print(e.round(3).to_string())


# ------------------------------------------------- serie por comunidad (web)
def serie_ccaa(d: pd.DataFrame) -> pd.DataFrame | None:
    """Tasa por comunidad 2013–2024 desde las tablas web por CCAA (tramo «Total»)."""
    q = d[(d.nivel_territorial.isin(["ccaa", "nacional"])) & (d.categoria == "Total")
          & (d.desagregacion == "tramo_rendimiento|tipo_declaracion=Total")
          & d.variable.isin(["cuota_sindical", "ingresos_computables_trabajo"])]
    if (q.nivel_territorial == "ccaa").sum() == 0:
        return None
    p = q.pivot_table(index=["año", "nivel_territorial", "codigo", "nombre"], columns="variable",
                      values="numero", aggfunc="first").reset_index()
    imp = q[q.variable == "cuota_sindical"].set_index(["año", "codigo"]).importe
    p["importe_cuota"] = p.set_index(["año", "codigo"]).index.map(imp)
    p = p.rename(columns={"cuota_sindical": "declaraciones_cuota",
                          "ingresos_computables_trabajo": "declaraciones_trabajo"})
    p["tasa"] = p.declaraciones_cuota / p.declaraciones_trabajo
    p["media_cuota"] = p.importe_cuota / p.declaraciones_cuota
    p["nombre"] = p.codigo.map(CCAA).fillna(p.nombre)  # el nombre publicado cambia entre años
    p.loc[p.nivel_territorial == "nacional", "nombre"] = "Régimen común"
    p.to_csv(T / "serie_ccaa.csv", index=False)
    return p


def fig_serie_ccaa(p: pd.DataFrame):
    y0, y1 = int(p.año.min()), int(p.año.max())
    a = p[p.nivel_territorial == "ccaa"].pivot_table(index="nombre", columns="año", values="tasa") * 100
    a = a[[y0, y1]].dropna().sort_values(y1)
    fig, ax = plt.subplots(figsize=(8, 5.2))
    for i, (n, r) in enumerate(a.iterrows()):
        ax.plot([r[y0], r[y1]], [i, i], color=estilo.GRID, lw=2, zorder=1)
    ax.scatter(a[y0], range(len(a)), color=estilo.SERIES[1], s=36, zorder=2, label=str(y0),
               edgecolor="white", linewidth=1.5)
    ax.scatter(a[y1], range(len(a)), color=estilo.SERIES[0], s=36, zorder=3, label=str(y1),
               edgecolor="white", linewidth=1.5)
    ax.set_yticks(range(len(a)), a.index)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    ax.set_title(f"% que deduce cuota sindical por comunidad, {y0} y {y1}")
    estilo.pie(fig, f"{FUENTE_IRPF} (tablas por comunidad), {y0}–{y1}. {estilo.NOTA_RC} "
               "Denominador: declaraciones con ingresos computables del trabajo.")
    fig.subplots_adjust(bottom=0.13)
    estilo.guardar(fig, F / "f10_ccaa_2013_2024")


# ---------------------------------------------------------- códigos postales
def codigos_postales() -> pd.DataFrame | None:
    """Línea combinada sindicatos + colegios por código postal (no es afiliación)."""
    f = P / "codpostal_largo.parquet"
    if not f.exists():
        return None
    c = pd.read_parquet(f)
    c = c[(c.categoria == "Total") & c.variable.isin(["cuota_sindical_y_colegios", "ingresos_integros_trabajo"])
          & c.nivel_territorial.isin(["codigo_postal", "municipio"])]
    p = c.pivot_table(index=["año", "nivel_territorial", "codigo", "nombre", "municipio", "codigo_municipio"], columns="variable",
                      values="numero", aggfunc="first").reset_index()
    p = p.rename(columns={"cuota_sindical_y_colegios": "declaraciones_cuotas",
                          "ingresos_integros_trabajo": "declaraciones_trabajo"})
    p["tasa_combinada"] = p.declaraciones_cuotas / p.declaraciones_trabajo
    p.to_csv(T / "codigos_postales.csv", index=False)
    return p


def fig_castello(cp: pd.DataFrame):
    y = int(cp.año.max())
    q = cp[(cp.año == y) & (cp.nivel_territorial == "codigo_postal")
           & cp.municipio.str.contains("Castell") & cp.codigo.str.startswith("12")].sort_values("codigo")
    if q.empty:
        return
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.bar(range(len(q)), q.tasa_combinada * 100, color=estilo.SERIES[0], width=0.6)
    for i, v in enumerate(q.tasa_combinada * 100):
        ax.text(i, v + 0.3, f"{v:.1f}", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(q)), ["Resto" if c.endswith("-resto") else c for c in q.codigo], fontsize=8.5)
    ax.grid(axis="x", visible=False)
    ax.set_title(f"Castelló de la Plana: % con cuota sindical o de colegio, por código postal, {y}")
    estilo.pie(fig, f"Fuente: AEAT, Estadística por código postal, {y}. Sindicatos y colegios profesionales "
               "sumados: no equivale a afiliación sindical.")
    fig.subplots_adjust(bottom=0.2)
    estilo.guardar(fig, F / "f11_castello_cp")


def mapas_castellon(t: pd.DataFrame, cp: pd.DataFrame | None):
    """Provincia de Castellón: municipios (solo sindicatos) y códigos postales (combinada)."""
    import geopandas as gpd  # noqa: PLC0415
    from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: PLC0415

    geo = ROOT / "data" / "raw" / "geo"
    y = int(t.año.max())
    cmap = ListedColormap(estilo.SEQ)

    def dibuja(g, col, titulo, pie, nombre, cortes, etq):
        fig, ax = plt.subplots(figsize=(6.5, 7.5))
        g[g[col].isna()].plot(ax=ax, color="#d9d7d0", edgecolor="white", linewidth=0.4)
        g[g[col].notna()].plot(ax=ax, column=col, cmap=cmap, norm=BoundaryNorm(cortes, len(estilo.SEQ)),
                               edgecolor="white", linewidth=0.4, legend=True,
                               legend_kwds={"shrink": 0.5, "orientation": "horizontal", "pad": 0.01,
                                            "label": etq, "format": "%.1f"})
        ax.set_axis_off()
        ax.set_aspect(1 / np.cos(np.radians(40)))
        ax.set_title(titulo)
        estilo.pie(fig, pie)
        estilo.guardar(fig, F / nombre)

    mun = gpd.read_file(geo / "es_municipios.topojson", layer="municipalities")
    mun = mun[mun.id.str.startswith("12")].copy()
    q = t[(t.año == y) & (t.nivel_territorial == "municipio")].drop_duplicates("codigo").set_index("codigo")
    mun["tasa"] = mun.id.map(q.tasa) * 100
    dibuja(mun, "tasa", f"Provincia de Castellón: % que deduce cuota sindical, {y}",
           f"Fuente: AEAT, IRPF por municipios, {y} (solo sindicatos). Gris: secreto estadístico.",
           "f12_castellon_municipios", np.nanquantile(mun.tasa, np.linspace(0, 1, 8)), "% de declaraciones con rentas del trabajo")


# ---------------------------------------------------------------------- mapas
def mapas(t: pd.DataFrame):
    """Mapa estático de provincias (PNG+SVG) y mapa interactivo de municipios (HTML, folium)."""
    import folium  # noqa: PLC0415
    import geopandas as gpd  # noqa: PLC0415
    from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: PLC0415
    from shapely.affinity import translate  # noqa: PLC0415

    geo = ROOT / "data" / "raw" / "geo"
    y = int(t.año.max())
    prov = gpd.read_file(geo / "es_provincias.topojson", layer="provinces")
    q = t[(t.año == y) & (t.nivel_territorial == "provincia")].set_index("codigo")
    prov["tasa"] = prov.id.map(q.tasa) * 100
    can = prov.id.isin(["35", "38"])
    prov.loc[can, "geometry"] = prov.loc[can, "geometry"].apply(lambda s: translate(s, 6.5, 7.6))
    cortes = np.nanquantile(prov.tasa, np.linspace(0, 1, 8))
    cmap, norm = ListedColormap(estilo.SEQ), BoundaryNorm(cortes, len(estilo.SEQ))
    fig, ax = plt.subplots(figsize=(8, 6.2))
    prov[prov.tasa.isna()].plot(ax=ax, color="#d9d7d0", edgecolor="white", linewidth=0.5)
    prov[prov.tasa.notna()].plot(ax=ax, column="tasa", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.5,
                                 legend=True, legend_kwds={"shrink": 0.5, "orientation": "horizontal", "pad": 0.01,
                                                              "label": "% de declaraciones con rentas del trabajo", "format": "%.1f"})
    ax.set_axis_off()
    ax.set_aspect(1 / np.cos(np.radians(40)))
    ax.set_title(f"% que deduce cuota sindical, por provincia, {y}")
    estilo.pie(fig, f"Fuente: AEAT, Estadística de los declarantes del IRPF por municipios, {y}. "
               f"{estilo.NOTA_RC} En gris, régimen foral. Canarias desplazada.")
    estilo.guardar(fig, F / "f09_mapa_provincias")

    mun = gpd.read_file(geo / "es_municipios.topojson", layer="municipalities")
    q = t[(t.año == y) & (t.nivel_territorial == "municipio")].drop_duplicates("codigo").set_index("codigo")
    mun["tasa"] = (mun.id.map(q.tasa) * 100).round(1)
    mun["declaraciones_cuota"] = mun.id.map(q.declaraciones_cuota)
    mun["declaraciones_trabajo"] = mun.id.map(q.declaraciones_trabajo)
    mun["geometry"] = mun.geometry.simplify(0.008, preserve_topology=True)
    mun = mun[["id", "name", "tasa", "declaraciones_cuota", "declaraciones_trabajo", "geometry"]]
    m = folium.Map(location=[40.2, -3.7], zoom_start=6, tiles="cartodbpositron")
    import branca.colormap as bcm  # noqa: PLC0415
    cortes = list(np.nanquantile(mun.tasa, np.linspace(0, 1, 8)))
    cm = bcm.StepColormap(estilo.SEQ, index=cortes, vmin=cortes[0], vmax=cortes[-1],
                          caption=f"% de declaraciones con rentas del trabajo que deducen cuota sindical, {y}")
    gj = mun.to_json(drop_id=True)
    folium.GeoJson(gj, style_function=lambda f: {
        "fillColor": "#d9d7d0" if f["properties"]["tasa"] is None else cm(f["properties"]["tasa"]),
        "fillOpacity": 0.85, "color": "white", "weight": 0.2},
        tooltip=folium.GeoJsonTooltip(["name", "tasa", "declaraciones_cuota", "declaraciones_trabajo"],
                                      aliases=["Municipio", "% con cuota", "Con cuota", "Con rentas del trabajo"])).add_to(m)
    cm.add_to(m)
    nota = (f"<div style='position:fixed;bottom:8px;left:8px;z-index:999;background:white;padding:4px 8px;font:12px sans-serif'>"
            f"Fuente: AEAT, IRPF por municipios, {y}. Régimen común (sin País Vasco ni Navarra). "
            "Gris: secreto estadístico o régimen foral.</div>")
    m.get_root().html.add_child(folium.Element(nota))
    (ROOT / "outputs" / "mapas").mkdir(parents=True, exist_ok=True)
    m.save(str(ROOT / "outputs" / "mapas" / f"municipios_{y}.html"))


if __name__ == "__main__":
    main()
