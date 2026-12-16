#!/usr/bin/env python3
"""Maintainer tool: find the blank surfaces in a scene photo and check the corners written in its JSON.

Subcommands:
  detect   list bright, low-saturation four-sided regions (blank paper, signs, labels) with their corners in
           top-left, top-right, bottom-right, bottom-left order. Needs opencv-python-headless.
  grid     write a copy of the photo with a labelled pixel grid, to read corners of surfaces detect misses
           (fabric, dark materials, curved labels) by eye.
  refine   snap rough corners to the nearest strong edge corner (cv2.cornerSubPix) within a small window.
  preview  draw every surface of a scene JSON on its photo (outline, corner order, id), to check before commit.

Not used at run time. The skill only reads the JSON this tool helps write.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def order_corners(pts):
    pts = np.asarray(pts, float)
    c = pts.mean(0)
    ang = np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0])
    pts = pts[np.argsort(ang)]
    k = int(np.argmin(pts.sum(1)))
    return np.roll(pts, -k, 0)


def cmd_detect(a):
    import cv2
    img = cv2.imread(a.image)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    v, s = hsv[..., 2], hsv[..., 1]
    mask = ((v > a.min_v) & (s < a.max_s)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    min_area = img.shape[0] * img.shape[1] * a.min_area
    for c in sorted(cnts, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(c) < min_area:
            continue
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) == 4:
            out.append({"area": int(cv2.contourArea(c)),
                        "quad": order_corners(approx.reshape(4, 2)).round(1).tolist()})
        else:
            rect = cv2.minAreaRect(c)
            out.append({"area": int(cv2.contourArea(c)), "approx_rect": True,
                        "quad": order_corners(cv2.boxPoints(rect)).round(1).tolist()})
    for o in out:
        print(json.dumps(o))


def cmd_refine(a):
    import cv2
    gray = cv2.cvtColor(cv2.imread(a.image), cv2.COLOR_BGR2GRAY).astype(np.float32)
    pts = np.array(json.loads(a.quad), np.float32).reshape(-1, 1, 2)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01)
    cv2.cornerSubPix(gray, pts, (a.win, a.win), (-1, -1), crit)
    print(json.dumps(pts.reshape(-1, 2).round(1).tolist()))


def cmd_grid(a):
    im = Image.open(a.image).convert("RGB")
    if a.crop:
        x0, y0, x1, y1 = map(int, a.crop.split(","))
        im = im.crop((x0, y0, x1, y1))
    else:
        x0 = y0 = 0
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default()
    step = a.step
    for x in range((x0 // step + 1) * step, x0 + im.width, step):
        d.line([(x - x0, 0), (x - x0, im.height)], fill=(255, 0, 255) if x % (step * 5) == 0 else (0, 220, 255))
        d.text((x - x0 + 2, 2), str(x), fill=(255, 255, 0), font=f)
    for y in range((y0 // step + 1) * step, y0 + im.height, step):
        d.line([(0, y - y0), (im.width, y - y0)], fill=(255, 0, 255) if y % (step * 5) == 0 else (0, 220, 255))
        d.text((2, y - y0 + 2), str(y), fill=(255, 255, 0), font=f)
    im.save(a.out)
    print(a.out)


def cmd_preview(a):
    spec = json.loads(Path(a.scene_json).read_text())
    im = Image.open(Path(a.scene_json).with_name(spec["image"])).convert("RGB")
    d = ImageDraw.Draw(im)
    for s in spec["surfaces"]:
        q = [tuple(p) for p in s["quad"]]
        d.polygon(q, outline=(255, 0, 80))
        for i, p in enumerate(q):
            d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=[(255, 0, 0), (0, 255, 0), (0, 0, 255),
                                                                       (255, 255, 0)][i])
        d.text(q[0], f" {s['id']} {s['shows']} {s.get('finish', 'ink')}", fill=(255, 0, 80))
    im.save(a.out)
    print(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("detect")
    d.add_argument("image")
    d.add_argument("--min-v", type=int, default=200, help="minimum HSV value of a blank surface")
    d.add_argument("--max-s", type=int, default=40, help="maximum HSV saturation of a blank surface")
    d.add_argument("--min-area", type=float, default=0.01, help="minimum area as a fraction of the image")
    d.set_defaults(fn=cmd_detect)
    r = sub.add_parser("refine")
    r.add_argument("image")
    r.add_argument("quad", help="JSON list of four [x, y]")
    r.add_argument("--win", type=int, default=6)
    r.set_defaults(fn=cmd_refine)
    g = sub.add_parser("grid")
    g.add_argument("image")
    g.add_argument("out")
    g.add_argument("--step", type=int, default=50)
    g.add_argument("--crop", help="x0,y0,x1,y1 to zoom into one region")
    g.set_defaults(fn=cmd_grid)
    v = sub.add_parser("preview")
    v.add_argument("scene_json")
    v.add_argument("out")
    v.set_defaults(fn=cmd_preview)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
