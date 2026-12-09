"""Las cifras del texto (web e informe) salen de los datos, y los datos nuevos son coherentes."""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cifras import calcular  # noqa: E402

T = ROOT / "outputs" / "tablas"
P = ROOT / "data" / "processed"

# cifras que el informe escribe literalmente (se comprueba que estén y con el valor actual)
EN_INFORME = ["tasa_rc", "tasa_madrid", "tasa_cataluña", "tasa_rioja", "tasa_burgos", "tasa_girona",
              "tasa_30_60", "tasa_mujer", "tasa_hombre", "tasa_extranjero", "tasa_nacional",
              "asal_tasa_madrid", "asal_tasa_cataluña", "esp_tramo_madrid", "esp_tramo_cataluña",
              "e20_t20_den19", "del_cataluña", "moran_eb", "se_pct_decl",
              "conc_cap_cuota", "conc_g6_cuota", "conc_mod_capital", "conc_cs_cuota",
              "pf_21_60_cuota_fin", "pf_mujer_cuota_fin", "ev_ast_dif", "ev_cyl_dif", "ev_r_ingreso", "epa_r_35", "epa_parte_madrid", "epa_temp_antes"]


@pytest.fixture(scope="module")
def cifras():
    return calcular()


def test_web_usa_solo_cifras_conocidas(cifras):
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    claves = re.findall(r'<span data-c="([^"]+)">([^<]*)</span>', html)
    assert len(claves) > 40
    for k, v in claves:
        assert k in cifras, f"clave desconocida en index.html: {k}"
        assert v.replace("\u00a0", " ") == cifras[k], f"{k}: la web dice {v!r} y los datos {cifras[k]!r} (ejecuta src/web.py)"


@pytest.mark.parametrize("clave", EN_INFORME)
def test_informe_al_dia(cifras, clave):
    texto = (ROOT / "informe.md").read_text(encoding="utf-8")
    assert cifras[clave] in texto, f"informe.md no contiene {clave} = {cifras[clave]!r}"


def test_modelo190_personas_2024():
    """Asalariados del modelo 190 en 2024 (cifra publicada por la AEAT: 20.637.992)."""
    m = pd.read_parquet(P / "mercado_largo.parquet")
    q = m[(m.tabla != "grupos_poblacion") & (m.año == 2024) & (m.codigo == "00")
          & (m.categoria == "Total") & (m.concepto == "Asalariados") & (m.sexo == "Total")]
    assert q.valor.iloc[0] == 20_637_992


def test_denominador_ccaa_suma():
    d = pd.read_csv(T / "denominador_190_ccaa.csv", dtype={"codigo": str})
    u = d[d.año == 2024]
    tot = u[u.codigo == "00"].perceptores_salario.iloc[0]
    suma = u[u.codigo != "00"].perceptores_salario.sum()
    # Ceuta y Melilla no tienen tablas de IRPF por comunidad: la suma queda un poco por debajo
    assert 0.98 < suma / tot <= 1.0


def test_sin_codigos_municipales_duplicados():
    x = pd.read_parquet(P / "xlsx_municipios_largo.parquet")
    m = x[x.nivel_territorial == "municipio"].drop_duplicates(["año", "codigo", "nombre"])
    assert m.groupby(["año", "codigo"]).size().max() == 1


def test_tasas_municipales_plausibles():
    t = pd.read_csv(T / "tasa_territorial.csv", dtype={"codigo": str})
    assert t.tasa.dropna().between(0, 0.6).all()


def test_descomposicion_suma_nacional():
    """Con la tasa nacional de cada tramo, la suma ponderada de las comunidades se acerca a la nacional."""
    d = pd.read_csv(T / "descomposicion_ccaa.csv", dtype={"codigo": str})
    q = d[(d.desagregacion == "tramo") & (d.año == 2024)]
    assert abs(q.tasa_esperada.mean() - q.nacional.iloc[0]) < 0.02


def test_secreto_como_ausente():
    r = json.loads((T / "profundizar_resumen.json").read_text())["secreto"]
    assert 0 < r["pct_declaraciones_trabajo_en_se"] < 2


def test_concentracion_reparto():
    """Los grupos más el secreto suman el total, y cada municipio está en un solo grupo."""
    r = json.loads((T / "concentracion_resumen.json").read_text())
    g = pd.DataFrame(r["grupos"])
    assert g.municipios.sum() == r["resumen"]["municipios"]
    assert abs(g.pct_cuota.sum() + r["resumen"]["pct_cuota_secreto"] - 1) < 1e-4
    assert abs(g.pct_trabajo.sum() - 1) < 1e-4


def test_evolucion_ccaa_descomposicion():
    """El cambio en número = efecto de las declaraciones con trabajo + efecto de la tasa."""
    c = pd.read_csv(T / "evolucion_ccaa_cambio.csv", dtype={"codigo": str})
    assert ((c.cuota_fin - c.cuota_ini) - (c.efecto_trabajo + c.efecto_tasa)).abs().max() < 1


def test_perfil_tramos_suman_uno():
    t = pd.read_csv(T / "perfil_tramos.csv")
    assert (t.groupby("año").pct_cuota.sum() - 1).abs().max() < 1e-6


def test_sexo_ccaa_cuadra_con_nacional():
    """Mujeres con cuota: la suma de las 15 comunidades queda justo por debajo del nacional (faltan Ceuta y Melilla)."""
    d = pd.read_parquet(P / "irpf_largo.parquet")
    q = d[(d.variable == "cuota_sindical") & (d.categoria == "Mujer")]
    for y in (2013, 2024):
        nac = q[(q.nivel_territorial == "nacional") & (q.desagregacion == "sexo") & (q.año == y)].numero.iloc[0]
        cc = q[(q.nivel_territorial == "ccaa") & (q.tabla == "genero") & (q.año == y)].groupby("codigo").numero.first()
        assert len(cc) == 15 and 0.98 < cc.sum() / nac <= 1.0


def test_datos_web_tienen_todos_los_bloques():
    """Los gráficos de la web leen estos bloques de datos.json; si falta uno, el gráfico sale vacío sin error."""
    d = json.loads((ROOT / "web" / "datos.json").read_text())
    for k in ["evolucion", "tramos", "sexo", "nacionalidad", "ccaa", "provincias", "serie_ccaa", "marco",
              "profundizar", "concentracion", "perfil", "evolucion_ccaa", "epa_cruce", "inmigracion"]:
        assert k in d, k


def test_epa_cruce_panel_completo():
    """El panel EPA × IRPF tiene las 15 comunidades en todos los años y proporciones entre 0 y 1."""
    s = pd.read_csv(ROOT / "outputs" / "tablas" / "epa_cruce_panel.csv", dtype={"codigo": str})
    assert s.groupby("año").codigo.nunique().eq(15).all()
    for v in ["pct_temporal", "pct_parcial", "pct_menos_35", "pct_55_mas", "pct_50_mas", "pct_publicos_m", "pct_industria_constr_v"]:
        assert s[v].notna().all() and s[v].between(0, 1).all(), v


def test_ess_contraste_solo_agregados():
    """El contraste con la ESS solo guarda agregados (sin microdatos) y las comunidades suman la muestra total."""
    f = ROOT / "outputs" / "tablas" / "ess_contraste_resumen.json"
    if not f.exists():
        pytest.skip("sin el proyecto hermano de la ESS")
    r = json.loads(f.read_text())
    assert len(r["ccaa"]) == 15 and sum(c["n"] for c in r["ccaa"]) == r["n"]
    assert all(0 < c["ess"] < 1 for c in r["ccaa"])
    assert not list((ROOT / "data").rglob("ess*.parquet")) and not list((ROOT / "data").rglob("*.sav"))


def test_inmigracion_no_copia_microdatos():
    """La parte ESS solo guarda agregados; los municipios del modelo son los del censo con dato de cuota."""
    r = json.loads((ROOT / "outputs" / "tablas" / "inmigracion_resumen.json").read_text())
    assert r["municipios"]["n"] > 3000
    assert 0 < r["comunidades"]["fuera_madrid"] < 1
    assert not list((ROOT / "data").rglob("ESS*.sav"))
