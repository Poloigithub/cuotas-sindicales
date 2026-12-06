"""Estilo común de los gráficos (paleta de referencia validada, marcas finas)."""
import matplotlib as mpl
import matplotlib.pyplot as plt

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SEQ = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = ("#257de0", "#efefef", "#ec4647")
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
NOTA_RC = "Régimen fiscal común: no incluye País Vasco ni Navarra."


def aplicar():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "figure.facecolor": "white",
        "font.family": "sans-serif", "font.size": 10,
        "axes.edgecolor": GRID, "axes.labelcolor": TEXT2, "axes.titlesize": 12,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": TEXT,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": TEXT2, "ytick.color": TEXT2, "lines.linewidth": 2,
        "legend.frameon": False, "axes.prop_cycle": mpl.cycler(color=SERIES),
    })


def pie(fig, texto: str):
    """Fuente y nota metodológica al pie de la figura."""
    fig.text(0.01, 0.01, texto, fontsize=7.5, color=TEXT2, ha="left", va="bottom", wrap=True)


def guardar(fig, ruta_sin_ext):
    from pathlib import Path
    p = Path(ruta_sin_ext)
    p.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(p.with_suffix(".png"), bbox_inches="tight")
    fig.savefig(p.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)
