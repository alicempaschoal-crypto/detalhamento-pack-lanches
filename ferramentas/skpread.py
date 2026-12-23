"""Leitor do model.dat (SketchUp 2021+) - formato TLV <u16 tag><u32 len><payload>."""
import struct, sys, zipfile, re, io

def tlv(d, a, b):
    i = a; out = []
    while i < b:
        if i + 6 > b: return None
        t, L = struct.unpack_from('<HI', d, i)
        j = i + 6 + L
        if j > b: return None
        out.append((t, i + 6, j)); i = j
    return out

def kids(d, a, b):
    r = tlv(d, a, b)
    return r if r is not None else []

def first(d, a, b, tag):
    for t, x, y in kids(d, a, b):
        if t == tag: return (x, y)
    return None

def uint(d, x, y):
    return int.from_bytes(d[x:y], 'little') if y > x else None

def idlist(d, x, y):
    """lista de ids: <n bytes><id LE>..."""
    out = []; i = x
    while i < y:
        n = d[i]; i += 1
        out.append(int.from_bytes(d[i:i+n], 'little')); i += n
    return out

def ent_header(d, x, y):
    """07d0 -> id (05dc/05de), material 07d1, layer 07d3, other flags"""
    h = {}
    for t, a, b in kids(d, x, y):
        if t == 0x05dc:
            s = first(d, a, b, 0x05de)
            if s: h['id'] = uint(d, *s)
        elif t == 0x07d1: h['mat'] = uint(d, a, b)
        elif t == 0x07d2: h['layer'] = uint(d, a, b)
        elif t == 0x07d3: h['hidden'] = uint(d, a, b)
        else: h.setdefault('other', []).append((t, d[a:b][:8].hex()))
    return h

def parse_entities(d, x, y):
    """1388 container"""
    E = {'verts': {}, 'edges': {}, 'faces': [], 'inst': [], 'groups': [], 'id': None, 'unk': set()}
    for t, a, b in kids(d, x, y):
        if t == 0x07d0:
            E['id'] = ent_header(d, a, b).get('id'); E['hdr'] = ent_header(d, a, b)
        elif t == 0x1389:
            for t2, a2, b2 in kids(d, a, b):
                vid = None; p = None
                for t3, a3, b3 in kids(d, a2, b2):
                    if t3 == 0x05dc:
                        s = first(d, a3, b3, 0x05de); vid = uint(d, *s)
                    elif t3 == 0x09c5:
                        p = struct.unpack_from('<3d', d, a3)
                E['verts'][vid] = p
        elif t == 0x138a:
            for t2, a2, b2 in kids(d, a, b):
                eid = v0 = v1 = None; hdr = None
                for t3, a3, b3 in kids(d, a2, b2):
                    if t3 == 0x07d0: hdr = ent_header(d, a3, b3); eid = hdr.get('id')
                    elif t3 == 0x0bb9: v0 = uint(d, a3, b3)
                    elif t3 == 0x0bba: v1 = uint(d, a3, b3)
                E['edges'][eid] = (v0, v1, (hdr or {}).get('hidden') or 0)
        elif t == 0x138b:
            for t2, a2, b2 in kids(d, a, b):
                f = {'loops': []}
                for t3, a3, b3 in kids(d, a2, b2):
                    if t3 == 0x07d0:
                        h = ent_header(d, a3, b3); f['id'] = h.get('id'); f['mat'] = h.get('mat'); f['layer'] = h.get('layer'); f['hidden'] = h.get('hidden')
                    elif t3 == 0x0daf: f['bmat'] = uint(d, a3, b3)
                    elif t3 == 0x0dad: f['plane'] = struct.unpack_from('<4d', d, a3)
                    elif t3 == 0x0dae:
                        for t4, a4, b4 in kids(d, a3, b3):  # 1194
                            for t5, a5, b5 in kids(d, a4, b4):  # 1195 loops
                                loop = []
                                for t6, a6, b6 in kids(d, a5, b5):  # 0fa0
                                    e = r = None
                                    for t7, a7, b7 in kids(d, a6, b6):
                                        if t7 == 0x0fa1: e = uint(d, a7, b7)
                                        elif t7 == 0x0fa2: r = uint(d, a7, b7)
                                    loop.append((e, r))
                                f['loops'].append(loop)
                E['faces'].append(f)
        elif t == 0x138c:
            for t2, a2, b2 in kids(d, a, b):
                if t2 == 0x1964: E['inst'].append(parse_inst(d, a2, b2))
        elif t == 0x138d:
            for t2, a2, b2 in kids(d, a, b):  # 1d4c
                for t3, a3, b3 in kids(d, a2, b2):
                    if t3 == 0x1964:
                        g = parse_inst(d, a3, b3); g['group'] = True; E['groups'].append(g)
        else:
            E['unk'].add(t)
    return E

def parse_inst(d, x, y):
    I = {}
    for t, a, b in kids(d, x, y):
        if t == 0x07d0:
            h = ent_header(d, a, b); I.update({'id': h.get('id'), 'mat': h.get('mat'), 'layer': h.get('layer'), 'hidden': h.get('hidden'), 'hother': h.get('other')})
        elif t == 0x1965: I['name'] = d[a:b].decode('utf-8', 'replace')
        elif t == 0x1966: I['xf'] = struct.unpack_from('<13d', d, a)
        elif t == 0x1967: I['def'] = uint(d, a, b)
        else: I.setdefault('extra', []).append(t)
    return I

def parse_model(d):
    top = tlv(d, 16, len(d))
    T = {}
    for t, a, b in top: T.setdefault(t, []).append((a, b))
    M = {'defs': {}, 'root': None, 'mats': {}, 'layers': {}}
    # definitions
    a, b = T[0x1f9][0]
    def walk_defs(a, b):
        for t, x, y in kids(d, a, b):
            if t in (0x1770, 0x1771): walk_defs(x, y)
            elif t == 0x157c:
                D = {'name': None}
                for t2, x2, y2 in kids(d, x, y):
                    if t2 == 0x1388: D['E'] = parse_entities(d, x2, y2)
                    elif t2 == 0x157e: D['name'] = d[x2:y2].decode('utf-8', 'replace')
                    elif t2 == 0x157f: D['desc'] = d[x2:y2].decode('utf-8', 'replace')
                    elif t2 == 0x1583: D['kind'] = uint(d, x2, y2)
                M['defs'][D['E']['id']] = D
    walk_defs(a, b)
    a, b = T[0x1f6][0]
    s = first(d, a, b, 0x1388)
    M['root'] = parse_entities(d, *s)
    # materials
    if 0x1f7 in T:
        a, b = T[0x1f7][0]
        def walk_m(a, b):
            for t, x, y in kids(d, a, b):
                if t in (0x30d4, 0x30d5): walk_m(x, y)
                elif t == 0x32c8:
                    mid = name = None
                    for t2, x2, y2 in kids(d, x, y):
                        if t2 == 0x05dc: mid = uint(d, *first(d, x2, y2, 0x05de))
                        elif t2 == 0x32cc: name = d[x2:y2].decode('utf-8', 'replace')
                    M['mats'][mid] = name
        walk_m(a, b)
    # layers
    if 0x1f8 in T:
        a, b = T[0x1f8][0]
        def walk_l(a, b, folder=None):
            for t, x, y in kids(d, a, b):
                if t == 0x3c8c:
                    lid = name = None; vis = None
                    for t2, x2, y2 in kids(d, x, y):
                        if t2 == 0x05dc: lid = uint(d, *first(d, x2, y2, 0x05de))
                        elif t2 == 0x3c8d: name = d[x2:y2].decode('utf-8', 'replace')
                        elif t2 == 0x3c8e: vis = uint(d, x2, y2)
                    M['layers'][lid] = {'name': name, 'flag': vis, 'folder': folder}
                elif t in (0x3a98, 0x3a99) or (y - x) > 8:
                    sub = tlv(d, x, y)
                    if sub: walk_l(x, y, folder)
        walk_l(a, b)
    M['T'] = T
    return M
