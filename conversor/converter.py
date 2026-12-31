"""build/geo (three.js) -> build/mod: DFF/TXD/COL/IDE/IPL de Brasília. Eixos: gtaX=-z (leste), gtaY=-x (norte), gtaZ=y."""
import json, os, re, sys, time, collections
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rw, embasamento, relevo, arvores, area, materiais, carros, marcos, mobiliario
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GEO = R + '/build/geo/'; OUT = R + '/build/mod/'; os.makedirs(OUT, exist_ok=True)
SA = sys.argv[1]; CELL = 128; t0 = time.time()
sc = json.load(open(GEO + 'scene.json', encoding='utf-8')); chunks = {}
def arr(c, off, n, t):
    if c not in chunks: chunks[c] = np.fromfile(GEO + f'geo_{c}.bin', 'u1')
    return np.frombuffer(chunks[c].data, t, n, off)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
BRILHO = .5  # o SA reforça a luz no pós-processamento
SUN = np.array([.45, -.35, .82]); SUN /= np.linalg.norm(SUN)
SURF = {'grass': 16, 'asphalt': 1, 'concrete': 4, 'wood': 43}
imgs = {i: Image.open(GEO + f'tex_{i}.png').convert('RGBA') for i in range(sc['ntex'])}
avg = {i: np.array(im.resize((1, 1), Image.BOX))[0, 0, :3] / 255 for i, im in imgs.items()}
talpha = {i: im.getextrema()[3][0] < 250 for i, im in imgs.items()}
relevo.aplicar(sc, chunks, arr)  # degraus dos viadutos e ladeira leste
embasamento.aplicar(sc, chunks, arr)  # prédios em ladeira: concreto e pilares até o chão
arv = arvores.coletar(sc, arr)  # saem da malha: viram árvores do jogo e ipês próprios
vagas = carros.coletar(sc, arr)  # saem da malha e da colisão: viram carros do jogo
mob = mobiliario.Mobiliario(sc, arr)  # postes, placas, paradas e bancas saem da malha: viram objetos soltos
monumentos = marcos.Marcos(sc)
modelo = area.Area()  # área com materiais, fachadas e luz no padrão do GTA (issue 8)
W = [[] for _ in range(9)]; boxes = []; cols = []; obox = []; skipped = collections.Counter(); oid = 0
for m in sc['meshes']:
    n, k, cnt = m['n'], m['ni'], m['count']; o = m['off']; c = m['chunk']
    if not k or not cnt: continue
    def rd(q, t='<f4'):
        global o
        a = arr(c, o, q, t); o += q * 4; return a
    P = rd(n * 3).reshape(-1, 3); N = rd(n * 3).reshape(-1, 3); U = rd(n * 2).reshape(-1, 2) if m['U'] else np.zeros((n, 2)); C = rd(n * 3).reshape(-1, 3) if m['C'] else None
    I = rd(k, '<u4').reshape(-1, 3); M = rd(cnt * 16).reshape(-1, 4, 4).astype('f8'); IC = rd(cnt * 3).reshape(-1, 3) if m['IC'] else None
    top = m['path'].split('/')[1] if '/' in m['path'] else m['path']
    w = np.einsum('ni,cij->cnj', np.c_[P, np.ones(n)], M)[:, :, :3]; w = np.stack([-w[..., 2], -w[..., 0], w[..., 1]], -1)
    det = np.linalg.det(M[:, :3, :3]) < 0
    lo, hi = w.min(1), w.max(1)
    if monumentos.substituir(m['path'], sc['mats'][m['mats'][0]]['name'], lo, hi): continue
    # --- colisão: tudo que colide no jogo, mais as pistas (dão o piso de asfalto)
    su = m.get('surface')
    # A colisão do ministério está no GLB, com passagem atrás da colunata.
    if (not m['noCol'] or su == 'asphalt') and m['path'] != 'cidade/ministerios':
        s = SURF.get(su, 4); lift = .04 if m['noCol'] else 0
        if m.get('collider') == 'pole':
            # como o poleShape do Supremo Motorista: a origem da instância, não o centro da malha (o braço da luminária o desloca)
            r = (m.get('poleRadius') or .22) * np.linalg.norm(M[:, 0, :3], axis=1); ce = np.c_[-M[:, 3, 2], -M[:, 3, 0]]
            boxes.append(np.c_[ce[:, 0] - r, ce[:, 1] - r, lo[:, 2], ce[:, 0] + r, ce[:, 1] + r, hi[:, 2], np.full(cnt, 53 if top == 'postes' else 43)]); obox += [m['path']] * cnt
        else:
            e = .004; ax = (((np.abs(w - lo[:, None]) < e) | (np.abs(w - hi[:, None]) < e)).all((1, 2))) & (len(I) == 12) | (m.get('collider') == 'box')
            ax &= (hi - lo).max(1) < 100
            if ax.any(): boxes.append(np.c_[lo[ax], hi[ax], np.full(ax.sum(), s)]); obox += [m['path']] * int(ax.sum())
            if (~ax).any(): q = w[~ax][:, I].reshape(-1, 3, 3).copy(); q[..., 2] += lift; cols.append((q, np.full(len(q), s, 'u1'), m['path']))
    if not m['vis']: skipped[top] += 1; continue
    # --- visual
    fica = modelo.predio(m, sc['mats'][m['mats'][0]]['name'], lo, hi, IC)  # prédios refeitos por regra: só a colisão continua
    if not fica.all():
        if not fica.any(): continue
        w, M, det, lo, hi = (x[fica] for x in (w, M, det, lo, hi)); IC = IC[fica] if IC is not None else None; cnt = int(fica.sum())
    nm = np.linalg.inv(M[:, :3, :3]); nw = np.einsum('ni,cji->cnj', N, nm.transpose(0, 2, 1).transpose(0, 2, 1)) if False else np.einsum('ni,cji->cnj', N, nm)
    nw = np.stack([-nw[..., 2], -nw[..., 0], nw[..., 1]], -1); nw /= np.linalg.norm(nw, axis=-1, keepdims=True) + 1e-9
    dl = .60 + .42 * np.clip(nw @ SUN, 0, 1) + .06 * nw[..., 2]
    size = (hi - lo).max(1); mid = (lo + hi) / 2
    for a, b, mi in m['groups']:
        mt = sc['mats'][m['mats'][mi]]
        if mt['transparent'] and abs(mt['opacity'] - .9) < .001 and top == 'lago': skipped['agua'] += 1; continue
        T = I[a // 3:(a + b) // 3]; nt = len(T)
        if not nt: continue
        base = np.array(mt['color'])[None, None] * (C[None] if C is not None and mt['vc'] else 1) * (IC[:, None] if IC is not None else 1)
        base = srgb(np.broadcast_to(base, (cnt, n, 3)))
        day = base * dl[..., None]; glow = max(mt['night'], .9 if mt['lamp'] else 0)
        ngt = base * (np.array([.20, .22, .30]) * dl[..., None] + np.array([1, .85, .6]) * glow * (1.9 if mt['tex'] >= 0 else .0))
        e = np.array(mt['emissive']) * mt['ei']
        if e.any() and not mt['night']: ngt = ngt + srgb(np.clip(e, 0, 1)) * .8
        uv = U
        if m['uvT'][mi]: q = m['uvT'][mi]; uv = np.c_[U[:, 0] * q[0] + U[:, 1] * q[3] + q[6], U[:, 0] * q[1] + U[:, 1] * q[4] + q[7]]
        if mt['flipY']: uv = np.c_[uv[:, 0], 1 - uv[:, 1]]
        tid = mt['tex']; al = mt['opacity'] < .99 or (tid >= 0 and talpha[tid] and (mt['transparent'] or mt['alphaTest'] > 0))
        z = np.where(nw[..., 2] > .5, abs(mt['offset']) * .02, 0)
        pw = w.copy(); pw[..., 2] += z
        t = pw[:, T].reshape(-1, 3, 3); uu = np.broadcast_to(uv[T], (cnt, nt, 3, 2)).reshape(-1, 3, 2)
        dc = day[:, T].reshape(-1, 3, 3); nc = ngt[:, T].reshape(-1, 3, 3)
        inst = np.repeat(np.arange(cnt), nt); fl = det[inst]
        if mt['back']: fl = ~fl
        def flip(x, f): x = x.copy(); x[f] = x[f][:, ::-1]; return x
        t, uu, dc, nc = (flip(x, fl) for x in (t, uu, dc, nc))
        big = size[inst] > 64; ce = np.where(big[:, None], t.mean(1), mid[inst])
        dec = (abs(mt['offset']) > 0)
        distante = size[inst] > 5
        fica = modelo.guarda(m, mt['name'], t, uu, flip(base[:, T].reshape(-1, 3, 3), fl), distante, cnt)
        if not fica.all():
            t, uu, dc, nc, ce, distante = (x[fica] for x in (t, uu, dc, nc, ce, distante))
            if not len(t): continue
        rec = [t, uu, dc * BRILHO, nc * .6, np.full(len(t), tid), np.full(len(t), al), ce[:, :2], distante, np.full(len(t), dec)]
        if mt['double']:
            rec = [np.concatenate([x, x[:, ::-1] if i < 4 else x]) for i, x in enumerate(rec)]
        for l, x in zip(W, rec): l.append(x.astype('f4') if x.dtype == 'f8' else x)
        op = mt['opacity']
        if al: ALP = globals().setdefault('ALP', []); ALP.append((oid, op))
        oid += 1; W_op = globals().setdefault('W_op', []); W_op.append(np.full(len(rec[0]), op, 'f4'))
P, U, D, NG, T, A, CE, LOD, DEC = (np.concatenate(x) for x in W); OP = np.concatenate(W_op); del W, W_op
modelo.marcos = monumentos.montar(cols)
cp = np.concatenate([x[0] for x in cols]); cs = np.concatenate([x[1] for x in cols]); co = np.repeat([x[2] for x in cols], [len(x[0]) for x in cols]); bx = np.concatenate(boxes)
ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); ok = ar > 1e-5
P, U, D, NG, T, A, CE, LOD, DEC, OP = (x[ok] for x in (P, U, D, NG, T, A, CE, LOD, DEC, OP))
# triângulos visuais enormes (fundo do lago): subdivide para caber no bloco
for _ in range(10):
    e = np.stack([np.linalg.norm(P[:, i] - P[:, (i + 1) % 3], axis=1) for i in range(3)], 1); l = e.argmax(1); bad = e.max(1) > 90
    if not bad.any(): break
    r = np.arange(bad.sum()); i = l[bad]; j = (i + 1) % 3; k = (i + 2) % 3
    def sub(x): q = x[bad]; a, b, c = q[r, i], q[r, j], q[r, k]; h = (a + b) / 2; return np.concatenate([x[~bad], np.stack([a, h, c], 1), np.stack([h, b, c], 1)])
    dup = lambda x: np.concatenate([x[~bad], x[bad], x[bad]])
    P, U, D, NG = (sub(x) for x in (P, U, D, NG)); T, A, CE, LOD, DEC, OP = (dup(x) for x in (T, A, CE, LOD, DEC, OP))
    CE[-2 * len(r):] = P[-2 * len(r):].mean(1)[:, :2]; LOD[-2 * len(r):] = True
mob.montar(cp, cs, co, bx, obox, arv)
# --- materiais, prédios e luz no padrão do GTA: entram com texturas de id acima das da cidade
HD = np.ones(len(P), bool); DT = np.zeros(len(P), bool); BASE = sc['ntex']
q, caixas, objetos = modelo.monta(np.concatenate([x[0] for x in cols if x[2].startswith('cidade/chao')]), arv, mob.lampadas, P[(np.linalg.norm(P[:, 0] - P[:, 1], axis=1) < 90) & ~A], SUN, BRILHO); n = len(q['P'])
P, U, D, NG = (np.concatenate([x, y.astype('f4')]) for x, y in ((P, q['P']), (U, q['U']), (D, q['D']), (NG, q['NG'])))
T, A, LOD, DEC, HD = (np.concatenate([x, y]) for x, y in ((T, q['X'] + BASE), (A, q['alfa']), (LOD, q['longe']), (DEC, q['dec']), (HD, q['perto']))); DT = np.concatenate([DT, q['detalhe']]); CE = np.concatenate([CE, q['P'].mean(1)[:, :2]]); OP = np.concatenate([OP, np.ones(n, 'f4')])
bx = np.concatenate([bx, [(*c, 4) for c in caixas]]); obox += ['cidade/telhados'] * len(caixas); DOJOGO = set(range(BASE, BASE + len(materiais.GTA)))
print(f'{len(P)} triângulos visuais, {len(cp)} de colisão, {len(bx)} caixas; pulados {dict(skipped)}; {time.time()-t0:.0f}s; limites {P.min((0,1))} {P.max((0,1))}')
# triângulos de colisão muito grandes: subdivide (COL guarda até 256 m do centro)
for _ in range(8):
    e = np.stack([np.linalg.norm(cp[:, i] - cp[:, (i + 1) % 3], axis=1) for i in range(3)], 1); l = e.argmax(1); bad = e.max(1) > 90
    if not bad.any(): break
    q, i = cp[bad], l[bad]; r = np.arange(len(q)); a, b, c = q[r, i], q[r, (i + 1) % 3], q[r, (i + 2) % 3]; h = (a + b) / 2
    cp = np.concatenate([cp[~bad], np.stack([a, h, c], 1), np.stack([h, b, c], 1)]); cs, co = (np.concatenate([x[~bad], x[bad], x[bad]]) for x in (cs, co))
ar = np.linalg.norm(np.cross(cp[:, 1] - cp[:, 0], cp[:, 2] - cp[:, 0]), axis=1); cp, cs, co = (x[ar > .003] for x in (cp, cs, co))
nomes, on = np.unique(np.r_[co, obox], return_inverse=True)
col_artefato = []
key = lambda xy: ((np.floor(xy[:, 0] / CELL).astype(int) + 64) << 8) | (np.floor(xy[:, 1] / CELL).astype(int) + 64)
kv, kc, kb = key(CE), key(cp.mean(1)[:, :2]), key((bx[:, :2] + bx[:, 3:5]) / 2)
# --- texturas: as usadas em muitas células vão para um TXD comum (pai)
use = collections.Counter(); 
for q in np.unique(np.c_[kv, T][T >= 0], axis=0): use[int(q[1])] += 1
common = {t for t, n in use.items() if n >= 6 or t >= BASE or t in [m['tex'] for m in sc['mats'] if m['name'] in ('glass', 'towerGlass')]}  # o vidro do Congresso aparece de longe
def tn(i): return f'bsbt{i}' if i < BASE else materiais.nome_txd(materiais.NOMES[i - BASE])
def pot(im):
    f = lambda v: 2 ** max(2, min(10, round(np.log2(v)))); return im.resize((f(im.width), f(im.height)), Image.LANCZOS)
for t in use:
    if t >= BASE and t not in DOJOGO: n = materiais.NOMES[t - BASE]; imgs[t], talpha[t] = materiais.PROPRIAS[n][0](), materiais.alfa(n)
native = {t: rw.tex_native(tn(t), pot(imgs[t]), talpha[t]) for t in use if t not in DOJOGO}  # as do jogo entram na instalação
print(f'{len(use)} texturas ({len(common)} comuns); {time.time()-t0:.0f}s')
# --- ids livres (sem os IDEs regionais de San Andreas)
gta = open(SA + '/data/gta.dat', encoding='latin1').read().splitlines()
isreg = lambda p: bool(re.search(r'\\(LA|SF|vegas|country)\\(?!.*xref)|\\interior\\(int_|gen_int|savehous|stadint)|seabed', p, re.I))
ides = [l.split(None, 1)[1].strip() for l in gta if l.startswith('IDE ')]; drop = [p for p in ides if isreg(p)]
used = set()
for r, _, fs in os.walk(SA + '/data'):
    for fn in fs:
        if fn.lower().endswith('.ide') and not any(d.lower().endswith('\\' + fn.lower()) for d in drop):
            s = None
            for l in open(os.path.join(r, fn), encoding='latin1'):
                l = l.split('#')[0].strip()
                if not l: continue
                if l == 'end': s = None
                elif s is None: s = l
                elif s in ('objs', 'tobj', 'anim', 'peds', 'cars', 'weap', 'hier'): used.add(int(l.split(',')[0]))
free = iter(i for i in range(700, 18600) if i not in used)
def weld(p, *r):
    v = np.concatenate([np.round(p.reshape(-1, 3), 3)] + [x.reshape(-1, x.shape[-1]) for x in r], 1); u, inv = np.unique(v, axis=0, return_inverse=True); return u, inv.reshape(-1, 3)
def rgba(c, op): return np.c_[np.clip(c * 255, 0, 255), np.clip(op * 255, 0, 255)]
def model(name, idx, org, lod):
    """DFF com os triângulos idx; no LOD só entram texturas comuns (o resto vira a cor média)."""
    t = T[idx].copy(); d, n = D[idx].copy(), NG[idx].copy(); p = P[idx].copy()
    if lod:
        for q in np.unique(t):
            if q >= 0 and q not in common: s = t == q; d[s] *= avg[int(q)]; n[s] *= avg[int(q)]; t[s] = -1
        p[DEC[idx], :, 2] += .45
    names = np.unique(t); tm = np.searchsorted(names, t); op = np.repeat(OP[idx], 3).reshape(-1, 3, 1)
    q = np.concatenate([d, op, n, op], 2); q = np.round(np.clip(q, 0, 1) * 255)
    uv = U[idx]; ini = np.floor(uv.min(1, keepdims=True))
    for i in np.unique(t[t >= BASE]): s = t == i; ini[s] = ini[s].min(0)  # um só deslocamento por textura: os vizinhos repartem os vértices
    uv = np.where((t >= 0)[:, None, None], uv - ini, 0); uv = np.round(uv, 4)
    v, f = weld(p - org, uv, q); g = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f, tm = f[g], tm[g]
    assert len(v) < 65000, (name, len(v))
    return rw.dff(name, v[:, :3], v[:, 3:5], v[:, 5:9], v[:, 9:13], f.astype('u2'), tm.astype('u2'), [tn(int(x)) if x >= 0 else None for x in names]), len(f)
order = lambda k: np.argsort(k, kind='stable')
def split(k): o = order(k); u, s = np.unique(k[o], return_index=True); return dict(zip(u.tolist(), np.split(o, s[1:])))
gv, gc, gb = split(kv), split(kc), split(kb); cells = sorted(set(gv) | set(gc) | set(gb), key=lambda c: ((c >> 8) // 4, (c & 255) // 4, c))
files = [('bsbcom.txd', rw.txd([native[t] for t in sorted(common - DOJOGO)])), ('bsbgta.txd', rw.txd([]))]; objs = []; txdp = ['bsbcom, bsbgta']; insts = []; colf = collections.OrderedDict(); st = collections.Counter(); mx = collections.Counter()
for c in cells:
    cx, cy = (c >> 8) - 64, (c & 255) - 64; tag = f'{c >> 8:02d}{c & 255:02d}'
    iv = gv.get(c, np.zeros(0, int)); ic = gc.get(c, np.zeros(0, int)); ib = gb.get(c, np.zeros(0, int))
    z = P[iv][..., 2] if len(iv) else cp[ic][..., 2] if len(ic) else bx[ib][:, [2, 5]]
    org = np.array([(cx + .5) * CELL, (cy + .5) * CELL, round(float((z.min() + z.max()) / 2), 1)])
    own = sorted({int(t) for t in np.unique(T[iv]) if t >= 0} - common) if len(iv) else []; tx = 'bsbcom'
    if own: tx = 'bsbx' + tag; files.append((tx + '.txd', rw.txd([native[t] for t in own]))); txdp.append(f'{tx}, bsbcom')
    op, al = iv[~A[iv] & HD[iv]], iv[A[iv] & HD[iv]]; mid = next(free); name = 'bsb' + tag; pts = [x for x in (P[iv].reshape(-1, 3), cp[ic].reshape(-1, 3), bx[ib][:, :3], bx[ib][:, 3:6]) if len(x)]
    pts = np.concatenate(pts) - org; lo, hi = pts.min(0) - .1, pts.max(0) + .1; assert np.abs(pts[:, :2]).max() < 250, (c, lo, hi)
    parts = np.array_split(op, max(1, -(-len(op) // 18000))) if len(op) else []
    lodid = None
    lod = iv[~A[iv] & LOD[iv]]; lod = np.concatenate([lod, iv[A[iv] & LOD[iv] & (T[iv] >= BASE)]])  # a pintura das ruas também vai no distante
    if len(lod):
        # LOD: descarta miudezas; sempre visível até 1500 m
        b, k = model('lod' + tag, lod, org, True); lid = next(free); files.append((f'lod{tag}.dff', b)); objs.append(f'{lid}, lod{tag}, bsbcom, 1500, 0'); st['lod tris'] += k; st['lod MB'] += len(b) / 1e6; lodid = (lid, 'lod' + tag)
    if not parts: parts = [None]
    for i, q in enumerate(parts):
        nm = name + ('' if i == 0 else 'abcdef'[i - 1]); 
        if i: mid = next(free)
        if q is None:  # só colisão: triângulo invisível mínimo
            b = rw.vazio(nm); k = 1
        else: b, k = model(nm, q, org, False)
        st['tris'] += k; st['MB'] += len(b) / 1e6; mx['tris'] = max(mx['tris'], k); files.append((nm + '.dff', b)); objs.append(f'{mid}, {nm}, {tx}, 299, 0')
        if i == 0:
            v, f = weld(cp[ic] - org) if len(ic) else (np.zeros((0, 3)), np.zeros((0, 3), int)); s = cs[ic]
            if len(f):
                g = rw.tem_area(v, f)
                f, s = f[g], s[g]
                # Guarda as mesmas faces e os mesmos vértices que entram no COL3.
                col_artefato.append((np.round(v[f] * 128) / 128 + org, s, on[ic[g]]))
            assert len(f) < 32000 and len(v) < 32000, (c, len(f)); mx['col tris'] = max(mx['col tris'], len(f)); bb = bx[ib].copy(); bb[:, :3] -= org; bb[:, 3:6] -= org
            cb = rw.col3(nm, mid, lo, hi, bb, v, f, s)
        else: cb = rw.col3(nm, mid, lo, hi, np.zeros((0, 7)), np.zeros((0, 3)), np.zeros((0, 3), int), None)
        colf.setdefault(f'bsb_{(c >> 8) // 4:02d}{(c & 255) // 4:02d}.col', []).append(cb); insts.append((mid, nm, org, lodid if i == 0 else None))
    dt = iv[DT[iv]]
    if len(dt):  # relevo fino das fachadas: some antes do modelo próximo e fica fora da pré-carga do modo residente
        nm = 'bsd' + tag; did = next(free); b, k = model(nm, dt, org, False); files.append((nm + '.dff', b)); objs.append(f'{did}, {nm}, {tx}, 160, 0'); st['relevo'] += k; st['relevo MB'] += len(b) / 1e6
        q = P[dt].reshape(-1, 3) - org; colf[f'bsb_{(c >> 8) // 4:02d}{(c & 255) // 4:02d}.col'].append(rw.col3(nm, did, q.min(0) - .1, q.max(0) + .1, np.zeros((0, 7)), np.zeros((0, 3)), np.zeros((0, 3), int), None)); insts.append((did, nm, org, None))
    if len(al):
        nm = 'bsa' + tag; aid = next(free); b, k = model(nm, al, org, False); files.append((nm + '.dff', b)); objs.append(f'{aid}, {nm}, {tx}, 299, 4')
        q = P[al].reshape(-1, 3) - org; colf[f'bsb_{(c >> 8) // 4:02d}{(c & 255) // 4:02d}.col'].append(rw.col3(nm, aid, q.min(0) - .1, q.max(0) + .1, np.zeros((0, 7)), np.zeros((0, 3)), np.zeros((0, 3), int), None)); insts.append((aid, nm, org, None)); st['alfa'] += k
q, l = mob.modelos(imgs, free); files += q; objs += l; objetos += mob.objetos; proprios = {i for n, i in mob.ids.items() if isinstance(n, str)}
veg = arvores.gerar(arv, SA, cp, co, bx, np.array(obox), CELL, free, objetos, {**area.OBJETOS, **mobiliario.JOGO}, proprios); files += veg['files']; objs += veg['objs']
for (a, b), v in veg['regcol'].items(): colf.setdefault(f'bsb_{a:02d}{b:02d}.col', []).extend(v)
files += [(n, b''.join(v)) for n, v in colf.items()]
def top_z(x, y, zmax=1e9):
    a, b, c3 = cp[:, 0], cp[:, 1], cp[:, 2]; n = np.nonzero((cp[..., 0].min(1) <= x) & (cp[..., 0].max(1) >= x) & (cp[..., 1].min(1) <= y) & (cp[..., 1].max(1) >= y))[0]; best = -99
    for i in n:
        A_ = np.array([[*(b[i] - a[i])[:2]], [*(c3[i] - a[i])[:2]]]).T
        if abs(np.linalg.det(A_)) < 1e-6: continue
        u, v = np.linalg.solve(A_, [x - a[i][0], y - a[i][1]])
        if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0001:
            z = a[i][2] + u * (b[i] - a[i])[2] + v * (c3[i] - a[i])[2]
            if z <= zmax: best = max(best, z)
    return best
# estacionamentos, garagem da frota e os cinco carros do Eixo Monumental viram geradores de carros
frota = [(carros.FROTA[i % 6], -f['position']['z'], -f['position']['x'], f['position']['y'], (f['yaw'] + np.pi / 2) % 6.2832) for i, f in enumerate(sc['fleet'] or [])]
frota += [(560, x, y, top_z(x, y, 60), np.pi / 2 * (1 if y > 0 else -1)) for x, y in ((560, 141), (560, -141), (300, 141), (0, -141), (-300, 141))]
piso = np.isin(cs, (1, 4, 16)); vagas = carros.desimpedidas(vagas, cp[~piso | np.char.startswith(co, "cidade/marcos/")], np.concatenate([bx, veg['troncos'], [(x - r, y - r, h, x + r, y + r, h + 2.6, 4) for x, y, r, h in mob.caixas]]), np.array([((b[0] + b[3]) / 2, (b[1] + b[4]) / 2) for b in veg['troncos']] + [q[1:3] for q in objetos]))
par = carros.gerar(carros.ocupar(vagas, frota), embasamento.chao(cp[piso]), free); files += par['files']; objs += par['objs']
os.makedirs(OUT + 'maps', exist_ok=True)
for f in os.listdir(OUT + 'maps'): os.remove(OUT + 'maps/' + f)
open(OUT + 'maps/brasilia.ide', 'w').write('objs\n' + '\n'.join(objs) + '\nend\ntxdp\n' + '\n'.join(txdp) + '\nend\n')
nipl = 0
for a in range(0, len(insts), 1200):
    part = insts[a:a + 1200]; hd = []; ld = []
    for mid, nm, o, l in part: hd.append((mid, nm, o, len(part) + len(ld) if l else -1)); ld += [(*l, o, -1)] if l else []
    txt = 'inst\n' + '\n'.join(f'{i}, {n}, 0, {o[0]:.3f}, {o[1]:.3f}, {o[2]:.3f}, 0, 0, 0, 1, {l}' for i, n, o, l in hd + ld) + '\nend\n'
    open(OUT + f'maps/brasilia{nipl}.ipl', 'w').write(txt); nipl += 1
for i, t in enumerate(veg['pais']): open(OUT + f'maps/bsbarv{i}.ipl', 'w').write(t)
open(OUT + 'maps/bsbcar0.ipl', 'w').write(par['texto']); open(OUT + 'vagas.json', 'w').write(par['vagas'])
import radar, rotas
movel = np.array([(q[1] - .3, q[2] - .3, q[3] - .5, q[1] + .3, q[2] + .3, q[3] + 3, 53) for q in mob.pecas])  # só para o batidas.py: a colisão de verdade é a do modelo
p, s, o = (np.concatenate(a) for a in zip(*col_artefato))
np.savez(R + '/build/colisao.npz', p=p.astype('f4'), s=s, b=np.concatenate([bx, veg['troncos'], movel]), o=o, ob=np.r_[on[len(co):], np.full(len(veg['troncos']), len(nomes)), np.full(len(movel), len(nomes) + 1)], nomes=np.r_[nomes, ['cidade/arvores', 'cidade/mobiliario']])
json.dump(dict(lampadas=[(m, x, y, z, *u) for m, x, y, z, u in mob.lampadas], semaforos=[(m, x, y, z, *r) for m, x, y, z, r in mob.semaforos], objetos=[(int(i), *map(float, q)) for i, *q in objetos]), open(R + '/build/mobiliario.json', 'w'), default=float)  # para o diagnostico.py
im = radar.draw(); im.save(R + '/build/mapa.png'); files += radar.tiles(im) + rotas.gerar()
rw.write_img(OUT + 'brasilia.img', files)
spawn = (580., 0.); info = dict(versao=open(R + '/VERSAO').read().strip(), spawn=[*spawn, top_z(*spawn)], drop=drop, nipl=nipl, spawn2=[620., 30., top_z(620, 30)], cells=len(cells), objs=len(objs), insts=len(insts), cols=len(colf) + 1, arvores=veg['ids'], vista=arvores.VISTA, objetos=len(objetos), vistas=mobiliario.VISTAS, derruba=mob.derruba, patrimonio=mob.patrimonio, carros=par['n'],
            texturas=sorted({materiais.GTA[n][:2] for n in materiais.GTA if BASE + materiais.NOMES.index(n) in use}))
json.dump(info, open(OUT + 'info.json', 'w'), indent=1)
print(info | {'drop': len(drop)}, dict(st), dict(mx), f'img {os.path.getsize(OUT+"brasilia.img")/1e6:.0f} MB; {time.time()-t0:.0f}s'); print('maiores', sorted(((len(b) // 1024, n) for n, b in files), reverse=True)[:5])
