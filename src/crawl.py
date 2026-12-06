"""Recorrido de las publicaciones «jrubik» de la AEAT.

Cada tabla tiene variantes (tipo de declaración, género, municipio, código postal,
tramo...) publicadas como páginas distintas, enlazadas desde menús
<ul aria-label="...">. `closure()` recorre esos menús hasta obtener todas las
combinaciones. Todas las páginas quedan en la caché de `fetch.py` y se anotan en
un manifiesto JSONL (`data/raw/manifest_<nombre>.jsonl`) que luego usa el parser.

Uso:
    python src/crawl.py irpf 2013 2024        # estadística general
    python src/crawl.py codpostal 2024         # código postal (+ Castelló 2023)
    python src/crawl.py municipios 2024        # EDM, una página por municipio
"""
from __future__ import annotations

import json
import re
import sys
import warnings
from collections import deque
from pathlib import Path

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

sys.path.insert(0, str(Path(__file__).parent))
from fetch import BASE, RAW, fetch  # noqa: E402

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

SKIP_MENUS = {"Filtros"}


def soup(url: str) -> BeautifulSoup:
    return BeautifulSoup(fetch(url), "lxml")


def page_title(s: BeautifulSoup) -> str:
    return re.sub(r"\s+", " ", s.title.get_text(" ", strip=True)) if s.title else ""


def menu_links(s: BeautifulSoup, base: str) -> dict[str, list[tuple[str, str]]]:
    out = {}
    for ul in s.find_all("ul", attrs={"aria-label": True}):
        if ul.get("id") == "menubar0" or ul["aria-label"] in SKIP_MENUS:
            continue
        opts = [(a.get_text(" ", strip=True), base + a["href"])
                for a in ul.find_all("a", href=True)
                if a["href"].startswith("jrubik")]
        if opts:
            out[ul["aria-label"]] = opts
    # formato antiguo (≈2013–2017): <div id="horizontal-menu"><ul id="liveMenu1">
    #   <li><a>Género</a><ul class="lm-submenu"><li><a href=jrubik…>Total</a>…
    hm = s.find(id="horizontal-menu") or s.find("ul", id="liveMenu1")
    if hm is not None:
        for ul in hm.find_all("ul", class_="lm-submenu"):
            li = ul.find_parent("li")
            a0 = li.find("a") if li else None
            name = a0.get_text(" ", strip=True) if a0 else "menu"
            opts = [(a.get_text(" ", strip=True), base + a["href"])
                    for a in ul.find_all("a", href=True) if a["href"].startswith("jrubik")]
            if opts and name not in out:
                out[name] = opts
    return out


def closure(start: str, base: str, limit: int = 20000, only_menus=None):
    """Devuelve las URL de todas las variantes alcanzables desde `start`."""
    seen, queue, pages = {start}, deque([start]), []
    while queue and len(pages) < limit:
        u = queue.popleft()
        try:
            s = soup(u)
        except Exception as e:  # noqa: BLE001
            print("  ERROR", u, e, flush=True)
            continue
        pages.append((u, page_title(s)))
        for name, opts in menu_links(s, base).items():
            if only_menus and name not in only_menus:
                continue
            for _, href in opts:
                if href not in seen:
                    seen.add(href)
                    queue.append(href)
        if len(pages) % 200 == 0:
            print(f"  … {len(pages)} páginas, cola {len(queue)}", flush=True)
    return pages


class Manifest:
    def __init__(self, name: str):
        self.path = RAW / f"manifest_{name}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.done = set()
        if self.path.exists():
            for line in self.path.open(encoding="utf-8"):
                self.done.add(json.loads(line)["url"])
        self.f = self.path.open("a", encoding="utf-8")

    def add(self, **rec):
        if rec["url"] in self.done:
            return
        self.done.add(rec["url"])
        self.f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        self.f.flush()


# ---------------------------------------------------------------- IRPF general
def _mapa_url(site_year: str) -> str:
    base = BASE + site_year + "/"
    s = soup(base + "home.html")
    href = next(a["href"] for a in s.find_all("a", href=True) if a["href"].startswith("mapa"))
    return base + href


def _sections(mapa: BeautifulSoup):
    """Itera (sección, texto, href) de los jrubik del mapa web, en orden."""
    section = ""
    for a in mapa.find_all("a", href=True):
        h, t = a["href"], a.get_text(" ", strip=True)
        if h.startswith("home_parcial"):
            section = t
        elif h.startswith("jrubik"):
            yield section, t, h


def _wanted_irpf(section: str, text: str) -> str | None:
    t, sec = text.lower(), section.lower()
    if sec == "rendimientos del trabajo":  # por tramos de rendimiento
        for key, tag in [("sindicat", "tramos_sindicatos"),
                         ("colegios profesionales", "tramos_colegios"),
                         ("defensa jur", "tramos_defensa_juridica"),
                         ("cotizaciones", "tramos_cotizaciones_ss"),
                         ("total ingresos computables", "tramos_ingresos_computables"),
                         ("ingresos íntegros", "tramos_ingresos_computables")]:
            if key in t:
                return tag
    if t.strip() == "rendimientos del trabajo":
        return "detalle_trabajo"
    if "datos económicos" in t:
        if "género" in sec or "genero" in sec:
            return "genero"
        if "nacionalidad" in sec:
            return "nacionalidad"
        if "declarante" in sec:
            return "declarante"
    if "distribución por comunidades" in t:
        return "distribucion_ccaa_prov"
    if t.strip() == "conceptos generales":
        return "conceptos_generales"
    return None


def crawl_irpf(y0: int, y1: int, solo_total: bool = False, tags=None, variantes: int = 60):
    """`tags` restringe las tablas; `variantes=1` descarga solo la página inicial (tipo «Total»)."""
    man = Manifest("irpf")
    for year in range(y0, y1 + 1):
        base = BASE + f"irpf/{year}/"
        mapa_total = soup(_mapa_url(f"irpf/{year}"))
        # mapas por CCAA: primer menú del mapa (Total, Andalucía, ...)
        ccaa = []
        for a in mapa_total.find_all("a", href=True):
            lab = a.get_text(strip=True)
            if a["href"].startswith("mapa") and lab and not lab.isdigit():
                ccaa.append((lab, base + a["href"]))
        ccaa = list(dict.fromkeys(ccaa))
        if tags is not None:
            ccaa = [c for c in ccaa if c[0] != "Total"]
        if solo_total:
            ccaa = [c for c in ccaa if c[0] == "Total"]
        for name, url in ccaa:
            m = soup(url)
            found = {}
            for sec, text, href in _sections(m):
                tag = _wanted_irpf(sec, text)
                if tag and (tags is None or tag in tags):
                    found.setdefault(tag, []).append((text, base + href))
            print(year, name, {k: len(v) for k, v in found.items()}, flush=True)
            for tag, links in found.items():
                for text, href in links:
                    for u, title in closure(href, base, limit=variantes):
                        man.add(fuente="irpf", año=year, ambito=name, tabla=tag,
                                enlace=text, url=u, titulo=title)


# ------------------------------------------------------------- código postal
CP_TABLES = ["Datos económicos y tributarios", "Renta bruta y Renta disponible inframunicipal",
             "Composición Renta Bruta", "Situación familiar"]


def crawl_codpostal(year: int, municipios: list[str] | None = None, tramos=True, tablas=None):
    man = Manifest("codpostal")
    base = BASE + f"irpfCodPostal/{year}/"
    home = soup(base + "home.html")
    for a in home.find_all("a", href=True):
        text = a.get_text(" ", strip=True)
        if text not in (tablas or CP_TABLES):
            continue
        print(year, text, flush=True)
        start = base + a["href"]
        s = soup(start)
        menus = menu_links(s, base)
        only = None if tramos else {"Municipio", "Código Postal"}
        starts = [start]
        if municipios:  # restringe a ciertos municipios
            starts = [h for lab, h in menus.get("Municipio", []) if any(m in lab for m in municipios)]
            only = {"Código Postal", "Tramos de Base Imponible"} if tramos else {"Código Postal"}
        for st in starts:
            for u, title in closure(st, base, only_menus=only):
                man.add(fuente="irpfCodPostal", año=year, tabla=text, url=u, titulo=title)


# ------------------------------------------------------------------ municipios
MUN_TABLES = ["Datos municipales por orden alfabético",
              "Datos económicos y tributarios del impuesto por CCAA, provincia y tamaño de población",
              "Principales variables por CCAA, provincia y tamaño de población"]


def crawl_municipios(year: int):
    man = Manifest("municipios")
    base = BASE + f"irpfmunicipios/{year}/"
    mapa = soup(_mapa_url(f"irpfmunicipios/{year}"))
    for sec, text, href in _sections(mapa):
        if text not in MUN_TABLES:
            continue
        print(year, text, flush=True)
        for u, title in closure(base + href, base):
            man.add(fuente="irpfmunicipios", año=year, tabla=text, url=u, titulo=title)


# ------------------------------------------- mercado de trabajo (modelo 190)
def crawl_mercado(y0: int, y1: int):
    """Perceptores de salarios, pensiones y desempleo (declaren o no la renta)."""
    man = Manifest("mercado")
    for year in range(y0, y1 + 1):
        base = BASE + f"mercado/{year}/"
        try:
            mapa = soup(_mapa_url(f"mercado/{year}"))
        except Exception as e:  # noqa: BLE001
            print(year, "sin publicación", e, flush=True)
            continue
        for sec, text, href in _sections(mapa):
            t = text.lower()
            if "grupos de población" in t:
                tag, menus = "grupos_poblacion", [{"Distribución geográfica"}, {"Tramos de renta anual"}]
            elif "comunidad autónoma, tramos de salario y sexo" in t:
                tag, menus = "asalariados_ccaa_tramos_salario", [{"Tramos de salario"}]
            else:
                continue
            print(year, tag, flush=True)
            for only in menus:
                for u, title in closure(base + href, base, only_menus=only):
                    man.add(fuente="mercado", año=year, tabla=tag, url=u, titulo=title)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "irpf":
        crawl_irpf(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "irpf_total":
        crawl_irpf(int(sys.argv[2]), int(sys.argv[3]), solo_total=True)
    elif cmd == "codpostal":
        crawl_codpostal(int(sys.argv[2]))
    elif cmd == "irpf_ccaa":  # serie por comunidad: solo cuota sindical y denominador
        crawl_irpf(int(sys.argv[2]), int(sys.argv[3]),
                   tags={"tramos_sindicatos", "tramos_ingresos_computables"}, variantes=1)
    elif cmd == "irpf_ccaa_perfil":  # sexo (página inicial) y nacionalidad (Total, Nacional, Extranjero)
        crawl_irpf(int(sys.argv[2]), int(sys.argv[3]), tags={"genero"}, variantes=1)
        crawl_irpf(int(sys.argv[2]), int(sys.argv[3]), tags={"nacionalidad"}, variantes=4)
    elif cmd == "codpostal_total":  # último año, sin tramos, solo la tabla principal
        crawl_codpostal(int(sys.argv[2]), tramos=False, tablas=["Datos económicos y tributarios"])
    elif cmd == "castello2023":
        crawl_codpostal(2023, municipios=["Castelló de la Plana"], tramos=False)
    elif cmd == "municipios":
        crawl_municipios(int(sys.argv[2]))
    elif cmd == "mercado":
        crawl_mercado(int(sys.argv[2]), int(sys.argv[3]))
