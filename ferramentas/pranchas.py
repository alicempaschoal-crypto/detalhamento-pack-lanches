"""Compose plan sheets (drawing area of the A4 LayOut template, 287x172 mm @300dpi)."""
import numpy as np, pickle, json, os
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

SC = '/tmp/claude-0/s/066271757716/scratchpad/'
OUT = '/home/user/detalhamento-pack-lanches/plantas/'
os.makedirs(OUT, exist_ok=True)
DPI = 300
CW, CH = int(287 / 25.4 * DPI), int(172 / 25.4 * DPI)   # 3390 x 2031
FONT = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def F(sz, w='Regular'): return ImageFont.truetype(FONT % w, sz)
RED = (205, 32, 39); ORANGE = (226, 110, 30); YEL = (242, 196, 36); DARK = (40, 40, 40); TEAL = (43, 76, 79); GREY = (110, 110, 110)

R = {r['i']: r for r in pickle.load(open(SC + 'tops_bbox.pkl', 'rb'))}

def fmt(v): return ('%.2f' % v).replace('.', ',')

class Floor:
    def __init__(s, render_c, render_s, render_wh, yr, xr, S, ox, oy):
        s.rc, s.rs, s.rwh = render_c, render_s, render_wh   # render center (x,y), px/m, (W,H)
        s.yr, s.xr, s.S, s.ox, s.oy = yr, xr, S, ox, oy      # y range shown (max->left), x range (max->top), sheet px/m, offset
    def rpx(s, x, y):
        W, H = s.rwh; return (W / 2 - (y - s.rc[1]) * s.rs, H / 2 - (x - s.rc[0]) * s.rs)
    def p(s, x, y):  # sheet px
        return (s.ox + (s.yr[1] - y) * s.S, s.oy + (s.xr[1] - x) * s.S)
    def crop(s, img):
        a = s.rpx(s.xr[1], s.yr[1]); b = s.rpx(s.xr[0], s.yr[0])
        im = img.crop((int(a[0]), int(a[1]), int(b[0]), int(b[1])))
        w = int((s.yr[1] - s.yr[0]) * s.S); h = int((s.xr[1] - s.xr[0]) * s.S)
        return im.resize((w, h), Image.LANCZOS)
    def wallmask(s, path):
        m = np.array(Image.open(path).convert('L')) < 60
        return m
    def sample(s, mask, x0, y0, x1, y1, n=None):
        L = np.hypot(x1 - x0, y1 - y0); n = n or int(L * s.rs * 2)
        t = np.linspace(0, 1, n); xs = x0 + (x1 - x0) * t; ys = y0 + (y1 - y0) * t
        px = np.array([s.rpx(a, b) for a, b in zip(xs, ys)])
        ok = (px[:, 0] >= 0) & (px[:, 0] < mask.shape[1]) & (px[:, 1] >= 0) & (px[:, 1] < mask.shape[0])
        v = np.zeros(n, bool); v[ok] = mask[px[ok, 1].astype(int), px[ok, 0].astype(int)]
        return t * L, v

def runs(v):
    out = []; i = 0
    while i < len(v):
        j = i
        while j < len(v) and v[j] == v[i]: j += 1
        out.append((v[i], i, j)); i = j
    return out

def tick(d, x, y, sz=9, col=RED, w=3):
    d.line([(x - sz, y + sz), (x + sz, y - sz)], fill=col, width=w)

def text_c(img, d, xy, txt, font, col, rot=0, bg=None):
    if rot == 0:
        bb = d.textbbox((0, 0), txt, font=font); w, h = bb[2] - bb[0], bb[3] - bb[1]
        if bg: d.rectangle([xy[0] - w / 2 - 4, xy[1] - h / 2 - 6, xy[0] + w / 2 + 4, xy[1] + h / 2 + 2], fill=bg)
        d.text((xy[0] - w / 2, xy[1] - h / 2 - bb[1]), txt, font=font, fill=col)
    else:
        bb = d.textbbox((0, 0), txt, font=font); w, h = bb[2] - bb[0] + 8, bb[3] + 8
        t = Image.new('RGBA', (w, h), (255, 255, 255, 0)); td = ImageDraw.Draw(t)
        if bg: td.rectangle([0, 0, w, h], fill=bg + (255,))
        td.text((4, 2), txt, font=font, fill=col)
        t = t.rotate(rot, expand=True)
        img.paste(t, (int(xy[0] - t.width / 2), int(xy[1] - t.height / 2)), t)

def chain(img, d, fl, pts, axis, at, off=0, col=RED, font=None, minlab=0.06, ext=None, labels=None):
    """pts: list of coordinates along axis ('y' -> horizontal on sheet, 'x' -> vertical), at: fixed other coord"""
    font = font or F(24, 'Medium')
    pts = sorted(set(round(p, 3) for p in pts))
    P = [(fl.p(at, q) if axis == 'y' else fl.p(q, at)) for q in pts]
    if axis == 'y': P = [(a, b - off) for a, b in P]
    else: P = [(a + off, b) for a, b in P]
    d.line([P[0], P[-1]], fill=col, width=2)
    for k, (a, b) in enumerate(P):
        tick(d, a, b, col=col)
        if ext is not None:
            e = fl.p(at, pts[k]) if axis == 'y' else fl.p(pts[k], at)
            d.line([e, (a, b)], fill=col, width=1)
    for k in range(len(pts) - 1):
        L = abs(pts[k + 1] - pts[k])
        if L < minlab: continue
        m = ((P[k][0] + P[k + 1][0]) / 2, (P[k][1] + P[k + 1][1]) / 2)
        s = labels[k] if labels else fmt(L)
        if not s: continue
        if axis == 'y':
            text_c(img, d, (m[0], m[1] - 18), s, font, col)
        else:
            text_c(img, d, (m[0] - 18, m[1]), s, font, col, rot=90)

def scan_chain(img, d, fl, mask, axis, at, lo, hi, furn, off=0, minseg=0.08):
    """interior chain from wall mask + furniture boxes along a line"""
    if axis == 'y': t, v = fl.sample(mask, at, hi, at, lo)
    else: t, v = fl.sample(mask, hi, at, lo, at)
    coord = hi - t
    pts = []
    rr = runs(v)
    # wall faces
    for val, i, j in rr:
        if val and (j - i) / len(v) * (hi - lo) > 0.04:
            pts += [coord[i], coord[j - 1]]
    for fi in furn:
        r = R[fi]; lo3, hi3 = r['lo'], r['hi']
        if axis == 'y' and lo3[0] <= at <= hi3[0]: pts += [lo3[1], hi3[1]]
        if axis == 'x' and lo3[1] <= at <= hi3[1]: pts += [lo3[0], hi3[0]]
    pts = sorted(p for p in pts if lo - 0.01 <= p <= hi + 0.01)
    # keep only first wall-face at each end inside, drop tiny segments
    clean = []
    for p in pts:
        if not clean or p - clean[-1] > minseg: clean.append(p)
    # remove pure wall-thickness spans (segment fully wall)
    if len(clean) >= 2:
        labs = []
        for a_, b_ in zip(clean[:-1], clean[1:]):
            mid = (a_ + b_) / 2
            px = fl.rpx(at, mid) if axis == 'y' else fl.rpx(mid, at)
            iswall = mask[int(px[1]), int(px[0])] if 0 <= px[1] < mask.shape[0] and 0 <= px[0] < mask.shape[1] else False
            labs.append('' if (iswall or (b_ - a_) < 0.25) else fmt(b_ - a_))
        chain(img, d, fl, clean, axis, at, off=off, labels=labs)
    return clean

def num(d, xy, n, r=26, col=ORANGE):
    d.ellipse([xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r], fill=(255, 255, 255), outline=col, width=4)
    f = F(26, 'Bold'); bb = d.textbbox((0, 0), str(n), font=f)
    d.text((xy[0] - (bb[2] - bb[0]) / 2 - bb[0], xy[1] - (bb[3] - bb[1]) / 2 - bb[1]), str(n), font=f, fill=col)

def room(img, d, fl, x, y, name, area=None, pd=None, nivel=None, rot=0, size=30):
    p = fl.p(x, y); lines = [(name, F(size, 'Bold'), DARK)]
    if area: lines.append(('A = %s m²' % fmt(area), F(size - 8), DARK))
    if pd: lines.append(('P.D. = %s' % fmt(pd), F(size - 8), DARK))
    yy = p[1] - (len(lines) - 1) * (size - 2) / 2
    for s, f, c in lines:
        text_c(img, d, (p[0], yy), s, f, c, bg=(255, 255, 255)); yy += size + 2
    if nivel is not None:
        level(d, (p[0], yy + 14), nivel)

def level(d, xy, v):
    x, y = xy; f = F(22, 'Medium')
    s = ('+' if v >= 0 else '') + fmt(v)
    d.polygon([(x - 46, y - 10), (x - 30, y - 10), (x - 38, y + 4)], outline=DARK, fill=None)
    d.line([(x - 50, y - 10), (x + 40, y - 10)], fill=DARK, width=2)
    d.text((x - 26, y - 36), s, font=f, fill=DARK)

def legend_table(d, x, y, title, rows, w=1500, fs=22, cols=1, colw=None):
    d.text((x, y), title, font=F(26, 'Bold'), fill=TEAL); y += 44
    d.line([(x, y - 8), (x + w, y - 8)], fill=TEAL, width=2)
    n = len(rows); per = (n + cols - 1) // cols; colw = colw or w // cols
    for k, (n_, txt) in enumerate(rows):
        c = k // per; r_ = k % per
        xx = x + c * colw; yy = y + r_ * (fs + 16)
        if n_ is not None: num(d, (xx + 18, yy + fs / 2 + 2), n_, r=17)
        d.text((xx + 44, yy), txt, font=F(fs), fill=DARK)
    return y + per * (fs + 16)

def north(d, xy):
    x, y = xy
    d.ellipse([x - 40, y - 40, x + 40, y + 40], outline=DARK, width=3)
    d.polygon([(x, y - 52), (x - 14, y + 10), (x, y), (x + 14, y + 10)], fill=DARK)

def scale_bar(d, x, y, S, label):
    seg = 1.0 if S < 200 else 0.4
    w = S * seg
    for k in range(5):
        d.rectangle([x + k * w, y, x + (k + 1) * w, y + 14], fill=DARK if k % 2 == 0 else (255, 255, 255), outline=DARK, width=2)
    f = F(20)
    for k in (0, 1, 5): d.text((x + k * w - 6, y + 20), ('%g' % (k * seg)).replace('.', ','), font=f, fill=DARK)
    d.text((x + 5 * w + 20, y - 4), label, font=F(24, 'Bold'), fill=DARK)

def alert(d, x, y, w, lines):
    f = F(21, 'Medium'); h = 22 + len(lines) * 30
    d.rectangle([x, y, x + w, y + h], outline=RED, width=3)
    yy = y + 12
    for s in lines: d.text((x + 16, yy), s, font=f, fill=RED); yy += 30
    return y + h

def title(d, x, y, t, sub):
    d.text((x, y), t, font=F(40, 'Bold'), fill=TEAL)
    d.text((x, y + 52), sub, font=F(24), fill=GREY)
