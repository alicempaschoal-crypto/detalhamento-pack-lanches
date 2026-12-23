import sys, pickle, glob, re, os, numpy as np, mapbox_earcut as ec
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
SC = '/tmp/claude-0/s/066271757716/scratchpad'
M = pickle.load(open(SC + '/big.pkl', 'rb'))
IN = 0.0254

# ---- material colors
mcol = {}
for f in glob.glob(SC + '/skp/zipx/materials/*/material.xml'):
    x = open(f, encoding='utf-8', errors='replace').read()
    m = re.search(r'<mat:material[^>]*', x)
    if not m: continue
    t = m.group(0)
    g = lambda k: (re.search(k + r'="([^"]*)"', t) or [None, None])[1]
    name = g('name'); r, gg, b = g('colorRed'), g('colorGreen'), g('colorBlue')
    col = (int(r or 200), int(gg or 200), int(b or 200))
    tex = g('hasTexture')
    if tex == '1':
        imgs = [p for p in glob.glob(os.path.dirname(f) + '/*') if p.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tif'))]
        if imgs:
            try:
                im = Image.open(imgs[0]).convert('RGB').resize((8, 8))
                col = tuple(int(v) for v in np.array(im).reshape(-1, 3).mean(0))
            except Exception: pass
    op = min(float(g('trans') or 1), 0.45) if g('useTrans') == '1' else 1.0
    mcol[name] = (col, op)
MAT = {}
for mid, name in M['mats'].items():
    MAT[mid] = mcol.get(name, ((200, 200, 200), 1.0)) + (name,)

LAY = {lid: L['name'] for lid, L in M['layers'].items()}

# ---- per-definition local mesh cache
cache = {}
def tri_face(verts, edges, f):
    loops = []
    for lp in f['loops']:
        pts = []
        for eid, rev in lp:
            e = edges.get(eid)
            if e is None: continue
            pts.append(e[1] if rev else e[0])
        loops.append([verts[v] for v in pts if v in verts])
    loops = [l for l in loops if len(l) >= 3]
    if not loops: return None
    allp = np.array([p for l in loops for p in l], float)
    n = np.array(f['plane'][:3]) if f.get('plane') else np.cross(allp[1] - allp[0], allp[2] - allp[0])
    ax = int(np.argmax(np.abs(n)))
    k = [i for i in range(3) if i != ax]
    rings = np.cumsum([len(l) for l in loops]).astype(np.uint32)
    try:
        idx = ec.triangulate_float64(allp[:, k], rings)
    except Exception:
        return None
    if len(idx) == 0: return None
    t = allp[idx.reshape(-1, 3)]
    tn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    flip = (tn @ n) < 0
    t[flip] = t[flip][:, [0, 2, 1]]
    return t, n

def local(E):
    key = id(E)
    if key in cache: return cache[key]
    verts = E['verts']
    edges = E['edges']
    tris = []; info = []
    for f in E['faces']:
        r = tri_face(verts, edges, f)
        if r is None: continue
        t, n = r
        tris.append(t); info += [(f.get('mat'), f.get('bmat'), f.get('layer'), f.get('hidden'))] * len(t)
    out = (np.concatenate(tris) if tris else np.zeros((0, 3, 3)), info)
    # edges (for line drawing)
    seg = np.array([[verts[a], verts[b]] for a, b, fl in E['edges'].values() if a in verts and b in verts and not (fl & 25)]) if E['edges'] else np.zeros((0, 2, 3))
    cache[key] = (out[0], out[1], seg)
    return cache[key]

def xf_mat(xf):
    R = np.array(xf[:9]).reshape(3, 3); t = np.array(xf[9:12]); s = xf[12] or 1.0
    A = np.eye(4); A[:3, :3] = R / s; A[:3, 3] = t / s
    return A

TRI = []; TINFO = []; SEG = []; ITEMS = []; TOPS = []
LEAF=[0]
def walk(E, A, inh_mat, path, layer_chain, hidden_chain, depth, leaf=0, top=-1):
    tris, info, seg = local(E)
    if len(tris):
        P = (tris.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]).reshape(-1, 3, 3)
        if np.linalg.det(A[:3, :3]) < 0: P = P[:, [0, 2, 1]]
        TRI.append(P)
        for (m, bm, lay, hid) in info:
            TINFO.append((m if m is not None else inh_mat, lay, hidden_chain or bool((hid or 0) & 1), layer_chain, path, leaf, top))
    if len(seg):
        S = seg.reshape(-1, 3) @ A[:3, :3].T + A[:3, 3]
        SEG.append((S.reshape(-1, 2, 3), layer_chain, hidden_chain, path))
    for I in E['inst'] + E['groups']:
        D = M['defs'].get(I['def'])
        if D is None: continue
        B = A @ xf_mat(I['xf'])
        nm = I['name'] or D['name']
        lc = layer_chain + ((I['layer'],) if I.get('layer') else ())
        hc = hidden_chain or bool((I.get('hidden') or 0) & 1)
        tp = top
        if depth == 0:
            tp = len(TOPS); TOPS.append({'name': nm, 'def': D['name'], 'layer': I.get('layer'), 'hidden': hc})
        if depth < 3:
            ITEMS.append({'name': nm, 'def': D['name'], 'depth': depth, 'path': path + (nm,), 'layers': lc, 'hidden': hc, 'A': B})
        LEAF[0] += 1
        walk(D['E'], B, I['mat'] if I.get('mat') is not None else inh_mat, path + (nm,) if depth < 3 else path, lc, hc, depth + 1, LEAF[0], tp)

walk(M['root'], np.eye(4), None, (), (), False, 0)
T = np.concatenate(TRI) * IN
print('tris', len(T), 'items', len(ITEMS))
pickle.dump({'T': T.astype(np.float32), 'info': TINFO, 'seg': [(s * IN, l, h, p) for s, l, h, p in SEG], 'items': ITEMS, 'tops': TOPS, 'MAT': MAT, 'LAY': LAY},
            open(SC + '/flat.pkl', 'wb'), protocol=4)
