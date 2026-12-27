"""Draws the Regrasp wordmark: the g and p descenders are gripper fingers holding a tilted block."""
import sys, math
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

font_path, out_dir, weight, track = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
f = TTFont(font_path)
f = instancer.instantiateVariableFont(f, {"wght": weight})
gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
x, d, boxes = 0, [], {}
for i, ch in enumerate("regrasp"):
    g = cmap[ord(ch)]
    pen = SVGPathPen(gs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    gs[g].draw(TransformPen(pen, (1, 0, 0, -1, x, 0)))
    b = BoundsPen(gs); gs[g].draw(b)
    boxes[f"{ch}{i}"] = (b.bounds[0] + x, b.bounds[1], b.bounds[2] + x, b.bounds[3])
    d.append(pen.getCommands())
    x += gs[g].width + track * upm
print("upm", upm, {k: tuple(round(v) for v in b) for k, b in boxes.items()})
gx = boxes["g2"][2]; px = boxes["p6"][0]
print("gap between g stem right and p stem left:", round(gx), round(px), round(px - gx))
open(f"{out_dir}/_glyphs.txt", "w").write("\n".join(d))
