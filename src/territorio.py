"""Códigos INE de comunidades y provincias, y normalización de nombres."""
from __future__ import annotations

import unicodedata

CCAA = {
    "01": "Andalucía", "02": "Aragón", "03": "Asturias, Principado de", "04": "Balears, Illes",
    "05": "Canarias", "06": "Cantabria", "07": "Castilla y León", "08": "Castilla - La Mancha",
    "09": "Cataluña", "10": "Comunitat Valenciana", "11": "Extremadura", "12": "Galicia",
    "13": "Madrid, Comunidad de", "14": "Murcia, Región de", "15": "Navarra, Comunidad Foral de",
    "16": "País Vasco", "17": "Rioja, La", "18": "Ceuta", "19": "Melilla",
}
PROVINCIAS = {
    "01": "Araba/Álava", "02": "Albacete", "03": "Alicante/Alacant", "04": "Almería", "05": "Ávila",
    "06": "Badajoz", "07": "Balears, Illes", "08": "Barcelona", "09": "Burgos", "10": "Cáceres",
    "11": "Cádiz", "12": "Castellón/Castelló", "13": "Ciudad Real", "14": "Córdoba",
    "15": "Coruña, A", "16": "Cuenca", "17": "Girona", "18": "Granada", "19": "Guadalajara",
    "20": "Gipuzkoa", "21": "Huelva", "22": "Huesca", "23": "Jaén", "24": "León", "25": "Lleida",
    "26": "Rioja, La", "27": "Lugo", "28": "Madrid", "29": "Málaga", "30": "Murcia",
    "31": "Navarra", "32": "Ourense", "33": "Asturias", "34": "Palencia", "35": "Palmas, Las",
    "36": "Pontevedra", "37": "Salamanca", "38": "Santa Cruz de Tenerife", "39": "Cantabria",
    "40": "Segovia", "41": "Sevilla", "42": "Soria", "43": "Tarragona", "44": "Teruel",
    "45": "Toledo", "46": "Valencia/València", "47": "Valladolid", "48": "Bizkaia",
    "49": "Zamora", "50": "Zaragoza", "51": "Ceuta", "52": "Melilla",
}
PROV_CCAA = {
    "04": "01", "11": "01", "14": "01", "18": "01", "21": "01", "23": "01", "29": "01", "41": "01",
    "22": "02", "44": "02", "50": "02", "33": "03", "07": "04", "35": "05", "38": "05", "39": "06",
    "05": "07", "09": "07", "24": "07", "34": "07", "37": "07", "40": "07", "42": "07", "47": "07",
    "49": "07", "02": "08", "13": "08", "16": "08", "19": "08", "45": "08", "08": "09", "17": "09",
    "25": "09", "43": "09", "03": "10", "12": "10", "46": "10", "06": "11", "10": "11", "15": "12",
    "27": "12", "32": "12", "36": "12", "28": "13", "30": "14", "31": "15", "01": "16", "20": "16",
    "48": "16", "26": "17", "51": "18", "52": "19",
}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    for ch in ",.-/()'":
        s = s.replace(ch, " ")
    return " ".join(sorted(w for w in s.split() if w not in {"de", "la", "el", "del", "comunidad",
                                                              "region", "principado", "foral",
                                                              "comunitat", "illes", "les"}))


_CCAA_N = {norm(v): k for k, v in CCAA.items()}
_CCAA_N.update({norm("Valenciana"): "10", norm("Comunidad Valenciana"): "10",
                norm("Baleares"): "04", norm("Madrid"): "13", norm("Murcia"): "14",
                norm("Asturias"): "03", norm("Rioja"): "17", norm("Castilla-La Mancha"): "08",
                norm("Navarra"): "15"})
_PROV_N = {norm(v): k for k, v in PROVINCIAS.items()}
_PROV_N.update({norm("Alicante"): "03", norm("Castellón"): "12", norm("Valencia"): "46",
                norm("Baleares"): "07", norm("A Coruña"): "15", norm("Las Palmas"): "35",
                norm("Álava"): "01", norm("Gipuzkoa"): "20", norm("Bizkaia"): "48",
                norm("La Rioja"): "26"})


def ccaa_codigo(nombre: str) -> str:
    return _CCAA_N.get(norm(nombre), "")


def provincia_codigo(nombre: str) -> str:
    return _PROV_N.get(norm(nombre), "")
