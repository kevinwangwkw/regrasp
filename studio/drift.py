"""Draws the two panels on the essay page: what clean demonstrations cover, and what recoveries add.

    python drift.py > drift.html      (paste into why/index.html)
"""
import math
import random

W, H = 620, 430
R = random.Random(11)
INK, MISS, HOLD = "#14161B", "#FF4A1C", "#1F3DFF"
X0, X1 = 44, 560


def mid(x):
    u = (x - X0) / (X1 - X0)
    return 236 - 34 * math.sin(u * math.pi * 1.15) - 22 * u


def smooth(pts):
    """Catmull-Rom through the points, written as cubic Beziers."""
    d = f"M{pts[0][0]:.0f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.0f} {c1[1]:.1f} {c2[0]:.0f} {c2[1]:.1f} {p2[0]:.0f} {p2[1]:.1f}"
    return d


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def demos():
    out = []
    for _ in range(15):
        a, b, c = (R.uniform(-1, 1) for _ in range(3))
        pts = []
        for k in range(9):
            u = k / 8
            env = math.sin(math.pi * (0.10 + 0.82 * u))
            pts.append((X0 + (X1 - X0) * u, mid(X0 + (X1 - X0) * u) + env * (9 * a * math.sin(3.1 * u + b * 3) + 7 * c)))
        out.append(smooth(pts))
    return "".join(out)


def recoveries():
    out, dots = [], []
    n = 30
    for i in range(n):
        x = 92 + (430 - 92) * (i + R.uniform(0, 0.9)) / n
        side = -1 if i % 2 else 1
        off = side * R.uniform(42, 142)
        run = R.uniform(74, 124)
        pts = []
        for k in range(7):
            u = k / 6
            xx = x + run * u + 26 * max(0, u - 0.7)
            pts.append((xx, mid(xx) + off * (1 - ease(u * 1.08)) + side * 3 * math.sin(u * 3)))
        out.append(smooth(pts))
        dots.append(f'<circle cx="{pts[0][0]:.0f}" cy="{pts[0][1]:.1f}" r="3.6"/>')
    return "".join(out), "".join(dots)


def robot_lost():
    pts = [(x, mid(x) + 2) for x in (X0, 90, 136, 176)]
    for k in range(1, 7):
        x = 176 + 36 * k
        pts.append((x, mid(x) + 2 - 4.6 * (math.exp(0.565 * k) - 1)))
    return smooth(pts), pts[-1]


def robot_back():
    a = [(x, mid(x) + 2) for x in (X0, 90, 136, 176)]
    for k in range(1, 5):
        x = 176 + 30 * k
        a.append((x, mid(x) + 2 - 5.2 * (math.exp(0.62 * k) - 1)))
    top = a[-1]
    b = [top]
    off = top[1] - mid(top[0])
    for k in range(1, 5):
        x = top[0] + 28 * k
        b.append((x, mid(x) + off * (1 - ease(k / 4))))
    b += [(x, mid(x)) for x in (460, 510, X1)]
    return smooth(a), smooth(b), top


def panel(body, label):
    return f'''<svg viewBox="0 0 {W} {H}" role="img" aria-label="{label}">{body}</svg>'''


ends = (f'<circle cx="{X0}" cy="{mid(X0):.0f}" r="11" fill="{INK}"/>'
        f'<circle cx="{X1}" cy="{mid(X1):.0f}" r="17" fill="none" stroke="{INK}" stroke-width="3"/><circle cx="{X1}" cy="{mid(X1):.0f}" r="8" fill="#FFC21A" stroke="{INK}" stroke-width="2.5"/>')
words = (f'<text x="{X0 - 12}" y="{mid(X0) + 38:.0f}">Start</text><text x="{X1 + 20}" y="{mid(X1) + 44:.0f}" text-anchor="end">Mug on the shelf</text>')
D = f'<path class="d-demo" d="{demos()}"/>'
lost, (lx, ly) = robot_lost()
A = panel(D + words + f'<path class="d-robot d-miss" pathLength="1" d="{lost}"/><path class="d-x" d="M{lx - 13:.0f} {ly - 13:.0f}l26 26M{lx + 13:.0f} {ly - 13:.0f}l-26 26"/>' + ends
          + f'<text class="d-say" x="{lx + 26:.0f}" y="{ly + 6:.0f}">Nothing to copy here</text>',
          "A narrow bundle of recorded paths runs from start to goal. The robot’s own path leaves the bundle, bends further and further away, and ends in a miss.")
rec, dots = recoveries()
out, back, (tx, ty) = robot_back()
B = panel(D + f'<path class="d-rec" d="{rec}"/><g class="d-dots">{dots}</g>' + words
          + f'<path class="d-robot d-miss" pathLength="1" d="{out}"/><path class="d-robot d-hold" pathLength="1" d="{back}"/>' + ends,
          "The same bundle, with many short blue paths that start outside it and lead back in. The robot’s path leaves the bundle, meets one of them, and returns to reach the goal.")
print(f'''<figure class="drift in-view">
  <div class="drift__panel">{A}<figcaption><b>Clean recordings only.</b> The thin black lines are what people recorded. The robot (red) slips off them and has nothing to follow.</figcaption></div>
  <div class="drift__panel">{B}<figcaption><b>With recoveries.</b> Each blue line starts from a mistake and leads back. The robot slips off, meets one, and finishes.</figcaption></div>
</figure>''')
