"""Cifras clave del texto de la web, calculadas desde las tablas de outputs/tablas/.

src/web.py sustituye el contenido de cada `<span data-c="clave">…</span>` de web/index.html
por el valor de aquí, así el texto no se queda atrás cuando cambian los datos (p. ej. al
añadir 2025). tests/test_cifras.py comprueba que todas las claves existen y que las del
informe coinciden.

    python src/cifras.py     # imprime las cifras y escribe outputs/tablas/cifras_clave.json
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "outputs" / "tablas"


def num(v: float, d: int = 1) -> str:
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")  # signo menos tipográfico


def pct(v: float, d: int = 1) -> str:
    return num(v * 100, d) + " %"


def ent(v: float) -> str:
    return num(round(v), 0)


def calcular() -> dict[str, str]:
    c: dict[str, str] = {}
    e = pd.read_csv(T / "evolucion_nacional.csv", index_col=0)
    y = int(e.index.max())
    u = e.loc[y]
    c["año"] = str(y)
    c["decl_cuota_mill"] = num(u.declaraciones_cuota_sindical / 1e6, 2)
    c["importe_mill"] = num(u.importe_cuota_sindical / 1e6, 0)
    c["tasa_rc"] = pct(u.tasa_desgravacion_sobre_trabajo)
    c["cuota_media"] = num(u.media_cuota, 0)

    t = pd.read_csv(T / "tasa_por_tramo.csv")
    t = t[t.año == y].set_index("categoria").tasa
    c["tasa_30_60"] = pct(t["(30 - 60]"])

    # evolución del perfil por renta
    ta = pd.read_csv(T / "tasa_por_tramo.csv")
    y0 = int(ta.año.min())
    tr = ta.set_index(["año", "categoria"]).tasa
    c["renta_desde"] = str(y0)
    for k, cat in {"12_21": "(12 - 21]", "21_30": "(21 - 30]", "30_60": "(30 - 60]", "60_150": "(60 - 150]"}.items():
        c[f"tramo_{k}_ini"], c[f"tramo_{k}_fin"] = pct(tr[(y0, cat)]), pct(tr[(y, cat)])
    pc = pd.read_csv(T / "tasa_por_percentil.csv").set_index(["año", "banda"]).tasa
    for k, b in {"p0": "P0–30", "p30": "P30–50", "p50": "P50–70", "p70": "P70–90", "p90": "P90–100"}.items():
        c[f"pct_{k}_ini"], c[f"pct_{k}_fin"] = pct(pc[(y0, b)]), pct(pc[(y, b)])
    co = json.loads((T / "tramos_composicion.json").read_text())
    c["renta_tasa_ini"] = pct(co["tasa_inicio"])
    c["renta_con_tasas_ini"] = pct(co["fin_con_tasas_inicio"])
    c["renta_con_pesos_ini"] = pct(co["fin_con_pesos_inicio"])
    c["cuota_30_60_ini"], c["cuota_30_60_fin"] = pct(co["pct_cuota_30_60_inicio"], 0), pct(co["pct_cuota_30_60_fin"], 0)
    c["cuota_12_21_ini"], c["cuota_12_21_fin"] = pct(co["pct_cuota_12_21_inicio"], 0), pct(co["pct_cuota_12_21_fin"], 0)

    s = pd.read_csv(T / "tasa_por_sexo.csv")
    s = s[s.año == y].set_index("categoria").tasa
    c["tasa_mujer"], c["tasa_hombre"] = pct(s["Mujer"]), pct(s["Varón"])
    n = pd.read_csv(T / "tasa_por_nacionalidad.csv")
    n = n[n.año == y].set_index("categoria").tasa
    c["tasa_extranjero"], c["tasa_nacional"] = pct(n["Extranjero"]), pct(n["Nacional"])

    tt = pd.read_csv(T / "tasa_territorial.csv", dtype={"codigo": str})
    tt = tt[tt.año == tt.año.max()]
    cc = tt[tt.nivel_territorial == "ccaa"].drop_duplicates("codigo").set_index("codigo").tasa
    for k, cod in {"madrid": "13", "cataluña": "09", "rioja": "17", "ceuta": "18", "asturias": "03",
                   "cantabria": "06", "cyl": "07"}.items():
        c[f"tasa_{k}"] = pct(cc[cod])
    pv = tt[tt.nivel_territorial == "provincia"].drop_duplicates("codigo").set_index("codigo")
    c["tasa_burgos"], c["tasa_girona"] = pct(pv.tasa["09"]), pct(pv.tasa["17"])
    c["tasa_prov_castellon"] = pct(pv.tasa["12"])
    c["decl_prov_castellon"] = ent(pv.declaraciones_cuota["12"])
    mu = tt[tt.nivel_territorial == "municipio"]
    c["mun_con_dato"] = ent(mu.tasa.notna().sum())

    p = json.loads((T / "profundizar_resumen.json").read_text())
    den = {r["codigo"]: r for r in p["denominador"]["filas"]}
    c["asal_tasa_rc"] = pct(den["00"]["tasa_sobre_asalariados"])
    c["asal_tasa_madrid"] = pct(den["13"]["tasa_sobre_asalariados"])
    c["asal_tasa_cataluña"] = pct(den["09"]["tasa_sobre_asalariados"])
    c["asal_tasa_rioja"] = pct(den["17"]["tasa_sobre_asalariados"])
    c["asal_tasa_asturias"] = pct(den["03"]["tasa_sobre_asalariados"])
    c["cobertura_madrid"] = pct(den["13"]["declaraciones_trabajo_sobre_perceptores"], 0)
    c["cobertura_rc"] = pct(den["00"]["declaraciones_trabajo_sobre_perceptores"], 0)
    c["smi_madrid"] = pct(den["13"]["pct_asalariados_menos_1smi"], 0)
    c["smi_cataluña"] = pct(den["09"]["pct_asalariados_menos_1smi"], 0)
    c["smi_rc"] = pct(den["00"]["pct_asalariados_menos_1smi"], 0)

    dl = {r["codigo"]: r for r in p["delegados"]["filas"]}
    c["del_cataluña"] = num(dl["09"]["delegados_por_mil_asalariados"], 1)
    c["del_madrid"] = num(dl["13"]["delegados_por_mil_asalariados"], 1)
    c["del_andalucia"] = num(dl["01"]["delegados_por_mil_asalariados"], 1)
    c["del_rioja"] = num(dl["17"]["delegados_por_mil_asalariados"], 1)
    k = p["delegados"]["correlacion"]["tasa_2024"]
    c["del_n"], c["del_r"], c["del_rho"] = str(k["n"]), num(k["pearson"], 2), num(k["spearman"], 2)
    sp = p["sector_publico"]["correlacion"]
    c["pub_r"], c["pub_rho"] = num(sp["pearson"], 2), num(sp["spearman"], 2)

    desc = pd.DataFrame(p["descomposicion"])
    for cod, k in [("13", "madrid"), ("09", "cataluña")]:
        r = desc[(desc.codigo == cod) & (desc.desagregacion == "tramo")].iloc[0]
        c[f"esp_tramo_{k}"] = pct(r.tasa_esperada)
        q = desc[(desc.codigo == cod) & (desc.desagregacion == "nacionalidad")]
        if len(q):
            q = q.iloc[0]
            c[f"esp_nac_{k}"] = pct(q.tasa_esperada)
            c[f"pct_extr_{k}"] = pct(q.pct_extranjeros, 0)
            c[f"tasa_espanoles_{k}"] = pct(q.tasa_nacional)
    q = desc[(desc.codigo == "13") & (desc.desagregacion == "nacionalidad")]
    if len(q):
        c["tasa_espanoles_rc"] = pct(q.iloc[0].tasa_nacional_nacional)
        c["tasa_extranjeros_rc"] = pct(q.iloc[0].tasa_extranjero_nacional)

    e20 = p["efecto_2020"]
    c["e20_t19"], c["e20_t20"] = pct(e20["tasa_2019"]), pct(e20["tasa_2020"])
    c["e20_t20_den19"] = pct(e20["tasa_2020_con_denominador_2019"])
    c["e20_var_cuota"] = num(e20["var_cuota_pct"], 1) + " %"
    c["e20_var_trabajo"] = num(e20["var_trabajo_pct"], 1) + " %"
    c["e20_erte"] = num(e20["perceptores_erte_190"].get("2020", 0) / 1e6, 1)
    ad = e20["asalariados_y_desempleados_190"]
    c["e20_ad_2019"], c["e20_ad_2020"] = num(ad["2019"] / 1e6, 1), num(ad["2020"] / 1e6, 1)

    cv = p["convergencia"]["resumen"]
    c["conv_sd0"], c["conv_sd1"] = num(cv["sd_inicio_pp"], 1), num(cv["sd_fin_pp"], 1)
    c["conv_desde"], c["conv_hasta"] = str(cv["desde"]), str(cv["hasta"])

    m = p["modelo"]
    c["mod_n"] = ent(m["info"]["n"])
    c["mod_r2_a"] = num(m["info"]["sin_efectos_ccaa"]["r2"], 2)
    c["mod_r2_b"] = num(m["info"]["con_efectos_ccaa"]["r2"], 2)
    co = {(r["modelo"], r["variable"]): r for r in m["coef"]}
    c["mod_extr"] = num(co[("con_efectos_ccaa", "pct_extranjeros")]["coef_pp_por_1de"], 1)
    c["mod_agri"] = num(co[("con_efectos_ccaa", "pct_agricultura")]["coef_pp_por_1de"], 1)
    c["mod_ingreso_a"] = num(co[("sin_efectos_ccaa", "log_ingreso")]["coef_pp_por_1de"], 1)
    es = p["espacial"]
    c["moran_eb"], c["moran_res"] = num(es["moran_i_tasa_eb"], 2), num(es["moran_i_residuo"], 2)
    c["lisa_aa"], c["lisa_bb"] = ent(es["lisa"].get("AA", 0)), ent(es["lisa"].get("BB", 0))

    # concentración: capitales, grandes ciudades y resto (src/concentracion.py)
    k = json.loads((T / "concentracion_resumen.json").read_text())
    gr = {g["grupo"]: g for g in k["grupos"]}
    for clave, g in {"g6": "Seis mayores ciudades", "cap": "Otras capitales de provincia",
                     "ciu": "Otras ciudades grandes", "ent": next(x for x in gr if x.startswith("Entorno")),
                     "resto": "Resto del territorio"}.items():
        c[f"conc_{clave}_cuota"] = pct(gr[g]["pct_cuota"])
        c[f"conc_{clave}_trab"] = pct(gr[g]["pct_trabajo"])
        c[f"conc_{clave}_tasa"] = pct(gr[g]["tasa"])
        c[f"conc_{clave}_n"] = ent(gr[g]["municipios"])
    r = k["resumen"]
    c["conc_mitad_cuota"], c["conc_mitad_trab"] = ent(r["n_mitad_cuota"]), ent(r["n_mitad_trabajo"])
    c["conc_ciudades_n"] = ent(r["ciudades"])
    c["conc_ciudades_cuota"], c["conc_ciudades_trab"] = pct(r["pct_cuota_ciudades"]), pct(r["pct_trabajo_ciudades"])
    c["conc_top10"] = pct(r["pct_cuota_top10"])
    c["conc_cuota_madrid_bcn"] = ent(sum(t["cuota_declarantes"] for t in r["top10"] if t["nombre"] in ("Madrid", "Barcelona")))
    c["conc_mad_bcn_pct"] = pct(sum(t["cuota_declarantes"] for t in r["top10"] if t["nombre"] in ("Madrid", "Barcelona"))
                                / r["total_cuota"])
    c["conc_radio"] = str(k["radio_corona"])
    ds = {d["banda_km"]: d for d in k["distancia"]}
    for clave, bnd in {"ciudad": "La ciudad", "0_10": "0–10 km", "10_25": "10–25 km", "25_50": "25–50 km",
                       "50": "Más de 50 km"}.items():
        c[f"conc_dist_{clave}"] = pct(ds[bnd]["tasa"])
    mo = {(x["modelo"], x["variable"]): x for x in k["modelo"]["coef"]}
    for v in ["d_grandes6", "d_capital", "d_ciudad", "d_0_10", "d_10_25", "d_25_50"]:
        c[f"conc_mod_{v[2:]}"] = num(mo[("con_controles", v)]["coef_pp"], 1)
        c[f"conc_mod0_{v[2:]}"] = num(mo[("solo_provincia", v)]["coef_pp"], 1)
    cap = k["capitales"]
    c["conc_cap_total"] = ent(len(cap))
    c["conc_cap_mas"] = ent(sum(x["tasa_capital"] > x["tasa_resto"] for x in cap))
    cs = next(x for x in cap if x["codigo"] == "12")
    c["conc_cs_tasa_cap"], c["conc_cs_tasa_resto"] = pct(cs["tasa_capital"]), pct(cs["tasa_resto"])
    c["conc_cs_cuota"], c["conc_cs_trab"] = pct(cs["pct_cuota_en_capital"], 0), pct(cs["pct_trabajo_en_capital"], 0)

    # evolución por comunidad (src/evolucion_ccaa.py)
    ev = json.loads((T / "evolucion_ccaa_resumen.json").read_text())
    cam = {r["codigo"]: r for r in ev["cambio"]}
    for k, cod in {"ast": "03", "ara": "02", "mad": "13", "cat": "09", "cyl": "07", "clm": "08", "bal": "04",
                   "rio": "17", "can": "05", "and": "01"}.items():
        r = cam[cod]
        c[f"ev_{k}_dif"] = num(r["dif_tasa_pp"], 1)
        c[f"ev_{k}_dif16"] = num(r["dif_tasa_desde_2016_pp"], 1)
        c[f"ev_{k}_var"] = num(r["var_cuota_pct"], 0) + " %"
        c[f"ev_{k}_ini"], c[f"ev_{k}_fin"] = pct(r["tasa_ini"]), pct(r["tasa_fin"])
    c["ev_mad_efecto_trab"], c["ev_mad_efecto_tasa"] = ent(cam["13"]["efecto_trabajo"]), ent(-cam["13"]["efecto_tasa"])
    c["ev_mad_var_n"] = ent(cam["13"]["cuota_fin"] - cam["13"]["cuota_ini"])
    c["ev_n_bajan"] = ent(sum(r["dif_tasa_pp"] < -0.25 for r in ev["cambio"]))
    c["ev_n_suben16"] = ent(sum(r["dif_tasa_desde_2016_pp"] > 0 for r in ev["cambio"]))
    c["ev_n_ccaa"] = ent(len(ev["cambio"]))
    co2 = ev["correlaciones"]
    c["ev_r_ingreso"], c["ev_r_ini"] = num(co2["var_ingreso_real"]["pearson"], 2), num(co2["tasa_inicial"]["pearson"], 2)
    c["ev_r_publico"], c["ev_r_extr"] = num(co2["dif_publico"]["pearson"], 2), num(co2["dif_extranjeros"]["pearson"], 2)
    pa = ev["panel"]["con_publico"]
    c["ev_panel_ingreso"] = num(pa["log_ingreso"]["coef_pp"], 1)
    c["ev_panel_ingreso_inf"], c["ev_panel_ingreso_sup"] = num(pa["log_ingreso"]["ic95_inf"], 1), num(pa["log_ingreso"]["ic95_sup"], 1)
    c["ev_desde"], c["ev_hasta"] = str(ev["desde"]), str(ev["hasta"])
    mn = pd.read_csv(T / "marco_nacional.csv").set_index("año")
    y0m, y1m = int(mn.index.min()), int(mn.index.max())
    c["ev_rc_ini"], c["ev_rc_2016"] = pct(mn.tasa_desgravacion_sobre_trabajo[y0m]), pct(mn.tasa_desgravacion_sobre_trabajo[2016])
    c["ev_rc_2020"] = pct(mn.tasa_desgravacion_sobre_trabajo[2020])
    c["ev_ratio_asal_ini"], c["ev_ratio_asal_fin"] = pct(mn.declaraciones_cuota_sobre_asalariados[y0m]), pct(mn.declaraciones_cuota_sobre_asalariados[y1m])
    c["ev_var_asal_epa"] = num((mn.asalariados_epa_rc[y1m] / mn.asalariados_epa_rc[y0m] - 1) * 100, 0) + " %"
    c["ev_var_cuota_rc"] = num((mn.declaraciones_cuota_sindical[y1m] / mn.declaraciones_cuota_sindical[y0m] - 1) * 100, 0) + " %"
    c["ev_var_trab_rc"] = num((mn.declaraciones_con_trabajo[y1m] / mn.declaraciones_con_trabajo[y0m] - 1) * 100, 0) + " %"
    if "sexo" in ev:
        sx = pd.DataFrame(ev["sexo"]["serie"])
        a0, a1 = sx[sx.año == sx.año.min()].set_index("codigo"), sx[sx.año == sx.año.max()].set_index("codigo")
        c["ev_sx_mujer_ini"] = ent(ev["sexo"]["comunidades_mujer_por_encima_ini"])
        c["ev_sx_mujer_fin"] = ent(ev["sexo"]["comunidades_mujer_por_encima_fin"])
        c["ev_sx_corr"] = num(ev["sexo"]["corr_dif_mujer_varon"], 2)
        c["ev_sx_varon_baja"] = ent(ev["sexo"]["comunidades_varon_baja"])
        c["ev_sx_mujer_sube"] = ent(ev["sexo"]["comunidades_mujer_sube"])
        c["ev_sx_corr_m"] = num(ev["sexo"]["corr_dif_total_mujer"], 2)
        c["ev_sx_corr_v"] = num(ev["sexo"]["corr_dif_total_varon"], 2)
        c["ev_sx_ast_m24"], c["ev_sx_ast_v24"] = pct(a1.Mujer["03"]), pct(a1.Varón["03"])
        c["ev_sx_ast_v13"] = pct(a0.Varón["03"])
        c["ev_sx_cyl_m13"], c["ev_sx_cyl_m24"] = pct(a0.Mujer["07"]), pct(a1.Mujer["07"])
        for k, cod in {"ast": "03", "cyl": "07", "mad": "13", "cat": "09", "rio": "17", "and": "01", "ara": "02"}.items():
            c[f"ev_sx_{k}_m"] = num((a1.Mujer[cod] - a0.Mujer[cod]) * 100, 1)
            c[f"ev_sx_{k}_v"] = num((a1.Varón[cod] - a0.Varón[cod]) * 100, 1)
    # radiografía (src/perfil.py)
    pf = json.loads((T / "perfil_resumen.json").read_text())
    r0, r1 = pf["resumen"][0], pf["resumen"][-1]
    for k in ["pct_mujer_cuota", "pct_mujer_trabajo", "pct_conjunta_cuota", "pct_conjunta_trabajo", "pct_extranjero_cuota",
              "pct_extranjero_trabajo", "pct_21_60_cuota", "pct_21_60_trabajo", "pct_menos_12_cuota", "pct_menos_12_trabajo",
              "pct_mas_60_cuota", "pct_mas_60_trabajo"]:
        dd = 1 if "extranjero" in k else 0
        c[f"pf_{k[4:]}_ini"], c[f"pf_{k[4:]}_fin"] = pct(r0[k], dd), pct(r1[k], dd)
    c["pf_cuota_media_ini"], c["pf_cuota_media_fin"] = num(r0["cuota_media"], 0), num(r1["cuota_media"], 0)
    c["pf_cuota_mujer"], c["pf_cuota_varon"] = num(r1["cuota_media_mujer"], 0), num(r1["cuota_media_varon"], 0)
    c["pf_tramo_mediano_ini"], c["pf_tramo_mediano_fin"] = r0["tramo_mediano"], r1["tramo_mediano"]
    c["pf_desde"] = str(r0["año"])

    se = p["secreto"]
    c["mun_total"] = ent(se["municipios"])
    c["se_pct_mun"] = num(se["pct_municipios_se"], 0) + " %"
    c["se_pct_decl"] = num(se["pct_declaraciones_trabajo_en_se"], 1) + " %"
    c["se_mun"] = ent(se["municipios_se"])
    c["se_mediana"] = ent(se["mediana_declaraciones_se"])

    # cruce con la EPA (src/epa_cruce.py)
    fe = T / "epa_cruce_resumen.json"
    if fe.exists():
        ep = json.loads(fe.read_text())
        r = lambda x: num(x["r"], 2)
        c["epa_r_publicos_m"] = r(ep["p1_mujeres"]["corr_cambios"])
        c["epa_publicos_m_dif"] = num(ep["p1_mujeres"]["cambio_publicos_m_medio"], 1)
        c["epa_panel_publicos_m"] = num(ep["p1_mujeres"]["panel"]["pct_publicos_m"]["coef"], 2)
        c["epa_r_industria_v"] = r(ep["p2_hombres"]["corr_cambios"])
        c["epa_industria_v_dif"] = num(ep["p2_hombres"]["cambio_industria_v_medio"], 1)
        p3 = ep["p3_reforma"]
        c["epa_temp_antes"], c["epa_temp_despues"] = pct(p3["temporal_nac_antes"]), pct(p3["temporal_nac_despues"])
        c["epa_temp_fin"] = pct(p3["temporal_nac_fin"])
        c["epa_tasa_rc_2021"], c["epa_tasa_rc_fin"] = pct(p3["tasa_rc_antes"]), pct(p3["tasa_rc_fin"])
        c["epa_r_reforma"] = r(p3["corr_cambios"])
        n4 = ep["p4_niveles"]
        c["epa_temp_madrid"], c["epa_temp_cataluna"] = pct(n4["pct_temporal"]["madrid"]), pct(n4["pct_temporal"]["cataluna"])
        c["epa_temp_media"] = pct(n4["pct_temporal"]["media"])
        c["epa_r_temporal"] = r(n4["pct_temporal"]["corr_nivel"])
        c["epa_r_parcial"] = r(n4["pct_parcial"]["corr_nivel"])
        c["epa_r_50"] = r(n4["pct_50_mas"]["corr_nivel"])
        c["epa_50_madrid"] = pct(n4["pct_50_mas"]["madrid"], 0)
        c["epa_r_servpriv"] = r(n4["pct_serv_privados"]["corr_nivel"])
        c["epa_r_industria"] = r(n4["pct_industria_constr"]["corr_nivel"])
        c["epa_r_publicos"] = r(n4["pct_publicos"]["corr_nivel"])
        p5 = ep["p5_edad"]
        c["epa_r_35"], c["epa_r_55"] = r(p5["corr_nivel_35"]), r(p5["corr_nivel_55"])
        c["epa_r2_35"] = num(p5["r2_menos_35"] * 100, 0) + " %"
        c["epa_coef_35"] = num(-p5["coef_menos_35"], 1)
        c["epa_35_madrid"], c["epa_35_cataluna"] = pct(n4["pct_menos_35"]["madrid"]), pct(n4["pct_menos_35"]["cataluna"])
        c["epa_35_media"] = pct(n4["pct_menos_35"]["media"])
        c["epa_esp_madrid"], c["epa_esp_cataluna"] = num(p5["esperada_madrid"], 1) + " %", num(p5["esperada_cataluna"], 1) + " %"
        c["epa_media_ccaa"] = num(p5["media_ccaa"], 1) + " %"
        gm, gc = p5["media_ccaa"] - p5["real_madrid"], p5["media_ccaa"] - p5["real_cataluna"]
        c["epa_parte_madrid"] = num((p5["media_ccaa"] - p5["esperada_madrid"]) / gm * 100, 0) + " %"
        c["epa_parte_cataluna"] = num((p5["media_ccaa"] - p5["esperada_cataluna"]) / gc * 100, 0) + " %"
        c["epa_r_cambios_55"] = r(p5["corr_cambios_55"])
        c["epa_55_ini"], c["epa_55_fin"] = pct(p5["pct_55_ini"]), pct(p5["pct_55_fin"])
        c["epa_panel_55"] = num(p5["panel"]["pct_55_mas"]["coef"], 2)
        c["epa_panel_55_inf"] = num(p5["panel"]["pct_55_mas"]["inf"], 2).replace("−0,00", "0,00")
        c["epa_panel_55_sup"] = num(p5["panel"]["pct_55_mas"]["sup"], 2)
        pv = ep["provincias"]
        c["epa_prov_n"] = str(pv["n"])
        c["epa_prov_r_55"] = r(pv["pct_55_activos"])
        c["epa_prov_r_ind"] = r(pv["pct_industria"])

    # contraste con la Encuesta Social Europea (src/ess_contraste.py)
    fs = T / "ess_contraste_resumen.json"
    if fs.exists():
        es = json.loads(fs.read_text())
        cc = {r["codigo"]: r for r in es["ccaa"]}
        c["ess_desde"], c["ess_hasta"] = str(es["años"][0]), str(es["años"][1])
        c["ess_n"] = ent(es["n"])
        c["ess_nac"] = pct(es["nacional"]["ess"])
        c["ess_r15"] = num(es["corr_15"]["r"], 2)
        c["ess_r100"], c["ess_r100_n"] = num(es["corr_n100"]["r"], 2), str(es["corr_n100"]["n"])
        c["ess_r200"], c["ess_r200_n"] = num(es["corr_n200"]["r"], 2), str(es["corr_n200"]["n"])
        for k, cod in {"madrid": "13", "cataluna": "09"}.items():
            r = cc[cod]
            c[f"ess_{k}"], c[f"ess_{k}_inf"], c[f"ess_{k}_sup"] = pct(r["ess"]), pct(r["ess_inf"], 0), pct(r["ess_sup"], 0)
            c[f"ess_ratio_{k}"] = num(r["ratio"], 2)
        otros = [v for k, v in es["ratio_grandes"].items() if k not in ("13", "09")]
        c["ess_ratio_otros_min"], c["ess_ratio_otros_max"] = num(min(otros), 2), num(max(otros), 2)
        co = {(r["cohorte"], r["anio"]): r for r in es["cohortes"]}
        for clave, (coh, a) in {"c65_2002": ("1965-1979", 2002), "c65_2008": ("1965-1979", 2008),
                                "c65_2020": ("1965-1979", 2020), "c80_2016": ("1980-1994", 2016),
                                "c80_2023": ("1980-1994", 2023)}.items():
            c[f"ess_{clave}"] = num(co[(coh, a)]["tasa"], 1) + " %"
            c[f"ess_{clave}_edad"] = num(co[(coh, a)]["edad_media"], 0)
        m = es["modelo"]
        c["ess_or_publico"] = num(m["sector:Público"]["or"], 1)
        c["ess_or_temporal"] = num(m["contrato:Temporal"]["or"], 2)
        c["ess_or_menos10"] = num(m["tamano:<10"]["or"], 2)
        c["ess_or_16_24"] = num(m["grupo_edad:16-24"]["or"], 2)
        c["ess_or_mujer"] = num(m["sexo:Mujer"]["or"], 2)
        c["ess_modelo_n"] = ent(es["modelo_n"])

    # inmigración por lugar de nacimiento (src/inmigracion.py)
    fi = T / "inmigracion_resumen.json"
    if fi.exists():
        im = json.loads(fi.read_text())
        cm, mu, pe = im["comunidades"], im["municipios"], im.get("personas")
        for k in ("madrid", "cataluna"):
            c[f"inm_fuera_{k}"] = pct(cm[f"fuera_{k}"])
            c[f"inm_rango_{k}"] = str(cm[f"rango_fuera_{k}"])
            c[f"inm_nat_{k}"] = pct(cm[f"nat_{k}"], 0)
            c[f"inm_esp_fuera_{k}"] = num(cm["solo_fuera"][f"esperada_{k}"], 1) + " %"
            c[f"inm_parte_fuera_{k}"] = num(cm["solo_fuera"][f"parte_{k}"] * 100, 0) + " %"
            c[f"inm_parte_ambos_{k}"] = num(cm["fuera_y_edad"][f"parte_{k}"] * 100, 0) + " %"
            c[f"inm_mun_fuera_{k}"] = pct(mu[f"fuera_mun_{k}"], 0)
            d0, d1 = mu["renta_sector"][f"d_{k}"][0], mu["mas_fuera_y_edad"][f"d_{k}"][0]
            c[f"inm_mun_gap0_{k}"], c[f"inm_mun_gap1_{k}"] = num(d0, 1), num(d1, 1)
            c[f"inm_mun_gapf_{k}"] = num(mu["mas_nacidos_fuera"][f"d_{k}"][0], 1)
            c[f"inm_mun_red_{k}"] = num((1 - d1 / d0) * 100, 0) + " %"
        c["inm_fuera_media"] = pct(cm["fuera_media"])
        c["inm_nat_media"] = pct(cm["nat_media"], 0)
        c["inm_r_fuera"] = num(cm["corr_nacidos_fuera"]["r"], 2)
        c["inm_r_fuera_35"] = num(cm["corr_fuera_35"]["r"], 2)
        c["inm_r2_fuera"] = num(cm["solo_fuera"]["r2"] * 100, 0) + " %"
        c["inm_panel_f"] = num(cm["panel_fuera"]["F"][0], 2)
        c["inm_panel_f_inf"], c["inm_panel_f_sup"] = num(cm["panel_fuera"]["F"][1], 2), num(cm["panel_fuera"]["F"][2], 2)
        c["inm_panel_fe"] = num(cm["panel_fuera_edad"]["F"][0], 2)
        c["inm_mun_n"] = ent(mu["n"])
        c["inm_mun_fuera_resto"] = pct(mu["fuera_mun_resto"], 0)
        c["inm_mun_coef_fuera"] = num(-mu["mas_fuera_y_edad"]["pct_ocup_fuera"][0], 1)
        c["inm_mun_coef_jov"] = num(-mu["mas_fuera_y_edad"]["pct_ocup_jovenes"][0], 1)
        c["inm_mun_r_fj"] = num(mu["corr_fuera_jovenes"]["r"], 2)
        if pe:
            c["inm_ess_esp"], c["inm_ess_fuera"] = pct(pe["nacidos_espana"]["tasa"]), pct(pe["nacidos_fuera"]["tasa"])
            c["inm_ess_or"], c["inm_ess_or_aj"] = num(pe["or_bruto"][0], 2), num(pe["or_ajustado"][0], 2)
            c["inm_ess_or_aj_inf"], c["inm_ess_or_aj_sup"] = num(pe["or_ajustado"][1], 2), num(pe["or_ajustado"][2], 2)
            cc = {r["codigo"]: r for r in pe["ccaa"]}
            c["inm_ess_esp_regiones"] = pct(pe["nacional_nacidos_espana_regiones"])
            for k, cod in {"madrid": "13", "cataluna": "09"}.items():
                c[f"inm_ess_{k}_todos"] = pct(cc[cod]["todos"])
                c[f"inm_ess_{k}_esp"] = pct(cc[cod]["nacidos_espana"])
                c[f"inm_ess_{k}_esp_inf"], c[f"inm_ess_{k}_esp_sup"] = pct(cc[cod]["nacidos_espana_inf"], 0), pct(cc[cod]["nacidos_espana_sup"], 0)
    return c


if __name__ == "__main__":
    c = calcular()
    (T / "cifras_clave.json").write_text(json.dumps(c, ensure_ascii=False, indent=1))
    for k, v in c.items():
        print(f"{k:24s} {v}")
