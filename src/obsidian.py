"""Copia la documentación del proyecto a la bóveda de Obsidian, con las propiedades del vault.

    python src/obsidian.py              # crea las notas que no existen
    python src/obsidian.py --actualizar # reescribe también las que creó este script

Nunca sobrescribe una nota que no lleve la marca `origen: repo cuotas-sindicales`.
Tipos según «90 - SISTEMA/Tipos de nota»: la nota del proyecto es `proyecto`; los
documentos son `referencia`.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VAULT = Path.home() / "Documents" / "V2027"
DEST = VAULT / "20 - CGT" / "29 - PROYECTOS" / "CUOTAS SINDICALES"
HOY = dt.date.today().isoformat()
MARCA = "repo cuotas-sindicales"
REPO = "https://github.com/Poloigithub/cuotas-sindicales"
WEB = "https://poloigithub.github.io/cuotas-sindicales/"

# (fichero del repo, título de la nota, tags)
DOCS = [
    ("informe.md", "Cuotas sindicales — Análisis de los datos", ["sindical", "datos", "irpf"]),
    ("docs/marco_normativo.md", "Cuotas sindicales — Marco normativo", ["sindical", "irpf", "normativa"]),
    ("docs/inventario_fuentes.md", "Cuotas sindicales — Inventario de fuentes", ["sindical", "datos"]),
    ("docs/proceso.md", "Cuotas sindicales — Diario del proceso", ["sindical", "datos"]),
    ("docs/diccionario.md", "Cuotas sindicales — Diccionario de datos", ["sindical", "datos"]),
]
HUB = "Cuotas sindicales en el IRPF"


def front(campos: dict) -> str:
    out = ["---"]
    for k, v in campos.items():
        if isinstance(v, list):
            out.append(f"{k}:" + ("" if v else " []"))
            out += [f"  - {x}" for x in v]
        else:
            out.append(f"{k}: {v}")
    return "\n".join(out + ["---", ""])


def es_nuestra(p: Path) -> bool:
    return p.exists() and f"origen: {MARCA}" in p.read_text(encoding="utf-8")[:600]


def escribir(p: Path, texto: str, actualizar: bool):
    if p.exists() and not (actualizar and es_nuestra(p)):
        print("  ya existe, no se toca:", p.name)
        return
    p.write_text(texto, encoding="utf-8")
    print("  escrita:", p.name)


def adaptar(md: str, fichero: str) -> str:
    """Rutas relativas del repo → enlaces a GitHub; imágenes de outputs → URL de GitHub."""
    base = REPO + "/blob/main/"
    raw = REPO.replace("github.com", "raw.githubusercontent.com") + "/main/"
    md = re.sub(r"!\[([^\]]*)\]\((?!http)([^)]+)\)", lambda m: f"![{m.group(1)}]({raw}{m.group(2).lstrip('./')})", md)
    md = re.sub(r"(?<!!)\[([^\]]+)\]\((?!http|#)([^)]+)\)",
                lambda m: f"[{m.group(1)}]({base}{m.group(2).lstrip('./')})", md)
    return md


def main(actualizar=False):
    DEST.mkdir(parents=True, exist_ok=True)
    creada = {}
    for f, titulo, tags in DOCS:
        src = ROOT / f
        if not src.exists():
            print("  falta", f)
            continue
        p = DEST / f"{titulo}.md"
        creada[titulo] = HOY
        fm = front({"tipo": "referencia", "ambito": "cgt", "creada": HOY, "actualizada": HOY,
                    "tags": tags, "fuente": REPO + "/blob/main/" + f, "autor": "Claude Opus 5.5 para @poloi",
                    "fecha_documento": HOY, "origen": MARCA})
        cuerpo = adaptar(src.read_text(encoding="utf-8"), f)
        escribir(p, fm + cuerpo + f"\n\n## 🔗 Relacionado\n\n- [[{HUB}]]\n", actualizar)
    hub = front({"tipo": "proyecto", "ambito": "cgt", "estado": "activo", "creada": HOY, "actualizada": HOY,
                 "fecha_inicio": "2026-12-06", "fecha_objetivo": "", "tags": ["proyecto", "sindical", "datos"],
                 "origen": MARCA})
    hub += f"""# {HUB}

Análisis de las cuotas sindicales deducidas en el IRPF (AEAT, 2013–2024): evolución, perfil
(renta, sexo, nacionalidad), territorio, y comparación con la EPA y la afiliación de la OCDE.
Incluye una profundización: denominador del modelo 190, delegados sindicales, afiliación de CCOO por comunidades, descomposición
por renta y nacionalidad, modelo municipal con autocorrelación espacial, efecto ERTE de 2020
y convergencia entre comunidades.

- Web: {WEB}
- Repositorio (código, datos, figuras): {REPO}

## 📄 Notas

""" + "\n".join(f"- [[{t}]]" for _, t, _ in DOCS) + """

## 🔗 Relacionado

- [[Sistema organización Sindical]]
"""
    escribir(DEST / f"{HUB}.md", hub, actualizar)


if __name__ == "__main__":
    main("--actualizar" in sys.argv)
