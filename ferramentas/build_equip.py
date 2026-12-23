"""Pranchas de equipamentos: medida de cada bancada, cuba e chapa (térreo, 1:50)."""
import sys, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/066271757716/scratchpad/tools')
from pranchas import *
from subparts import parts, T as TRI

FLOOR = 0.95
FA = Floor((44.35, 6.4), 300, (3900, 2010), (-0.1, 12.9), (41.0, 47.7), 236.22, 160, 230)
FB = Floor((44.35, 14.8), 300, (2340, 2010), (10.9, 18.7), (41.0, 47.7), 236.22, 150, 230)

_cache = {}
def P(top, name, k=None, depth=1):
    key = (top, depth)
    if key not in _cache: _cache[key] = sorted(parts(top, depth), key=lambda x: (round(x[1][1], 2), round(x[1][0], 2)))
    L = [p for p in _cache[key] if p[0].startswith(name) and max((p[2] - p[1])[:2]) > 0.08]
    if k is None:
        lo = np.min([p[1] for p in L], 0); hi = np.max([p[2] for p in L], 0); ix = np.concatenate([p[3] for p in L])
    else: _, lo, hi, ix = L[k]
    return lo, hi, ix

def top_h(ix):
    """altura da maior superfície horizontal voltada para cima (tampo)"""
    t = TRI[ix]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1)
    up = (np.abs(n[:, 2]) > 0.98 * a) & (a > 0)
    if not up.any(): return None
    z = np.round(t[up, :, 2].mean(1), 2); w = a[up]
    zs = {}
    for zz, ww in zip(z, w): zs[zz] = zs.get(zz, 0) + ww
    m = max(zs.values())
    return max(z for z in zs if zs[z] >= 0.6 * m) - FLOOR  # tampo = nível alto com área comparável à maior

# código, descrição, (top, nome, índice), prancha, tipo
ITEMS = [
    ('B01', 'Bancada de pré-preparo, lavagem e desinfecção (inox)', (215, 'Diferença', None), 'A', 'b'),
    ('C01', 'Cuba pré-preparo — Pianette Gourmet RG 75 inox', (215, 'cuba-pianette-gourmet-rg-75-inox#1', 0), 'A', 'c'),
    ('C02', 'Cuba pré-preparo — Pianette Gourmet RG 75 inox', (215, 'cuba-pianette-gourmet-rg-75-inox#1', 1), 'A', 'c'),
    ('Q01', 'Chapa bifeteira 150 (a gás ou elétrica: a definir)', (41, 'Chapa Bifeteira-40g#4', None), 'A', 'q'),
    ('Q02', 'Chapa bifeteira 90', (42, 'Chapa Bifeteira-40g#4', None), 'A', 'q'),
    ('Q03', 'Chapa bifeteira 150', (30, 'Chapa Bifeteira-40g#4', None), 'A', 'q'),
    ('Q04', 'Chapa de pão', (84, 'CHAPA PÃO', 0), 'A', 'q'),
    ('Q05', 'Chapa de pão', (84, 'CHAPA PÃO', 1), 'A', 'q'),
    ('Q06', 'Chapa de montagem', (84, 'CHAPA MONTAGEM', 0), 'A', 'q'),
    ('Q07', 'Chapa de montagem', (84, 'CHAPA MONTAGEM', 1), 'A', 'q'),
    ('E01', 'Banho-maria (entre as chapas)', (84, 'BANHO MARIA', None), 'A', 'q'),
    ('B02', 'Bancada lateral inox — tampo contínuo', (75, 'Diferença', None), 'A', 'b'),
    ('B03', 'Balcão refrigerado sob a bancada lateral', (75, 'balcão refrigerado 01', None), 'A', 'b'),
    ('C03', 'Cuba bancada lateral — Mekal LR 50 inox', (75, 'cuba-simples-para-cozinha-linha-lr-50-r10-', 0), 'A', 'c'),
    ('C04', 'Cuba bancada lateral — Mekal LR 50 inox', (75, 'cuba-simples-para-cozinha-linha-lr-50-r10-', 1), 'A', 'c'),
    ('C05', 'Cuba bancada lateral — Mekal LR 50 inox', (75, 'cuba-simples-para-cozinha-linha-lr-50-r10-', 2), 'A', 'c'),
    ('B04', 'Bancada de montagem refrigerada (meta: até 4,50 m)', (78, 'Cuba 50x40x25#2', None), 'A', 'b'),
    ('C06', 'Conjunto de cubas GN embutido na montagem', (78, 'Agrupar#51', 0), 'A', 'c'),
    ('C07', 'Conjunto de cubas GN embutido na montagem', (78, 'Agrupar#51', 1), 'A', 'c'),
    ('B05', 'Bancada de embalagem 1', (65, 'Cuba 50x40x25#5', None), 'B', 'b'),
    ('B06', 'Bancada de embalagem 2', (66, 'Cuba 50x40x25#5', None), 'B', 'b'),
    ('B07', 'Lavatório de desinfecção de mãos (funcionários)', (73, 'Agrupar#81', None), 'B', 'b'),
    ('B08', 'Balcão caixa WhatsApp / expedição — tampo', (77, '(geom)', None), 'B', 'b'),
    ('B09', 'Balcão de atendimento ao cliente', (89, '(geom)', None), 'B', 'b'),
    ('V01', 'Vitrine de doces embutida no balcão (medida a confirmar)', (90, 'Agrupar#192', None), 'B', 'b'),
]
G = {}
for code, txt, sel, sh, kind in ITEMS:
    lo, hi, ix = P(*sel)
    G[code] = dict(lo=lo, hi=hi, ix=ix, txt=txt, sh=sh, kind=kind)
    sx = abs(round(hi[0], 3) - round(lo[0], 3)); sy = abs(round(hi[1], 3) - round(lo[1], 3))
    G[code]['C'], G[code]['P'] = max(sx, sy), min(sx, sy)
    if kind == 'c': G[code]['H'] = hi[2] - lo[2]
    elif kind == 'q': G[code]['H'] = hi[2] - FLOOR
    else:
        th = top_h(ix); G[code]['H'] = th if th and th > 0.3 else hi[2] - FLOOR
    print(code, '%.2f x %.2f  h %s' % (G[code]['C'], G[code]['P'], G[code]['H']), txt)

def tag(img, d, fl, code, dx=0, dy=0):
    g = G[code]; c = fl.p((g['lo'][0] + g['hi'][0]) / 2, (g['lo'][1] + g['hi'][1]) / 2)
    f = F(22, 'Bold'); bb = d.textbbox((0, 0), code, font=f); w = bb[2] - bb[0] + 16; h = 32
    x, y = c[0] + dx, c[1] + dy
    d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], 8, fill=(255, 255, 255), outline=ORANGE, width=3)
    d.text((x - (bb[2] - bb[0]) / 2 - bb[0], y - (bb[3] - bb[1]) / 2 - bb[1]), code, font=f, fill=ORANGE)

def hy(img, d, fl, pts, at, off):      # cota ao longo de y (horizontal na folha)
    chain(img, d, fl, pts, 'y', at, off=off, ext=True)
def vx(img, d, fl, pts, at, off):      # cota ao longo de x (vertical na folha)
    chain(img, d, fl, pts, 'x', at, off=off, ext=True)
lo = lambda c, a: G[c]['lo'][a]; hi = lambda c, a: G[c]['hi'][a]

def canvas_from(fl, base):
    im = Image.new('RGB', (CW, CH), 'white'); im.paste(fl.crop(Image.open(base).convert('RGB')), (fl.ox, fl.oy))
    return im, ImageDraw.Draw(im)

ALERT = ['** Medidas do modelo final; conferir no local e com o fornecedor do inox antes da encomenda.',
         '** C × P = comprimento × profundidade; h = altura do tampo acabado; cubas: prof. = altura do corpo.',
         '** Bancada de montagem B04: 3,02 m no modelo; o cliente pediu até 4,50 m (a definir).']

# ================= PRANCHA A — FUNDOS E LINHA QUENTE
img, d = canvas_from(FA, SC + 'eqA.png')
# pré-preparo
vx(img, d, FA, [lo('B01', 0), lo('C01', 0), hi('C01', 0), lo('C02', 0), hi('C02', 0), hi('B01', 0)], hi('B01', 1), -60)
vx(img, d, FA, [lo('B01', 0), hi('B01', 0)], lo('B01', 1), 50)
hy(img, d, FA, [lo('B01', 1), lo('C01', 1), hi('C01', 1), hi('B01', 1)], lo('B01', 0), -50)
hy(img, d, FA, [lo('B01', 1), hi('B01', 1)], lo('B01', 0), -105)
# chapas 150 + 90 + 150
vx(img, d, FA, [lo('Q01', 0), hi('Q01', 0), hi('Q02', 0), hi('Q03', 0)], lo('Q01', 1), 50)
vx(img, d, FA, [lo('Q01', 0), hi('Q03', 0)], lo('Q01', 1), 120)
hy(img, d, FA, [lo('Q01', 1), hi('Q01', 1)], lo('Q01', 0), -50)
# estação quente
vx(img, d, FA, [lo('Q06', 0), hi('Q06', 0), hi('E01', 0), hi('Q07', 0)], hi('Q06', 1), -60)
hy(img, d, FA, [lo('Q04', 1), lo('Q06', 1), hi('Q06', 1)], lo('Q06', 0), -50)
hy(img, d, FA, [lo('E01', 1), hi('E01', 1)], hi('Q07', 0), 50)
# bancada lateral, balcão refrigerado e cubas
hy(img, d, FA, [lo('B02', 1), hi('B02', 1)], hi('B02', 0), 75)
hy(img, d, FA, [lo('B02', 1), lo('C03', 1), hi('C03', 1), lo('C04', 1), hi('C04', 1), lo('C05', 1), hi('C05', 1), hi('B03', 1)], lo('B02', 0), -45)
hy(img, d, FA, [lo('B03', 1), hi('B03', 1)], lo('B02', 0), -115)
vx(img, d, FA, [lo('B02', 0), hi('B02', 0)], lo('B02', 1), 50)
vx(img, d, FA, [lo('C03', 0), hi('C03', 0)], lo('C03', 1), 40)
# montagem + cubas GN
vx(img, d, FA, [lo('B04', 0), lo('C06', 0), hi('C06', 0), lo('C07', 0), hi('C07', 0), hi('B04', 0)], lo('B04', 1), 50)
vx(img, d, FA, [lo('B04', 0), hi('B04', 0)], hi('B04', 1), -60)
hy(img, d, FA, [lo('B04', 1), lo('C06', 1), hi('C06', 1), hi('B04', 1)], lo('B04', 0), -50)
hy(img, d, FA, [lo('B04', 1), hi('B04', 1)], lo('B04', 0), -105)
for c in [k for k, g in G.items() if g['sh'] == 'A']:
    dy = {'Q04': -22, 'Q05': -22, 'Q06': 22, 'Q07': 22, 'C03': 0, 'B02': -30, 'B03': 250}.get(c, 0)
    dx = {'B02': -330, 'B03': -60}.get(c, 0)
    tag(img, d, FA, c, dx, dy)
title(d, 150, 40, 'PLANTA DE EQUIPAMENTOS — BANCADAS, CUBAS E CHAPAS · FUNDOS E LINHA QUENTE', 'Térreo · cotas de cada peça em metros · códigos conforme o quadro (prancha frente)')
scale_bar(d, CW - 760, 70, FA.S, 'ESC. 1:50')
alert(d, 150, 1840, 2300, ALERT)
img.save(OUT + '07_equipamentos_fundos.png', dpi=(DPI, DPI)); print('saved A')

# ================= PRANCHA B — FRENTE + QUADRO
img, d = canvas_from(FB, SC + 'eqB.png')
vx(img, d, FB, [lo('B05', 0), hi('B05', 0)], lo('B05', 1), 50)
vx(img, d, FB, [lo('B06', 0), hi('B06', 0)], hi('B06', 1), -60)
hy(img, d, FB, [lo('B05', 1), hi('B05', 1), lo('B06', 1), hi('B06', 1)], lo('B05', 0), -50)
hy(img, d, FB, [lo('B07', 1), hi('B07', 1)], hi('B07', 0), 60)
vx(img, d, FB, [lo('B07', 0), hi('B07', 0)], hi('B07', 1), -50)
vx(img, d, FB, [lo('B08', 0), hi('B08', 0)], hi('B08', 1), -60)
hy(img, d, FB, [lo('B08', 1), hi('B08', 1)], lo('B08', 0), -50)
vx(img, d, FB, [lo('B09', 0), hi('B09', 0)], hi('B09', 1), -60)
hy(img, d, FB, [lo('B09', 1), hi('B09', 1)], lo('B09', 0), -50)
vx(img, d, FB, [lo('V01', 0), hi('V01', 0)], lo('V01', 1), 50)
hy(img, d, FB, [lo('V01', 1), hi('V01', 1)], hi('V01', 0), 50)
for c in [k for k, g in G.items() if g['sh'] == 'B']:
    tag(img, d, FB, c, {'V01': -40}.get(c, 0), {'V01': -40, 'B09': 25}.get(c, 0))
title(d, 150, 40, 'PLANTA DE EQUIPAMENTOS — BANCADAS, CUBAS E CHAPAS · FRENTE', 'Térreo · cotas de cada peça em metros')
scale_bar(d, CW - 760, 70, FB.S, 'ESC. 1:50')
# quadro
x0, y = 2080, 230; cw = [90, 640, 200, 110]
d.text((x0, y), 'QUADRO DE BANCADAS, CUBAS E CHAPAS', font=F(26, 'Bold'), fill=TEAL); y += 44
d.line([(x0, y - 8), (x0 + sum(cw), y - 8)], fill=TEAL, width=2)
for k, hd in enumerate(['CÓD.', 'ITEM', 'C × P (m)', 'h (m)']):
    d.text((x0 + sum(cw[:k]), y), hd, font=F(18, 'Bold'), fill=GREY)
y += 30
fs = F(18)
for code, txt, _, _, kind in ITEMS:
    g = G[code]
    h = ('prof. ' + fmt(g['H'])) if kind == 'c' else (fmt(g['H']) if g['H'] else '—')
    if code == 'B09': h = '1,00 / 0,75'  # balcão cliente / tampo de trabalho
    t = txt if len(txt) <= 58 else txt[:56] + '…'
    d.text((x0, y), code, font=F(18, 'Bold'), fill=ORANGE)
    d.text((x0 + cw[0], y), t, font=fs, fill=DARK)
    d.text((x0 + cw[0] + cw[1], y), '%s × %s' % (fmt(g['C']), fmt(g['P'])), font=fs, fill=DARK)
    d.text((x0 + sum(cw[:3]), y), h, font=fs, fill=DARK)
    y += 29
    d.line([(x0, y - 4), (x0 + sum(cw), y - 4)], fill=(225, 225, 225), width=1)
alert(d, 150, 1840, 3090, ALERT)
img.save(OUT + '08_equipamentos_frente_quadro.png', dpi=(DPI, DPI)); print('saved B')
