# -*- coding: utf-8 -*-
"""Builds the report solution/raport.pdf (the report text is in Polish).

The listings in the report are cut directly from the source files (the base code ../tsunamipool.py
and the modified code ../solution/tsunamipool.py), and the numbers in the text come from the files
results/verification.json and results/results_summary.json - the report always matches the current code.

Usage:  python build_report.py
"""
import ast
import json
import os

from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, SimpleDocTemplate, Spacer, Table, TableStyle)

from pdf_layout import *

AUTHOR = ""            # e.g. "Jan Kowalski, nr albumu 123456" - shown under the title

HERE = os.path.dirname(os.path.abspath(__file__))
SOLUTION = os.path.join(HERE, "..", "solution")
BASE = os.path.join(HERE, "..", "tsunamipool.py")
NEW = os.path.join(SOLUTION, "tsunamipool.py")
FIGURES = os.path.join(HERE, "figures")
VER = json.load(open(os.path.join(HERE, "results", "verification.json")))
SUM = json.load(open(os.path.join(HERE, "results", "results_summary.json")))

WIDTH = A4[0] - 4 * cm          # width of the text column


# ---------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------
def num(x, n=2):
    """Number with a decimal comma."""
    return ("%.*f" % (n, x)).replace(".", ",")


def source(path):
    return open(path, encoding="utf-8").read()


def function_source(path, name):
    src = source(path)
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return "\n".join(src.split("\n")[node.lineno - 1:node.end_lineno])
    raise KeyError(name)


def fragment_between(path, start_text, end_function):
    """File fragment from the line starting with 'start_text' to the end of the function 'end_function'."""
    src = source(path)
    lines = src.split("\n")
    start = next(k for k, l in enumerate(lines) if l.startswith(start_text))
    end = next(n.end_lineno for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == end_function)
    return "\n".join(lines[start:end])


def figure(name, width, caption, folder=FIGURES):
    path = os.path.join(folder, name)
    w, h = PILImage.open(path).size
    return KeepTogether([Image(path, width, width * h / w), P(caption, CAPTION)])


def table(data, col_widths, header_row=True, pad=3.4):
    t = Table(data, colWidths=col_widths, repeatRows=1 if header_row else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), pad), ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, INK2), ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK2),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, HAIR),
    ]
    if header_row:
        style.append(("LINEBELOW", (0, 0), (-1, 0), 0.6, INK2))
    t.setStyle(TableStyle(style))
    return t


def bullets(items):
    return [P(text, BULLET.clone("b", bulletText="•")) for text in items]


def code_cell(s):
    """Code in a table cell."""
    return P(s.replace("&", "&amp;").replace("<", "&lt;").replace(" ", " "), CELL_CODE)


# variables and symbols used in the text
u, z, H, c, g, h, t, x, y, C, X, i_, j_, r = ("<i>%s</i>" % s for s in "u z H c g h t x y C X i j r".split())
NB = " "
dt = "Δ" + t
uz = nobreak(f"{u} − {z}")
X1, X2, X3, X4 = (X + sub(k) for k in "1234")
ux = "∂%s/∂%s" % (u, x)
m2 = "m/s" + sup("2")
m3 = "m" + sup("3")

story = []
A = story.append
E = story.extend

# =============================================================================================
# report header
# =============================================================================================
A(P("Symulacja tsunami<br/>z uwzględnieniem dna morskiego", TITLE))
A(P("Modyfikacja kodu TsunamiPool – wpływ topografii dna na zachowanie fali", SUBTITLE))
if AUTHOR:
    A(P(AUTHOR, META))
A(Spacer(1, 4))
rule = Table([[""]], colWidths=[WIDTH], rowHeights=[2])
rule.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 1.2, INK)]))
A(rule)

# =============================================================================================
A(P("1. Zakres pracy", H1))
A(P(f"""Kod bazowy {code("tsunamipool.py")} (notebook {code("TsunamiPool.ipynb")}) symuluje falę wzbudzoną w basenie
10{NB}m{NB}×{NB}10{NB}m o płaskim dnie i głębokości 2{NB}m. Celem pracy było dodanie do tego kodu wpływu dna morskiego
na zachowanie fali, przy czym topografia dna ma być czytana z pliku. Zgodnie z treścią zadania zmieniono samo dno –
bez wysp wystających ponad poziom wody. Poniżej zestawiono, gdzie znajdują się poszczególne elementy rozwiązania."""))

rows = [[P("Punkt zadania", CELL_HEAD), P("Gdzie w rozwiązaniu", CELL_HEAD)]]
for a_, b_ in [
    ("1. Zmodyfikowany kod", f"""{code("tsunamipool.py")} oraz {code("TsunamiPool.ipynb")} (ten sam kod; notebook zawiera wyniki uruchomienia)"""),
    ("2. Zmodyfikowane fragmenty kodu z opisem", "rozdział 3 raportu"),
    ("3. Wzór na falę z wpływem dna i jego przełożenie na kod", "rozdział 2 raportu"),
    ("4. Bitmapa dna morskiego", f"""plik {code("seabed.png")}; rozdział 4 raportu"""),
    ("5. Animacje z symulacji", f"""{code("animation.gif")}, dodatkowo {code("animation_comparison.gif")} i {code("animation_3d.gif")}; rozdział 5.3"""),
    ("6. Pliki PNG z krokami czasowymi", f"""katalog {code("steps/")} (20 plików {code("step_0000.png")} … {code("step_1900.png")}); rozdział 5.1"""),
]:
    rows.append([P(a_, CELL), P(b_, CELL)])
A(table(rows, [6.6 * cm, WIDTH - 6.6 * cm]))
A(Spacer(1, 7))

shelf_pt = SUM["points"]["shelf"]
A(P("Najważniejsze wyniki:", BODY_L))
E(bullets([
    f"""Dno wchodzi do równania przez głębokość wody {uz}. W kodzie zmienia się jedna funkcja licząca falę
    ({code("calculate_wave")}): w składnikach z drugą pochodną poziom wody {u} zastępuje głębokość {uz},
    a w składnikach z pierwszą pochodną pojawia się nachylenie dna.""",
    f"""Dno jest czytane z bitmapy {code("seabed.png")} (128{NB}×{NB}128 pikseli, skala szarości: czarny – najgłębiej,
    biały – najpłycej); zawiera szelf, górę podwodną i ławicę.""",
    f"""Nad płyciznami fala zwalnia i rośnie. Na szelfie pierwszy grzbiet dociera do punktu kontrolnego po
    {num(shelf_pt["seabed_t"])}{NB}s zamiast po {num(shelf_pt["flat_t"])}{NB}s i jest o {round(100 * (shelf_pt["amplitude_ratio"] - 1))}% wyższy
    niż nad płaskim dnem; tam, gdzie dno pozostało płaskie, fala się nie zmienia.""",
    f"""Poprawność sprawdzono testami (rozdz. 6): między innymi prędkość fali zgadza się z {nobreak(f"√({g}{H})")} z dokładnością
    do 0,5%, a wzrost amplitudy na płyciźnie – z prawem Greena ({num(VER["T4"][1]["ratio_new"])} wobec {num(VER["T4_green"])}).""",
]))

# =============================================================================================
E(heading("2. Wzór na falę z wpływem dna i jego przełożenie na kod", H1, 105))
A(P("2.1. Równanie", H2))
A(P(f"""W rozdziale 6 artykułu [1] propagację tsunami opisuje nieliniowe równanie falowe – wzór (1) artykułu:"""))
A(Formula(r"\dfrac{\partial^2 u}{\partial t^2} \,-\, \nabla\cdot\left(g\,(u - z)\,\nabla u\right) \;=\; 0", number=1, size=12.5))
A(P(f"""gdzie {nobreak(f"{u}({x}, {y}, {t})")} jest poziomem powierzchni wody, {nobreak(f"{z}({x}, {y})")} – topografią terenu i dna
(batymetrią), a {nobreak(f"{g} = 9,81 {m2}")} – przyspieszeniem ziemskim. Obie wysokości mierzone są od tego samego poziomu
odniesienia (tutaj: od płaskiego dna basenu), więc różnica {nobreak(f"{H} = {u} − {z}")} jest lokalną głębokością wody.
Kod bazowy rozwiązuje to samo równanie dla {nobreak(f"{z} = 0")} – parametr {z} jest jedyną różnicą."""))
A(P(f"""Równanie (1) jest równaniem falowym, w którym prędkość fali zależy od głębokości:
{nobreak(f"{c} = √({g}{H})")}. Dno wpływa więc na falę na dwa sposoby. Po pierwsze, nad płycizną fala zwalnia,
przez co jej czoło zagina się w stronę płytszej wody (refrakcja). Po drugie, wolniejsza fala się spiętrza – jej amplituda
rośnie; przy łagodnych zmianach głębokości w przybliżeniu jak {H}{sup("−1/4")} (prawo Greena). Oba efekty widać
w wynikach (rozdz. 5) i oba sprawdzono ilościowo (rozdz. 6)."""))

E(heading("2.2. Dyskretyzacja w czasie", H2))
A(P(f"""Tak jak w artykule (wzory (2), (3) i (5)), drugą pochodną po czasie zastępuje iloraz różnicowy,
a człon przestrzenny liczony jest ze stanu z poprzedniego kroku (schemat jawny). Po uwzględnieniu stałej tłumienia {C}
nowy stan wynosi:"""))
A(Formula(r"u^{t} \;=\; u^{t-1} \,+\, C\left(u^{t-1} - u^{t-2}\right) \,+\, \Delta t^{2}\, g\, X, \qquad\quad "
          r"X \;=\; \nabla\cdot\left(\left(u^{t-1} - z\right)\nabla u^{t-1}\right)", number=2, size=12.5))
A(P(f"""Jest to ostatnia instrukcja funkcji {code("calculate_wave")} – krok czasowy {dt} nosi w kodzie nazwę {code("t")}:""", BODY_L))
A(CodeBlock.new_code("val = u_t_1[i, j] + C * (u_t_1[i, j] - u_t_2[i, j]) + g * (t**2) * X"))

E(heading("2.3. Dyskretyzacja w przestrzeni", H2))
A(P(f"""Wyrażenie {X} rozpisujemy ze wzoru na pochodną iloczynu:"""))
A(Formula(r"X \;=\; \nabla\cdot\left((u - z)\,\nabla u\right) \;=\; \nabla (u - z)\cdot\nabla u \,+\, (u - z)\,\nabla^{2} u"
          r" \;=\; X_1 + X_2 + X_3 + X_4", number=3, size=12.5))
A(Formula(r"X_1 = \left(\dfrac{\partial u}{\partial x} - \dfrac{\partial z}{\partial x}\right)\dfrac{\partial u}{\partial x},\qquad "
          r"X_2 = (u - z)\,\dfrac{\partial^2 u}{\partial x^2},\qquad "
          r"X_3 = \left(\dfrac{\partial u}{\partial y} - \dfrac{\partial z}{\partial y}\right)\dfrac{\partial u}{\partial y},\qquad "
          r"X_4 = (u - z)\,\dfrac{\partial^2 u}{\partial y^2}", number=4, size=11.6))
A(P(f"""Dla {nobreak(f"{z} = 0")} składniki te przechodzą w {nobreak(f"({ux}){sup('2')}")}, {nobreak(f"{u}·∂{sup('2')}{u}/∂{x}{sup('2')}")},
{nobreak(f"(∂{u}/∂{y}){sup('2')}")} i {nobreak(f"{u}·∂{sup('2')}{u}/∂{y}{sup('2')}")}, czyli dokładnie w cztery składniki
{nobreak(code("X_1") + " … " + code("X_4"))} kodu bazowego. Dno zmienia każdy z nich w prosty sposób: w {X2} i {X4} poziom wody {u}
zostaje zastąpiony głębokością {uz}, a w {X1} i {X3} jedna z pochodnych powierzchni wody zostaje pomniejszona
o nachylenie dna."""))
A(P(f"""Pochodne przybliżamy różnicami centralnymi na siatce o kroku {nobreak(f"{h} = 10/" + code("size"))}
(indeks {i_} odpowiada kierunkowi {x}, indeks {j_} – kierunkowi {y}):"""))
A(Formula(r"\dfrac{\partial u}{\partial x} \approx \dfrac{u_{i+1,j} - u_{i-1,j}}{2h},\qquad\quad "
          r"\dfrac{\partial z}{\partial x} \approx \dfrac{z_{i+1,j} - z_{i-1,j}}{2h},\qquad\quad "
          r"\dfrac{\partial^2 u}{\partial x^2} \approx \dfrac{u_{i+1,j} - 2u_{i,j} + u_{i-1,j}}{h^2}", number=5, size=11.6))
A(P(f"""i analogicznie w kierunku {y} (różnice po indeksie {j_})."""))

E(heading("2.4. Przełożenie wzoru na kod", H2, 170))
A(P(f"""Tabela 1 zestawia wielkości ze wzorów (2)–(5) z odpowiadającymi im instrukcjami funkcji {code("calculate_wave")}."""))
table1 = [[P("Wzór", CELL_HEAD), P("Kod", CELL_HEAD)],
          [MathCell(r"u^{t-1},\;\; u^{t-2}"), code_cell("u_t_1, u_t_2")],
          [MathCell(r"z"), [code_cell("z"), P("tablica wysokości dna wczytana z pliku", CELL_SANS)]],
          [MathCell(r"\Delta t,\;\; h"), code_cell("t,   h = 10/u_t_1.shape[0]")],
          [MathCell(r"\dfrac{\partial u}{\partial x},\;\; \dfrac{\partial u}{\partial y}"),
           [code_cell("du_dx = (u_t_1[i+1, j] - u_t_1[i-1, j]) / (2*h)"),
            code_cell("du_dy = (u_t_1[i, j+1] - u_t_1[i, j-1]) / (2*h)")]],
          [MathCell(r"\dfrac{\partial z}{\partial x},\;\; \dfrac{\partial z}{\partial y}"),
           [code_cell("dz_dx = (z[i+1, j] - z[i-1, j]) / (2*h)"), code_cell("dz_dy = (z[i, j+1] - z[i, j-1]) / (2*h)")]],
          [MathCell(r"H = u - z"), code_cell("H = u_t_1[i, j] - z[i, j]")],
          [MathCell(r"X_1 = \left(\dfrac{\partial u}{\partial x} - \dfrac{\partial z}{\partial x}\right)\dfrac{\partial u}{\partial x}"),
           code_cell("X_1 = (du_dx - dz_dx) * du_dx")],
          [MathCell(r"X_2 = (u - z)\,\dfrac{\partial^2 u}{\partial x^2}"),
           code_cell("X_2 = H * ((u_t_1[i+1, j]-2*u_t_1[i, j]+ u_t_1[i-1, j]) / h**2)")],
          [MathCell(r"X_3 = \left(\dfrac{\partial u}{\partial y} - \dfrac{\partial z}{\partial y}\right)\dfrac{\partial u}{\partial y}"),
           code_cell("X_3 = (du_dy - dz_dy) * du_dy")],
          [MathCell(r"X_4 = (u - z)\,\dfrac{\partial^2 u}{\partial y^2}"),
           code_cell("X_4 = H * ((u_t_1[i, j+1]-2*u_t_1[i, j]+ u_t_1[i, j-1]) / h**2)")],
          [[MathCell(r"u^{t}"), P("nowy stan, wzór (2)", CELL_SANS)],
           code_cell("val = u_t_1[i, j] + C * (u_t_1[i, j] - u_t_2[i, j]) + g * (t**2) * X")],
          ]
A(CondPageBreak(190))
A(P("Tabela 1. Wielkości ze wzorów i odpowiadający im kod.", LISTING_TITLE))
A(table(table1, [5.0 * cm, WIDTH - 5.0 * cm], pad=3.0))
A(Spacer(1, 7))
A(P(f"""Na brzegu basenu kod bazowy utrzymuje stały poziom {nobreak(f"{u} = 2")} (tablica {code("u_new")} jest wypełniana
wartością 2, a aktualizowane są tylko węzły wewnętrzne) – tego nie zmieniano."""))

# =============================================================================================
E(heading("3. Zmodyfikowane fragmenty kodu", H1, 150))
A(P(f"""Zmiany obejmują cztery miejsca: wczytanie dna z pliku (nowa funkcja), równanie fali ({code("calculate_wave")}),
przekazanie dna do kroku czasowego ({code("wave_step")}) oraz pętlę symulacji z zapisem wyników ({code("wave_simulation")}).
Funkcja {code("create_board")} (warunek początkowy) pozostała bez zmian."""))

E(heading("3.1. Dno czytane z pliku – nowa funkcja load_terrain", H2, 130))
A(CodeBlock.new_code(function_source(NEW, "load_terrain"), title="Listing 1. Nowa funkcja <b>load_terrain</b>."))
E(bullets([
    f"""{code('Image.open(path).convert("L")')} – plik graficzny w dowolnym formacie zostaje zamieniony na skalę szarości 0–255;""",
    f"""jeśli bitmapa ma inną rozdzielczość niż siatka obliczeniowa, jest do niej przeskalowywana – nie musi mieć
    128{NB}×{NB}128 pikseli;""",
    f"""jasność piksela przeliczana jest liniowo na wysokość dna: {nobreak(f"{z} = jasność / 255 · " + code("z_max"))}
    (czarny: {nobreak(f"{z} = 0")}, biały: {nobreak(f"{z} = " + code("z_max"))});""",
    f"""warunek {code("z.max() >= water_lvl")} zatrzymuje program, gdyby dno wystawało ponad wodę – zadanie nie obejmuje wysp.""",
]))

E(heading("3.2. Równanie z dnem – funkcja calculate_wave", H2, 130))
A(CodeBlock.changes(function_source(BASE, "calculate_wave"), function_source(NEW, "calculate_wave"),
                    title="Listing 2. Funkcja <b>calculate_wave</b> – zmiany względem kodu bazowego."))
A(P(f"""Funkcja dostaje nowy argument {code("z")} – tablicę wysokości dna. Najpierw liczone są pierwsze pochodne powierzchni
wody ({code("du_dx")}, {code("du_dy")}) i dna ({code("dz_dx")}, {code("dz_dy")}) oraz głębokość {code("H")} w węźle
{nobreak(f"({i_}, {j_})")}, a następnie składniki {nobreak(code("X_1") + " … " + code("X_4"))} według wzoru (4). Sumowanie składników
i wzór (2) na nowy stan pozostały bez zmian."""))

E(heading("3.3. Przekazanie dna do kroku czasowego – funkcja wave_step", H2, 130))
A(CodeBlock.changes(function_source(BASE, "wave_step"), function_source(NEW, "wave_step"),
                    title="Listing 3. Funkcja <b>wave_step</b> – zmiany względem kodu bazowego."))
A(P(f"""Funkcja {code("wave_step")} przyjmuje tablicę {code("z")} i przekazuje ją do {code("calculate_wave")}.
Poza tym jest bez zmian: pętla po węzłach wewnętrznych, na brzegu stała wartość 2."""))

E(heading("3.4. Rysowanie klatek – nowe funkcje pomocnicze", H2, 130))
A(P(f"""Te funkcje służą tylko do zapisu wyników: {code("draw_frame")} rysuje jeden krok czasowy (poziom wody i izolinie dna),
{code("gif_palette")} i {code("figure_to_image")} zamieniają rysunki na klatki animacji GIF, a {code("show_frame")} odświeża podgląd
w notebooku."""))
A(CodeBlock.new_code(fragment_between(NEW, "# blue = wave trough", "show_frame"),
                     title="Listing 4. Mapa barw i nowe funkcje <b>draw_frame</b>, <b>gif_palette</b>, <b>figure_to_image</b>, <b>show_frame</b>."))

E(heading("3.5. Symulacja: wczytanie dna, zapis kroków PNG i animacji – funkcja wave_simulation", H2, 130))
A(CodeBlock.changes(function_source(BASE, "wave_simulation"), function_source(NEW, "wave_simulation"),
                    title="Listing 5. Funkcja <b>wave_simulation</b> – zmiany względem kodu bazowego."))
new_lines = source(NEW).split("\n")
k0 = next(k for k, l in enumerate(new_lines) if l.strip().startswith("b = wave_simulation("))
call_new = "\n".join(l[4:] for l in new_lines[k0:k0 + 2])
call_old = next(l for l in source(BASE).split("\n") if l.startswith("b = wave_simulation("))
A(CodeBlock.changes(call_old, call_new, title="Listing 6. Wywołanie symulacji."))
E(bullets([
    f"""dno jest wczytywane raz, przed pętlą ({code("z = load_terrain(...)")}), i przekazywane do każdego wywołania
    {code("wave_step")};""",
    f"""co {nobreak(code("png_every") + " = 100")} kroków zapisywany jest plik {code("steps/step_XXXX.png")} (numer w nazwie to liczba
    wykonanych kroków, czyli czas {nobreak(f"{t} = numer · {dt}")}), a co {nobreak(code("gif_every") + " = 20")} kroków – klatka animacji;
    po pętli klatki trafiają do pliku {code("animation.gif")};""",
    f"""nowe parametry funkcji: {code("terrain_file")} (plik z dnem), {code("z_max")} (wysokość dna odpowiadająca białemu
    pikselowi) oraz {code("out_dir")}, {code("png_every")}, {code("gif_every")}, {code("gif_file")} (zapis wyników);""",
    f"""w wywołaniu liczbę iteracji zwiększono z 1000 do 2000 ({nobreak("2 s")} symulacji – tyle, ile w eksperymencie z rozdz. 7
    artykułu), bo nad płycizną fala biegnie wolniej i potrzebuje więcej czasu, by dojść do ściany; pozostałe parametry
    (siatka 128{NB}×{NB}128, {nobreak(f"{dt} = 0,001 s")}, {nobreak(f"{C} = 0,999")}) są bez zmian. W pliku {code(".py")} wywołanie
    umieszczono w bloku {code('if __name__ == "__main__":')}, aby funkcje symulacji można było importować z innych skryptów.""",
]))

# =============================================================================================
E(heading("4. Bitmapa dna morskiego", H1, 150))
SB = SUM["seabed"]
A(P(f"""Dno zapisane jest w pliku {code("seabed.png")}: 128{NB}×{NB}128 pikseli, 8-bitowa skala szarości (rys. 1a). Jeden piksel
odpowiada jednemu węzłowi siatki obliczeniowej ({nobreak(f"{h} = 10 m / 128 ≈ 7,8 cm")}). Kolor czarny oznacza {nobreak(f"{z} = 0")}
(pełna głębokość {nobreak("2 m")}), biały – {nobreak(f"{z} = {num(SB['z_max'], 1)} m")}. Dno składa się z trzech form; wszystkie leżą
pod powierzchnią wody (brak wysp):"""))
E(bullets([
    f"""<b>szelf</b> (płycizna) wzdłuż prawego brzegu: dno podnosi się łagodnie do {nobreak(num(SB["shelf"]) + " m")}
    (głębokość {nobreak(num(2 - SB["shelf"]) + " m")}), a krawędź szelfu jest falista;""",
    f"""<b>góra podwodna</b> w lewej górnej części basenu: wysokość {nobreak(num(SB["seamount"], 1) + " m")}, promień ok. {nobreak("1 m")}
    (głębokość nad szczytem {nobreak(num(2 - SB["seamount"], 1) + " m")});""",
    f"""<b>ławica</b> – podłużne wzniesienie w lewej dolnej części: wysokość {nobreak(num(SB["bank"], 1) + " m")}
    (głębokość {nobreak(num(2 - SB["bank"], 1) + " m")}).""",
]))
A(P(f"""Fala wzbudzana jest w środku basenu (znak + na rys. 1a), więc w drodze do ścian przechodzi nad każdą z tych form.
W kierunku lewej ściany (wzdłuż wiersza {nobreak(f"{i_} = 64")}) dno jest płaskie, co daje naturalny punkt odniesienia.
Bitmapę wygenerowano skryptem {code("generate_seabed.py")}, ale program wczyta dowolny
obraz – dno można na przykład narysować w programie graficznym."""))

path_a, path_b = os.path.join(FIGURES, "seabed_bitmap.png"), os.path.join(FIGURES, "seabed_3d.png")
wa, ha = PILImage.open(path_a).size
wb, hb = PILImage.open(path_b).size
panel_h = 6.6 * cm
sa, sb = panel_h * wa / ha, panel_h * wb / hb
if sa + sb > WIDTH - 6:
    sb = WIDTH - 6 - sa
panels = Table([[Image(path_a, sa, panel_h), Image(path_b, sb, sb * hb / wb)],
                [P("(a) bitmapa <b>seabed.png</b> w powiększeniu, bez wygładzania", FRAME_LABEL),
                 P("(b) to samo dno w widoku 3D, pod spokojną wodą (poziom 2 m)", FRAME_LABEL)]],
               colWidths=[sa + 6, WIDTH - sa - 6])
panels.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                            ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
A(KeepTogether([panels, P(f"""<b>Rys. 1.</b> Dno morskie użyte w symulacji. Jasność piksela bitmapy to wysokość dna nad płaskim
dnem basenu: czarny = 0{NB}m, biały = 1,3{NB}m. Wiersz bitmapy odpowiada indeksowi i, kolumna indeksowi j – tak samo
jak na rysunkach kroków czasowych.""", CAPTION)]))

# =============================================================================================
E(heading("5. Wyniki symulacji", H1, 150))
A(P(f"""Symulację wykonano dla dna z rys. 1 na siatce 128{NB}×{NB}128, z krokiem {nobreak(f"{dt} = 0,001 s")} i tłumieniem
{nobreak(f"{C} = 0,999")}, przez 2000 kroków ({nobreak("2 s")}). Warunek początkowy jest taki jak w kodzie bazowym:
{nobreak(f"{u}{sub('0')} = 2 + 2·exp(−{r}{sup('2')})")}, czyli górka wody o wysokości {nobreak("2 m")} w środku basenu, bez prędkości
początkowej. Obliczenia trwają około minuty."""))

TIMELINE = [
    f"""<b>{nobreak(f"{t} = 0–0,3 s")}:</b> górka wody zapada się i powstaje kolista fala, a w miejscu górki tworzy się dolina
    (kolor niebieski);""",
    f"""<b>{nobreak(f"{t} ≈ 0,5–0,6 s")}:</b> czoło fali dociera do góry podwodnej, ławicy i krawędzi szelfu; nad płyciznami fala
    zwalnia i rośnie (ciemniejsza czerwień);""",
    f"""<b>{nobreak(f"{t} ≈ 0,7–0,9 s")}:</b> pierścień przestaje być kołem – nad szelfem (prawa strona) czoło fali jest wyraźnie
    opóźnione i wyższe, a za górą podwodną fala jest skupiona (plama w lewym górnym rogu);""",
    f"""<b>{nobreak(f"{t} ≥ 1,0 s")}:</b> fala odbija się od ścian. Kod bazowy utrzymuje na brzegu stały poziom {nobreak(f"{u} = 2")},
    więc fala wraca z odwróconym znakiem – jako dolina (niebieskie pasma). Nad szelfem fala odbita jest węższa i głębsza
    niż przy pozostałych ścianach.""",
]

E(heading("5.1. Kroki czasowe (pliki PNG)", H2, 120))
A(P(f"""Program zapisuje stan co 100 kroków do katalogu {code("steps/")} – łącznie 20 plików; wszystkie pokazano na rys. 2.
Przebieg zjawiska:"""))
E(bullets(TIMELINE))

step_files = sorted(p_ for p_ in os.listdir(os.path.join(SOLUTION, "steps")) if p_.endswith(".png"))
assert len(step_files) == 20
cols = 4
cell_w = WIDTH / cols
grid_cells = []
for p_ in step_files:
    n = int(p_[5:9])
    grid_cells.append([Image(os.path.join(SOLUTION, "steps", p_), cell_w - 5, (cell_w - 5) * 520 / 640),
                       P(f"{p_} · t = {num(n * 0.001, 1)} s", FRAME_LABEL)])
grid = Table([grid_cells[k:k + cols] for k in range(0, len(grid_cells), cols)], colWidths=[cell_w] * cols)
grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                          ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                          ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
A(KeepTogether([grid, P(f"""<b>Rys. 2.</b> Kroki czasowe zapisane przez program (pliki {code("steps/step_XXXX.png")}, co 100 kroków).
Kolor: poziom wody u w skali 2 ± 0,5{NB}m (niebieski – dolina, czerwony – grzbiet); cienkie linie: izolinie dna co 0,2{NB}m.""", CAPTION)]))

E(heading("5.2. Porównanie z płaskim dnem", H2, 120))
A(P(f"""Aby oddzielić wpływ dna od pozostałych zjawisk, tę samą symulację powtórzono dla płaskiego dna ({nobreak(f"{z} = 0")},
czyli czarnej bitmapy). Rys. 3 zestawia oba przypadki w tych samych chwilach, a tabela 2 podaje czas dojścia i wysokość
pierwszego grzbietu w sześciu punktach kontrolnych."""))
A(figure("comparison.png", WIDTH, f"""<b>Rys. 3.</b> Ta sama fala nad płaskim dnem (górny rząd, jak w kodzie bazowym) i nad dnem
wczytanym z pliku (dolny rząd). Nad płaskim dnem fala jest symetryczna; dno z pliku opóźnia ją i wzmacnia nad szelfem,
górą podwodną i ławicą."""))

points = SUM["points"]
table2 = [[P("Punkt kontrolny (i, j)", CELL_HEAD), P("Głębokość<br/>w spoczynku", CELL_HEAD),
           P("Czas dojścia [s]<br/>płaskie → z pliku", CELL_HEAD),
           P("Wysokość grzbietu [m]<br/>płaskie → z pliku", CELL_HEAD), P("Zmiana<br/>wysokości", CELL_HEAD)]]
for key, label in (("shelf_edge", "krawędź szelfu"), ("shelf", "szelf przy prawej ścianie"), ("seamount_top", "szczyt góry podwodnej"),
                   ("behind_seamount", "za górą podwodną"), ("bank_ridge", "grzbiet ławicy"), ("left_side", "lewa strona, płaskie dno")):
    q = points[key]
    change = round(100 * (q["amplitude_ratio"] - 1))
    table2.append([P(f"""{label} ({q["i"]}, {q["j"]})""", CELL), P(f"""{num(2 - q["z"])} m""", CELL),
                   P(f"""{num(q["flat_t"])} → {num(q["seabed_t"])}""", CELL),
                   P(f"""{num(q["flat_u"] - 2)} → {num(q["seabed_u"] - 2)}""", CELL),
                   P(("+%d%%" % change) if change > 0 else ("%d%%" % change).replace("-", "−"), CELL)])
A(CondPageBreak(200))
A(P("Tabela 2. Pierwszy grzbiet fali w punktach kontrolnych: czas dojścia i wysokość ponad poziom spoczynkowy 2 m "
    "(płaskie dno → dno z pliku).", LISTING_TITLE))
A(table(table2, [5.7 * cm, 2.4 * cm, 3.4 * cm, 3.5 * cm, WIDTH - 15.0 * cm]))
A(Spacer(1, 7))
A(P(f"""Nad każdą płycizną fala przychodzi później i jest wyższa. Największe opóźnienie
({nobreak(num(shelf_pt["seabed_t"] - shelf_pt["flat_t"]) + " s")}) występuje na szelfie, gdzie fala najdłużej biegnie po płytkiej wodzie;
największy wzrost wysokości widać za górą podwodną, gdzie załamane czoło fali się skupia. Po lewej stronie basenu, gdzie dno
jest płaskie, czas dojścia i wysokość fali są praktycznie takie same jak bez dna."""))
CS = SUM["cross_section"]
A(figure("cross_section.png", WIDTH, f"""<b>Rys. 4.</b> Przekrój przez środek basenu (wiersz i = 64) w chwili t = {num(CS["step"] * 0.001, 1)}{NB}s.
Po lewej stronie, nad płaskim dnem, obie krzywe prawie się pokrywają. Po prawej grzbiet nad szelfem jest wyższy
({num(CS["crest_seabed_u"])}{NB}m wobec {num(CS["crest_flat_u"])}{NB}m), bardziej stromy i znajduje się bliżej środka basenu
({num(CS["crest_seabed_x"], 1)}{NB}m wobec {num(CS["crest_flat_x"], 1)}{NB}m)."""))

E(heading("5.3. Animacje", H2, 120))
A(P("Do rozwiązania dołączono trzy animacje (pliki GIF, po 100 klatek – co 20 kroków czasowych):"))
E(bullets([
    f"""{code("animation.gif")} – widok z góry, zapisywany przez {code("tsunamipool.py")}; klatki są takimi samymi rysunkami
    jak kroki PNG;""",
    f"""{code("animation_comparison.gif")} – płaskie dno i dno z pliku obok siebie (jak na rys. 3);""",
    f"""{code("animation_3d.gif")} – widok 3D: półprzezroczysta powierzchnia wody nad dnem (rys. 5).""",
]))
A(P(f"""Dwie ostatnie tworzy skrypt {code("extra_animations.py")}, który nie zawiera własnej fizyki – korzysta z funkcji
symulacji importowanych z {code("tsunamipool.py")}."""))
frames3d = ["frame3d_0800.png", "frame3d_1500.png"]
wk, hk = PILImage.open(os.path.join(FIGURES, frames3d[0])).size
half_w = WIDTH / 2
row3d = Table([[Image(os.path.join(FIGURES, k), half_w - 4, (half_w - 4) * hk / wk) for k in frames3d]], colWidths=[half_w, half_w])
row3d.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
A(KeepTogether([row3d, P(f"""<b>Rys. 5.</b> Dwa kadry z animacji 3D ({code("animation_3d.gif")}): półprzezroczysta powierzchnia wody
nad dnem z pliku. Na przednich ścianach widać przekrój – wodę (niebieski) i grunt (brąz). Szelf znajduje się po prawej
stronie, ławica z przodu po lewej, góra podwodna w głębi.""", CAPTION)]))

# =============================================================================================
E(heading("6. Sprawdzenie poprawności", H1, 150))
A(P(f"""Modyfikację sprawdzono zestawem testów wykonanych osobnym skryptem. Testy 1 i 2 wykonuje bezpośrednio oddawany kod
(pętle po węzłach); pozostałe – jego zwektoryzowana kopia (te same wzory zapisane na całych tablicach), która po 60 krokach
różni się od oddawanego kodu o mniej niż {nobreak(f"10{sup('−14')} m")}. W testach 2 i 3 użyto fali płaskiej o małej amplitudzie
({nobreak("5–10 mm")}) i {nobreak(f"{C} = 1")}, aby wynik można było porównać ze wzorami teorii liniowej."""))

T3, T4, T6 = VER["T3"], VER["T4"], VER["T6"]
tests = [[P("Nr", CELL_HEAD), P("Co sprawdza test", CELL_HEAD), P("Wynik", CELL_HEAD)],
         [P("1", CELL), P(f"""„Jezioro w spoczynku”: płaska powierzchnia wody nad dnem z pliku""", CELL),
          P(f"""po 20 krokach {nobreak(f"max |{u} − 2| = " + ("0" if VER["T2_max_deviation"] == 0 else "%.1e" % VER["T2_max_deviation"]))} –
          samo dno nie wzbudza fali""", CELL)],
         [P("2", CELL), P(f"""Prędkość fali nad płaskim dnem podniesionym o {nobreak(f"{z}{sub('0')} = 0; 0,6; 1,2 m")}
          (głębokość {nobreak(f"{H} = 2,0; 1,4; 0,8 m")})""", CELL),
          P(f"""{nobreak(f"{num(T3[0]['v_measured'])}; {num(T3[1]['v_measured'])}; {num(T3[2]['v_measured'])} m/s")} wobec
          {nobreak(f"√({g}{H}) = {num(T3[0]['v_theory'])}; {num(T3[1]['v_theory'])}; {num(T3[2]['v_theory'])} m/s")} – różnica do
          {num(max(abs(q["error_pct"]) for q in T3), 1)}% (na siatce 256: do {num(max(abs(q["error_pct_256"]) for q in T3), 2)}%)""", CELL)],
         [P("3", CELL), P(f"""Wypłycanie: fala przechodzi z głębokości {nobreak("2,0 m")} na {nobreak("0,8 m")}; prawo Greena przewiduje
          wzrost amplitudy {nobreak(f"(2,0/0,8){sup('1/4')} = {num(VER['T4_green'], 3)}")} razy""", CELL),
          P(f"""wzrost {num(T4[0]["ratio_new"])} razy (siatka 128), {num(T4[1]["ratio_new"])} (256) i {num(T4[2]["ratio_new"])} (512)""", CELL)],
         [P("4", CELL), P(f"""Bilans objętości wody do {nobreak(f"{t} = 0,5 s")}, zanim fala dojdzie do ścian (objętość wzbudzonej górki:
          {nobreak(f"6,28 {m3}")})""", CELL),
          P(f"""ubytek {nobreak(num(-T6["seabed_new"]["500"]) + " " + m3)} ({num(-100 * T6["seabed_new"]["500"] / 6.2832, 1)}% objętości górki)""", CELL)],
         [P("5", CELL), P(f"""Głębokość wody {uz} w całej symulacji z rozdz. 5""", CELL),
          P(f"""minimum {nobreak(num(VER["T7_min_depth"]) + " m &gt; 0")} – dno nigdzie się nie wynurza""", CELL)],
         ]
A(CondPageBreak(200))
A(P("Tabela 3. Testy poprawności i ich wyniki.", LISTING_TITLE))
A(table(tests, [0.9 * cm, 6.9 * cm, WIDTH - 7.8 * cm]))
A(Spacer(1, 7))
GL = SUM["green_law"]
A(P(f"""Najbardziej czuły na poprawność członów z nachyleniem dna ({X1}, {X3}) jest test 3, pokazany na rys. 6.
Fala o amplitudzie {nobreak(num(GL["A_in_mm"]) + " mm")} po wejściu na płyciznę ma {nobreak(num(GL["A_new_mm"]) + " mm")}, a prawo Greena daje
{nobreak(num(GL["green_mm"]) + " mm")}."""))
A(figure("green_law.png", WIDTH, f"""<b>Rys. 6.</b> Test wypłycania (siatka 256): fala płaska biegnie w prawo i wchodzi łagodną rampą z głębokości
2,0{NB}m na 0,8{NB}m. Szara krzywa – fala wejściowa; niebieska – ta sama fala po wejściu na płyciznę."""))

# =============================================================================================
E(heading("7. Pliki rozwiązania i uruchomienie", H1, 200))
files_table = [[P("Plik", CELL_HEAD), P("Zawartość", CELL_HEAD)]]
for a_, b_ in [
    ("tsunamipool.py", "zmodyfikowany kod symulacji (wersja skryptowa)"),
    ("TsunamiPool.ipynb", "ten sam kod jako notebook, z wynikami uruchomienia"),
    ("seabed.png", "bitmapa dna morskiego – dane wejściowe programu"),
    ("generate_seabed.py", "skrypt, którym wygenerowano bitmapę dna"),
    ("steps/step_0000.png … step_1900.png", "kroki czasowe, 20 plików PNG (co 100 kroków)"),
    ("animation.gif", "animacja z symulacji (widok z góry)"),
    ("animation_comparison.gif, animation_3d.gif", "animacje dodatkowe: porównanie z płaskim dnem, widok 3D"),
    ("extra_animations.py", "skrypt tworzący animacje dodatkowe"),
    ("raport.pdf", "niniejszy raport"),
]:
    files_table.append([code_cell(a_), P(b_, CELL)])
A(table(files_table, [7.2 * cm, WIDTH - 7.2 * cm]))
A(Spacer(1, 7))
A(P(f"""Uruchomienie: {code("python tsunamipool.py")} w katalogu zawierającym plik {code("seabed.png")} (około minuty); program tworzy
katalog {code("steps/")} i plik {code("animation.gif")}. Wymagane biblioteki: {code("numpy")}, {code("matplotlib")}, {code("pillow")}
oraz {code("pandas")} (importowany w kodzie bazowym). Notebook uruchamia się tak samo – w Google Colab trzeba wcześniej
przesłać plik {code("seabed.png")}."""))

E(heading("Literatura", H1, 90))
A(P(f"""[1] P. Maczuga, A. Oliver-Serra, A. Paszyńska, E. Valseth, M. Paszyński, <i>Graph-grammar based algorithm for asteroid
tsunami simulations</i>, Journal of Computational Science 64 (2022) 101856,
https://www.sciencedirect.com/science/article/pii/S1877750322002150 (rozdział 6: równanie (1) i schemat (2)–(5)).""", BODY_L))


# ---------------------------------------------------------------------------------------------
# footer with the page number
# ---------------------------------------------------------------------------------------------
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._pages)
        for state in self._pages:
            self.__dict__.update(state)
            self.setFont("Sans", 8)
            self.setFillColor(MUTED)
            self.drawString(2 * cm, 1.15 * cm, "Symulacja tsunami z uwzględnieniem dna morskiego")
            self.drawRightString(A4[0] - 2 * cm, 1.15 * cm, "%d / %d" % (self._pageNumber, n))
            super().showPage()
        super().save()


target = os.path.join(SOLUTION, "raport.pdf")
doc = SimpleDocTemplate(target, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.9 * cm, bottomMargin=2.1 * cm,
                        title="Symulacja tsunami z uwzględnieniem dna morskiego", author=AUTHOR,
                        subject="Modyfikacja kodu TsunamiPool - wpływ dna morskiego na falę")
doc.build(story, canvasmaker=NumberedCanvas)
print("saved", os.path.normpath(target), "(%.1f MB)" % (os.path.getsize(target) / 1e6))
