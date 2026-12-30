"""Corrige o relevo das pistas: degraus nos viadutos do Eixão e a ladeira no leste do Eixo Monumental.

O Supremo Motorista sobe cada peça do viaduto (rampas, tabuleiro, faixas) reta, pela altura de um ponto só (drape.ts);
em ladeira elas não se encontram e sobram paredes de até 2 m na pista. No leste do Eixo, o terreno plano da praça cai
12 m em 45 m. `aplicar` roda antes do embasamento.py e do laço de malhas do converter.py, sobre a geometria já lida.
Coordenadas no sistema do GTA (x leste, y norte, z altura).
"""
import collections
import numpy as np
from embasamento import chao
# medidas de EIXAO em layout.ts: centros, eixo, largura e perfil (distância ao centro -> altura)
CENTROS = (-1500, -800, 800, 1500); EIXO = -1060; LARG = 12.; PERFIL = ((9., 6.5), (24., 3.1), (54., 0.)); LAJE = 1.2
FAIXA = .03      # as faixas pintadas ficam isto acima do asfalto
SAIA = .8        # quanto a base das rampas entra no terreno
X0, X1 = 1302., 1368.  # ladeira: do fim da praça à beira da via do lago
YL = 560.; CURVA = 10.  # alcance em y e trecho em que a inclinação cresce e diminui

def aplicar(sc, chunks, arr):
    """arr(chunk, posição, quantidade, tipo) lê (sem copiar) a geometria exportada."""
    conta = collections.Counter()
    def le(m):
        n, o, c = m['n'], m['off'], m['chunk']; r = {}
        for k, q, s in (('P', 3, 1), ('N', 3, 1), ('U', 2, m['U']), ('C', 3, m['C'])):
            if s: r[k] = arr(c, o, n * q, '<f4').reshape(-1, q); o += 4 * n * q
        return r, arr(c, o, m['ni'], '<u4').reshape(-1, 3), arr(c, o + 4 * m['ni'], m['count'] * 16, '<f4').reshape(-1, 4, 4)
    def gta(w): return np.stack([-w[..., 2], -w[..., 0], w[..., 1]], -1)
    def mundo(P, M): return gta(np.einsum('ni,cij->cnj', np.c_[P, np.ones(len(P))], M.astype('f8'))[:, :, :3])
    def deforma(m, dz):
        """Soma dz(x, y) à altura de cada vértice de uma malha única e divide os triângulos onde dz faz curva."""
        A, I, M = le(m); assert m['count'] == 1 and not m['IC'], m['path']; M = M[0].astype('f8')
        L = [(k, v.shape[1]) for k, v in A.items()]; V = np.concatenate([mundo(A['P'], M[None])[0]] + [v.astype('f8') for v in A.values()], 1); novos = []; grupos = []; ini = 0
        for a, b, mat in m['groups']:
            t = V[I[a // 3:(a + b) // 3]]
            for _ in range(24):  # só a aresta decide se é dividida: triângulos vizinhos dividem igual e não abre fresta
                p, q = t, t[:, [1, 2, 0]]; l = np.linalg.norm((q - p)[..., :2], axis=2); za, zb = dz(p[..., 0], p[..., 1]), dz(q[..., 0], q[..., 1]); s = 0
                for f in (.25, .5, .75): r = p + (q - p) * f; s = np.maximum(s, np.abs(dz(r[..., 0], r[..., 1]) - za - (zb - za) * f))
                l = np.where((s > .01) & (l > 1.5), l, 0); ruim = l.max(1) > 0
                if not ruim.any(): break
                x = t[ruim]; i = l[ruim].argmax(1); r = np.arange(len(x)); a_, b_, c_ = x[r, i], x[r, (i + 1) % 3], x[r, (i + 2) % 3]; h = (a_ + b_) / 2
                t = np.concatenate([t[~ruim], np.stack([a_, h, c_], 1), np.stack([h, b_, c_], 1)])
            novos.append(t); grupos.append([ini, 3 * len(t), mat]); ini += 3 * len(t)
        t = np.concatenate(novos).reshape(-1, V.shape[1]); x, y = t[:, 0], t[:, 1]; d = dz(x, y); e = .05; gx, gy = (dz(x + e, y) - dz(x - e, y)) / (2 * e), (dz(x, y + e) - dz(x, y - e)) / (2 * e)
        inv = np.linalg.inv(M); P = (np.c_[-y, t[:, 2] + d, -x, np.ones(len(t))] @ inv)[:, :3]; o = 3; b = []
        for k, q in L:
            v = t[:, o:o + q]; o += q
            if k == 'P': v = P
            if k == 'N':  # z' = z + dz: a normal perde nz × gradiente
                w = gta(v @ np.linalg.inv(M[:3, :3]).T); w = np.c_[w[:, 0] - w[:, 2] * gx, w[:, 1] - w[:, 2] * gy, w[:, 2]]; v = np.c_[-w[:, 1], w[:, 2], -w[:, 0]] @ M[:3, :3].T; v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
            b.append(v.astype('<f4').tobytes())
        k = f'rel{sum(str(c).startswith("rel") for c in chunks)}'; chunks[k] = np.frombuffer(bytearray(b''.join(b) + np.arange(len(t), dtype='<u4').tobytes() + M.astype('<f4').tobytes()), 'u1')
        m.update(n=len(t), ni=len(t), off=0, chunk=k, groups=grupos)
    terra = []
    for m in sc['meshes']:
        if m['path'].startswith('cidade/chao') and not m['noCol'] and m['ni']: A, I, M = le(m); terra.append(mundo(A['P'], M)[:, I].reshape(-1, 3, 3))
    z = chao(np.concatenate(terra))
    # --- viadutos: todas as peças sobre a mesma base, que liga a pista de um lado à do outro
    pe = PERFIL[-1][0]
    for yc in CENTROS:
        c = {(i, j): z(EIXO + i * (LARG - .1), yc + j * pe) for i in (-1, 1) for j in (-1, 1)}
        def base(x, y):
            u, v = (x - EIXO) / LARG, (y - yc) / pe; return sum(h * (1 + i * u) * (1 + j * v) / 4 for (i, j), h in c.items())
        for m in sc['meshes']:
            if m['path'] != 'cidade/eixao' or m['count'] != 1 or m['type'] not in ('ExtrudeGeometry', 'PlaneGeometry', 'BoxGeometry'): continue
            A, I, M = le(m); w = mundo(A['P'], M)[0]; lo, hi = w.min(0), w.max(0); d = np.abs(w[:, 1] - yc)
            if d.max() > pe + .1 or lo[0] < EIXO - LARG - .5 or hi[0] > EIXO + LARG + .5: continue
            topo = np.interp(d.max(), *zip(*PERFIL)); cunha = m['type'] == 'ExtrudeGeometry'
            descanso = 0 if cunha else topo + FAIXA if m['type'] == 'PlaneGeometry' else topo - LAJE if hi[0] - lo[0] > 1 else topo  # altura da base da peça num terreno plano
            if cunha:  # a base entra no terreno, menos no pé da rampa, onde ela encontra a pista
                assert np.allclose(M[0, :3, :3], np.eye(3)); f = w[:, 2] < lo[2] + .01; A['P'][f, 1] -= SAIA * np.clip((pe - d[f]) / 10, 0, 1)
            if m['type'] == 'PlaneGeometry' and gta(A['N'].astype('f8') @ M[0, :3, :3])[0, 2] < 0: I[:] = I[:, ::-1].copy(); A['N'][:] *= -1  # faixa de cabeça para baixo no original
            deforma(m, lambda x, y, k=lo[2] - descanso: base(x, y) - k); conta['peças de viaduto'] += 1
    # --- ladeira leste: mesma queda, do fim da praça à via do lago
    gx, gy = np.arange(X0, X1 + .5, 1.), np.arange(-YL, YL + 1, 2.); H = np.array([[z(x, y) for y in gy] for x in gx], float); assert not np.isnan(H).any()
    s = gx - X0; L = X1 - X0; q = np.where(s < CURVA, s ** 2 / (2 * CURVA), np.where(s > L - CURVA, L - CURVA - (L - s) ** 2 / (2 * CURVA), s - CURVA / 2)) / (L - CURVA)
    D = (H[:1] + (H[-1:] - H[:1]) * q[:, None] - H) * np.clip((YL - np.abs(gy)) / 40, 0, 1)
    def dz(x, y):
        i, j = np.clip((x - X0), 0, len(gx) - 1.001), np.clip((y + YL) / 2, 0, len(gy) - 1.001); a, b = i.astype(int), j.astype(int); i, j = i - a, j - b
        return (D[a, b] * (1 - i) * (1 - j) + D[a + 1, b] * i * (1 - j) + D[a, b + 1] * (1 - i) * j + D[a + 1, b + 1] * i * j) * ((x > X0) & (x < X1) & (np.abs(y) < YL))
    for m in list(sc['meshes']):
        if not m['ni'] or not m['count']: continue
        A, I, M = le(m)
        if m['count'] > 1 or m['IC']:  # árvores, postes, bancas: sobem ou descem inteiros
            v = dz(-M[:, 3, 2].astype('f8'), -M[:, 3, 0].astype('f8')); M[:, 3, 1] += v; conta['objetos da ladeira'] += int((v != 0).sum()); continue
        w = mundo(A['P'], M)[0]; lo, hi = w.min(0), w.max(0)
        if lo[0] >= X1 or hi[0] <= X0 or lo[1] >= YL or hi[1] <= -YL: continue
        if (hi - lo)[:2].max() <= 32: v = float(dz(*((lo + hi) / 2)[:2, None])[0]); M[0, 3, 1] += v; conta['objetos da ladeira'] += v != 0
        else: deforma(m, dz); conta['pisos da ladeira'] += 1
    print('relevo:', dict(conta))
