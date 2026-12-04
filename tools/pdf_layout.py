# -*- coding: utf-8 -*-
"""Building blocks of the PDF report layout (reportlab): fonts, styles, math formulas, code listings.

Formulas are typeset by matplotlib (mathtext, STIX fonts) and inserted into the PDF as
vector graphics. Code listings have syntax highlighting (Pygments) and mark the lines
added / removed with respect to the base code.
"""
import difflib
import os
import re

import matplotlib
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from pygments.lexers import PythonLexer
from pygments.token import Token
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, Flowable, Paragraph

matplotlib.rcParams["mathtext.fontset"] = "stix"

# ---------------------------------------------------------------------------------------------
# fonts
# ---------------------------------------------------------------------------------------------
MPL_TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
SUPP = "/System/Library/Fonts/Supplemental"

pdfmetrics.registerFont(TTFont("Serif", os.path.join(MPL_TTF, "STIXGeneral.ttf")))
pdfmetrics.registerFont(TTFont("Serif-Bold", os.path.join(MPL_TTF, "STIXGeneralBol.ttf")))
pdfmetrics.registerFont(TTFont("Serif-Italic", os.path.join(MPL_TTF, "STIXGeneralItalic.ttf")))
pdfmetrics.registerFont(TTFont("Serif-BoldItalic", os.path.join(MPL_TTF, "STIXGeneralBolIta.ttf")))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold", italic="Serif-Italic", boldItalic="Serif-BoldItalic")

pdfmetrics.registerFont(TTFont("Sans", os.path.join(SUPP, "Arial.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", os.path.join(SUPP, "Arial Bold.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Italic", os.path.join(SUPP, "Arial Italic.ttf")))
pdfmetrics.registerFont(TTFont("Sans-BoldItalic", os.path.join(SUPP, "Arial Bold Italic.ttf")))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-BoldItalic")

MENLO = "/System/Library/Fonts/Menlo.ttc"
pdfmetrics.registerFont(TTFont("Mono", MENLO, subfontIndex=0))
pdfmetrics.registerFont(TTFont("Mono-Bold", MENLO, subfontIndex=1))
pdfmetrics.registerFont(TTFont("Mono-Italic", MENLO, subfontIndex=2))
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono-Italic", boldItalic="Mono-Bold")

# ---------------------------------------------------------------------------------------------
# colours and styles
# ---------------------------------------------------------------------------------------------
INK = colors.HexColor("#0b0b0b")
INK2 = colors.HexColor("#52514e")
MUTED = colors.HexColor("#898781")
HAIR = colors.HexColor("#e1e0d9")
AXIS = colors.HexColor("#c3c2b7")
ACCENT = colors.HexColor("#1c5cab")
CODE_BG = colors.HexColor("#f7f7f4")
ADD_BG = colors.HexColor("#e2f3e5")
DEL_BG = colors.HexColor("#fbe5e3")
ADD_INK = colors.HexColor("#1a7f37")
DEL_INK = colors.HexColor("#b3261e")

BODY = ParagraphStyle("body", fontName="Serif", fontSize=10.6, leading=14.6, textColor=INK, alignment=TA_JUSTIFY,
                      spaceAfter=6.5, allowWidows=0, allowOrphans=0)
BODY_L = ParagraphStyle("body_l", parent=BODY, alignment=TA_LEFT)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=15, bulletIndent=3, spaceAfter=3.2)
H1 = ParagraphStyle("h1", fontName="Sans-Bold", fontSize=13.4, leading=17, textColor=INK, spaceBefore=15, spaceAfter=7)
H2 = ParagraphStyle("h2", fontName="Sans-Bold", fontSize=10.8, leading=14, textColor=INK, spaceBefore=10, spaceAfter=4.5)
TITLE = ParagraphStyle("title", fontName="Sans-Bold", fontSize=21, leading=26, textColor=INK, alignment=TA_LEFT, spaceAfter=5)
SUBTITLE = ParagraphStyle("subtitle", fontName="Sans", fontSize=12, leading=16, textColor=INK2, alignment=TA_LEFT, spaceAfter=3)
META = ParagraphStyle("meta", fontName="Sans", fontSize=9, leading=12.5, textColor=INK2, alignment=TA_LEFT)
CAPTION = ParagraphStyle("caption", fontName="Sans", fontSize=8.6, leading=11.6, textColor=INK2, alignment=TA_LEFT,
                         spaceBefore=4, spaceAfter=10)
LISTING_TITLE = ParagraphStyle("listing_title", fontName="Sans", fontSize=8.6, leading=11.5, textColor=INK2,
                               spaceBefore=5, spaceAfter=2.5)
CELL = ParagraphStyle("cell", fontName="Serif", fontSize=9.8, leading=12.6, textColor=INK, alignment=TA_LEFT)
CELL_SANS = ParagraphStyle("cell_sans", fontName="Sans", fontSize=8.6, leading=11.4, textColor=INK, alignment=TA_LEFT)
CELL_HEAD = ParagraphStyle("cell_head", fontName="Sans-Bold", fontSize=8.6, leading=11.4, textColor=INK, alignment=TA_LEFT)
CELL_CODE = ParagraphStyle("cell_code", fontName="Mono", fontSize=7.5, leading=10.2, textColor=INK, alignment=TA_LEFT)
FRAME_LABEL = ParagraphStyle("frame_label", fontName="Sans", fontSize=7.6, leading=9.6, textColor=INK2, alignment=TA_CENTER)


def bind_short_words(text):
    """Non-breaking spaces after one-letter Polish conjunctions and prepositions (so they never end a line)."""
    return re.sub(r"(?<![\w<>/=\"])([aiouwzAIOUWZ])[ \n]+(?=[^\s])", "\\1\u00a0", text)


def P(text, style=BODY):
    # note: not str.split() - it treats a non-breaking space as an ordinary one
    return Paragraph(bind_short_words(re.sub(r"[ \t\r\n]+", " ", text).strip()), style)


def heading(text, style, room=95):
    """A heading that never stays alone at the bottom of a page: it needs 'room' points of free space."""
    return [CondPageBreak(room), P(text, style)]


def nobreak(s):
    """Formula inside a paragraph: spaces outside tags become non-breaking (the formula does not wrap)."""
    return re.sub(r" (?![^<]*>)", "\u00a0", s)


def sup(s):
    return '<super rise="3.8" size="7.4">%s</super>' % s


def sub(s):
    return '<sub rise="2.0" size="7.4">%s</sub>' % s


def code(s):
    """A code fragment inside a paragraph."""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return '<font name="Mono" size="8.6">%s</font>' % s.replace(" ", "\u00a0")


# ---------------------------------------------------------------------------------------------
# math formulas: mathtext -> vector paths
# ---------------------------------------------------------------------------------------------
_PROP = FontProperties(family="STIXGeneral")


class Formula(Flowable):
    """A formula centred on its own line, optionally with a number on the right."""

    def __init__(self, tex, size=12, number=None, space_before=3, space_after=7, align="center", indent=0):
        super().__init__()
        self.tex, self.size, self.number, self.align, self.indent = tex, size, number, align, indent
        self.path = TextPath((0, 0), "$" + tex + "$", size=size, prop=_PROP)
        bb = self.path.get_extents()
        self.x0, self.y0, self.w, self.h = bb.x0, bb.y0, bb.width, bb.height
        self.space_before, self.space_after = space_before, space_after

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, self.h + self.space_before + self.space_after

    def draw(self):
        c = self.canv
        if self.align == "center":
            dx = (self.aw - self.w) / 2.0 - self.x0
        else:
            dx = self.indent - self.x0
        dy = self.space_after - self.y0
        draw_path(c, self.path, dx, dy)
        if self.number:
            c.setFont("Serif", 10.6)
            c.setFillColor(INK)
            c.drawRightString(self.aw, dy - 0.2 * self.size + 2.2, "(%s)" % self.number)


def draw_path(c, path, dx, dy, color=INK):
    p = c.beginPath()
    cur = (0.0, 0.0)
    for verts, kind in path.iter_segments(curves=True):
        if kind == 1:                                   # MOVETO
            p.moveTo(verts[0] + dx, verts[1] + dy)
            cur = (verts[0], verts[1])
        elif kind == 2:                                 # LINETO
            p.lineTo(verts[0] + dx, verts[1] + dy)
            cur = (verts[0], verts[1])
        elif kind == 3:                                 # CURVE3 (quadratic) -> cubic
            qx, qy, x, y = verts
            c1 = (cur[0] + 2.0 / 3.0 * (qx - cur[0]), cur[1] + 2.0 / 3.0 * (qy - cur[1]))
            c2 = (x + 2.0 / 3.0 * (qx - x), y + 2.0 / 3.0 * (qy - y))
            p.curveTo(c1[0] + dx, c1[1] + dy, c2[0] + dx, c2[1] + dy, x + dx, y + dy)
            cur = (x, y)
        elif kind == 4:                                 # CURVE4
            x1, y1, x2, y2, x, y = verts
            p.curveTo(x1 + dx, y1 + dy, x2 + dx, y2 + dy, x + dx, y + dy)
            cur = (x, y)
        elif kind == 79:                                # CLOSEPOLY
            p.close()
    c.setFillColor(color)
    c.drawPath(p, stroke=0, fill=1, fillMode=1)         # non-zero winding rule, as in TrueType fonts


class MathCell(Flowable):
    """A formula with its natural size - for table cells."""

    def __init__(self, tex, size=10.5, pad=1.5):
        super().__init__()
        self.path = TextPath((0, 0), "$" + tex + "$", size=size, prop=_PROP)
        bb = self.path.get_extents()
        self.x0, self.y0, self.w, self.h, self.pad = bb.x0, bb.y0, bb.width, bb.height, pad

    def wrap(self, aw, ah):
        return self.w, self.h + 2 * self.pad

    def draw(self):
        draw_path(self.canv, self.path, -self.x0, self.pad - self.y0)


# ---------------------------------------------------------------------------------------------
# code listings
# ---------------------------------------------------------------------------------------------
TOKEN_STYLES = [
    (Token.Comment, ("#7b7a75", "Mono-Italic")),
    (Token.Literal.String.Doc, ("#7b7a75", "Mono-Italic")),
    (Token.Literal.String, ("#a4501c", "Mono")),
    (Token.Literal.Number, ("#0f6f8f", "Mono")),
    (Token.Keyword, ("#5b3cc4", "Mono")),
    (Token.Operator.Word, ("#5b3cc4", "Mono")),
    (Token.Name.Function, ("#1c5cab", "Mono-Bold")),
    (Token.Name.Builtin.Pseudo, ("#5b3cc4", "Mono")),
]


def token_style(ttype):
    for t, s in TOKEN_STYLES:
        if ttype in t:
            return s
    return ("#0b0b0b", "Mono")


def tokenize_code(source):
    """Returns a list of lines; each line is a list of (text, colour, font)."""
    lines = [[]]
    for ttype, value in PythonLexer(stripnl=False, ensurenl=False).get_tokens(source):
        col, font = token_style(ttype)
        parts = value.split("\n")
        for k, part in enumerate(parts):
            if k > 0:
                lines.append([])
            if part:
                lines[-1].append((part, col, font))
    return lines


def diff_lines(old, new):
    """Merges two versions of a fragment into a list of (sign, old_index, new_index)."""
    out = []
    sm = difflib.SequenceMatcher(lambda l: not l.strip(), old, new, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out += [(" ", i1 + k, j1 + k) for k in range(i2 - i1)]
        else:
            out += [("-", i, None) for i in range(i1, i2)]
            out += [("+", None, j) for j in range(j1, j2)]
    return out


class CodeBlock(Flowable):
    """Listing: a list of (sign, tokens), sign is ' ', '+' (line added) or '-' (line removed).

    The title (a paragraph) is drawn above the frame; a long listing can continue on the next page.
    """

    def __init__(self, rows, font_size=7.6, leading=10.3, gutter=True, title=None):
        super().__init__()
        self.rows, self.fs, self.leading, self.gutter, self.title = rows, font_size, leading, gutter, title
        self.pad_y = 4.5
        self.gut_w = 13 if gutter else 5
        self.spaceAfter = 7
        self.spaceBefore = 4

    @classmethod
    def new_code(cls, source, title=None, **kw):
        """A fragment shown entirely as new code (without +/- signs)."""
        return cls([(" ", toks) for toks in tokenize_code(source.rstrip("\n"))], gutter=False,
                   title=Paragraph(title, LISTING_TITLE) if title else None, **kw)

    @classmethod
    def changes(cls, old, new, title=None, **kw):
        """Comparison of a base code fragment (old) with the new one."""
        old_lines, new_lines = old.rstrip("\n").split("\n"), new.rstrip("\n").split("\n")
        old_tok, new_tok = tokenize_code(old.rstrip("\n")), tokenize_code(new.rstrip("\n"))
        rows = []
        for sign, i, j in diff_lines(old_lines, new_lines):
            rows.append((sign, old_tok[i] if sign == "-" else new_tok[j]))
        return cls(rows, title=Paragraph(title, LISTING_TITLE) if title else None, **kw)

    def _box_height(self):
        return len(self.rows) * self.leading + 2 * self.pad_y

    def wrap(self, aw, ah):
        self.aw = aw
        self.th = (self.title.wrap(aw, 1000)[1] + 3) if self.title else 0
        return aw, self._box_height() + self.th

    def split(self, aw, ah):
        self.wrap(aw, ah)
        n = int((ah - self.th - 2 * self.pad_y) // self.leading)
        if n >= len(self.rows):
            return [self]
        if len(self.rows) - n < 5:              # do not leave 1-4 lines for the next page
            n = len(self.rows) - 5
        if n < 6:
            return []

        def blank(row):
            return not any(text.strip() for text, _, _ in row[1])

        while n > 6 and blank(self.rows[n - 1]):        # the first part does not end with a blank line
            n -= 1
        rest = self.rows[n:]
        while rest and blank(rest[0]):                  # the second part does not start with blank lines
            rest = rest[1:]
        return [CodeBlock(self.rows[:n], self.fs, self.leading, self.gutter, self.title),
                CodeBlock(rest, self.fs, self.leading, self.gutter, None)]

    def draw(self):
        c = self.canv
        h = self._box_height()
        if self.title:
            self.title.drawOn(c, 0, h + 3)
        c.setFillColor(CODE_BG)
        c.setStrokeColor(HAIR)
        c.setLineWidth(0.5)
        c.rect(0, 0, self.aw, h, stroke=1, fill=1)
        y = h - self.pad_y - self.leading
        for sign, toks in self.rows:
            if sign != " ":
                c.setFillColor(ADD_BG if sign == "+" else DEL_BG)
                c.rect(0.25, y - 0.5, self.aw - 0.5, self.leading, stroke=0, fill=1)
                c.setFillColor(ADD_INK if sign == "+" else DEL_INK)
                c.setFont("Mono-Bold", self.fs)
                c.drawString(4, y + 2.6, "+" if sign == "+" else "\u2212")
            x = self.gut_w
            for text, col, font in toks:
                c.setFont(font, self.fs)
                c.setFillColor(colors.HexColor(col))
                c.drawString(x, y + 2.6, text)
                x += pdfmetrics.stringWidth(text, font, self.fs)
            y -= self.leading
