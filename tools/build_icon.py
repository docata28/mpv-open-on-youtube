#!/usr/bin/env python3
"""Builds fonts/uosc_yt_icon.otf – a one-glyph font with a "YT" icon in the
style of the "high_quality" (HQ) icon of uosc / Material Icons Round.

The frame is copied from the "high_quality" glyph of uosc's icon font; the
letters Y and T are drawn with the same stroke width (32 units) and round ends.
In the resulting font the letter "Y" (U+0059) is the icon, the family is "uoscYT".

Requires fontTools (pip install fonttools; Arch/Manjaro: python-fonttools).
Usage:  python3 tools/build_icon.py path/to/uosc_icons.otf fonts/uosc_yt_icon.otf
uosc_icons.otf is in uosc's release archive (fonts/uosc_icons.otf).
"""
import math
import sys

from fontTools import subset
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

GLYPH = "yt_box"
FAMILY = "uoscYT"
R = 16          # half of the stroke width
K = 0.5523      # cubic Bézier approximation of a quarter circle


def add(p, q): return (p[0] + q[0], p[1] + q[1])
def mul(p, s): return (p[0] * s, p[1] * s)
def unit(p):
    d = math.hypot(*p)
    return (p[0] / d, p[1] / d)


def quarter(pen, c, u, v):
    """arc from c+R*u to c+R*v (u ⟂ v)"""
    a, b = add(c, mul(u, R)), add(c, mul(v, R))
    pen.curveTo(add(a, mul(v, K * R)), add(b, mul(u, K * R)), b)


def at_x(p, d, x):
    """point of the line p + t*d with the given x"""
    return add(p, mul(d, (x - p[0]) / d[0]))


# Y and T leave a lot of empty space below their arms, so the gap between them
# (24 units) is smaller than the one between H and Q (42), and the letters are a
# bit wider to keep the text about as wide as "HQ".
def letter_y(pen, x1=146, x2=228, top=304, joint=250, bottom=208):
    cx = (x1 + x2) / 2
    p1, p2, j = (x1, top), (x2, top), (cx, joint)
    d1 = unit((j[0] - p1[0], j[1] - p1[1]))         # left arm, down-right
    d2 = unit((j[0] - p2[0], j[1] - p2[1]))         # right arm, down-left
    n1_low, n1_up = (d1[1], -d1[0]), (-d1[1], d1[0])
    n2_up, n2_low = (d2[1], -d2[0]), (-d2[1], d2[0])
    a = at_x(add(p1, mul(n1_low, R)), d1, cx - R)
    b = at_x(add(p2, mul(n2_low, R)), d2, cx + R)
    notch = at_x(add(p1, mul(n1_up, R)), d1, cx)
    # clockwise outline = a hole, like the letters of the HQ icon
    pen.moveTo((cx - R, bottom))
    pen.lineTo(a)
    pen.lineTo(add(p1, mul(n1_low, R)))
    back1 = (-d1[0], -d1[1])
    quarter(pen, p1, n1_low, back1); quarter(pen, p1, back1, n1_up)
    pen.lineTo(notch)
    pen.lineTo(add(p2, mul(n2_up, R)))
    back2 = (-d2[0], -d2[1])
    quarter(pen, p2, n2_up, back2); quarter(pen, p2, back2, n2_low)
    pen.lineTo(b)
    pen.lineTo((cx + R, bottom))
    quarter(pen, (cx, bottom), (1, 0), (0, -1)); quarter(pen, (cx, bottom), (0, -1), (-1, 0))
    pen.closePath()


def letter_t(pen, x1=284, x2=366, top=304, cx=325, bottom=208):
    pen.moveTo((x1, top - R))
    quarter(pen, (x1, top), (0, -1), (-1, 0)); quarter(pen, (x1, top), (-1, 0), (0, 1))
    pen.lineTo((x2, top + R))
    quarter(pen, (x2, top), (0, 1), (1, 0)); quarter(pen, (x2, top), (1, 0), (0, -1))
    pen.lineTo((cx + R, top - R))
    pen.lineTo((cx + R, bottom))
    quarter(pen, (cx, bottom), (1, 0), (0, -1)); quarter(pen, (cx, bottom), (0, -1), (-1, 0))
    pen.lineTo((cx - R, top - R))
    pen.closePath()


def draw_icon(pen, glyphs):
    rec = RecordingPen()
    glyphs["high_quality"].draw(rec)
    for op, args in rec.value:          # the frame = first contour of the HQ icon
        getattr(pen, op)(*args)
        if op == "closePath":
            break
    letter_y(pen)
    letter_t(pen)


def main(src, dst):
    font = TTFont(src)
    glyphs = font.getGlyphSet()
    cff = font["CFF "].cff
    top = cff.topDictIndex[0]
    pen = T2CharStringPen(512, glyphs)
    draw_icon(pen, glyphs)
    charstring = pen.getCharString(private=top.Private, globalSubrs=cff.GlobalSubrs)
    top.CharStrings.charStringsIndex.append(charstring)
    top.CharStrings.charStrings[GLYPH] = len(top.CharStrings.charStringsIndex) - 1
    order = font.getGlyphOrder() + [GLYPH]
    top.charset = order
    font.setGlyphOrder(order)
    font["hmtx"][GLYPH] = (512, 64)
    for table in font["cmap"].tables:
        if table.isUnicode():
            table.cmap[ord("Y")] = GLYPH

    opts = subset.Options()
    opts.layout_features = []
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=[ord("Y")])
    sub.subset(font)

    names = font["name"]
    for rec in list(names.names):
        if rec.nameID in (1, 4, 16, 21):
            names.setName(FAMILY, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 6:
            names.setName(FAMILY + "-Regular", 6, rec.platformID, rec.platEncID, rec.langID)
        elif rec.nameID == 3:
            names.setName(FAMILY + ";open-on-youtube", 3, rec.platformID, rec.platEncID, rec.langID)
    cff.fontNames = [FAMILY + "-Regular"]
    font.save(dst)
    print("saved", dst)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
