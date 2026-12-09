"""Radiografía de la declaración tipo que deduce cuota sindical: sexo, renta, nacionalidad,
tipo de declaración, dónde vive y cuánto paga; comparada con el conjunto de declaraciones
con rentas del trabajo, al principio y al final de la serie.

Lee data/processed/irpf_largo.parquet (tablas nacionales) y outputs/tablas/concentracion_resumen.json.
Escribe outputs/tablas/perfil_*.csv y el bloque «perfil» de web/datos.json.

La estadística no tiene la edad ni el sector de actividad del declarante: la radiografía
no puede decir nada de eso. Unidad: declaración. Régimen común.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
T = ROOT / "outputs" / "tablas"
W = ROOT / "web"
TRAMOS = ["Negativo y Cero", "(0 - 1,5]", "(1,5 - 6]", "(6 - 12]", "(12 - 21]", "(21 - 30]",
          "(30 - 60]", "(60 - 150]", "(150 - 601]", "Mayor de 601"]
ETQ = {"Negativo y Cero": "0 o negativo", "(0 - 1,5]": "hasta 1.500 €", "(1,5 - 6]": "1.500–6.000 €",
       "(6 - 12]": "6.000–12.000 €", "(12 - 21]": "12.000–21.000 €", "(21 - 30]": "21.000–30.000 €",
       "(30 - 60]": "30.000–60.000 €", "(60 - 150]": "60.000–150.000 €", "(150 - 601]": "150.000–601.000 €",
       "Mayor de 601": "más de 601.000 €"}


def _n(d, desag, var):
    q = d[(d.nivel_territorial == "nacional") & (d.desagregacion == desag) & (d.variable == var)]
    return q.pivot_table(index="año", columns="categoria", values="numero", aggfunc="first")


def main():
    d = pd.read_parquet(P / "irpf_largo.parquet")
    imp = d[(d.nivel_territorial == "nacional") & (d.desagregacion == "sexo") & (d.variable == "cuota_sindical")] \
        .pivot_table(index="año", columns="categoria", values="importe", aggfunc="first")
    cs, ts = _n(d, "sexo", "cuota_sindical"), _n(d, "sexo", "ingresos_integros_trabajo")
    cn, tn = _n(d, "nacionalidad", "cuota_sindical"), _n(d, "nacionalidad", "ingresos_integros_trabajo")
    tr = pd.read_csv(T / "tasa_por_tramo.csv")
    años = [int(cs.index.min()), int(cs.index.max())]
    filas, tramos = [], []
    for y in años:
        c, t = cs.loc[y], ts.loc[y]
        conj_c = c["Conjuntas casados mujer"] + c["Conjuntas casados varón"]
        conj_t = t["Conjuntas casados mujer"] + t["Conjuntas casados varón"]
        q = tr[tr.año == y].set_index("categoria").reindex(TRAMOS)
        pc, pt = q.declaraciones_cuota / q.declaraciones_cuota.sum(), q.declaraciones_trabajo / q.declaraciones_trabajo.sum()
        acum = pc.cumsum()
        mediana = acum[acum >= 0.5].index[0]
        filas.append({
            "año": y,
            "pct_mujer_cuota": c.Mujer / (c.Mujer + c.Varón), "pct_mujer_trabajo": t.Mujer / (t.Mujer + t.Varón),
            "pct_conjunta_cuota": conj_c / c.Total, "pct_conjunta_trabajo": conj_t / t.Total,
            "pct_extranjero_cuota": cn.loc[y, "Extranjero"] / cn.loc[y, "Total"],
            "pct_extranjero_trabajo": tn.loc[y, "Extranjero"] / tn.loc[y, "Total"],
            "pct_21_60_cuota": pc[["(21 - 30]", "(30 - 60]"]].sum(), "pct_21_60_trabajo": pt[["(21 - 30]", "(30 - 60]"]].sum(),
            "pct_menos_12_cuota": pc[TRAMOS[:4]].sum(), "pct_menos_12_trabajo": pt[TRAMOS[:4]].sum(),
            "pct_mas_60_cuota": pc[TRAMOS[7:]].sum(), "pct_mas_60_trabajo": pt[TRAMOS[7:]].sum(),
            "tramo_mediano": ETQ[mediana], "tramo_modal": ETQ[pc.idxmax()],
            "cuota_media": c.Total and imp.loc[y, "Total"] / c.Total,
            "cuota_media_mujer": imp.loc[y, "Mujer"] / c.Mujer, "cuota_media_varon": imp.loc[y, "Varón"] / c.Varón,
            "declaraciones_cuota": c.Total,
        })
        for k in TRAMOS:
            tramos.append({"año": y, "tramo": ETQ[k], "pct_cuota": pc[k], "pct_trabajo": pt[k]})
    f = pd.DataFrame(filas)
    tt = pd.DataFrame(tramos)
    f.to_csv(T / "perfil_resumen.csv", index=False)
    tt.to_csv(T / "perfil_tramos.csv", index=False)
    co = json.loads((T / "concentracion_resumen.json").read_text())
    terr = {g["grupo"]: {"pct_cuota": g["pct_cuota"], "pct_trabajo": g["pct_trabajo"]} for g in co["grupos"]}
    out = {"años": años, "resumen": f.round(5).to_dict("records"), "tramos": tt.round(5).to_dict("records"),
           "territorio": terr}
    (T / "perfil_resumen.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float))
    fj = W / "datos.json"
    dj = json.loads(fj.read_text())
    dj["perfil"] = out
    fj.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    print(f.T.to_string())


if __name__ == "__main__":
    main()
