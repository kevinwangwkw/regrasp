"""The same moment from the same eyes: once with the person's hands, once with the robot's.

    python pov.py person|humanoid out.png [percent] [samples]
"""
import sys

from arm import mug
from kit import kit_mats
from lib import *
from pose import HELD, figure
from variants import surface

YELLOW = "#FFC21A"


def scene(kind):
    m = kit_mats()
    white = mat("white", "#F4F5F1", 0.55)
    wall = mat("wall", "#DDE0DE", 0.8)
    obj = mat("obj", YELLOW, 0.36, coat=0.3)
    top = 0.95
    # worktop, wall tiles, a shelf edge
    box("top", (3.4, 0.74, 0.04), (0, -0.66, top - 0.02), surface("oak"), 0.004, 2)
    box("base", (3.4, 0.68, 0.86), (0, -0.68, 0.45), mat("cab", HOLD, 0.6), 0.004, 1)
    box("wall", (3.4, 0.05, 1.6), (0, -1.055, top + 0.8), wall, 0.0)
    tw, th = 0.20, 0.10
    for r in range(8):
        for k in range(-9, 10):
            box("tile", (tw - 0.006, 0.012, th - 0.006), (k * tw + (tw / 2 if r % 2 else 0), -1.024, top + th * (r + 0.5) + 0.004), white, 0.004, 2)
    # sink on the left
    sx = 0.62
    box("s0", (0.50, 0.40, 0.006), (sx, -0.68, top + 0.002), m["steel"], 0.003, 1)
    box("s1", (0.45, 0.35, 0.006), (sx, -0.68, top + 0.004), mat("basin", "#4A4E55", 0.4, metal=0.6), 0.002, 1)
    sweep("tap", [(sx, -0.93, top), (sx, -0.93, top + 0.22), (sx, -0.92, top + 0.31), (sx, -0.82, top + 0.32), (sx, -0.76, top + 0.27), (sx, -0.76, top + 0.22)], 0.014, m["steel"])
    # plates, board, bottle, other mugs
    for k in range(5):
        lx = 0.27
        o = lathe("pl", [(0, 0), (0.062, 0), (0.104, 0.014), (0.103, 0.017), (0.060, 0.005), (0, 0.005)], 64, white, sharp=60)
        o.location = (lx, -0.86, top + 0.0095 * k)
    mug((-0.52, -0.82, top), yaw=200, material=white)
    mug((-0.66, -0.70, top), yaw=150, material=mat("mb", HOLD, 0.4, coat=0.2))
    box("board", (0.26, 0.022, 0.34), (-0.16, -0.995, top + 0.168), surface("walnut"), 0.010, 3, rot=(-6, 0, 0))
    cyl("bt", 0.036, (-0.38, -0.92, top), (-0.38, -0.92, top + 0.19), mat("mr", MISS, 0.4, coat=0.2), 0.014)
    cyl("bc", 0.016, (-0.38, -0.92, top + 0.188), (-0.38, -0.92, top + 0.226), m["dark"], 0.005)
    # the taped spot the mug came from
    for a in (45, 135):
        box("x", (0.15, 0.015, 0.0014), (-0.20, -0.50, top + 0.0007), m["miss"], 0.0, rot=(0, 0, a))
    R = (-0.135, -0.55, top + 0.225, -5, HELD)
    L = (0.175, -0.50, top + 0.150, -8, 0.135)
    figure(kind, m, (0, 0, 0), 0, R, L, body=False)
    mug((R[0], R[1], R[2] - 0.060), yaw=-38, material=obj)
    world("#DDE3EC", 0.65, top="#FFFFFF")
    sun((44, 34, 0), 2.6, 4, "#FFF3E2")
    area((-1.2, 0.2, 2.6), (0, -0.6, top), 22, 1.4)
    camera((0.02, -0.035, 1.63), (0.0, -0.60, top + 0.10), lens=23)


if __name__ == "__main__":
    kind, out = sys.argv[1], sys.argv[2]
    pct = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    sm = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    reset()
    scene(kind)
    render(out, 1800, 1080, samples=sm, pct=pct, bounces=6)
