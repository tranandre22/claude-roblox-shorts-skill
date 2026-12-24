#!/usr/bin/env python3
"""Cut a sheet of eyes (flat skin-colored background, a dark number tag under each pair) into see-through images.

  .venv/bin/python scripts/cutfaces.py sheet.webp gold          writes library/faces/art/eyes/gold_01.png (eyes), gold_01~brow.png (brows) ...
  .venv/bin/python scripts/cutfaces.py sheet.webp gold dark    the first half of the tags is gold, the second half dark

Every image has the same frame (W x H units of the head, eye line in the same place), so faces can be swapped without jumping.
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

import lib

ART = os.path.join(lib.ROOT, "library", "faces", "art")
W, H, UP, PX = 1.2, .6, .36, 1000  # frame: width and height on the head, how much of it is above the eye line, pixels per unit
SPAN = 1.0  # how wide a pair of eyes sits on the head


def blobs(mask):
    """Touching pixels as numbered groups (runs joined row by row)."""
    parent, runs, last = [], [], []

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for y, row in enumerate(mask):
        edge = np.flatnonzero(np.diff(np.concatenate([[0], row.view(np.int8), [0]])))
        now = []
        for a, b in zip(edge[::2], edge[1::2]):
            k = len(parent)
            parent.append(k)
            for c, d, j in last:
                if c <= b and d >= a:
                    parent[root(j)] = root(k)
            now.append((a, b, k))
            runs.append((y, a, b, k))
        last = now
    out = {}
    for y, a, b, k in runs:
        out.setdefault(root(k), []).append((y, a, b))
    return list(out.values())


def box(blob):
    return min(a for _, a, _ in blob), blob[0][0], max(b for _, _, b in blob), max(y for y, _, _ in blob) + 1


def soft(a, r):
    """Gaussian blur of a 2D array."""
    n = int(r * 3) + 1
    k = np.exp(-.5 * (np.arange(-n, n + 1) / r) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        q = np.pad(a, [(n, n) if i == axis else (0, 0) for i in (0, 1)], mode="edge")
        a = sum(w * (q[i:i + a.shape[0]] if axis == 0 else q[:, i:i + a.shape[1]]) for i, w in enumerate(k))
    return a


def grow(mask, r):
    """Fatter (r > 0) or thinner (r < 0) shape, with round corners."""
    if r < 0:
        return ~grow(~mask, -r)
    im = Image.fromarray(mask.astype(np.uint8) * 255)
    while r > 0:
        im, r = im.filter(ImageFilter.MaxFilter(3)) if int(r) % 2 else im.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(.8)).point(lambda v: 255 if v > 110 else 0), r - 1
    return np.asarray(im) > 127


def paint(shape, runs):
    m = np.zeros(shape, bool)
    for y, p, q in runs:
        m[y, p:q] = True
    return m


def step(x, low, high):
    k = np.clip((x - low) / (high - low), 0, 1)
    return k * k * (3 - 2 * k)


def size(blob):
    return sum(q - p for _, p, q in blob)


def pair(groups, mid):
    """The left and the right eye: in each half the lowest of the large pieces (brows are higher)."""
    out = []
    for side in (-1, 1):
        half = [b for b in groups if ((box(b)[0] + box(b)[2]) / 2 - mid) * side > 0]
        most = max(size(b) for b in half)
        out.append(max((b for b in half if size(b) > .35 * most), key=lambda b: box(b)[1] + box(b)[3]))
    return out


def lift(rgb, back):
    """One pair of eyes, already enlarged: color, see-through amount, and which part is brow."""
    dark = (back - rgb).max(2)
    warm = soft((rgb[..., 0] - rgb[..., 2]) - (back[0] - back[2]), 5)  # eye whites are as light as skin, but less orange
    small = Image.fromarray(np.clip(dark, 0, 255).astype(np.uint8)).resize((dark.shape[1] // 4, dark.shape[0] // 4), Image.BOX).filter(ImageFilter.MaxFilter(7))
    peak = np.maximum(np.asarray(small.resize(dark.shape[::-1], Image.BILINEAR)).astype(float), 72)
    a_ink = step(soft(dark, 1.2) / peak, .28, .62)
    ink = a_ink > .5
    big = pair(blobs(ink), ink.shape[1] / 2)
    eyes = paint(ink.shape, [r for b in big for r in b])
    lid = grow(grow(eyes, -5), 5)
    under = np.maximum.accumulate(lid, 0)  # an eye white always has the lid above it; glow over the lid does not
    cool = np.maximum(-warm, soft(rgb[..., 2] - back[2], 4))
    mid = ink.shape[1] / 2
    across = np.abs(np.arange(ink.shape[1]) - mid) < .37 * SPAN * PX  # not in the outer wings
    white = (cool > 11) & (soft(dark, 2) < 60) & under
    white = grow(grow(white, -5), 6) & under
    white |= np.maximum.accumulate(white[::-1], 0)[::-1] & under & ~ink & (dark < 60) & across  # up to the lid: its shadow is skin-colored
    keep = []
    for b in blobs(grow(grow(white, 3), -3)):
        wide = np.median([sum(q - p for y, p, q in b if y == row) for row in {r[0] for r in b}])
        own = box(big[0] if box(b)[0] + box(b)[2] < 2 * mid else big[1])
        inner = abs((box(b)[0] + box(b)[2]) / 2 - mid) < abs((own[0] + own[2]) / 2 - mid)
        if size(b) > 1500 and (wide > 34 or not inner):  # a thin glow beside the iris is left out: the iris has its own outline
            keep.append(b)
    white = paint(ink.shape, [r for b in keep for r in b])
    white = (soft(white.astype(float), 7) > .5) & ~ink | white & grow(ink, 9) & ~ink
    rest = ink & grow(eyes | white, 16)
    body = eyes | white | grow(grow(rest | white, 8), -8) & grow(white, 12) & under  # gaps between lashes stay open
    hole = [b for b in blobs(~body) if sum(q - p for _, p, q in b) < 20000]
    body |= paint(ink.shape, [r for b in hole for r in b])
    skin = (soft(cool, 2) < 6) & (soft(dark, 2) < 22)  # the soft shadow on an eye white is cooler than skin
    gap = skin & body & ~white & ~grow(eyes, 1) & ~paint(ink.shape, [r for b in hole for r in b])  # slits between white and lashes: ink
    gap = grow(grow(gap, -2), 2) & (soft(white.astype(float), 14) < .4)  # not the specks inside a white
    alpha = np.maximum(a_ink, step(soft(body.astype(float), 2.2), .3, .7))
    # rims take their color from further in, so none of the old skin shows on a new one
    solid = alpha > .5
    good = grow(solid, -5)
    tint = np.median(rgb[ink & (dark > 120) & (rgb[..., 0] - rgb[..., 2] > 9)], 0)
    w = soft(good.astype(float), 5)
    fill = np.dstack([soft(rgb[..., c] * good, 5) for c in range(3)])
    fill = (fill + tint * .004) / (w + .004)[..., None]  # hairlines and tips have no inside: plain ink
    inner = step(soft(good.astype(float), 2), .5, .95)[..., None] * good[..., None]
    color = rgb * inner + fill * (1 - inner)
    g = step(soft(gap.astype(float), 2), .2, .6)[..., None]
    color = color * (1 - g) + tint * g
    groups, brow = blobs(solid), np.zeros(ink.shape, bool)
    for side, own in zip((-1, 1), big):
        lids = np.argmax(paint(ink.shape, own), 0)  # height of the lid in every column (0 = none)
        high = []
        for b in groups:
            x0, y0, x1, y1 = box(b)
            x = (x0 + x1) // 2
            if (x - mid) * side > 0 and (y0 + y1) / 2 < (lids[x] or box(own)[1] + 60) - 3 and not any(body[y, p:q].any() for y, p, q in b):
                high.append(b)
        if not high:
            continue
        top = min((b for b in high if size(b) > 1800), key=lambda b: box(b)[1] + box(b)[3])
        for b in high:
            x0, y0, x1, y1 = box(b)
            beside = x1 <= box(top)[0] + 4 or x0 >= box(top)[2] - 4
            if b is top or beside and y0 < box(top)[3] + 45 and size(b) > 60:  # the rest of a cut brow, frown marks
                brow |= paint(ink.shape, b)
    brow = grow(brow, 5)
    for b in groups:  # specks left over from the glow
        if size(b) < 260 and not brow[b[0][0], b[0][1]]:
            for y, p, q in b:
                alpha[max(0, y - 3):y + 4, max(0, p - 3):q + 3] = 0
    for b in groups:  # creases are lighter ink: keep how strong they were
        m = max(dark[y, p:q].max() for y, p, q in b)
        if sum(q - p for _, p, q in b) < 3500 and not any(body[y, p:q].any() for y, p, q in b):
            y0, y1, x0, x1 = b[0][0] - 6, max(r[0] for r in b) + 7, min(r[1] for r in b) - 6, max(r[2] for r in b) + 6
            color[max(0, y0):y1, max(0, x0):x1][~body[max(0, y0):y1, max(0, x0):x1]] = tint
            alpha[max(0, y0):y1, max(0, x0):x1] *= np.where(body[max(0, y0):y1, max(0, x0):x1], 1, min(1, m / 150))
    return color, alpha, brow


def save(job):
    spot, path = job
    frame = np.concatenate([spot[-60:].reshape(-1, 3), spot[:, :30].reshape(-1, 3), spot[:, -30:].reshape(-1, 3)])
    color, alpha, brow = lift(spot, np.median(frame, 0))
    for end, part in ((".png", ~brow), ("~brow.png", brow)):
        out = np.dstack([np.clip(color, 0, 255), alpha * part * 255]).round().astype(np.uint8)
        Image.fromarray(out).save(path + end, optimize=True)


def main(path, *names):
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(float)
    plain = np.median(rgb.reshape(-1, 3), 0)
    parts = [b for b in blobs(np.abs(rgb - plain).max(2) > 26) if size(b) > 12]
    tags, art = [], []
    for b in parts:
        x0, y0, x1, y1 = box(b)
        if 36 < x1 - x0 < 72 and 28 < y1 - y0 < 42 and size(b) > .75 * (x1 - x0) * (y1 - y0):
            tags.append((x0, y0, x1, y1))
        elif x1 - x0 < 200:  # wider: titles and lines
            art.append(b)
    if not tags:
        sys.exit("STOP: no number tags found")
    tags.sort(key=lambda t: (round(t[1] / 60), t[0]))
    sets = [[] for _ in tags]
    for b in art:
        x0, y0, x1, y1 = box(b)
        near = [(t[1], abs(t[0] + t[2] - x0 - x1) / 2, i) for i, t in enumerate(tags) if t[1] > y1]
        if near:
            row = min(n[0] for n in near)
            sets[min((n for n in near if n[0] < row + 40), key=lambda n: n[1])[2]].append(b)
    eyes = [[box(b) for b in pair(s, (t[0] + t[2]) / 2)] for s, t in zip(sets, tags)]
    k = SPAN / np.mean([b[2] - a[0] for a, b in eyes])  # one scale for the whole sheet
    os.makedirs(os.path.join(ART, "eyes"), exist_ok=True)
    each, jobs = len(sets) // len(names), []
    for i, (own, (a, b)) in enumerate(zip(sets, eyes)):
        mine = grow(paint(rgb.shape[:2], [r for p in own for r in p]), 3)
        other = grow(paint(rgb.shape[:2], [r for p in parts if not any(p is q for q in own) for r in p]), 2) & ~mine
        clean = np.pad(np.where(other[..., None], plain, rgb).astype(np.uint8), ((200, 200), (200, 200), (0, 0)), mode="edge")
        mid, line = (a[0] + b[2]) / 2, (a[1] + a[3] + b[1] + b[3]) / 4
        area = [v + 200 for v in (mid - W / k / 2, line - UP / k, mid + W / k / 2, line + (H - UP) / k)]
        spot = Image.fromarray(clean).transform((int(W * PX), int(H * PX)), Image.EXTENT, area, Image.BICUBIC)
        jobs.append((np.asarray(spot).astype(float), os.path.join(ART, "eyes", "{}_{:02d}".format(names[i // each], i % each + 1))))
    with Pool(4) as pool:
        pool.map(save, jobs)
    print(len(jobs), "pairs in", os.path.join(ART, "eyes"))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
