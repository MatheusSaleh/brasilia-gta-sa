"""Apoia no terreno os prédios retos: embasamento de concreto e pilares até o chão.

O Supremo Motorista sobe cada prédio pela altura de um ponto só (drape.ts); em ladeira, um lado fica no ar.
`aplicar` roda antes do laço de malhas do converter.py: acrescenta malhas a sc['meshes'] e ajusta os pilares nas
matrizes já lidas. O laço então cuida de colisão, luz, células e modelo distante, como em qualquer outra malha.
Coordenadas no sistema do GTA (x leste, y norte, z altura).
"""
import collections, re
import numpy as np
FUNDO = .3       # quanto o embasamento entra no ponto mais baixo do terreno
VAO = .05        # vão que já merece embasamento
ABA = .3         # o embasamento avança isto além da parede
PILOTIS = 3.     # altura livre normal sob os blocos residenciais
ESTICA = 3.      # o pilar cresce até isto; acima, o bloco ganha uma plataforma
CHEIOS = re.compile(r'/(ministerios|comercio-local|qg-arco|portarias|casas|quiosques)$')
BLOCO = re.compile(r'/blocos-pilotis-\d+$')
SAGUAO = re.compile(r'/saguao-[^/]+$')

def chao(cp):
    """Altura do terreno: a menor superfície sob o ponto."""
    n = np.cross(cp[:, 1] - cp[:, 0], cp[:, 2] - cp[:, 0]); t = cp[n[:, 2] > .6 * np.linalg.norm(n, axis=1)]; g = collections.defaultdict(list)
    lo, hi = np.floor(t[..., :2].min(1) / 16).astype(int), np.floor(t[..., :2].max(1) / 16).astype(int)
    for i, (a, b) in enumerate(zip(lo.tolist(), hi.tolist())):
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1): g[x, y].append(i)
    def z(x, y):
        q = t[g.get((int(x // 16), int(y // 16)), [])]
        if not len(q): return None
        a, e, f = q[:, 0], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; d = e[:, 0] * f[:, 1] - f[:, 0] * e[:, 1]
        u = ((x - a[:, 0]) * f[:, 1] - f[:, 0] * (y - a[:, 1])) / d; v = (e[:, 0] * (y - a[:, 1]) - (x - a[:, 0]) * e[:, 1]) / d
        k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6); return float((a[:, 2] + u * e[:, 2] + v * f[:, 2])[k].min()) if k.any() else None
    return z

def base(w):
    """Contorno da base de um prédio reto (vértices no nível mais baixo), em ordem anti-horária."""
    q = np.unique(np.round(w[w[:, 2] < w[:, 2].min() + .05][:, :2], 3), axis=0); c = q - q.mean(0)
    return q[np.argsort(np.arctan2(c[:, 1], c[:, 0]))]

def borda(q, passo=2.):
    """Pontos ao longo do contorno q, com as pontas."""
    r = []
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / passo))); r += [a + (b - a) * k / n for k in range(n)]
    return np.array(r)

def cresce(q, d):
    """Afasta d metros as paredes de um contorno retangular."""
    u, v = q[1] - q[0], q[3] - q[0]; u, v = u / np.linalg.norm(u) * d, v / np.linalg.norm(v) * d
    return q + np.array([-u - v, u - v, u + v, v - u])

def dentro(q, p):
    """p (x, y) está no contorno anti-horário q? x e y podem ser vetores."""
    return np.logical_and.reduce([(b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0 for a, b in zip(q, np.roll(q, -1, 0))])

def aplicar(sc, chunks, arr):
    """arr(chunk, posição, quantidade, tipo) lê (sem copiar) a geometria exportada."""
    def le(m):
        n, o = m['n'], m['off']; P = arr(m['chunk'], o, n * 3, '<f4').reshape(-1, 3); o += 4 * n * (6 + 2 * bool(m['U']) + 3 * bool(m['C']))
        I = arr(m['chunk'], o, m['ni'], '<u4').reshape(-1, 3); return P, I, arr(m['chunk'], o + 4 * m['ni'], m['count'] * 16, '<f4').reshape(-1, 4, 4)
    def mundo(P, M): w = np.einsum('ni,cij->cnj', np.c_[P, np.ones(len(P))], M.astype('f8'))[:, :, :3]; return np.stack([-w[..., 2], -w[..., 0], w[..., 1]], -1)
    terra = []
    for m in sc['meshes']:
        if m['path'].startswith('cidade/chao') and not m['noCol'] and m['ni']: P, I, M = le(m); terra.append(mundo(P, M)[:, I].reshape(-1, 3, 3))
    z = chao(np.concatenate(terra)); novas = []; conta = collections.Counter()
    concreto = next(m for m in sc['meshes'] if m['path'] == 'cidade/ministerios')['mats'][0]
    def baixo(p): h = [z(*q) for q in p]; h = [x for x in h if x is not None]; return min(h) if h else None
    def poe(q, zb, zt, nome, mat=concreto):
        """Caixa de base q (4 pontos, anti-horária) entre zb e zt, no formato do exportador."""
        c = np.r_[np.c_[q, np.full(4, zb)], np.c_[q, np.full(4, zt)]]; f = [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)] + [(4, 5, 6, 7), (3, 2, 1, 0)]
        V = c[np.array(f)]; N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N = np.repeat(N / np.linalg.norm(N, axis=1, keepdims=True), 4, 0); V = V.reshape(-1, 3)
        tres = lambda a: np.stack([-a[:, 1], a[:, 2], -a[:, 0]], -1).astype('<f4').tobytes()
        I = (np.arange(6)[:, None] * 4 + [0, 1, 2, 0, 2, 3]).ravel(); k = f'emb{len(novas)}'
        chunks[k] = np.frombuffer(tres(V) + tres(N) + I.astype('<u4').tobytes() + np.eye(4, dtype='<f4').tobytes(), 'u1')
        novas.append(dict(path='cidade/embasamento/' + nome, n=24, ni=36, count=1, off=0, chunk=k, U=False, C=False, IC=False, noCol=False, vis=True, mats=[mat], uvT=[None], groups=[[0, 36, 0]])); conta[nome] += 1
    # --- blocos sobre pilotis: pilares da laje ao chão e plataforma onde eles cresceriam demais
    blocos = [(base(w), w[:, 2].min()) for m in sc['meshes'] if BLOCO.search(m['path']) for P, I, M in [le(m)] for w in mundo(P, M)]; plataformas = []
    for q, zb in blocos:
        g = cresce(q, ABA); h = baixo(borda(g))
        if h is not None and zb - h > PILOTIS + ESTICA: poe(g, h - FUNDO, zb - PILOTIS, 'plataforma'); plataformas.append(g)
    cen = np.array([q.mean(0) for q, _ in blocos])
    for m in sc['meshes']:
        if not m['path'].endswith('/pilotis'): continue
        P, I, M = le(m); alto = float(np.ptp(P[:, 1])); assert abs(P[:, 1].min()) < 1e-3
        for i in range(len(M)):
            p = np.array([-M[i, 3, 2], -M[i, 3, 0]]); h = z(*p); d = np.abs(cen - p).max(1)
            zb = next((blocos[j][1] for j in np.nonzero(d < 60)[0] if dentro(blocos[j][0], p)), None)
            if zb is None or h is None: conta['pilar sem bloco'] += 1; continue
            pe = min(h, zb - 1) - FUNDO; M[i, 1, :3] *= (zb + VAO - pe) / alto; M[i, 3, 1] = pe; conta['pilares'] += 1
    # --- prédios cheios: concreto da parede ao chão
    for m in list(sc['meshes']):
        if not CHEIOS.search(m['path']): continue
        P, I, M = le(m); nome = m['path'].rsplit('/', 1)[1]
        for w in mundo(P, M):
            q, zb = base(w), w[:, 2].min(); g = cresce(q, ABA); h = baixo(borda(g))
            if h is None or zb - h < VAO or any(dentro(p, q.mean(0)) for p in plataformas): continue
            poe(g, h - FUNDO, zb + VAO, nome)
    # --- saguões: o piso, as paredes e os pilares que passam da beira do piso
    gr = collections.defaultdict(list)
    for m in sc['meshes']:
        if SAGUAO.search(m['path']) and not m['noCol'] and m['ni'] == 36:
            P, I, M = le(m); gr[m['path']] += [(w.min(0), w.max(0), m['mats'][0]) for w in mundo(P, M)]
    for nome, L in gr.items():
        a, b, mp = max((x for x in L if abs(x[1][2] - x[0][2] - 1.8) < .01), key=lambda x: np.prod((x[1] - x[0])[:2])); piso = b[2]
        for lo, hi, mat in L:
            if lo[2] > piso + .05: continue
            e = np.minimum(.3, .4 * (hi - lo)[:2]); p = borda(np.array([[lo[0] + e[0], lo[1] + e[1]], [hi[0] - e[0], lo[1] + e[1]], [hi[0] - e[0], hi[1] - e[1]], [lo[0] + e[0], hi[1] - e[1]]]))
            solto = np.ones(len(p), bool)
            for c, d, _ in L:
                if c[2] < lo[2] - .05 and d[2] > lo[2] - .05: solto &= ~((p > c[:2] - .05) & (p < d[:2] + .05)).all(1)
            q = np.array([lo[:2], [hi[0], lo[1]], hi[:2], [lo[0], hi[1]]]); h = baixo(p[solto]) if solto.any() else None
            if h is not None and lo[2] - h > VAO: poe(q, min(h, baixo(borda(q))) - FUNDO, lo[2], nome.rsplit('/', 1)[1], mp)
    sc['meshes'] += novas; print('embasamento:', dict(conta)); return novas
