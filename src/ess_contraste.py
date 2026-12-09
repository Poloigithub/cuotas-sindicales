"""Contraste con la Encuesta Social Europea (ESS): afiliación declarada persona a persona.

Los microdatos ESS de España no están en este repositorio: los descarga y prepara el proyecto hermano
«afiliacion-sindical» (~/Documents/sindicacion, https://github.com/Poloigithub/afiliacion-sindical).
Este script lee su fichero intermedio y sus tablas y solo guarda resultados agregados:

  1. Afiliación por comunidad (asalariados ocupados de 16 a 64 años, rondas 7-11, 2014-2023, peso pspwght,
     IC 95 % de Wilson con n efectivo de Kish), frente a la tasa media del IRPF 2014-2024 de cada comunidad.
  2. Afiliación por generación y edad (tabla es_cohortes del proyecto hermano): efecto de ciclo de vida
     frente a efecto generacional.
  3. Odds ratios del modelo logístico individual (tabla es_modelo del proyecto hermano).

Si el proyecto hermano no está disponible, el script no hace nada (no rompe run.py).
El ISSP de ese proyecto no se usa: las condiciones de GESIS prohíben procesarlo con IA.

Escribe: outputs/tablas/ess_contraste_ccaa.csv, ess_contraste_resumen.json y el bloque «ess» de web/datos.json.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from evolucion_ccaa import CORTO  # noqa: E402

ESS = Path(os.environ.get("ESS_REPO", Path.home() / "Documents" / "sindicacion"))
T = ROOT / "outputs" / "tablas"
W = ROOT / "web"
N2C = {"ES61": "01", "ES24": "02", "ES12": "03", "ES53": "04", "ES70": "05", "ES13": "06", "ES41": "07", "ES42": "08",
       "ES51": "09", "ES52": "10", "ES43": "11", "ES11": "12", "ES30": "13", "ES62": "14", "ES23": "17"}
RONDA_MIN = 7  # 2014: periodo comparable con la serie del IRPF
N_MIN = 100


def _tasa(g: pd.DataFrame) -> pd.Series:
    w = g.pspwght
    p = float((w * g.afiliado).sum() / w.sum())
    ne = float(w.sum() ** 2 / (w ** 2).sum())
    z = 1.96
    c = (p + z * z / (2 * ne)) / (1 + z * z / ne)
    h = z * np.sqrt(p * (1 - p) / ne + z * z / (4 * ne * ne)) / (1 + z * z / ne)
    return pd.Series({"ess": p, "ess_inf": c - h, "ess_sup": c + h, "n": len(g), "n_ef": ne})


def main():
    fi = ESS / "data" / "interim" / "ess_es.parquet"
    if not fi.exists():
        print(f"No está el proyecto hermano ({fi}): se omite el contraste con la ESS.")
        return
    from scipy import stats
    d = pd.read_parquet(fi)
    u = d[d.asalariado_ocupado & d.edad_16_64 & d.afiliado.notna() & d.nuts2.notna() & (d.ronda >= RONDA_MIN)].copy()
    u["codigo"] = u.nuts2.astype(str).map(N2C)
    u = u[u.codigo.notna()]
    t = u.groupby("codigo").apply(_tasa)
    nac = _tasa(u)
    s = pd.read_csv(T / "serie_ccaa.csv", dtype={"codigo": str})
    años = sorted(u.anio.unique())
    irpf = s[s.codigo.isin(N2C.values()) & (s.año >= min(años))].groupby("codigo").tasa.mean()
    t["irpf"] = irpf
    t["ratio"] = t.irpf / t.ess
    t["nombre"] = t.index.map(CORTO)
    t = t.reset_index()
    t.round(5).to_csv(T / "ess_contraste_ccaa.csv", index=False)
    g = t[t.n >= N_MIN]
    grandes = t[t.n >= 200]
    res = {
        "rondas": [int(u.ronda.min()), int(u.ronda.max())], "años": [int(min(años)), int(max(años))],
        "n": int(len(u)), "nacional": nac.to_dict(),
        "corr_15": {"r": round(float(stats.pearsonr(t.ess, t.irpf)[0]), 2), "p": float(stats.pearsonr(t.ess, t.irpf)[1]),
                    "rho": round(float(stats.spearmanr(t.ess, t.irpf)[0]), 2), "n": int(len(t))},
        "corr_n100": {"r": round(float(stats.pearsonr(g.ess, g.irpf)[0]), 2), "n": int(len(g))},
        "corr_n200": {"r": round(float(stats.pearsonr(grandes.ess, grandes.irpf)[0]), 2), "n": int(len(grandes))},
        "ratio_grandes": {r.codigo: float(r.ratio) for r in grandes.itertuples()},
        "ccaa": t.round(5).to_dict("records"),
    }
    # generaciones (tabla agregada del proyecto hermano)
    co = pd.read_csv(ESS / "output" / "tablas" / "es_cohortes.csv")
    co = co[co.n >= N_MIN]
    res["cohortes"] = co[["cohorte", "anio", "edad_media", "tasa", "ic_inf", "ic_sup", "n"]].round(3).to_dict("records")
    # modelo individual (tabla agregada del proyecto hermano)
    mo = pd.read_csv(ESS / "output" / "tablas" / "es_modelo.csv")
    mo = mo[mo.variable.notna()]
    res["modelo"] = {f"{r.variable}:{r.categoria}": {"or": float(r.odds_ratio), "inf": float(r.or_ic_inf),
                                                      "sup": float(r.or_ic_sup), "ref": r.referencia}
                     for r in mo.itertuples()}
    res["modelo_n"] = int(mo.n.iloc[0])
    (T / "ess_contraste_resumen.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    fj = W / "datos.json"
    dj = json.loads(fj.read_text())
    dj["ess"] = res
    fj.write_text(json.dumps(dj, ensure_ascii=False, default=float))
    print(t.round(3).sort_values("ess").to_string())
    print({k: v for k, v in res.items() if k in ("corr_15", "corr_n100", "corr_n200", "nacional", "n")})


if __name__ == "__main__":
    main()
