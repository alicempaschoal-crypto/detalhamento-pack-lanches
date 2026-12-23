import sys; sys.path.insert(0, '/tmp/claude-0/s/066271757716/scratchpad/tools')
from pranchas import *

T = Floor((44.3, 8.6), 150, (4200, 2400), (-2.6, 21.0), (40.5, 48.2), 118.11, 150, 330)
M = Floor((44.3, 4.6), 240, (3000, 2400), (-0.6, 9.8), (40.9, 47.8), 236.22, 150, 250)

byname = {}
for i, r in R.items(): byname.setdefault(r['name'], []).append(i)
BISTRO = byname.get('Agrupar#245', [None])[0]

def dims(ids):
    lo = np.min([R[i]['lo'] for i in ids], 0); hi = np.max([R[i]['hi'] for i in ids], 0)
    a, b = hi[1] - lo[1], hi[0] - lo[0]
    return max(a, b), min(a, b), hi[2] - 0.95, lo, hi

ITEMS_T = [
    (1, [89], 'Balcão de atendimento ao cliente'),
    (2, [90], 'Vitrine de doces (tortas e bolos) com janela de retirada para a calçada'),
    (3, [64], 'Geladeira vertical de bebidas'),
    (4, [69, 71], 'Prateleiras de retirada com porta-comandas'),
    (5, [77], 'Balcão Caixa WhatsApp / Expedição (2 postos com notebook)'),
    (6, [76], 'Geladeira vertical de apoio à expedição'),
    (7, [65, 66], 'Bancadas de embalagem (2 un.) com impressora de pedidos'),
    (8, [73], 'Lavatório de desinfecção de mãos — funcionários'),
    (9, [37], 'Lixeiras de reciclagem'),
    (10, [78], 'Bancada de montagem refrigerada com cubas GN'),
    (11, [84], 'Estação quente: chapa pão + banho-maria + chapa montagem'),
    (12, [41, 42, 30], 'Linha de chapas bifeteiras 150 + 90 + 150 (sob coifa)'),
    (13, [75], 'Bancada inox lateral com 3 cubas + balcão refrigerado'),
    (14, [63, 80, 81, 82, 83], 'Câmara fria: 5 freezers verticais'),
    (15, [213], 'Escada de acesso ao mezanino'),
    (16, [215], 'Bancada de pré-preparo, lavagem e desinfecção com 2 cubas'),
]
if BISTRO is not None: ITEMS_T.append((17, [BISTRO], 'Mesa bistrô + 3 banquetas (espera do cliente)'))
FURN_T = [i for _, ids, _ in ITEMS_T for i in ids]

def furn_rows(items):
    rows = []
    for n, ids, txt in items:
        L, P, H, lo, hi = dims(ids)
        q = ' (%d un.)' % len(ids) if len(ids) > 1 and n in (7, 14) else ''
        if n == 7: L, P = dims([ids[0]])[:2]
        if n == 12: rows.append((n, '%s — total %s × %s' % (txt, fmt(L), fmt(P))))
        elif n == 14: rows.append((n, '%s — %s × %s cada' % (txt, fmt(dims([ids[0]])[0]), fmt(dims([ids[0]])[1]))))
        elif n == 15: rows.append((n, txt))
        else: rows.append((n, '%s — %s × %s%s' % (txt, fmt(L), fmt(P), q)))
    return rows

def place_nums(d, fl, items):
    for n, ids, _ in items:
        for i in ids[:1] if n not in (7,) else ids:
            lo, hi = R[i]['lo'], R[i]['hi']
            num(d, fl.p((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2), n)

def canvas():
    im = Image.new('RGB', (CW, CH), 'white'); return im, ImageDraw.Draw(im)

def save(im, name):
    im.save(OUT + name + '.png', dpi=(DPI, DPI)); print('saved', name)

# ---------------- base images
tech_T = Image.open(SC + 'hb_tech_T.png').convert('RGB')
hum_T = Image.open(SC + 'hb_hum_T.png').convert('RGB')
tech_M = Image.open(SC + 'm2_tech.png').convert('RGB')
hum_M = Image.open(SC + 'm2_hum.png').convert('RGB')
wall_T = T.wallmask(SC + 'hm_new_T.png'); wall_M = M.wallmask(SC + 'm2_new.png')

def dc_image(base, a, b, rs, fl=None):
    if fl is not None:
        H_, W_ = a.shape; yy, xx = np.mgrid[0:H_, 0:W_]
        Y = fl.rc[1] - (xx - W_ / 2) / fl.rs; X = fl.rc[0] - (yy - H_ / 2) / fl.rs
        inside = (Y < 18.62) & (X > 40.95) & (X < 47.7)
        a = a & inside; b = b & inside
    ad = nd.binary_dilation(a, iterations=3); bd = nd.binary_dilation(b, iterations=3)
    dem = nd.binary_opening(b & ~ad, iterations=2); con = nd.binary_opening(a & ~bd, iterations=2)
    keep = a & ~con
    arr = np.array(base).astype(float); arr = 255 - (255 - arr) * 0.40
    arr[keep] = (70, 70, 70); arr[dem] = YEL; arr[con] = RED
    return Image.fromarray(arr.astype(np.uint8)), dem.sum() / rs ** 2, con.sum() / rs ** 2

ROOMS_T = [
    (43.1, 17.15, 'ATENDIMENTO E CAIXA', 8.31, 3.24),
    (46.05, 17.15, 'ACESSO MOTOBOY', 4.83, 3.24),
    (45.95, 14.25, 'COZINHA — PRODUÇÃO', 64.30, 4.63),
    (45.55, 6.65, 'LINHA QUENTE', None, None),
    (44.95, 0.55, 'PRÉ-PREPARO E CÂMARA FRIA', 20.67, 2.49),
    (43.4, -1.05, 'FUNDOS — ÁREA TÉCNICA', 6.22, None),
    (44.3, 20.55, 'CALÇADA', None, None),
]
ROOMS_M = [
    (44.2, 7.6, 'ESTOQUE', 19.36, 2.38),
    (44.9, 5.62, 'DML', 1.38, None),
    (46.62, 4.75, 'VESTIÁRIO 1', 3.72, 2.38),
    (46.62, 2.0, 'VESTIÁRIO 2', 3.74, 2.38),
    (43.9, 1.55, 'COPA FUNCIONÁRIOS', 11.40, 2.38),
    (43.0, 3.7, 'VAZIO ESCADA', None, None),
]

def ext_dims_T(img, d):
    chain(img, d, T, [18.485, 15.95, 15.78, 8.48, 5.09, 4.94, 0.30], 'y', 47.64, off=90)
    chain(img, d, T, [18.485, -2.22], 'y', 47.64, off=170)
    chain(img, d, T, [41.005, 41.19, 44.82, 44.97, 47.08, 47.237], 'x', 18.485, off=-70)
    chain(img, d, T, [41.36, 41.63, 46.66, 46.81, 47.48, 47.64], 'x', -2.4, off=110)

def int_dims_T(img, d):
    scan_chain(img, d, T, wall_T, 'y', 42.12, -2.1, 18.3, FURN_T)
    for yy in (17.4, 13.1, 9.9, 7.75, 5.5, 3.5, 1.7):
        scan_chain(img, d, T, wall_T, 'x', yy, 41.0, 47.6, FURN_T)

def frame_info(d, t, sub, scale_lbl, S, x=150, y=40):
    title(d, x, y, t, sub)
    scale_bar(d, CW - 900, y + 30, S, scale_lbl)
    pass  # norte real a confirmar

# ===== 1) DEMOLIR E CONSTRUIR — TÉRREO
for key, fl, base_tech, a_p, b_p, rooms, lab, sub, sl in (
        ('T', T, tech_T, 'hm_new_T.png', 'hm_lev_T.png', ROOMS_T, 'PLANTA DEMOLIR E CONSTRUIR — TÉRREO', 'Comparação levantamento × projeto final · corte a 1,20 m', 'ESC. 1:100'),
        ('M', M, tech_M, 'm2_new.png', 'm2_lev.png', ROOMS_M, 'PLANTA DEMOLIR E CONSTRUIR — MEZANINO', 'Comparação levantamento × projeto final · corte a 1,20 m do piso do mezanino', 'ESC. 1:50')):
    a = np.array(Image.open(SC + a_p).convert('L')) < 60; b = np.array(Image.open(SC + b_p).convert('L')) < 60
    dcim, adem, acon = dc_image(base_tech, a, b, fl.rs, fl)
    img, d = canvas(); img.paste(fl.crop(dcim), (fl.ox, fl.oy))
    for x, y, n, ar, pd in rooms: room(img, d, fl, x, y, n, size=26)
    if key == 'T':
        ext_dims_T(img, d)
        ly = 1330; lx = 150
    else:
        ly = 300; lx = 2680
    frame_info(d, lab, sub, 'ESC. 1:%d' % (100 if key == 'T' else 50), fl.S)
    y = legend_table(d, lx, ly, 'LEGENDA — DEMOLIR E CONSTRUIR', [], w=650)
    for col, txt in ((( 70, 70, 70), 'Alvenaria / estrutura existente a manter'), (YEL, 'A demolir'), (RED, 'A construir')):
        d.rectangle([lx, y, lx + 70, y + 30], fill=col, outline=DARK); d.text((lx + 90, y), txt, font=F(24), fill=DARK); y += 46
    y += 10
    al = ['** Conferir todas as medidas no local antes da execução.',
          '** Avaliar pontos elétricos e hidráulicos existentes nas paredes a demolir.',
          '** Nivelar contrapiso com a altura final do piso após as demolições.',
          '** Paredes novas de cozinha: acabamento lavável até o teto (RDC 216).']
    if key == 'M': al = al[:2] + ['** Divisórias do mezanino: confirmar sistema (alvenaria ou drywall',
                                  '    RU com manta acústica) e carga sobre a laje existente.']
    if key == 'T':
        alert(d, 1400, 1330, 1850, al)
        d.text((1400, 1330 + 22 + len(al) * 30 + 20), 'Áreas aproximadas: demolir %s m² · construir %s m² (projeção em planta)' % (fmt(adem), fmt(acon)), font=F(22), fill=GREY)
    else:
        alert(d, lx, y + 10, 690, ['** Conferir medidas no local.', '** Avaliar pontos existentes', '    antes de demolir.', '** Divisórias: confirmar sistema', '    (alvenaria ou drywall RU', '    com manta acústica) e carga', '    sobre a laje existente.'])
    save(img, '0%d_demolir_construir_%s' % (1 if key == 'T' else 2, 'terreo' if key == 'T' else 'mezanino'))

# ===== 2) LAYOUT TÉCNICO (cotas)
img, d = canvas(); img.paste(T.crop(tech_T), (T.ox, T.oy))
ext_dims_T(img, d); int_dims_T(img, d); place_nums(d, T, ITEMS_T)
frame_info(d, 'PLANTA LAYOUT TÉCNICO — TÉRREO', 'Cotas de alvenaria, posição e dimensão de bancadas e equipamentos (m)', 'ESC. 1:100', T.S)
rows = furn_rows(ITEMS_T)
legend_table(d, 150, 1330, 'LEGENDA PLANTA LAYOUT — ITENS (C × P em metros)', rows, w=3100, fs=21, cols=2, colw=1560)
save(img, '03_layout_tecnico_terreo')

img, d = canvas(); img.paste(M.crop(tech_M), (M.ox, M.oy))
chain(img, d, M, [9.141, 6.2, 6.05, 5.25, 3.41, 3.26, 0.61, 0.458], 'y', 47.47, off=80)
chain(img, d, M, [41.113, 41.263, 44.04, 45.77, 45.91, 47.32, 47.466], 'x', 9.6, off=-120)
for yy in (7.6, 5.65, 4.7, 2.0):
    scan_chain(img, d, M, wall_M, 'x', yy, 41.0, 47.6, [])
scan_chain(img, d, M, wall_M, 'y', 46.6, 0.3, 9.3, [])
scan_chain(img, d, M, wall_M, 'y', 42.0, 0.3, 9.3, [])
frame_info(d, 'PLANTA LAYOUT TÉCNICO — MEZANINO', 'Cotas de alvenaria e ambientes (m)', 'ESC. 1:50', M.S)
legend_table(d, 2680, 300, 'AMBIENTES', [(None, '%s — %s m²' % (n.title(), fmt(a))) for x, y, n, a, pd in ROOMS_M if a], w=690, fs=22)
alert(d, 2680, 700, 690, ['** Conferir medidas no local.', '** Prever ventilação mecânica', '    nos vestiários e DML.', '** Tomadas 20A; chuveiro com', '    disjuntor exclusivo.'])
save(img, '04_layout_tecnico_mezanino')

# ===== 3) HUMANIZADA
img, d = canvas(); img.paste(T.crop(hum_T), (T.ox, T.oy))
for x, y, n, ar, pd in ROOMS_T: room(img, d, T, x, y, n, ar, pd, 0.0 if ar and 'CALÇADA' not in n else None, size=28)
place_nums(d, T, ITEMS_T)
frame_info(d, 'PLANTA HUMANIZADA — TÉRREO', 'Fluxo linear: do fogo à moto', 'ESC. 1:100', T.S)
legend_table(d, 150, 1330, 'LEGENDA PLANTA LAYOUT — ITENS', [(n, t) for n, _, t in ITEMS_T], w=3100, fs=21, cols=2, colw=1560)
save(img, '05_humanizada_terreo')

img, d = canvas(); img.paste(M.crop(hum_M), (M.ox, M.oy))
for x, y, n, ar, pd in ROOMS_M: room(img, d, M, x, y, n, ar, pd, 2.62 if ar else None, size=30)
frame_info(d, 'PLANTA HUMANIZADA — MEZANINO', 'Apoio dos funcionários: vestiários, copa, DML e estoque', 'ESC. 1:50', M.S)
legend_table(d, 2680, 300, 'AMBIENTES', [(None, '%s — %s m²' % (n.title(), fmt(a))) for x, y, n, a, pd in ROOMS_M if a], w=690, fs=22)
save(img, '06_humanizada_mezanino')
