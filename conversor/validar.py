"""Relê os arquivos instalados e confere estrutura, referências e limites do motor."""
import struct, sys, re, os, collections
D = sys.argv[1]; U = struct.unpack_from; err = []
def img(p):
    f = open(p, 'rb'); c = U('<4sI', f.read(8))[1]; r = {}
    for _ in range(c): o, a, _, n = struct.unpack('<IHH24s', f.read(32)); r[n.split(b'\0')[0].decode('latin1').lower()] = (o, a)
    return f, r
def get(i, n): f, r = i; o, a = r[n]; f.seek(o * 2048); return f.read(a * 2048)
def walk(b, o, e, path=()):
    while o + 12 <= e:
        t, s, v = U('<III', b, o)
        if not t: return
        assert o + 12 + s <= e, (path, hex(t), s); yield path + (t,), b[o + 12:o + 12 + s]
        if t in (0x10, 0xE, 0x1A, 0xF, 0x14, 8, 7, 6, 3, 0x16, 0x15): yield from walk(b, o + 12, o + 12 + s, path + (t,))
        o += 12 + s
B = img(D + '/models/brasilia.img'); G = img(D + '/models/gta3.img'); I = img(D + '/models/gta_int.img')
tex = {}
for n in B[1]:
    if n.endswith('.txd'):
        b = get(B, n); tex[n[:-4]] = {d[8:40].split(b'\0')[0].decode() for p, d in walk(b, 0, len(b)) if p == (0x16, 0x15, 1)}
atom = 0; objs = {}; par = {}; ids = collections.Counter()
for l in open(D + '/data/gta.dat', encoding='latin1').read().splitlines() + ['IDE data/default.ide', 'IDE data/vehicles.ide', 'IDE data/peds.ide']:
    if not l.startswith('IDE '): continue
    s = None
    for q in open(D + '/' + l[4:].strip().replace('\\', '/'), encoding='latin1'):
        q = q.split('#')[0].strip()
        if q == 'end': s = None
        elif s is None and q: s = q
        elif q:
            c = [x.strip() for x in q.split(',')]
            if s in ('objs', 'tobj', 'anim', 'cars', 'peds', 'weap', 'hier'): ids[int(c[0])] += 1; atom += s == 'objs'
            if 'brasilia' in l and s == 'objs': objs[int(c[0])] = c
            if 'brasilia' in l and s == 'txdp': par[c[0]] = c[1]
err += [f'id repetido {k}' for k, v in ids.items() if v > 1][:5]
for i, c in objs.items():
    b = get(B, c[1] + '.dff'); have = tex.get(c[2], set()) | tex.get(par.get(c[2], ''), set())
    for p, d in walk(b, 0, len(b)):
        if p[-2:] == (6, 2) and d.strip(b'\0') and d.split(b'\0')[0].decode() not in have: err.append((c[1], 'sem textura', d))
        if p[-2:] == (0xF, 1):
            _, _, _, t, v, _ = U('<HBBiii', d)
            f = memoryview(d)[16 + 12 * v:16 + 12 * v + 8 * t]
            if 16 + 12 * v + 8 * t + 24 + 12 * v != len(d) or max(struct.unpack(f'<{4*t}H', f), default=0) >= 65535:
                err.append((c[1], 'geometria'))
col = {}; planos = 0
for n in B[1]:
    if n.endswith('.col'):
        b = get(B, n); o = 0
        while b[o:o + 4] == b'COL3':
            s, nm, m = U('<I22sH', b, o + 4); h = U('<10f3H2BI6I', b, o + 32); col[m] = nm.split(b'\0')[0].decode(); nf, ofv, off = h[12], h[19], h[20]
            if nf:
                if not (116 <= ofv < off and o + 4 + off + nf * 8 <= min(o + 8 + s, len(b))):
                    err.append((nm, 'colisão'))
                    o += 8 + s
                    continue
                nv = 1 + max(max(U('<3H', b, o + 4 + off + 8 * k)) for k in range(nf))
                if ofv + nv * 6 > off:
                    err.append((nm, 'colisão'))
                    o += 8 + s
                    continue
                vs = struct.unpack_from(f'<{3 * nv}h', b, o + 4 + ofv)
                for k in range(nf):  # face que virou linha: normal nula, que o motor troca por um plano invisível no meio da rua
                    i, j, l = (vs[3 * q:3 * q + 3] for q in U('<3H', b, o + 4 + off + 8 * k)); x, y, z = (j[q] - i[q] for q in range(3)); u, v, w = (l[q] - i[q] for q in range(3))
                    planos += not (y * w - z * v or z * u - x * w or x * v - y * u)
            o += 8 + s
if planos: err.append(('planos invisíveis na colisão', planos))
inst = 0; lods = set()
for f in sorted(os.listdir(D + '/data/maps')):
    if re.fullmatch(r'brasilia\d+\.ipl', f):
        L = open(D + '/data/maps/' + f).read().split('inst\n')[1].split('\nend')[0].split('\n'); inst += len(L)
        if len(L) > 4096: err.append((f, 'instâncias demais'))
        for q in L:
            c = [x.strip() for x in q.split(',')]; k = int(c[10])
            if objs[int(c[0])][1] != c[1]: err.append(('ipl', q))
            if k >= 0 and not L[k].split(',')[1].strip().startswith('lod'): err.append(('lod', q))
            if not c[1].startswith('lod') and col.get(int(c[0])) != c[1]: err.append(('sem COL', c[1]))
nc = sum(n.endswith('.col') for i in (B, G, I) for n in i[1]); nt = sum(n.endswith('.txd') for i in (B, G, I) for n in i[1])
print(f'atômicos {atom}/14000, prédios {inst}/13000, COL {nc}/255, TXD {nt}/5000, modelos Brasília {len(objs)}'); print('ERROS', len(err), err[:8]); sys.exit(bool(err))
