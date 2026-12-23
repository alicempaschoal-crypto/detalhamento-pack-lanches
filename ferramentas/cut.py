import numpy as np
def cut(T, z):
    """intersect triangles (n,3,3) with plane Z=z -> segments (m,2,2)"""
    d = T[:, :, 2] - z
    s = np.sign(d); s[s == 0] = 1e-9
    m = ~((s > 0).all(1) | (s < 0).all(1))
    T = T[m]; d = d[m]
    segs = []
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = d[:, a], d[:, b]
        cr = (da * db) < 0
        t = np.where(cr, da / (da - db + 1e-30), 0)
        P = T[:, a] + (T[:, b] - T[:, a]) * t[:, None]
        pts.append(np.where(cr[:, None], P[:, :2], np.nan))
    P = np.stack(pts, 1)  # n,3,2
    out = []
    for i in range(len(P)):
        q = P[i][~np.isnan(P[i][:, 0])]
        if len(q) >= 2: out.append(q[:2])
    return np.array(out)
