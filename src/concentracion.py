"""Dónde se concentran las declaraciones con cuota sindical: capitales, grandes ciudades,
su entorno y el resto del territorio.

Responde a dos preguntas:
1. En números absolutos, ¿qué parte de las declaraciones con cuota está en las grandes
   ciudades, en las capitales de provincia y en el resto? ¿Más o menos de lo que les
   tocaría por su peso en declaraciones con rentas del trabajo?
2. ¿Tiene la tasa un «efecto capital» o un efecto de cercanía a una ciudad grande, una
   vez se compara dentro de cada provincia y con los mismos controles socioeconómicos
   que el modelo municipal de profundizar.py?

Lee outputs/tablas/municipios_explicativo.csv (lo escribe profundizar.py), tasa_territorial.csv
y la capa de municipios. Escribe outputs/tablas/concentracion_*.csv, figura f19 y añade el bloque
«concentracion» a web/datos.json.

La unidad es la declaración (no la persona afiliada), régimen común, año más reciente.
Los municipios con secreto estadístico no tienen cifra de cuota: su total sale por diferencia
con el total de cada provincia y se da aparte. Asociaciones, no efectos causales.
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
T = ROOT / "outputs" / "tablas"
F = ROOT / "outputs" / "figuras"
W = ROOT / "web"
GEO = ROOT / "data" / "raw" / "geo"
estilo.aplicar()
warnings.filterwarnings("ignore")

# capitales de provincia del régimen común (código INE de municipio); Ceuta y Melilla no tienen
# datos municipales en la estadística de la AEAT
CAPITALES = set("""02003 03014 04013 05019 06015 07040 08019 09059 10037 11012 12040 13034 14021 15030
16078 17079 18087 19130 21041 22125 23050 24089 25120 26089 27028 28079 29067 30030 32054 33044 34120
35016 36038 37274 38038 39075 40194 41091 42173 43148 44216 45168 46250 47186 49275 50297""".split())
# las seis ciudades con más de 250.000 declaraciones con rentas del trabajo (unos 500.000 habitantes o más)
UMBRAL_GRANDES6 = 250_000
# ciudad grande: 50.000 declaraciones con rentas del trabajo o más (unos 100.000 habitantes)
UMBRAL_CIUDAD = 50_000
RADIO_CORONA = 25  # km
GRUPOS = ["Seis mayores ciudades", "Otras capitales de provincia", "Otras ciudades grandes",
          f"Entorno (< {RADIO_CORONA} km)", "Resto del territorio"]
BANDAS = ["La ciudad", "0–10 km", "10–25 km", "25–50 km", "Más de 50 km"]


def _haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def preparar() -> tuple[pd.DataFrame, pd.DataFrame]:
    import geopandas as gpd
    p = pd.read_csv(T / "municipios_explicativo.csv", dtype={"codigo": str, "codigo_ccaa": str})
    p["prov"] = p.codigo.str[:2]
    geo = gpd.read_file(GEO / "es_municipios.topojson", layer="municipalities").set_crs(4326, allow_override=True)
    pt = geo.set_index("id").geometry.representative_point()
    p["lon"], p["lat"] = p.codigo.map(pt.x), p.codigo.map(pt.y)
    p["capital"] = p.codigo.isin(CAPITALES)
    p["ciudad"] = p.capital | (p.trabajo_declarantes >= UMBRAL_CIUDAD)
    c = p[p.ciudad]
    d = _haversine(p.lon.values[:, None], p.lat.values[:, None], c.lon.values[None, :], c.lat.values[None, :])
    j = np.nanargmin(np.where(np.isnan(d), np.inf, d), axis=1)
    p["km_ciudad"] = d[np.arange(len(p)), j]
    p["ciudad_cercana"] = c.nombre.values[j]
    p.loc[p.lon.isna(), ["km_ciudad", "ciudad_cercana"]] = [np.nan, None]
    p.loc[p.ciudad, "km_ciudad"] = 0.0
    p.loc[p.ciudad, "ciudad_cercana"] = p.nombre
    g = np.select([p.trabajo_declarantes >= UMBRAL_GRANDES6, p.capital, p.ciudad, p.km_ciudad < RADIO_CORONA],
                  GRUPOS[:4], GRUPOS[4])
    p["grupo"] = pd.Categorical(g, GRUPOS, ordered=True)
    p["banda_km"] = pd.Categorical(np.select(
        [p.ciudad, p.km_ciudad < 10, p.km_ciudad < 25, p.km_ciudad < 50], BANDAS[:4], BANDAS[4]), BANDAS, ordered=True)

    t = pd.read_csv(T / "tasa_territorial.csv", dtype={"codigo": str})
    t = t[(t.año == p.año.iloc[0]) & (t.nivel_territorial == "provincia")].drop_duplicates("codigo")
    prov = t.set_index("codigo")[["nombre", "declaraciones_cuota", "declaraciones_trabajo"]]
    return p, prov


def reparto(p: pd.DataFrame, prov: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Peso de cada grupo en las declaraciones con cuota y en las de rentas del trabajo."""
    tot_c, tot_t = prov.declaraciones_cuota.sum(), prov.declaraciones_trabajo.sum()
    r = p.groupby("grupo", observed=False).agg(municipios=("codigo", "size"),
                                                cuota=("cuota_declarantes", "sum"),
                                                trabajo=("trabajo_declarantes", "sum"),
                                                trabajo_con_dato=("trabajo_declarantes",
                                                                  lambda s: s[p.loc[s.index, "tasa"].notna()].sum()))
    sd = tot_c - r.cuota.sum()  # declaraciones con cuota en municipios con secreto estadístico
    r["tasa"] = r.cuota / r.trabajo_con_dato
    r["pct_cuota"] = r.cuota / tot_c
    r["pct_trabajo"] = r.trabajo / tot_t
    r["indice"] = r.tasa / (tot_c / tot_t)  # tasa del grupo frente a la del régimen común (1 = igual)
    r = r.reset_index()
    r.to_csv(T / "concentracion_grupos.csv", index=False)

    # curva de concentración: cuántos municipios reúnen la mitad
    def n_para(col, frac):
        s = p[col].dropna().sort_values(ascending=False).cumsum()
        return int((s < frac * (tot_c if col == "cuota_declarantes" else tot_t)).sum() + 1)
    con = {"total_cuota": int(tot_c), "total_trabajo": int(tot_t), "cuota_secreto": int(sd),
           "pct_cuota_secreto": float(sd / tot_c), "municipios": int(len(p)),
           "n_mitad_cuota": n_para("cuota_declarantes", 0.5), "n_mitad_trabajo": n_para("trabajo_declarantes", 0.5),
           "n_75_cuota": n_para("cuota_declarantes", 0.75), "n_75_trabajo": n_para("trabajo_declarantes", 0.75)}
    ciu = p[p.ciudad]
    con.update({"ciudades": int(len(ciu)), "pct_cuota_ciudades": float(ciu.cuota_declarantes.sum() / tot_c),
                "pct_trabajo_ciudades": float(ciu.trabajo_declarantes.sum() / tot_t),
                "tasa_ciudades": float(ciu.cuota_declarantes.sum() / ciu.trabajo_declarantes.sum())})
    no = p[~p.ciudad]
    con["tasa_no_ciudades"] = float((tot_c - ciu.cuota_declarantes.sum()) / no.trabajo_declarantes.sum())
    cap = p[p.capital]
    con.update({"pct_cuota_capitales": float(cap.cuota_declarantes.sum() / tot_c),
                "pct_trabajo_capitales": float(cap.trabajo_declarantes.sum() / tot_t),
                "tasa_capitales": float(cap.cuota_declarantes.sum() / cap.trabajo_declarantes.sum()),
                "tasa_no_capitales": float((tot_c - cap.cuota_declarantes.sum())
                                           / (tot_t - cap.trabajo_declarantes.sum()))})
    top = p.nlargest(10, "cuota_declarantes")[["nombre", "cuota_declarantes", "trabajo_declarantes", "tasa"]]
    con["top10"] = top.round(4).to_dict("records")
    con["pct_cuota_top10"] = float(top.cuota_declarantes.sum() / tot_c)
    return r, con


def por_distancia(p: pd.DataFrame) -> pd.DataFrame:
    q = p[p.tasa.notna()]
    b = q.groupby("banda_km", observed=False).agg(municipios=("codigo", "size"), cuota=("cuota_declarantes", "sum"),
                                                  trabajo=("trabajo_declarantes", "sum")).reset_index()
    b["tasa"] = b.cuota / b.trabajo
    b.to_csv(T / "concentracion_distancia.csv", index=False)
    return b


def capital_provincia(p: pd.DataFrame, prov: pd.DataFrame) -> pd.DataFrame:
    """Capital frente al resto de su provincia (el resto incluye los municipios con secreto)."""
    cap = p[p.capital].set_index("prov")
    f = prov.join(cap[["nombre", "cuota_declarantes", "trabajo_declarantes"]], rsuffix="_cap", how="inner")
    f = f.rename(columns={"nombre": "provincia", "nombre_cap": "capital"})
    f["tasa_capital"] = f.cuota_declarantes / f.trabajo_declarantes
    f["tasa_resto"] = (f.declaraciones_cuota - f.cuota_declarantes) / (f.declaraciones_trabajo - f.trabajo_declarantes)
    f["pct_cuota_en_capital"] = f.cuota_declarantes / f.declaraciones_cuota
    f["pct_trabajo_en_capital"] = f.trabajo_declarantes / f.declaraciones_trabajo
    f["diferencia_pp"] = (f.tasa_capital - f.tasa_resto) * 100
    f = f.reset_index(names="codigo").sort_values("diferencia_pp", ascending=False)
    f.to_csv(T / "concentracion_capital_provincia.csv", index=False)
    return f


def modelo(p: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """MCO ponderado por declaraciones con rentas del trabajo, con efectos fijos de provincia:
    compara cada municipio con los de su misma provincia. Referencia: municipios a más de 50 km
    de cualquier capital o ciudad grande."""
    import statsmodels.api as sm
    q = p.dropna(subset=["tasa", "km_ciudad"]).copy()
    q["d_grandes6"] = (q.grupo == GRUPOS[0]).astype(float)
    q["d_capital"] = (q.grupo == GRUPOS[1]).astype(float)
    q["d_ciudad"] = (q.grupo == GRUPOS[2]).astype(float)
    for k, b in [("d_0_10", "0–10 km"), ("d_10_25", "10–25 km"), ("d_25_50", "25–50 km")]:
        q[k] = (q.banda_km == b).astype(float)
    D = ["d_grandes6", "d_capital", "d_ciudad", "d_0_10", "d_10_25", "d_25_50"]
    C = ["log_ingreso", "pct_extranjeros", "pct_industria", "pct_agricultura"]
    q["log_ingreso"] = np.log(q.ingreso_medio_trabajo)
    fe = pd.get_dummies(q.prov, prefix="pv", drop_first=True, dtype=float)
    res, info = [], {}
    for nombre, X, sub in [("solo_provincia", D, q),
                           ("con_controles", D + C, q.dropna(subset=C))]:
        z = sub[X].copy()
        for c in C:
            if c in z:
                z[c] = (z[c] - z[c].mean()) / z[c].std()
        f = sm.WLS(sub.tasa * 100, sm.add_constant(z.join(fe.loc[sub.index])),
                   weights=sub.trabajo_declarantes).fit(cov_type="HC1")
        info[nombre] = {"n": int(len(sub)), "r2": round(float(f.rsquared), 3)}
        ci = f.conf_int()
        for v in X:
            res.append(dict(modelo=nombre, variable=v, coef_pp=f.params[v], ic95_inf=ci.loc[v, 0],
                            ic95_sup=ci.loc[v, 1], p=f.pvalues[v]))
    r = pd.DataFrame(res)
    r.to_csv(T / "concentracion_modelo.csv", index=False)
    return r, info


def fig(r: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    y = np.arange(len(r))[::-1]
    ax.barh(y + 0.18, r.pct_trabajo * 100, height=0.34, color="#c9cdd6", label="Declaraciones con rentas del trabajo")
    ax.barh(y - 0.18, r.pct_cuota * 100, height=0.34, color=estilo.SERIES[0], label="Declaraciones con cuota sindical")
    ax.set_yticks(y, r.grupo.astype(str))
    ax.set_xlabel("% del total del régimen común")
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    ax.set_title("Dónde están las declaraciones con cuota sindical")
    fig.tight_layout()
    fig.savefig(F / "f19_concentracion.png", dpi=200)
    plt.close(fig)


def main():
    p, prov = preparar()
    r, con = reparto(p, prov)
    b = por_distancia(p)
    cp = capital_provincia(p, prov)
    m, info = modelo(p)
    fig(r)
    out = {"año": int(p.año.iloc[0]), "umbral_ciudad": UMBRAL_CIUDAD, "umbral_grandes6": UMBRAL_GRANDES6,
           "radio_corona": RADIO_CORONA, "resumen": con,
           "grupos": r.round(5).replace({np.nan: None}).to_dict("records"),
           "distancia": b.round(5).to_dict("records"),
           "capitales": cp[["codigo", "provincia", "capital", "tasa_capital", "tasa_resto", "pct_cuota_en_capital",
                            "pct_trabajo_en_capital", "cuota_declarantes", "declaraciones_cuota"]].round(4)
           .to_dict("records"),
           "modelo": {"info": info, "coef": m.round(4).to_dict("records")},
           "grandes6": p[p.grupo == GRUPOS[0]].nombre.tolist()}
    # para el mapa de la web: grupo, km a la ciudad más cercana e índice de esa ciudad
    ciudades = sorted(p[p.ciudad].nombre.unique())
    ix = {c: i for i, c in enumerate(ciudades)}
    out["ciudades"] = ciudades
    out["mun"] = {r.codigo: [GRUPOS.index(r.grupo), None if pd.isna(r.km_ciudad) else round(float(r.km_ciudad)),
                             ix.get(r.ciudad_cercana)] for r in p.itertuples()}
    (T / "concentracion_resumen.json").write_text(json.dumps({k: v for k, v in out.items() if k != "mun"},
                                                             ensure_ascii=False, indent=1, default=float))
    f = W / "datos.json"
    dj = json.loads(f.read_text())
    dj["concentracion"] = out
    f.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    print(r.to_string())
    print(b.to_string())
    print(json.dumps(con, ensure_ascii=False, indent=1, default=float))
    print(m.round(3).to_string())
    print(info)
    print(cp[["provincia", "tasa_capital", "tasa_resto", "pct_cuota_en_capital", "pct_trabajo_en_capital"]].round(3).to_string())


if __name__ == "__main__":
    main()
