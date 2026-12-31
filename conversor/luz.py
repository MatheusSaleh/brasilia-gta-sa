"""Luz por vértice da cidade: oclusão do céu (perto do chão, sob marquises, entre blocos), sombra das copas e lâmpadas à noite."""
import numpy as np
VOX, ALCANCE = .5, 14.   # tamanho do voxel e até onde um obstáculo escurece (m)
FORCA, MINIMO = .82, .34
CLARAO, MEDIA = 19., (45., .22)  # raio da mancha de luz de um poste (m); raio e força da luz média, que clareia a rua por igual

def _direcoes(n=36):
    """Hemisfério em volta de +z, com densidade proporcional ao cosseno."""
    k = np.arange(n) + .5; r = np.sqrt(k / n); a = k * 2.399963; return np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)]
def _pontos(t, passo=.4):
    """Pontos espalhados sobre triângulos, a menos de `passo` um do outro."""
    lado = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1); n = np.exp2(np.ceil(np.log2(np.maximum(lado / passo, 1)))).astype(int)
    for k in np.unique(n):
        q = t[n == k].astype('f4'); u, v = np.meshgrid(np.arange(k + 1, dtype='f4') / k, np.arange(k + 1, dtype='f4') / k); m = u + v <= 1; u, v = u[m][:, None], v[m][:, None]; bl = max(1, 2_000_000 // len(u))
        for a in range(0, len(q), bl): x = q[a:a + bl, None]; yield (x[:, :, 0] * (1 - u - v) + x[:, :, 1] * u + x[:, :, 2] * v).reshape(-1, 3)
def oclusao(P, N, obstaculos):
    """Quanto céu cada ponto P (normal N) enxerga, de MINIMO a 1. obstaculos: triângulos (n, 3, 3)."""
    folga = ALCANCE + 1; lo, hi = P.min(0) - folga, P.max(0) + folga; dim = np.ceil((hi - lo) / VOX).astype(int) + 1; g = np.zeros(dim.prod(), bool); mul = np.array([dim[1] * dim[2], dim[2], 1])
    k = (obstaculos.max(1) > lo).all(1) & (obstaculos.min(1) < hi).all(1); lo4 = lo.astype('f4')
    for x in _pontos(obstaculos[k]): i = ((x - lo4) / VOX).astype('i4'); m = ((i >= 0) & (i < dim)).all(1); g[i[m] @ mul] = True
    # vértices repetidos (mesmo lugar e mesma face) são calculados uma vez só
    chave = np.c_[np.round((P - lo) * 5), np.round(N * 4) + 4].astype('i8'); lim = chave.max(0) + 1; k = np.zeros(len(P), 'i8')
    for c in range(6): k = k * lim[c] + chave[:, c]
    _, prim, inv = np.unique(k, return_index=True, return_inverse=True); n = N[prim].astype('f4'); b = ((P[prim] + n * .35 - lo) / VOX).astype('f4'); r = np.zeros(len(b), 'f4')
    # chão aberto: nada mais alto que o ponto por perto, o céu está todo livre
    topo = np.where(v := (h := g.reshape(dim)).any(2), dim[2] - 1 - h[:, :, ::-1].argmax(2), 0); q = 4; e = -(-dim[:2] // q); t2 = np.zeros(e * q, int); t2[:dim[0], :dim[1]] = topo; t2 = t2.reshape(e[0], q, e[1], q).max((1, 3)); alc = int(np.ceil(ALCANCE / VOX / q))
    for eixo in (0, 1): t2 = np.max([np.roll(np.pad(t2, alc), d, eixo)[alc:-alc, alc:-alc] for d in range(-alc, alc + 1)], 0)
    ij = (b[:, :2] / q).astype(int); vivo = np.nonzero((n[:, 2] < .97) | (t2[ij[:, 0], ij[:, 1]] > b[:, 2] + .5))[0]; n, b = n[vivo], b[vivo]; o = np.zeros(len(b), 'f4')
    a = np.where(np.abs(n[:, 2:]) < .9, np.array([[0, 0, 1.]], 'f4'), np.array([[1., 0, 0]], 'f4')); u = np.cross(a, n); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(n, u); D = _direcoes().astype('f4'); passos = np.r_[np.arange(.9, 4, VOX * .9), np.geomspace(4, ALCANCE, 9)]; mul = mul.astype('i4')
    for d in D:
        w = (u * d[0] + v * d[1] + n * d[2]) / np.float32(VOX); j = np.arange(len(b)); p = b
        for s in passos:
            i = (p + w * np.float32(s)).astype('i4'); h = g[i[:, 0] * mul[0] + i[:, 1] * mul[1] + i[:, 2]]
            if h.any(): o[j[h]] += 1 - (s / (ALCANCE * 1.15)) ** 1.5; h = ~h; j, p, w = j[h], p[h], w[h]
    r[vivo] = o; return np.clip(1 - FORCA * r / len(D), MINIMO, 1)[inv.ravel()]
def copas(P, N, arvores):
    """Mancha escura sob cada árvore (x, y, z, escala, ...). Só no chão."""
    s = np.ones(len(P)); c = N[:, 2] > .7
    for x, y, z, e, *_ in arvores:
        r = 4.2 * e; k = np.nonzero(c & (np.abs(P[:, 0] - x) < r) & (np.abs(P[:, 1] - y) < r) & (np.abs(P[:, 2] - z) < 2.5))[0]; d = np.hypot(P[k, 0] - x, P[k, 1] - y) / r; s[k] = np.minimum(s[k], np.where(d < 1, .58 + .42 * d * d * (3 - 2 * d), 1))
    return s
def lampadas(P, N, luzes):
    """Soma das lâmpadas (x, y, z, alcance, força) em cada vértice, para a cor da noite."""
    r = np.zeros(len(P))
    for x, y, z, a, f in luzes:
        d = np.array([x, y, z]) - P; k = np.nonzero((np.abs(d) < a).all(1))[0]; q = d[k]; l = np.linalg.norm(q, axis=1) + 1e-6; r[k] += f * np.clip(1 - l / a, 0, 1) ** 1.6 * np.clip((q * N[k]).sum(1) / l + .25, 0, 1)
    return np.minimum(r, 1.1)
def postes(P, N, lampadas, media):
    """Mancha de cada poste (x, y, z da lâmpada) no chão e nas paredes: forte embaixo e sumindo aos poucos até CLARAO.

    Onde `media` é verdadeiro, a mesma quantidade de luz se espalha por um raio maior, sem depender de onde caem os vértices."""
    r = np.zeros(len(P)); alcance = np.where(media, MEDIA[0], CLARAO); forca = np.where(media, MEDIA[1], 1.)
    for x, y, z in lampadas:
        k = np.nonzero((np.abs(P[:, 0] - x) < alcance) & (np.abs(P[:, 1] - y) < alcance) & (np.abs(P[:, 2] - z) < 16))[0]; q = np.array([x, y, z]) - P[k]
        c = np.where(media[k], np.clip(N[k, 2], 0, 1), np.clip((q * N[k]).sum(1) / (np.linalg.norm(q, axis=1) + 1e-6) * 1.15 + .1, 0, 1))
        r[k] += forca[k] * np.clip(1 - (q[:, :2] ** 2).sum(1) / alcance[k] ** 2, 0, 1) ** 2 * c
    return np.minimum(r, 1.25)

LADO = 256   # a cidade é calculada em ladrilhos deste tamanho, em processos separados, LOTE por vez
LOTE = 6
def _ladrilho(arq):
    d = np.load(arq + '.npz'); P, N = d['P'].astype('f8'), d['N'].astype('f8')
    np.save(arq + '-r.npy', np.stack([oclusao(P, N, d['O'].astype('f8')) * copas(P, N, d['A']), lampadas(P, N, d['L']), postes(P, N, d['S'], d['M'])]).astype('f4'))
def calcula(P, N, obstaculos, arvores, luzes, ruas, media):
    """Céu, lâmpadas dos prédios e postes das ruas em cada ponto do mapa; `media` marca os pontos que levam a luz média dos postes. O numpy fica num núcleo só, então cada ladrilho roda no seu processo."""
    import collections, os, subprocess, sys, tempfile
    ceu, g, s = np.ones(len(P)), np.zeros(len(P)), np.zeros(len(P)); c = np.floor(P[:, :2] / LADO).astype(int); chave = c[:, 0] * 1000 + c[:, 1]; o = np.argsort(chave, kind='stable'); u, ini = np.unique(chave[o], return_index=True); partes = np.split(o, ini[1:])
    a0, a1 = obstaculos[..., :2].min(1), obstaculos[..., :2].max(1); coluna = {x: np.nonzero((a1[:, 0] > x * LADO - ALCANCE) & (a0[:, 0] < (x + 1) * LADO + ALCANCE))[0] for x in np.unique(c[:, 0])}; A = np.array([q[:4] for q in arvores], 'f8').reshape(-1, 4); L = np.array(luzes, 'f8').reshape(-1, 5); S = np.array(ruas, 'f8').reshape(-1, 3); fila = sorted(range(len(u)), key=lambda i: -len(partes[i])); vivos = collections.deque()
    with tempfile.TemporaryDirectory() as t:
        def colhe():
            p, lote = vivos.popleft()
            if p.wait(): raise RuntimeError('ladrilho de luz falhou')
            for i in lote: ceu[partes[i]], g[partes[i]], s[partes[i]] = np.load(f'{t}/{i}-r.npy'); os.remove(f'{t}/{i}-r.npy'); os.remove(f'{t}/{i}.npz')
        for lote in (fila[i:i + LOTE] for i in range(0, len(fila), LOTE)):
            for i in lote:
                k = partes[i]; x0, x1 = P[k, :2].min(0), P[k, :2].max(0); m = coluna[c[k[0], 0]]; m = m[(a1[m] > x0 - ALCANCE).all(1) & (a0[m] < x1 + ALCANCE).all(1)]; perto = lambda q, r: q[((q[:, :2] > x0 - r) & (q[:, :2] < x1 + r)).all(1)]
                np.savez(f'{t}/{i}.npz', P=P[k].astype('f4'), N=N[k].astype('f4'), O=obstaculos[m].astype('f4'), A=perto(A, 12), L=perto(L, 20), S=perto(S, MEDIA[0]), M=media[k])
            if len(vivos) >= max(1, min(8, (os.cpu_count() or 2) - 3)): colhe()
            vivos.append((subprocess.Popen([sys.executable, __file__, *(f'{t}/{i}' for i in lote)], env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'}), lote))
        while vivos: colhe()
    return ceu, g, s
if __name__ == '__main__':
    
    import sys
    for arq in sys.argv[1:]: _ladrilho(arq)
