"""2.5D relief renderer.

A scene is a height field plus a material map, built from shapes drawn at
SCALE x the native skin resolution. Shapes are rasterised with PIL, their
cross-section profile comes from a distance transform, and the result is lit
with normals, cast shadows, ambient occlusion and an environment map for the
metals. render() returns a linear-light float image at high resolution and
downsample() produces the native-size sRGB image.

All public coordinates are in native (1x) skin pixels.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SCALE = 8

VOID, BONE, SILVER, GOLD, GLASS, SINEW, IRON = range(7)


def srgb_to_lin(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def hexc(h):
    h = h.lstrip('#')
    return srgb_to_lin([int(h[i:i + 2], 16) for i in (0, 2, 4)])


def fbm(shape, seed, octaves=5, base=8, persistence=0.55):
    """Fractal value noise in [0,1] at the given hi-res shape."""
    rng = np.random.default_rng(seed)
    H, W = shape
    out = np.zeros(shape, np.float32)
    amp, total = 1.0, 0.0
    cell = base
    for _ in range(octaves):
        gh, gw = max(2, H // cell + 2), max(2, W // cell + 2)
        g = rng.random((gh, gw)).astype(np.float32)
        layer = ndimage.zoom(g, (H / (gh - 1), W / (gw - 1)), order=3)[:H, :W]
        if layer.shape != shape:
            layer = np.pad(layer, ((0, H - layer.shape[0]), (0, W - layer.shape[1])), mode='edge')
        out += amp * layer
        total += amp
        amp *= persistence
        cell = max(1, cell // 2)
    out /= total
    lo, hi = np.percentile(out, 1), np.percentile(out, 99)
    return np.clip((out - lo) / (hi - lo + 1e-6), 0, 1)


class Scene:
    def __init__(self, w, h, scale=SCALE, seed=1):
        self.w, self.h, self.s = w, h, scale
        self.W, self.H = w * scale, h * scale
        self.height = np.zeros((self.H, self.W), np.float32)
        self.mat = np.zeros((self.H, self.W), np.uint8)
        self.emit = np.zeros((self.H, self.W, 3), np.float32)
        self.tint = np.ones((self.H, self.W), np.float32)   # albedo multiplier (grime, tarnish)
        self.seed = seed

    # ---------- geometry helpers ----------
    def _mask(self, draw_fn, pad):
        """Rasterise a shape into a full-size boolean mask using a PIL draw callback
        that receives (draw, s) where s converts native coords to hi-res."""
        im = Image.new('L', (self.W, self.H), 0)
        d = ImageDraw.Draw(im)
        draw_fn(d, lambda v: v * self.s)
        return np.asarray(im) > 127

    @staticmethod
    def _bbox(m, pad):
        ys, xs = np.nonzero(m)
        if len(ys) == 0:
            return None
        return (max(0, ys.min() - pad), ys.max() + pad + 1, max(0, xs.min() - pad), xs.max() + pad + 1)

    def shape(self, m, mat, height, profile='bevel', bevel=1.5, mode='max', base=None, tint=None):
        """Add a shape given its boolean mask.
        height/bevel are in native pixels (scaled internally).
        profile: 'round' (circular cross-section), 'bevel' (plate with rounded edge), 'flat'.
        mode: 'max' union, 'add' (stack on top of what's there), 'carve' (subtract), 'set'.
        base: for 'max', the shape sits on this base height (default 0)."""
        bb = self._bbox(m, 2)
        if bb is None:
            return
        y0, y1, x0, x1 = bb
        sub = m[y0:y1, x0:x1]
        d = ndimage.distance_transform_edt(sub).astype(np.float32)  # hi-res px to edge
        s = self.s
        hgt = height * s
        if profile == 'round':
            r = d.max() if bevel is None else bevel * s
            t = np.minimum(d, r)
            prof = np.sqrt(np.maximum(r * r - (r - t) ** 2, 0)) / max(r, 1e-6)
        elif profile == 'bevel':
            bw = max(bevel * s, 1)
            t = np.minimum(d / bw, 1.0)
            prof = np.sqrt(np.maximum(1 - (1 - t) ** 2, 0))
        else:
            prof = np.ones_like(d)
        val = hgt * prof
        val[~sub] = 0
        H = self.height[y0:y1, x0:x1]
        M = self.mat[y0:y1, x0:x1]
        T = self.tint[y0:y1, x0:x1]
        if mode == 'max':
            b = (base or 0) * s
            new = b + val
            w = sub & (new > H)
            H[w] = new[w]
            M[w] = mat
            if tint is not None:
                T[w] = tint
        elif mode == 'add':
            H[sub] += val[sub]
            if mat is not None:
                M[sub] = mat
            if tint is not None:
                T[sub] = tint
        elif mode == 'carve':
            H[sub] -= val[sub]
            if mat is not None:
                M[sub] = mat
            if tint is not None:
                T[sub] *= tint
        elif mode == 'set':
            b = (base or 0) * s
            H[sub] = (b + val)[sub]
            M[sub] = mat
            if tint is not None:
                T[sub] = tint

    # convenience shape builders -------------------------------------------
    def poly(self, pts, **kw):
        m = self._mask(lambda d, s: d.polygon([(s(x), s(y)) for x, y in pts], fill=255), 2)
        self.shape(m, **kw)
        return m

    def ellipse(self, cx, cy, rx, ry, **kw):
        m = self._mask(lambda d, s: d.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)], fill=255), 2)
        self.shape(m, **kw)
        return m

    def rect(self, x0, y0, x1, y1, r=0, **kw):
        m = self._mask(lambda d, s: d.rounded_rectangle([s(x0), s(y0), s(x1) - 1, s(y1) - 1], radius=s(r), fill=255), 2)
        self.shape(m, **kw)
        return m

    def stroke(self, pts, width, **kw):
        """Thick polyline with round joints/caps (good for bones, tendons, ribs)."""
        def fn(d, s):
            P = [(s(x), s(y)) for x, y in pts]
            wpx = s(width)
            d.line(P, fill=255, width=int(round(wpx)), joint='curve')
            r = wpx / 2
            for x, y in (P[0], P[-1]):
                d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        m = self._mask(fn, 2)
        kw.setdefault('profile', 'round')
        if kw['profile'] == 'round':
            kw.setdefault('bevel', width / 2)
        self.shape(m, **kw)
        return m

    def tube(self, pts, r0, r1=None, mat=BONE, flat=1.0, base=0.0, mode='max', tint=None, step=0.35):
        """Organic tube with a radius tapering from r0 to r1 along a polyline (or a
        smooth curve if more than two points are given). Height is the true
        spherical cross-section (times `flat`), so bones and tendons shade like
        real cylinders. Returns the footprint mask."""
        r1 = r0 if r1 is None else r1
        P = np.asarray(pts, np.float32)
        if len(P) > 2:   # Catmull-Rom style smoothing through the control points
            fine = []
            for i in range(len(P) - 1):
                p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
                for t in np.linspace(0, 1, 12, endpoint=False):
                    t2, t3 = t * t, t * t * t
                    fine.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            fine.append(P[-1])
            P = np.asarray(fine, np.float32)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        total = cum[-1] if cum[-1] > 0 else 1
        n = max(2, int(total / step) + 1)
        ts = np.linspace(0, total, n)
        xs = np.interp(ts, cum, P[:, 0]); ys = np.interp(ts, cum, P[:, 1])
        rs = r0 + (r1 - r0) * (ts / total)
        s = self.s
        rmax = max(r0, r1)
        x0 = int(max(0, (xs.min() - rmax - 1) * s)); x1 = int(min(self.W, (xs.max() + rmax + 1) * s))
        y0 = int(max(0, (ys.min() - rmax - 1) * s)); y1 = int(min(self.H, (ys.max() + rmax + 1) * s))
        if x1 <= x0 or y1 <= y0:
            return np.zeros((self.H, self.W), bool)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        hloc = np.full(yy.shape, -1.0, np.float32)
        for cx, cy, r in zip(xs * s, ys * s, rs * s):
            bx0, bx1 = int(max(cx - r - 1, x0)) - x0, int(min(cx + r + 2, x1)) - x0
            by0, by1 = int(max(cy - r - 1, y0)) - y0, int(min(cy + r + 2, y1)) - y0
            if bx1 <= bx0 or by1 <= by0:
                continue
            dx = xx[by0:by1, bx0:bx1] - cx; dy = yy[by0:by1, bx0:bx1] - cy
            hh = np.sqrt(np.maximum(r * r - dx * dx - dy * dy, -1.0))
            hh[r * r - dx * dx - dy * dy < 0] = -1
            np.maximum(hloc[by0:by1, bx0:bx1], hh, out=hloc[by0:by1, bx0:bx1])
        sub = hloc >= 0
        val = np.where(sub, hloc * flat + base * s, 0)
        H = self.height[y0:y1, x0:x1]; M = self.mat[y0:y1, x0:x1]; T = self.tint[y0:y1, x0:x1]
        if mode == 'max':
            w = sub & (val > H)
        elif mode == 'set':
            w = sub
        elif mode == 'add':
            H[sub] += hloc[sub] * flat
            M[sub] = mat
            w = None
        else:  # carve
            H[sub] -= hloc[sub] * flat
            if tint is not None:
                T[sub] *= tint
            w = None
        if w is not None:
            H[w] = val[w]; M[w] = mat
            if tint is not None:
                T[w] = tint
        full = np.zeros((self.H, self.W), bool)
        full[y0:y1, x0:x1] = sub
        return full

    def glow(self, m_or_pts, color, strength=1.0, radius=1.5):
        """Emissive light: a mask (bool array) or a callback is lit with colour."""
        m = m_or_pts
        e = m.astype(np.float32)
        if radius:
            e = ndimage.gaussian_filter(e, radius * self.s * 0.5) * 0.6 + e * 0.6
        self.emit += e[..., None] * np.asarray(color, np.float32)[None, None, :] * strength

    def mask_rect(self, x0, y0, x1, y1):
        m = np.zeros((self.H, self.W), bool)
        s = self.s
        m[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)] = True
        return m

    # ---------- rendering ----------
    def copy(self):
        c = Scene.__new__(Scene)
        c.w, c.h, c.s, c.W, c.H, c.seed = self.w, self.h, self.s, self.W, self.H, self.seed
        c.height, c.mat, c.emit, c.tint = self.height.copy(), self.mat.copy(), self.emit.copy(), self.tint.copy()
        if hasattr(self, '_nz'):
            c._nz = self._nz
        if hasattr(self, 'period'):
            c.period = self.period
        return c

    def render_crop(self, x0, y0, x1, y1, margin=10, **kw):
        """Render only a native-pixel rectangle (plus margin for shadows/AO).
        Noise is generated for the whole frame then sliced so textures line up
        with full renders. Returns linear hi-res pixels for exactly the rect."""
        s = self.s
        mx0, my0 = max(0, x0 - margin), max(0, y0 - margin)
        mx1, my1 = min(self.w, x1 + margin), min(self.h, y1 + margin)
        c = Scene.__new__(Scene)
        c.s, c.seed = s, self.seed
        c.w, c.h = mx1 - mx0, my1 - my0
        c.W, c.H = c.w * s, c.h * s
        sl = (slice(my0 * s, my1 * s), slice(mx0 * s, mx1 * s))
        c.height, c.mat, c.emit, c.tint = self.height[sl], self.mat[sl], self.emit[sl], self.tint[sl]
        c._noise_full = (self._noises(), sl)
        c._origin = (my0 * s, mx0 * s)
        c._full_w, c._full_h = self.W, self.H
        if hasattr(self, 'period'):
            c.period = self.period
        lin = c.render(**kw)
        return lin[(y0 - my0) * s:(y1 - my0) * s, (x0 - mx0) * s:(x1 - mx0) * s]

    def _noises(self):
        if not hasattr(self, '_nz'):
            per = getattr(self, 'period', None)
            if per:
                # tileable scene: noise is generated for one period and repeated, so a
                # crop of exactly one period joins seamlessly with its neighbours
                px, py = per
                ph = py * self.s if py else self.H
                pw = px * self.s if px else self.W
                reps = (-(-self.H // ph), -(-self.W // pw))
                self._nz = tuple(np.tile(fbm((ph, pw), sd, octaves=o, base=b), reps)[:self.H, :self.W]
                                 for sd, o, b in ((self.seed, 6, 48), (self.seed + 7, 4, 6)))
            else:
                self._nz = (fbm(self.height.shape, self.seed, octaves=6, base=48),
                            fbm(self.height.shape, self.seed + 7, octaves=4, base=6))
        return self._nz

    def tileable(self, px=None, py=None):
        """Mark the scene as periodic along x and/or y (native px). The viewer is held
        fixed along a periodic axis so metal sheen does not drift between tiles."""
        self.period = (px, py)
        return self

    def render(self,light=(-0.6, -0.72, 0.5), light_gain=1.0, env_gain=1.0, dim=1.0):
        s = self.s
        if hasattr(self, '_noise_full'):
            (nz0, fn0), sl0 = self._noise_full
            hammer = fn0[sl0]
        else:
            hammer = self._noises()[1]
        metal = (self.mat == SILVER) | (self.mat == GOLD)
        h = self.height + np.where(metal, ndimage.gaussian_filter(hammer, s * 0.25) * s * 0.10, 0).astype(np.float32)
        # normals from height (height already in hi-res pixel units)
        gy, gx = np.gradient(ndimage.gaussian_filter(h, 0.7))
        n = np.dstack([-gx, -gy, np.ones_like(h)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        L = np.asarray(light, np.float32)
        L /= np.linalg.norm(L)

        # cast shadows: march toward the light across the height field
        shadow = np.ones_like(h)
        dirxy = L[:2] / (np.linalg.norm(L[:2]) + 1e-6)
        rise = L[2] / (np.linalg.norm(L[:2]) + 1e-6)
        for step in range(1, 40):
            dist = step * s * 0.35
            sh = ndimage.shift(h, (-dirxy[1] * dist, -dirxy[0] * dist), order=1, mode='nearest')
            blocked = sh - (h + dist * rise)
            shadow = np.minimum(shadow, np.clip(1 - blocked / (0.8 * s), 0, 1))
        shadow = ndimage.gaussian_filter(shadow, s * 0.35)
        shadow = 0.25 + 0.75 * shadow

        # ambient occlusion from local height difference at several radii
        ao = np.ones_like(h)
        for r, k in ((1.0, 0.5), (3.0, 0.35), (8.0, 0.2)):
            occ = ndimage.gaussian_filter(h, r * s) - h
            ao -= k * np.clip(occ / (r * s * 0.9), 0, 1)
        ao = np.clip(ao, 0.15, 1)

        ndl = np.einsum('ijk,k->ij', n, L)
        diff = np.clip(ndl, 0, 1)
        # reflection with a slightly perspective viewer so flat metal shows a travelling sheen
        oy, ox = getattr(self, '_origin', (0, 0))
        fw = getattr(self, '_full_w', self.W)
        fh = getattr(self, '_full_h', self.H)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        f = fw * 1.4
        per = getattr(self, 'period', None) or (None, None)
        vx = np.zeros_like(xx) - 0.08 if per[0] else -(xx + ox - fw / 2) / f
        vy = np.zeros_like(yy) - 0.05 if per[1] else -(yy + oy - fh / 2) / f
        V = np.dstack([vx, vy, np.ones_like(xx)])
        V /= np.linalg.norm(V, axis=2, keepdims=True)
        ndv = np.sum(n * V, axis=2, keepdims=True)
        R = 2 * ndv * n - V
        env = self.environment(R) * env_gain
        Hh = (L + np.array([0, 0, 1], np.float32))
        Hh /= np.linalg.norm(Hh)
        ndh = np.clip(np.einsum('ijk,k->ij', n, Hh), 0, 1)

        out = np.zeros((self.H, self.W, 3), np.float32)
        if hasattr(self, '_noise_full'):
            (nz, fn), sl = self._noise_full
            noise, fine = nz[sl], fn[sl]
        else:
            noise, fine = self._noises()
        T = self.tint[..., None]

        def put(mid, col):
            w = self.mat == mid
            out[w] = col[w]

        lit = (diff * shadow)[..., None]
        amb = ao[..., None]

        # BONE: waxy, aged (yellow-brown staining in cavities), pitted, warm subsurface in shadow
        stain = np.clip((1 - ao) * 2.5 + (noise - 0.45) * 0.9, 0, 1)[..., None]
        bone_alb = hexc('#ebe0c4') * (1 - stain) + hexc('#6e5634') * stain
        pores = np.clip((0.12 - fine) / 0.06, 0, 1)[..., None]
        bone_alb = bone_alb * (0.9 + 0.1 * fine[..., None]) * (1 - 0.35 * pores)
        sss = hexc('#7a3b24') * (1 - shadow[..., None]) * 0.10
        wrap = np.clip((ndl + 0.2) / 1.2, 0, 1)[..., None] * (0.25 + 0.75 * shadow[..., None])
        bone = bone_alb * (0.10 * amb + 1.0 * wrap * amb) + sss + 0.16 * (ndh ** 20)[..., None] * shadow[..., None]
        put(BONE, bone * T * light_gain)

        # SILVER / GOLD: environment reflection with Fresnel and tarnish in cavities
        fres = (1 - np.clip(n[..., 2], 0, 1)) ** 2
        tarnish = np.clip((1 - ao) * 2.2 + (noise - 0.6) * 0.8, 0, 1)[..., None]
        for mid, f0, tc in ((SILVER, hexc('#c8ccce'), hexc('#1d2224')), (GOLD, hexc('#d7a84e'), hexc('#2e1f0a'))):
            refl = env * (f0 + (1 - f0) * fres[..., None])
            spec = (ndh ** 60)[..., None] * shadow[..., None] * 1.6
            col = refl * (0.55 + 0.45 * shadow[..., None]) + spec * f0 + 0.04 * lit * f0
            col = col * (1 - tarnish * 0.75) + tc * tarnish * 0.4
            put(mid, col * amb * T * light_gain)

        # IRON / lacquered black housing
        iron = hexc('#1a1c1f') * (0.3 + 0.7 * lit) * amb + env * 0.08 * (0.3 + fres[..., None]) + (ndh ** 30)[..., None] * 0.25 * shadow[..., None]
        put(IRON, iron * T * light_gain)

        # SINEW: dark, glossy, striated
        sin_alb = hexc('#5a1d17') * (0.6 + 0.4 * fine[..., None])
        sinew = sin_alb * (0.15 + 0.85 * lit) * amb + (ndh ** 40)[..., None] * 0.5 * shadow[..., None] * hexc('#ffd0c0')
        put(SINEW, sinew * T * light_gain)

        # GLASS: black crystal with faint reflections
        # glass must stay perfectly uniform where it is flat (text/digit sprites sit on it),
        # so it uses the fixed straight-down view, not the perspective one
        R0 = np.dstack([2 * n[..., 2] * n[..., 0], 2 * n[..., 2] * n[..., 1], 2 * n[..., 2] ** 2 - 1])
        env0 = self.environment(R0) * env_gain
        glass = hexc('#041210') * 0.6 + env0 * 0.10 * (0.4 + fres[..., None] * 2) + (ndh ** 80)[..., None] * 0.6
        put(GLASS, glass * T)

        # VOID: chapel darkness
        put(VOID, (hexc('#060708') * (0.6 + 0.4 * noise[..., None]) * amb) * T)

        out = out * dim
        # emission with bloom
        out += self.emit
        bloom = ndimage.gaussian_filter(self.emit, (s * 1.6, s * 1.6, 0))
        out += bloom * 0.45
        return out

    @staticmethod
    def environment(R):
        """Studio 'chapel' environment: dark vault, a bright clerestory band above,
        two tall lancet windows left and right, a dim warm floor."""
        rx, ry, rz = R[..., 0], R[..., 1], R[..., 2]
        up = np.clip(-ry, -1, 1)                  # screen-up is -y
        az = np.arctan2(rx, rz + 1e-6)
        sky = 0.05 + 0.9 * np.clip((up - 0.15) / 0.6, 0, 1) ** 1.5
        # broad candle-lit nave in front of the object (gives flat silver its sheen)
        sky += 0.22 * np.exp(-((az + 0.25) ** 2) / 0.05 - ((up - 0.12) ** 2) / 0.04)
        win = np.exp(-((az + 0.9) / 0.12) ** 2) * np.clip(up + 0.6, 0, 1) * 1.6
        win += np.exp(-((az - 1.1) / 0.08) ** 2) * np.clip(up + 0.4, 0, 1) * 1.0
        floor = np.clip(-up - 0.2, 0, 1) * 0.18
        base = sky + win
        col = np.dstack([base + floor * 0.9, base + floor * 0.7, base * 1.05 + floor * 0.5])
        return col.astype(np.float32)


def tonemap(x):
    # gentle filmic shoulder
    a = x / (1 + x * 0.35)
    return a * 1.12


def downsample(lin, scale=SCALE, sharpen=0.35):
    """Area-average in linear light, tone map, sRGB encode, mild unsharp mask."""
    H, W, _ = lin.shape
    small = lin.reshape(H // scale, scale, W // scale, scale, 3).mean(axis=(1, 3))
    small = tonemap(small)
    if sharpen:
        blur = ndimage.gaussian_filter(small, (0.6, 0.6, 0))
        small = small + (small - blur) * sharpen
    return (lin_to_srgb(small) * 255 + 0.5).clip(0, 255).astype(np.uint8)


def hires_preview(lin, max_w=1600):
    img = (lin_to_srgb(tonemap(lin)) * 255).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(img)
    if im.width > max_w:
        im = im.resize((max_w, int(im.height * max_w / im.width)), Image.LANCZOS)
    return im
