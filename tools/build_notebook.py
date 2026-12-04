# -*- coding: utf-8 -*-
"""Builds solution/TsunamiPool.ipynb from the file solution/tsunamipool.py and executes it.

The code in the notebook cells is literally the code of tsunamipool.py (split into cells),
so both versions are always identical. The markdown cells (descriptions) are in Polish.
The notebook is executed in an IPython shell (in a working folder with a copy of seabed.png)
and the results are stored in the cells as their outputs.

Usage:  python build_notebook.py
"""
import base64
import filecmp
import glob
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOLUTION = os.path.join(HERE, "..", "solution")
SRC = open(os.path.join(SOLUTION, "tsunamipool.py"), encoding="utf-8").read()

BANNER = "# " + "-" * 75


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n")}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": text.strip("\n")}


def sections(src):
    """Splits tsunamipool.py into sections by the banners '# ---- / # Title / # ----'."""
    lines = src.split("\n")
    out, cur, title = [], [], None
    k = 0
    while k < len(lines):
        if lines[k] == BANNER and k + 2 < len(lines) and lines[k + 2] == BANNER:
            out.append((title, "\n".join(cur)))
            title, cur = lines[k + 1][2:], []
            k += 3
            continue
        cur.append(lines[k])
        k += 1
    out.append((title, "\n".join(cur)))
    return out


def code_cells(text):
    """Splits a section into cells: each function (a block separated by two blank lines) separately."""
    return [c for c in (b.strip("\n") for b in text.split("\n\n\n")) if c.strip()]


sec = dict((t, s) for t, s in sections(SRC))
header = sec[None]
doc_start = header.index('"""')
imports = header[header.index('"""', doc_start + 3) + 3:]       # everything after the module docstring
main = code_cells(sec["Simulation"])
assert main[-1].startswith('if __name__ == "__main__":')
# in the notebook the main block without 'if __name__' (like the last cell of the base code)
run_cell = "\n".join(l[4:] if l.startswith("    ") else l for l in main[-1].split("\n")[1:])

cells = [
    md(r"""
# TsunamiPool – fala tsunami z uwzględnieniem dna morskiego

Zmodyfikowana wersja notebooka `TsunamiPool.ipynb`. W kodzie bazowym rozwiązywane jest równanie fali nad płaskim dnem; tutaj dodano wpływ dna morskiego $z(x, y)$ – równanie (1) z rozdziału 6 artykułu
[Graph-grammar based algorithm for asteroid tsunami simulations](https://www.sciencedirect.com/science/article/pii/S1877750322002150):

$$\frac{\partial^2 u}{\partial t^2} - \nabla\cdot\big(g\,(u - z)\,\nabla u\big) = 0$$

gdzie $u$ – poziom powierzchni wody, $z$ – wysokość dna (batymetria), $g = 9{,}81\ \mathrm{m/s^2}$. Różnica $u - z$ to głębokość wody.

**Topografia dna jest czytana z pliku** `seabed.png` (bitmapa w skali szarości) – plik musi leżeć obok notebooka
(w Google Colab: panel *Pliki* → *Prześlij*). Notebook zapisuje kroki czasowe do `steps/step_XXXX.png` i animację do `animation.gif`.
"""),
    code(imports),
    md(r"""
## Dno morskie czytane z pliku

Jasność piksela bitmapy wyznacza wysokość dna: czarny → $z = 0$ (najgłębiej), biały → $z = z_{max}$ (najpłycej).
Wiersz bitmapy odpowiada indeksowi `i`, kolumna indeksowi `j` tablicy `u`, więc bitmapa ma tę samą orientację co obrazki z `plt.imshow(u)`.
Funkcja sprawdza, że dno nigdzie nie wystaje ponad poziom wody (brak wysp).
"""),
]
cells += [code(c) for c in code_cells(sec["Seabed read from a file"])]
cells.append(md(r"""
## Równanie fali z wpływem dna

Schemat jawny w czasie (z tłumieniem $C$), jak w kodzie bazowym:

$$u^{t} = u^{t-1} + C\,(u^{t-1} - u^{t-2}) + \Delta t^2\, g\, X, \qquad X = \nabla\cdot\big((u - z)\,\nabla u\big)$$

Po rozpisaniu dywergencji iloczynu:

$$X = \underbrace{\Big(\frac{\partial u}{\partial x} - \frac{\partial z}{\partial x}\Big)\frac{\partial u}{\partial x}}_{X_1}
 + \underbrace{(u - z)\,\frac{\partial^2 u}{\partial x^2}}_{X_2}
 + \underbrace{\Big(\frac{\partial u}{\partial y} - \frac{\partial z}{\partial y}\Big)\frac{\partial u}{\partial y}}_{X_3}
 + \underbrace{(u - z)\,\frac{\partial^2 u}{\partial y^2}}_{X_4}$$

Dla $z = 0$ wzór przechodzi w ten z kodu bazowego: $X = u_x^2 + u\,u_{xx} + u_y^2 + u\,u_{yy}$.
Pochodne przybliżane są różnicami centralnymi na siatce o kroku $h$.
"""))
cells += [code(c) for c in code_cells(sec["Wave equation with the seabed"])]
cells.append(md(r"""
## Rysowanie klatek: kroki czasowe (PNG) i animacja (GIF)

Kolory pokazują poziom wody (niebieski – dolina fali, szary – poziom spoczynkowy 2 m, czerwony – grzbiet), a cienkie szare linie to izolinie dna co 0,2 m.
"""))
cells += [code(c) for c in code_cells(sec["Drawing frames: time steps (PNG) and animation (GIF)"])]
cells.append(md(r"""
## Symulacja

Dno jest wczytywane z pliku w funkcji `wave_simulation` i przekazywane do każdego kroku czasowego.
Co 100 kroków zapisywany jest plik PNG, a co 20 kroków klatka animacji.
"""))
cells += [code(c) for c in main[:-1]]
cells.append(code(run_cell))
cells.append(md("## Bitmapa dna wczytana z pliku `seabed.png`"))
cells.append(code('''z = load_terrain("seabed.png", 128, 1.3)
plt.figure(figsize=(5.6, 4.6))
plt.imshow(z, cmap="gray")
plt.colorbar(label="seabed height z [m]")
plt.xlabel("j")
plt.ylabel("i")
plt.title("seabed.png: pixel brightness = seabed height")
plt.show()'''))
cells.append(md("## Zapisane kroki czasowe (`steps/step_XXXX.png`)"))
cells.append(code('''import glob
files = sorted(glob.glob("steps/step_*.png"))
fig, axes = plt.subplots(5, 4, figsize=(16, 16.4))
for ax, f in zip(axes.ravel(), files):
    ax.imshow(plt.imread(f))
    ax.axis("off")
plt.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0, hspace=0)
plt.show()'''))
cells.append(md("## Animacja (`animation.gif`)"))
cells.append(code('''from IPython.display import Image as show_gif
show_gif(filename="animation.gif")'''))


# ---------------------------------------------------------------------------------------------
# executing the cells in an IPython shell and collecting the outputs
# ---------------------------------------------------------------------------------------------
def execute(cells, workdir):
    from IPython.core.displaypub import DisplayPublisher
    from IPython.core.interactiveshell import InteractiveShell

    os.chdir(workdir)
    shell = InteractiveShell.instance()
    sink = []

    class Stream:
        encoding = "utf-8"

        def write(self, text):
            if not text:
                return 0
            if sink and sink[-1]["output_type"] == "stream":
                sink[-1]["text"] += text
            else:
                sink.append({"output_type": "stream", "name": "stdout", "text": text})
            return len(text)

        def flush(self):
            pass

        def isatty(self):
            return False

    def pack(data):
        out = {}
        for k, v in data.items():
            out[k] = base64.b64encode(v).decode("ascii") if isinstance(v, bytes) else v
        return out

    class Publisher(DisplayPublisher):
        def publish(self, data, metadata=None, source=None, *, transient=None, update=False, **kwargs):
            sink.append({"output_type": "display_data", "data": pack(data), "metadata": metadata or {}})

        def clear_output(self, wait=False):
            sink.clear()

    def result_hook(value=None):
        if value is None:
            return
        data, meta = shell.display_formatter.format(value)
        sink.append({"output_type": "execute_result", "data": pack(data), "metadata": meta,
                     "execution_count": shell.execution_count})

    shell.display_pub = Publisher(shell=shell)
    shell.display_trap.hook = result_hook
    shell.enable_gui = lambda gui=None: None      # outside Jupyter there is no GUI event loop
    shell.run_line_magic("matplotlib", "inline")

    old_stdout = sys.stdout
    try:
        for cell in cells:
            if cell["cell_type"] != "code":
                continue
            sink.clear()
            sys.stdout = Stream()
            number = shell.execution_count
            result = shell.run_cell(cell["source"], store_history=True)
            sys.stdout = old_stdout
            if not result.success:
                raise RuntimeError("the cell did not execute correctly:\n" + cell["source"][:300])
            cell["execution_count"] = number
            cell["outputs"] = [dict(o) for o in sink]
            print("  [%d] %-58s -> %s" % (number, cell["source"].split("\n")[0][:58],
                                          ", ".join(o["output_type"] for o in cell["outputs"]) or "-"))
    finally:
        sys.stdout = old_stdout


work = tempfile.mkdtemp(prefix="tsunami_nb_")
shutil.copy(os.path.join(SOLUTION, "seabed.png"), work)
print("executing the notebook in", work)
execute(cells, work)

nb = {
    "cells": cells,
    "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                 "language_info": {"name": "python"}},
    "nbformat": 4,
    "nbformat_minor": 4,
}
target = os.path.join(SOLUTION, "TsunamiPool.ipynb")
json.dump(nb, open(target, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", os.path.normpath(target), "(%.1f MB)" % (os.path.getsize(target) / 1e6))

# compare the files produced by the notebook with the files produced by tsunamipool.py
files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(work, "steps", "*.png")))
different = [p for p in files
             if not filecmp.cmp(os.path.join(work, "steps", p), os.path.join(SOLUTION, "steps", p), shallow=False)]
print("steps from the notebook: %d files, different from the script's files: %d" % (len(files), len(different)))
print("animation.gif identical:", filecmp.cmp(os.path.join(work, "animation.gif"),
                                              os.path.join(SOLUTION, "animation.gif"), shallow=False))
print("working folder:", work)
