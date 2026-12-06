"""Datos de control: deben coincidir con las cifras publicadas por la AEAT."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

P = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def irpf():
    return pd.read_parquet(P / "irpf_largo.parquet")


@pytest.fixture(scope="module")
def muni():
    return pd.read_parquet(P / "xlsx_municipios_largo.parquet")


@pytest.fixture(scope="module")
def cp():
    return pd.read_parquet(P / "codpostal_largo.parquet")


def _nacional(df, variable, año):
    q = df[(df.nivel_territorial == "nacional")
           & (df.desagregacion == "tramo_rendimiento|tipo_declaracion=Total")
           & (df.categoria == "Total") & (df.variable == variable) & (df.año == año)]
    assert len(q) == 1, f"{variable} {año}: {len(q)} filas"
    return q.numero.iloc[0]


@pytest.mark.parametrize("año,esperado", [(2014, 1_816_077), (2016, 1_788_378),
                                          (2021, 2_047_078), (2022, 2_141_541),
                                          (2023, 2_227_176)])
def test_nacional_sindicatos(irpf, año, esperado):
    assert _nacional(irpf, "cuota_sindical", año) == esperado


@pytest.mark.parametrize("año,esperado", [(2022, 741_710), (2023, 772_473)])
def test_nacional_colegios(irpf, año, esperado):
    assert _nacional(irpf, "cuota_colegios", año) == esperado


def test_cv_sindicatos_2023_irpf(irpf):
    q = irpf[(irpf.nivel_territorial == "ccaa") & (irpf.codigo == "10") & (irpf.año == 2023)
             & (irpf.desagregacion == "tramo_rendimiento|tipo_declaracion=Total")
             & (irpf.categoria == "Total") & (irpf.variable == "cuota_sindical")]
    assert q.numero.iloc[0] == 242_531


def test_cv_sindicatos_2023_xlsx(muni):
    q = muni[(muni.nivel_territorial == "ccaa") & (muni.nombre == "Comunitat Valenciana")
             & (muni.año == 2023) & (muni.casilla == "14") & (muni.medida == "declarantes")]
    assert q.valor.iloc[0] == 242_531


def test_castello_combinada_2023(cp):
    q = cp[(cp.año == 2023) & (cp.codigo == "12040") & (cp.nivel_territorial == "municipio")
           & (cp.categoria == "Total")]
    v = q.set_index("variable")
    assert v.loc["cuota_sindical_y_colegios", "numero"] == 12_666
    assert v.loc["ingresos_integros_trabajo", "numero"] == 94_097


@pytest.mark.parametrize("cpostal,con_cuota,con_trabajo", [
    ("12001", 416, 4_018), ("12002", 606, 5_564), ("12003", 1_668, 11_738),
    ("12004", 2_510, 18_382), ("12005", 2_436, 16_999), ("12006", 3_535, 24_665),
    ("12100", 1_190, 9_517)])
def test_castello_cp_2023(cp, cpostal, con_cuota, con_trabajo):
    q = cp[(cp.año == 2023) & (cp.codigo == cpostal) & (cp.categoria == "Total")]
    v = q.set_index("variable")
    assert v.loc["cuota_sindical_y_colegios", "numero"] == con_cuota
    assert v.loc["ingresos_integros_trabajo", "numero"] == con_trabajo


def test_secreto_no_es_cero(muni):
    sec = muni[muni.secreto]
    assert len(sec) > 0
    assert sec.valor.isna().all(), "Los S.E. deben quedar como NaN, nunca 0"
