"""Datos de contexto: EPA, IPC, padrón y censo (INE) y afiliación sindical (OCDE).

Salida: data/processed/contexto_*.csv (medias anuales, formato largo).
Caché de las respuestas en data/raw/ine/ y data/raw/oecd/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

INE = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/{id}?nult=200"
INE_TABLAS = {
    65965: "EPA: ocupados por sexo y situación profesional (nacional)",
    66039: "EPA: ocupados por situación profesional, sexo y comunidad autónoma (anual)",
    65966: "EPA: ocupados por nacionalidad, sexo y situación profesional",
    65354: "EPA: ocupados por sector económico y provincia",
    24077: "IPC: índice general nacional",
}
OECD = ("https://sdmx.oecd.org/public/rest/data/OECD.ELS.SAE,DSD_TUD_CBC@{flow},1.0/"
        "{area}.......?startPeriod=2000&dimensionAtObservation=AllDimensions"
        "&format=csvfilewithlabels")


def _get(url: str, path: Path, binary=False):
    if path.exists():
        return path.read_bytes() if binary else path.read_text(encoding="utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = requests.get(url, timeout=120, headers={"User-Agent": "cuotas-sindicales-research"})
        r.raise_for_status()
        contenido = r.content
    except requests.exceptions.SSLError:
        # www.ine.es sirve una cadena de certificados incompleta: curl usa los del sistema
        import subprocess
        contenido = subprocess.run(["curl", "-sSfL", "--retry", "3", "-A", "cuotas-sindicales-research", url],
                                   check=True, capture_output=True, timeout=600).stdout
    path.write_bytes(contenido)
    return contenido if binary else contenido.decode("utf-8")


def ine_tabla(tid: int) -> pd.DataFrame:
    data = json.loads(_get(INE.format(id=tid), RAW / "ine" / f"tabla_{tid}.json"))
    rows = []
    for serie in data:
        for d in serie.get("Data", []):
            rows.append({"tabla": tid, "serie": serie["Nombre"].strip().rstrip("."),
                         "cod": serie.get("COD"), "año": d["Anyo"],
                         "periodo": d.get("FK_Periodo"), "valor": d["Valor"]})
    return pd.DataFrame(rows)


def epa() -> pd.DataFrame:
    """Medias anuales (de los cuatro trimestres) en miles de personas."""
    frames = []
    for tid in (65965, 66039, 65966, 65354):
        df = ine_tabla(tid)
        df = df[~df["serie"].str.contains("Porcentaje", case=False)]
        n = df.groupby(["tabla", "serie", "año"])["valor"].agg(["mean", "count"]).reset_index()
        # tablas anuales (periodo 28): un valor; trimestrales: media de 4
        n = n[(n["count"] == 4) | (df.groupby(["tabla", "serie", "año"])["periodo"].first().values == 28)]
        n = n.drop(columns="count").rename(columns={"mean": "miles"})
        n["descripcion_tabla"] = INE_TABLAS[tid]
        frames.append(n)
    return pd.concat(frames, ignore_index=True)


def ipc() -> pd.DataFrame:
    df = ine_tabla(24077)
    df = df[df["serie"].str.contains("Índice", case=False)]
    a = df.groupby("año")["valor"].agg(["mean", "count"]).reset_index()
    a = a[a["count"] == 12].rename(columns={"mean": "ipc_medio"}).drop(columns="count")
    return a


def ocde() -> pd.DataFrame:
    frames = []
    for flow, area in [("DF_TUD", "ESP+FRA+ITA+PRT+DEU+GBR+SWE+BEL+DNK+FIN+OECD"),
                       ("DF_CBC", "ESP")]:
        try:
            txt = _get(OECD.format(flow=flow, area=area), RAW / "oecd" / f"{flow}_{area[:3]}.csv")
        except requests.HTTPError as e:
            print("OCDE", flow, e, file=sys.stderr)
            continue
        from io import StringIO
        d = pd.read_csv(StringIO(txt))
        frames.append(d[["REF_AREA", "Reference area", "MEASURE", "Measure",
                         "TIME_PERIOD", "OBS_VALUE"]].rename(columns={
                             "REF_AREA": "pais", "Reference area": "nombre_pais",
                             "MEASURE": "medida", "Measure": "nombre_medida",
                             "TIME_PERIOD": "año", "OBS_VALUE": "valor"}))
    return pd.concat(frames, ignore_index=True)


CENSO_CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{id}.csv"


def poblacion_ccaa() -> pd.DataFrame:
    """Población residente a 1 de enero por comunidad (INE, Estadística Continua de
    Población, tabla 56940), ambos sexos, todas las edades."""
    url = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/56940?nult=12"
    data = json.loads(_get(url, RAW / "ine" / "tabla_56940.json"))
    rows = []
    for serie in data:
        partes = [x.strip() for x in serie["Nombre"].split(".") if x.strip()]
        if "Todas las edades" not in partes or "Total" not in partes:
            continue
        nombre = [x for x in partes if x not in {"Todas las edades", "Total", "Población", "Número"}][0]
        for d in serie.get("Data", []):
            if d.get("FK_Periodo") == 19 or str(d.get("Fecha", "")).startswith("1"):  # 1 de enero
                rows.append({"nombre": nombre, "año": d["Anyo"], "poblacion": d["Valor"]})
    return pd.DataFrame(rows).drop_duplicates(["nombre", "año"])


def censo_municipios() -> pd.DataFrame:
    """Censo anual de población (INE, tabla 69999): ocupados por municipio (≥500 hab.),
    actividad económica y nacionalidad. Formato largo, último año."""
    from io import StringIO
    txt = _get(CENSO_CSV.format(id=69999), RAW / "ine" / "censo_69999.csv")
    d = pd.read_csv(StringIO(txt.lstrip("\ufeff")), sep=";", dtype=str)
    d.columns = ["municipio", "sexo", "actividad", "nacionalidad", "año", "valor"]
    d = d[d.sexo == "Total"]
    d["año"] = d["año"].astype(int)
    d = d[d.año == d.año.max()]
    d["codigo_ine"] = d.municipio.str[:5]
    d["valor"] = pd.to_numeric(d.valor.str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
                               errors="coerce")
    return d[["codigo_ine", "municipio", "actividad", "nacionalidad", "año", "valor"]]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    e = epa(); e.to_csv(OUT / "contexto_epa.csv", index=False)
    i = ipc(); i.to_csv(OUT / "contexto_ipc.csv", index=False)
    o = ocde(); o.to_csv(OUT / "contexto_ocde.csv", index=False)
    pob = poblacion_ccaa(); pob.to_csv(OUT / "contexto_poblacion_ccaa.csv", index=False)
    c = censo_municipios(); c.to_parquet(OUT / "contexto_censo_municipios.parquet", index=False)
    print(pob.tail(3), c.actividad.unique(), c.nacionalidad.unique(), sep="\n")
    print(e.groupby("tabla").size(), i.tail(3), o.groupby(["medida", "pais"]).size().head(20), sep="\n")
