"""Clay-style rendering helpers: draw colour + height layers, then shade them
so every shape looks like soft modelling clay (bevels, highlights, grain)."""
import math, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FONT_PATH = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
_fonts = {}
def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(FONT_PATH, size)
    return _fonts[size]

# fixed grain textures (cycled per frame to make the clay "boil")
_rng = np.random.default_rng(7)
GRAIN = [cv2.GaussianBlur(_rng.standard_normal((H, W)).astype(np.float32), (0, 0), 1.2) for _ in range(3)]
BUMPS = [cv2.GaussianBlur(_rng.standard_normal((H, W)).astype(np.float32), (0, 0), 6) * 6 for _ in range(3)]


class Canvas:
    def __init__(self, bg, bg_h=30, frame=0):
        self.col = Image.new("RGB", (W, H), bg)
        self.hgt = Image.new("L", (W, H), bg_h)
        self.dc = ImageDraw.Draw(self.col)
        self.dh = ImageDraw.Draw(self.hgt)
        self.frame = frame
        self.glows = []  # (x, y, r, color, strength)

    def jit(self, key, amt=1.2):
        r = random.Random(hash((self.frame // 1, key)) & 0xffffffff)
        return r.uniform(-amt, amt), r.uniform(-amt, amt)

    def rect(self, box, color, h, r=0):
        if r:
            self.dc.rounded_rectangle(box, r, fill=color)
            self.dh.rounded_rectangle(box, r, fill=h)
        else:
            self.dc.rectangle(box, fill=color)
            self.dh.rectangle(box, fill=h)

    def ellipse(self, box, color, h):
        self.dc.ellipse(box, fill=color)
        self.dh.ellipse(box, fill=h)

    def circle(self, x, y, r, color, h):
        self.ellipse((x - r, y - r, x + r, y + r), color, h)

    def poly(self, pts, color, h):
        pts = [(float(a), float(b)) for a, b in pts]
        self.dc.polygon(pts, fill=color)
        self.dh.polygon(pts, fill=h)

    def line(self, pts, color, h, width):
        self.dc.line(pts, fill=color, width=width, joint="curve")
        self.dh.line(pts, fill=h, width=width, joint="curve")

    def text(self, xy, s, size, color, h, anchor="mm", stroke=0, stroke_col=None, stroke_h=None):
        f = font(size)
        if stroke:
            self.dc.text(xy, s, font=f, fill=color, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_col)
            self.dh.text(xy, s, font=f, fill=h, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_h)
            # inner text slightly higher than its outline
            self.dh.text(xy, s, font=f, fill=min(255, h + 25), anchor=anchor)
            self.dc.text(xy, s, font=f, fill=color, anchor=anchor)
        else:
            self.dc.text(xy, s, font=f, fill=color, anchor=anchor)
            self.dh.text(xy, s, font=f, fill=h, anchor=anchor)

    def text_w(self, s, size):
        b = font(size).getbbox(s)
        return b[2] - b[0]

    def glow(self, x, y, r, color, strength=1.0):
        self.glows.append((x, y, r, color, strength))

    # ---------- final clay shading ----------
    def render(self):
        f = self.frame
        col = np.asarray(self.col).astype(np.float32)
        h_raw = np.asarray(self.hgt).astype(np.float32)
        h = cv2.GaussianBlur(h_raw, (0, 0), 4.5) + BUMPS[f % 3]
        gy, gx = np.gradient(h)
        k = 0.11
        nx, ny, nz = -gx * k, -gy * k, np.ones_like(h)
        n = np.sqrt(nx * nx + ny * ny + 1)
        nx, ny, nz = nx / n, ny / n, nz / n
        L = np.array([-0.55, -0.7, 1.0]); L /= np.linalg.norm(L)
        diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
        Hv = L + np.array([0, 0, 1.0]); Hv /= np.linalg.norm(Hv)
        spec = np.clip(nx * Hv[0] + ny * Hv[1] + nz * Hv[2], 0, 1) ** 28
        shade = 0.42 + 0.78 * diff
        # cast shadow: higher objects shade lower surfaces (offset down-right)
        hb = cv2.GaussianBlur(h_raw, (0, 0), 7)
        M = np.float32([[1, 0, 9], [0, 1, 12]])
        hs = cv2.warpAffine(hb, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        occ = np.clip((hs - h_raw - 15) / 90.0, 0, 1)
        shade *= 1 - 0.38 * occ
        grain = 1 + 0.035 * GRAIN[f % 3]
        out = col * (shade * grain)[..., None] + (spec * 60)[..., None]
        # warm/soft studio grade
        out = out * np.array([1.03, 1.0, 0.96]) + 4
        # glows (lit traffic lights etc.)
        if self.glows:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            for (x, y, r, c, s) in self.glows:
                d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (r * r)
                g = np.exp(-d2) * s
                out += g[..., None] * np.array(c, np.float32) * 0.9
        # vignette
        yy, xx = np.ogrid[0:H, 0:W]
        v = 1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
        out *= v[..., None]
        return np.clip(out, 0, 255).astype(np.uint8)


# ---------- geometry ----------
def rot(px, py, x, y, ang):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return (x + px * c - py * s, y + px * s + py * c)

def rrect_local(cx, cy, w, h, r, n=5):
    pts = []
    r = min(r, w / 2, h / 2)
    corners = [(cx + w / 2 - r, cy - h / 2 + r, -90), (cx + w / 2 - r, cy + h / 2 - r, 0),
               (cx - w / 2 + r, cy + h / 2 - r, 90), (cx - w / 2 + r, cy - h / 2 + r, 180)]
    for (ox, oy, a0) in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts

def shade_col(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def car(cv, x, y, ang, color, eyes="normal", key=0, scale=1.0):
    jx, jy = cv.jit(("car", key), 1.0)
    x += jx; y += jy
    ang += cv.jit(("cara", key), 0.8)[0]
    s = scale
    def P(pts):
        return [rot(px * s, py * s, x, y, ang) for px, py in pts]
    # wheels
    for wx in (-31, 31):
        for wy in (-32, 32):
            cv.poly(P(rrect_local(wx, wy, 14, 26, 6)), (40, 38, 45), 90)
    cv.poly(P(rrect_local(0, 0, 62, 112, 22)), color, 150)            # body
    cv.poly(P(rrect_local(0, -44, 50, 18, 8)), shade_col(color, 1.12), 165)  # bonnet bump
    cv.poly(P(rrect_local(0, -18, 48, 24, 9)), (70, 120, 170), 170)   # windshield
    cv.poly(P(rrect_local(0, 10, 48, 34, 12)), shade_col(color, 1.08), 195)  # roof
    cv.poly(P(rrect_local(0, 36, 44, 12, 5)), (70, 120, 170), 168)    # rear window
    for hx in (-19, 19):
        lx, ly = rot(hx * s, -54 * s, x, y, ang)
        cv.circle(lx, ly, 6 * s, (255, 236, 120), 175)
        tx, ty = rot(hx * s, 55 * s, x, y, ang)
        cv.circle(tx, ty, 5 * s, (230, 50, 50), 170)
    # eyes on the windshield
    for i, ex in enumerate((-11, 11)):
        cx, cy = rot(ex * s, -18 * s, x, y, ang)
        if eyes == "sleepy":
            pts = P(rrect_local(ex, -17, 15, 6, 3))
            cv.poly(pts, (250, 250, 245), 205)
            px_, py_ = rot(ex * s, -16 * s, x, y, ang)
            cv.circle(px_, py_, 2.5 * s, (25, 25, 30), 212)
            continue
        er = (9 if eyes == "scared" else 7.5) * s
        cv.circle(cx, cy, er, (250, 250, 245), 205)
        pr = (3 if eyes == "scared" else 3.6) * s
        px_, py_ = rot(ex * s, -20 * s, x, y, ang)
        cv.circle(px_, py_, pr, (25, 25, 30), 215)
        if eyes in ("angry", "smug"):
            sgn = 1 if ex < 0 else -1
            if eyes == "smug":
                sgn = -sgn
            pts = [(ex - 9, -29 - 3 * sgn), (ex + 9, -29 + 3 * sgn), (ex + 9, -25 + 3 * sgn), (ex - 9, -25 - 3 * sgn)]
            cv.poly(P(pts), (30, 25, 30), 220)


def bubble(cv, x, y, s, size=30, col=(255, 255, 250), txt=(40, 40, 50), key=0, tail=(-1, 1)):
    jx, jy = cv.jit(("bub", key), 1.5)
    x += jx; y += jy
    w = cv.text_w(s, size) + 46
    h = size + 34
    tx, ty = x + tail[0] * w * 0.25, y + tail[1] * h * 0.4
    cv.poly([(tx - 14, ty), (tx + 14, ty), (tx + tail[0] * 18, ty + tail[1] * 30)], col, 200)
    cv.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), col, 200)
    cv.text((x, y + 2), s, size, txt, 235)


def caption(cv, s, y=655, size=36, plate=(255, 247, 228), col=(55, 45, 60), key=0):
    jx, jy = cv.jit(("cap", key), 0.8)
    while cv.text_w(s, size) > 1080:
        size -= 2
    w = cv.text_w(s, size) + 70
    cv.rect((W / 2 - w / 2 + jx, y - 38 + jy, W / 2 + w / 2 + jx, y + 38 + jy), plate, 150, r=30)
    cv.text((W / 2 + jx, y + 2 + jy), s, size, col, 205)


def title_tag(cv, num, s, color=(255, 110, 70), key=0):
    jx, jy = cv.jit(("tag", key), 0.8)
    size = 34
    w = cv.text_w(s, size) + 120
    x0, y0 = 30 + jx, 26 + jy
    cv.rect((x0, y0, x0 + w, y0 + 68), (255, 247, 228), 150, r=30)
    cv.circle(x0 + 38, y0 + 34, 24, color, 190)
    cv.text((x0 + 38, y0 + 36), str(num), 30, (255, 255, 255), 225)
    cv.text((x0 + 74, y0 + 36), s, size, (55, 45, 60), 205, anchor="lm")


def stamp(cv, s, t, x=W / 2, y=300, size=110, key=0):
    """Big clay 'BAHAYA!' stamp that pops in (t = seconds since appear)."""
    if t < 0:
        return
    k = 1 + 0.7 * max(0, 1 - t / 0.25) ** 2  # squash-in
    sz = int(size * k)
    jx, jy = cv.jit(("stamp", key), 1.5)
    w = cv.text_w(s, sz) + 80
    h = sz + 60
    cv.rect((x - w / 2 + jx, y - h / 2 + jy, x + w / 2 + jx, y + h / 2 + jy), (225, 40, 50), 175, r=36)
    cv.rect((x - w / 2 + 14 + jx, y - h / 2 + 14 + jy, x + w / 2 - 14 + jx, y + h / 2 - 14 + jy), (255, 248, 235), 185, r=26)
    cv.text((x + jx, y + 4 + jy), s, sz, (225, 40, 50), 230)


def tree(cv, x, y, r=34, key=0):
    jx, jy = cv.jit(("tree", key), 0.7)
    x += jx; y += jy
    cv.circle(x, y, r, (60, 150, 70), 150)
    cv.circle(x - r * 0.35, y - r * 0.3, r * 0.55, (85, 175, 80), 185)
    cv.circle(x + r * 0.4, y + r * 0.1, r * 0.45, (70, 160, 72), 170)


def flower(cv, x, y, c, key=0):
    jx, jy = cv.jit(("fl", key), 0.6)
    for a in range(0, 360, 72):
        cv.circle(x + jx + 7 * math.cos(math.radians(a)), y + jy + 7 * math.sin(math.radians(a)), 6, c, 110)
    cv.circle(x + jx, y + jy, 5, (255, 220, 80), 125)


# ---------- easing ----------
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))

def lerp(a, b, t):
    return a + (b - a) * t

def ease_in_out(t):
    t = clamp(t); return t * t * (3 - 2 * t)

def ease_out(t):
    t = clamp(t); return 1 - (1 - t) ** 3

def ease_in(t):
    t = clamp(t); return t ** 2.4

def seg(t, t0, t1):
    return clamp((t - t0) / (t1 - t0))
