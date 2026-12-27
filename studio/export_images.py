"""Turns finished renders, and the captures from stills.cjs, into the files the site uses.

    python export_images.py renders_dir ../assets/img
"""
import json
import os
import shutil
import sys

from PIL import Image

GROUND = (0xE6, 0xE7, 0xE4, 255)


def feather(im, px=170):
    """Fade the soft shadow out before the edge of the picture, so no box shows on the page."""
    import numpy as np

    a = np.asarray(im).astype(np.float32).copy()
    h, w = a.shape[:2]
    x, y = np.minimum(np.arange(w), np.arange(w)[::-1]), np.minimum(np.arange(h), np.arange(h)[::-1])
    d = np.clip(np.minimum(x[None, :], y[:, None]) / px, 0, 1)
    fade = d * d * (3 - 2 * d)
    solid = a[..., 3] > 235  # the object itself keeps its full strength
    a[..., 3] = np.where(solid, a[..., 3], a[..., 3] * fade)
    return Image.fromarray(a.round().astype("uint8"), "RGBA")


def save(im, path, q=86):
    im.save(path, quality=q, method=6)
    print(os.path.basename(path), im.size, os.path.getsize(path) // 1024, "KB")


def main(src, dst):
    f = lambda n: os.path.join(src, n)
    os.makedirs(os.path.join(dst, "sheet"), exist_ok=True)
    for a, b, crop in (("glasses_final.png", "glasses.webp", None), ("grip_final.png", "grip.webp", (0, 200, 1200, 1200))):
        if os.path.exists(f(a)):
            save(feather(Image.open(f(a)).convert("RGBA").crop(crop)), os.path.join(dst, b), 88)
    for a, b in (("pov_p_final.png", "pov-person.webp"), ("pov_h_final.png", "pov-robot.webp")):
        if os.path.exists(f(a)):
            save(Image.open(f(a)).convert("RGB"), os.path.join(dst, b), 84)
    if os.path.exists(f("rooms_final.png")):
        im = Image.open(f("rooms_final.png")).convert("RGBA")
        bg = Image.new("RGBA", im.size, GROUND)
        bg.alpha_composite(im)
        im = bg.convert("RGB").crop((7, 22, 2993, 938))
        save(im, os.path.join(dst, "rooms.webp"), 88)
        save(im.resize((1600, round(1600 * im.height / im.width)), Image.LANCZOS), os.path.join(dst, "rooms-1600.webp"), 86)
    for a, b in (("poster.png", "poster.webp"), ("fit.png", "fit.webp")):
        if os.path.exists(f(a)):
            save(Image.open(f(a)), os.path.join(dst, b), 84)
    if os.path.exists(f("og.png")):
        Image.open(f("og.png")).convert("RGB").resize((1200, 630), Image.LANCZOS).save(os.path.join(dst, "og.jpg"), quality=88, optimize=True, progressive=True)
    for n in ("touch-icon.png", "icon-48.png"):
        if os.path.exists(f(n)):
            shutil.copy(f(n), os.path.join(dst, n))
    var = f("varf")
    if os.path.isdir(var):
        total = 0
        for n in sorted(os.listdir(var)):
            if n.endswith(".png"):
                p = os.path.join(dst, "sheet", n[:-4] + ".webp")
                Image.open(os.path.join(var, n)).convert("RGB").save(p, quality=82, method=6)
                total += os.path.getsize(p)
        print("sheet", total // 1024, "KB")
        if os.path.exists(os.path.join(var, "variants.json")):
            meta = json.load(open(os.path.join(var, "variants.json")))
            json.dump(meta, open(os.path.join(dst, "sheet", "variants.json"), "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
