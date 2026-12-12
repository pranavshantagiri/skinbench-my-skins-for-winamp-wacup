"""Turn a native-resolution boolean mask into region.txt polygons.

Boundaries are traced on the pixel-corner lattice so every polygon covers
exactly the mask pixels (GDI regions exclude the right/bottom edge, which is
what corner coordinates give). Holes are removed by cutting the shape along
vertical seams through each hole; the resulting pieces only share edges and
never overlap, so the region is identical under GDI's ALTERNATE and WINDING
fill rules and under a plain union.
"""
import numpy as np
from scipy import ndimage


def _holes(mask):
    lab, n = ndimage.label(~mask)
    H, W = mask.shape
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    out = []
    for i in range(1, n + 1):
        if i in border:
            continue
        ys, xs = np.nonzero(lab == i)
        out.append((xs.min(), xs.max(), ys.min(), ys.max()))
    return out


def trace(mask, seams=()):
    """Return a list of clockwise loops [(x,y),...] on the corner lattice.
    `seams` are x positions (pixel boundaries) that act as walls."""
    H, W = mask.shape
    m = np.pad(mask, 1)
    seam = set(seams)
    edges = {}

    def add(a, b):
        edges.setdefault(a, []).append(b)

    for y in range(H):
        for x in range(W):
            if not m[y + 1, x + 1]:
                continue
            if not m[y, x + 1]:
                add((x, y), (x + 1, y))
            if not m[y + 1, x + 2] or (x + 1) in seam:
                add((x + 1, y), (x + 1, y + 1))
            if not m[y + 2, x + 1]:
                add((x + 1, y + 1), (x, y + 1))
            if not m[y + 1, x] or x in seam:
                add((x, y + 1), (x, y))
    loops = []
    while edges:
        start = next(iter(edges))
        loop = [start]
        cur = start
        prev_dir = None
        while True:
            outs = edges[cur]
            if len(outs) == 1:
                nxt = outs.pop()
            else:  # pinch point: prefer turning right (keeps loops simple)
                def turn(n_):
                    d = (n_[0] - cur[0], n_[1] - cur[1])
                    if prev_dir is None:
                        return 0
                    cross = prev_dir[0] * d[1] - prev_dir[1] * d[0]
                    return -cross
                outs.sort(key=turn)
                nxt = outs.pop(0)
            if not outs:
                del edges[cur]
            prev_dir = (nxt[0] - cur[0], nxt[1] - cur[1])
            cur = nxt
            if cur == start:
                break
            loop.append(cur)
        loops.append(_collinear(loop))
    return loops


def _collinear(loop):
    out = []
    n = len(loop)
    for i in range(n):
        a, b, c = loop[i - 1], loop[i], loop[(i + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
            out.append(b)
    return out


def _dp(points, eps):
    """Douglas-Peucker on a closed loop (keeps the two farthest points as anchors)."""
    if len(points) < 6 or eps <= 0:
        return points
    P = np.asarray(points, float)

    def rec(a, b):
        if b <= a + 1:
            return [a]
        seg = P[b % len(P)] - P[a]
        L = np.hypot(*seg) or 1e-9
        idx = np.arange(a + 1, b)
        d = np.abs(np.cross(seg, P[idx % len(P)] - P[a])) / L
        k = int(np.argmax(d))
        if d[k] > eps:
            m = idx[k]
            return rec(a, m) + rec(m, b)
        return [a]

    i0 = 0
    i1 = int(np.argmax(np.hypot(*(P - P[0]).T)))
    keep = rec(i0, i1) + rec(i1, len(P))
    return [tuple(map(int, P[i % len(P)])) for i in keep]


def region_polys(mask, eps=0.0):
    seams = []
    for (x0, x1, y0, y1) in _holes(mask):
        seams.append(int((x0 + x1 + 1) // 2))
    loops = trace(mask, seams)
    return [_dp(l, eps) if eps else l for l in loops if len(l) >= 3]


def rasterize(polys, shape, rule='alternate'):
    """Exact pixel-centre scanline fill of all polygons together, the way GDI's
    CreatePolyPolygonRgn fills them (ALTERNATE = even-odd, WINDING = nonzero)."""
    H, W = shape
    out = np.zeros(shape, bool)
    edges = []
    for p in polys:
        for i in range(len(p)):
            (x0, y0), (x1, y1) = p[i], p[(i + 1) % len(p)]
            if y0 != y1:
                edges.append((x0, y0, x1, y1))
    E = np.asarray(edges, float)
    xs_c = np.arange(W) + 0.5
    for y in range(H):
        yc = y + 0.5
        lo = np.minimum(E[:, 1], E[:, 3]); hi = np.maximum(E[:, 1], E[:, 3])
        sel = (lo <= yc) & (hi > yc)
        if not sel.any():
            continue
        e = E[sel]
        t = (yc - e[:, 1]) / (e[:, 3] - e[:, 1])
        xi = e[:, 0] + t * (e[:, 2] - e[:, 0])
        wdir = np.sign(e[:, 3] - e[:, 1])
        cross = xi[None, :] < xs_c[:, None]
        if rule == 'alternate':
            out[y] = (cross.sum(axis=1) % 2) == 1
        else:
            out[y] = (cross * wdir[None, :]).sum(axis=1) != 0
    return out


def section(name, polys):
    counts = ', '.join(str(len(p)) for p in polys)
    pts = ', '.join(f'{x},{y}' for p in polys for (x, y) in p)
    return f'[{name}]\nNumPoints={counts}\nPointList={pts}\n'
