"""Troca as árvores de baixo polígono do Supremo Motorista por árvores do GTA e por ipês próprios.

`coletar` tira as malhas de árvores e palmeiras da cena e devolve onde cada uma ficava. `plantar` escolhe a espécie.
As do GTA são citadas só por id e nome: o conversor lê as medidas no jogo de quem converte e não copia nada dele.
Os ipês e o desenho das árvores distantes são feitos aqui, com texturas próprias.
Coordenadas no sistema do GTA (x leste, y norte, z altura).
"""
import collections, os, re, struct
import numpy as np
from PIL import Image, ImageDraw
import rw
VISTA = 299       # distância de desenho das árvores; de 300 em diante o motor trata o objeto como LOD
TROCA = 150       # a esta distância do centro da célula entra o desenho distante: a árvore mais longe da célula ainda está à vista
BLOCO = 384.      # lado da região de cada IPL binário: 147 arquivos, e o motor aceita 255
ENTERRA = .2      # quanto o pé entra no chão, para não aparecer vão na ladeira
FLAGS = 2097284   # as mesmas da vegetação do jogo: desenha por último, sem sombra própria e com os dois lados
# nome no vegepart.ide -> forma do desenho distante
FORMAS = {'sm_veg_tree5': 'larga', 'sm_veg_tree4': 'alta', 'elmtreegrn_hism': 'larga', 'veg_treeb1': 'alta', 'veg_treea3': 'alta', 'sm_bevhiltree': 'redonda',
          'elmsparse_hism': 'rala', 'elmwee_hism': 'rala', 'sm_bushytree': 'arbusto', 'new_bushsm': 'arbusto', 'sjmpalmbig': 'palmeira', 'vgs_palm04': 'palmeira', 'veg_palmbig14': 'buriti'}
PESOS = {  # onde -> espécies e proporção
    'quadra': {'sm_veg_tree5': .27, 'sm_veg_tree4': .17, 'elmtreegrn_hism': .22, 'veg_treeb1': .11, 'veg_treea3': .13, 'sm_bevhiltree': .10},
    'bosque': {'sm_veg_tree5': .22, 'sm_veg_tree4': .16, 'elmtreegrn_hism': .24, 'elmsparse_hism': .14, 'veg_treea3': .14, 'sm_bushytree': .10},
    'cerrado': {'elmsparse_hism': .28, 'elmwee_hism': .18, 'sm_bushytree': .20, 'new_bushsm': .20, 'elmtreegrn_hism': .14},
    'palmeira': {'sjmpalmbig': .4, 'vgs_palm04': .6}, 'buriti': {'veg_palmbig14': 1.}}
APERTO = 'sm_bevhiltree'  # a mais estreita, para quando nenhuma cabe
# palmeiras só onde existem de verdade: (x0, y0, x1, y1, fração das árvores)
PALMEIRAS = ((620, -330, 850, -150, .7), (150, -260, 1300, 260, .25), (1385, -2400, 1500, 2400, .5))
VERDES = ((-2480, -1560, -2010, -790), (420, 1540, 1220, 2300))  # Parque da Cidade e UnB: bosque, não cerrado
IPES = {'roxo': (0x9b, 0x4f, 0xb5), 'rosa': (0xe5, 0x8f, 0xb5), 'amarelo': (0xf2, 0xc4, 0x18), 'branco': (0xf4, 0xf1, 0xea)}  # props.ts
PRATO = {'vgs_palm04': .35}  # a palmeira de Las Vegas traz um pedaço de calçada de 3 m no pé: fica enterrado
PORTES = {'a': (9.6, 3.9), 'b': (7.4, 3.0)}  # ipê grande e pequeno: altura e raio da copa
TRONCO = re.compile(r'^cidade/arvores/troncos$|/(palmeiras-troncos|pontao-palmeiras)$|/buriti-palmeira$')
COPA = re.compile(r'^cidade/arvores/copas$|/(palmeiras-copas|pontao-copas)$')

def coletar(sc, arr):
    """Tira árvores e palmeiras de sc['meshes']. Devolve [(x, y, z, escala, tipo)]; tipo: verde, palmeira, buriti ou a cor do ipê."""
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
    def le(m):
        n, o, c = m['n'], m['off'], m['chunk']; P = arr(c, o, n * 3, '<f4').reshape(-1, 3); o += n * (24 + 8 * bool(m['U']) + 12 * bool(m['C'])) + 4 * m['ni']
        M = arr(c, o, m['count'] * 16, '<f4').reshape(-1, 4, 4).astype('f8'); o += m['count'] * 64
        return P, M, arr(c, o, m['count'] * 3, '<f4').reshape(-1, 3) if m['IC'] else None
    troncos = [m for m in sc['meshes'] if TRONCO.search(m['path'])]; copas = [m for m in sc['meshes'] if COPA.search(m['path'])]
    cor = {}
    for m in copas:
        if m['path'] != 'cidade/arvores/copas': continue
        _, M, c = le(m)
        for q, k in zip(M[:, 3, :3], srgb(c) * 255):
            d = {n: np.abs(k - v).max() for n, v in IPES.items()}; n = min(d, key=d.get)
            cor[q.tobytes()] = n if d[n] < 40 else 'verde'  # a cor de cada ipê varia ±4% de luz no original
    r = []
    for m in troncos:
        if m['type'] != 'CylinderGeometry': continue  # a copa do buriti tem o mesmo nome do tronco
        P, M, _ = le(m); z = (np.c_[P, np.ones(len(P))] @ M)[:, :, 1].min(1)
        for q, b in zip(M, z):
            tipo = 'buriti' if 'buriti' in m['path'] else cor[q[3, :3].tobytes()] if m['path'].startswith('cidade/arvores') else 'palmeira'
            r.append((-q[3, 2], -q[3, 0], b, np.linalg.norm(q[0, :3]), tipo))
    fora = {id(m) for m in troncos + copas}; sc['meshes'] = [m for m in sc['meshes'] if id(m) not in fora]
    assert len(r) >= 8000 and not any(m['path'].startswith('cidade/arvores') for m in sc['meshes'])
    print('árvores:', dict(collections.Counter(a[4] for a in r))); return r

def especies(sa):
    """Id, TXD e medidas das espécies usadas, lidos do GTA de quem converte."""
    r = {}
    for l in open(sa + '/data/maps/generic/vegepart.IDE', encoding='latin1'):
        c = [x.strip() for x in l.split('#')[0].split(',')]
        if len(c) == 5 and c[1].lower() in FORMAS: r[c[1].lower()] = dict(id=int(c[0]), nome=c[1])
    assert len(r) == len(FORMAS), sorted(set(FORMAS) - set(r))
    for n, V in vertices(sa, r).items():
        lo, hi = V[:, 2].min(), V[:, 2].max(); alto = V[V[:, 2] > lo + min(2.5, .4 * (hi - lo))]
        # alguns modelos têm a origem no pé e outros no meio; raízes de até 1 m ficam enterradas
        r[n].update(pe=float(lo) if lo < -1.2 else 0., alt=float(hi), raio=float(np.hypot(alto[:, 0], alto[:, 1]).max()), larg=float(np.ptp(alto[:, :2], axis=0).sum() / 4))
    for n, h in PRATO.items(): r[n]['pe'] = h
    assert all('raio' in e for e in r.values()); return r

def vertices(sa, nomes):
    """Vértices dos modelos citados, lidos de gta3.img só para medir."""
    U = struct.unpack_from; r = {}
    def blocos(b, o, e):
        while o + 12 <= e:
            t, s, _ = U('<III', b, o)
            if not t: return
            yield t, o + 12
            if t in (0x10, 0x1A): yield from blocos(b, o + 12, o + 12 + s)
            o += 12 + s
    with open(sa + '/models/gta3.img', 'rb') as f:
        n = U('<4sI', f.read(8))[1]; ent = [struct.unpack('<IHH24s', f.read(32)) for _ in range(n)]
        for o, s, _, nome in ent:
            nome = nome.split(b'\0')[0].decode('latin1').lower()
            if nome[-4:] != '.dff' or nome[:-4] not in nomes: continue
            f.seek(o * 2048); b = f.read(s * 2048); V = []
            for t, p in blocos(b, 0, len(b)):
                if t != 0xF: continue
                fl, ns, _, nt, nv, _ = U('<HBBiii', b, p + 12); ns = ns or (2 if fl & 0x80 else 1 if fl & 4 else 0)
                V.append(np.frombuffer(b, '<f4', nv * 3, p + 28 + 4 * nv * bool(fl & 8) + 8 * nv * ns + 8 * nt + 24).reshape(-1, 3))
            r[nome[:-4]] = np.concatenate(V)
    return r

def folga(arv, cp, co, bx, obox, alcance=14):
    """Distância de cada tronco ao obstáculo mais próximo (prédio, muro, viaduto) com mais de 3 m de altura."""
    N = 6000; topo = np.full((N, N), -99., 'f4'); fora = re.compile(r'^cidade/(chao|limites|postes|placas|mastros|vida)|bandeira')
    nomes = np.unique(np.r_[co, obox]); ruim = [n for n in nomes if fora.search(n)]
    t = cp[~np.isin(co, ruim)]; b = bx[~np.isin(obox, ruim)]
    lado = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
    for n in (1, 2, 4, 8, 16, 32, 64, 128):  # um ponto por metro em cada triângulo; na ordem da altura, fica o mais alto
        q = t[(lado <= n) & (lado > (n // 2 if n > 1 else -1))].astype('f4'); u, v = np.meshgrid(np.arange(n + 1, dtype='f4') / n, np.arange(n + 1, dtype='f4') / n); m = u + v <= 1; u, v = u[m][:, None], v[m][:, None]
        for a in range(0, len(q), 4000):
            x = q[a:a + 4000, None]; x = (x[:, :, 0] * (1 - u - v) + x[:, :, 1] * u + x[:, :, 2] * v).reshape(-1, 3); x = x[np.argsort(x[:, 2])]
            i, j = np.clip(x[:, :2] + N / 2, 0, N - 1).astype(int).T; k = x[:, 2] > topo[i, j]; topo[i[k], j[k]] = x[k, 2]
    for c in b:
        i0, j0, i1, j1 = (int(np.clip(v + N / 2, 0, N - 1)) for v in (c[0], c[1], c[3], c[4])); topo[i0:i1 + 1, j0:j1 + 1] = np.maximum(topo[i0:i1 + 1, j0:j1 + 1], c[5])
    r = np.full(len(arv), float(alcance)); w = np.arange(-alcance, alcance + 1); dist = np.hypot(*np.meshgrid(w, w, indexing='ij'))
    for k, (x, y, z, *_) in enumerate(arv):
        i, j = int(x + N / 2), int(y + N / 2); m = topo[i - alcance:i + alcance + 1, j - alcance:j + alcance + 1] > z + 3
        if m.any(): r[k] = min(alcance, dist[m].min())
    return r

def plantar(arv, esp, livre):
    """Escolhe a espécie de cada árvore. Semente fixa: o mapa sai sempre igual."""
    rng = np.random.default_rng(6); xy = np.array([a[:2] for a in arv]); r = []
    # fileira plantada: divide exatamente o mesmo x ou y com outra árvore a menos de 20 m
    grade = collections.defaultdict(list)
    for k, (x, y) in enumerate(xy): grade[int(x // 20), int(y // 20)].append(k)
    def fileira(k):
        x, y = xy[k]; v = [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grade.get((int(x // 20) + i, int(y // 20) + j), ()) if q != k]
        return bool(v) and bool((np.abs(xy[v] - xy[k]).min(1) < .01).any())
    preferida = {}
    for k, (x, y, z, s, tipo) in enumerate(arv):
        giro = rng.uniform(0, 2 * np.pi); sorte = rng.random(2)
        if tipo in IPES:
            porte = 'a' if livre[k] >= 4 and s > 1 else 'b'; r.append((f'bsbipe{tipo[:3]}{porte}', x, y, z - ENTERRA, giro)); continue
        dentro = lambda q: q[0] <= x <= q[2] and q[1] <= y <= q[3]
        onde = tipo
        if tipo == 'verde':
            f = next((q[4] for q in PALMEIRAS if dentro(q)), 0)
            onde = 'palmeira' if sorte[0] < f else 'quadra' if fileira(k) or livre[k] < 14 else 'bosque' if any(map(dentro, VERDES)) else 'cerrado'
        p = PESOS[onde]; n = list(p); w = np.array([p[q] for q in n])
        if len(n) > 2:  # cada quarteirão tem uma espécie que predomina
            c = (onde, int(x // 128), int(y // 128))
            if c not in preferida: preferida[c] = np.random.default_rng([6, c[1] + 64, c[2] + 64]).choice(len(n), p=w / w.sum())
            w[preferida[c]] *= 4
        w = w * np.array([tipo != 'verde' or esp[q]['raio'] <= livre[k] + 1 for q in n]); nome = n[int(np.searchsorted(np.cumsum(w) / w.sum(), sorte[1]))] if w.sum() else APERTO
        r.append((nome, x, y, z - esp[nome]['pe'] - ENTERRA, giro))
    return r

# --- texturas próprias -------------------------------------------------------------------------------------------
def _limpa(im):
    """Alfa de corte: tudo ou nada, com a cor média sob a parte vazia para a borda não escurecer."""
    a = np.array(im); m = a[..., 3] > 127; a[~m, :3] = a[m, :3].mean(0); a[..., 3] = np.where(m, 255, 0); return Image.fromarray(a)
def _folhas(d, rng, elipses, cor, n, tam):
    """Pinceladas dentro de elipses (cx, cy, rx, ry), mais claras em cima e mais escuras embaixo e no miolo."""
    pts = []
    for cx, cy, rx, ry in elipses:
        q = max(8, int(n * rx * ry)); a = rng.uniform(0, 2 * np.pi, q); r = np.sqrt(rng.random(q))
        pts += [(cx + rx * i * np.cos(j), cy + ry * i * np.sin(j), -np.sin(j) * i) for i, j in zip(r, a)]
    y = np.array([p[1] for p in pts]); y0, y1 = y.min(), y.max(); ordem = rng.permutation(len(pts))
    for k in ordem:
        x, yy, luz = pts[k]; f = .62 + .30 * (1 - (yy - y0) / (y1 - y0 + 1e-6)) + .14 * luz + rng.uniform(-.13, .13); t = tam * rng.uniform(.6, 1.3)
        g = rng.uniform(0, np.pi); c, s = np.cos(g) * t, np.sin(g) * t
        d.polygon([(x + c, yy + s), (x - s * .5, yy + c * .5), (x - c, yy - s), (x + s * .5, yy - c * .5)], fill=tuple(int(np.clip(v * f, 0, 255)) for v in cor) + (255,))
VERDE = (112, 126, 62)
DESENHO = {  # copa em elipses e galhos em linhas, num quadro de 256 px com o chão embaixo
    'larga': ([(74, 92, 60, 40), (128, 62, 74, 46), (186, 88, 60, 42), (130, 108, 82, 26)], [(128, 256, 126, 190, 15), (126, 196, 76, 118, 9), (126, 196, 176, 112, 9), (127, 200, 128, 90, 9)]),
    'alta': ([(128, 48, 54, 40), (86, 104, 62, 48), (172, 100, 62, 50), (128, 140, 82, 36)], [(128, 256, 128, 120, 14), (128, 186, 92, 140, 7), (128, 180, 168, 136, 7)]),
    'redonda': ([(128, 74, 92, 62), (96, 104, 66, 42), (164, 100, 66, 46)], [(128, 256, 128, 110, 9)]),
    'rala': ([(70, 96, 58, 24), (128, 56, 60, 32), (190, 92, 56, 26), (126, 92, 50, 24)], [(128, 256, 126, 200, 9), (126, 204, 70, 100, 5), (126, 204, 128, 66, 5), (126, 204, 186, 94, 5)]),
    'arbusto': ([(78, 150, 70, 78), (176, 142, 72, 84), (128, 104, 82, 84), (128, 196, 106, 54)], [(128, 256, 128, 200, 14)]),
    'ipe': ([(76, 92, 60, 42), (128, 54, 62, 44), (182, 88, 60, 44), (128, 112, 70, 30)], [(128, 256, 126, 170, 11), (126, 186, 80, 110, 7), (126, 186, 174, 108, 7), (126, 180, 130, 80, 7)])}
CASCA = (104, 88, 70)
def quadro(forma, cor=None):
    """Desenho de uma árvore vista de longe, 256x256."""
    rng = np.random.default_rng([6, *forma.encode()]); im = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im); casca = CASCA + (255,)
    if forma in ('palmeira', 'buriti'):
        topo = 74; d.polygon([(121, topo), (135, topo), (139, 256), (117, 256)], fill=casca)
        for g in np.linspace(-.35, np.pi + .35, 17 if forma == 'palmeira' else 13):
            c = rng.uniform(88, 112); f = rng.uniform(.75, 1.2); ant = (128, topo)
            for k in np.linspace(.12, 1, 9):  # a folha sai, sobe e cai
                p = (128 + np.cos(g) * c * k, topo - np.sin(g) * 62 * k + (k * k * 44 if forma == 'palmeira' else k ** 4 * 14)); e = (17 if forma == 'palmeira' else 6 + 24 * k) * (1.1 - k * .55)
                d.polygon([ant, (p[0], p[1] - e * .35), p, (p[0] - 3, p[1] + e)], fill=tuple(int(np.clip(v * f, 0, 255)) for v in (98, 114, 60)) + (255,)); ant = p
        return _limpa(im)
    copa, galhos = DESENHO[forma]
    for x0, y0, x1, y1, e in galhos: d.line([(x0, y0), (x1, y1)], fill=casca, width=e)
    _folhas(d, rng, copa, cor or VERDE, .13 if forma == 'rala' else .34, 5.5); return _limpa(im)
def flores(cor):
    """Tufo de flores do ipê visto de perto, com galhos finos aparecendo."""
    rng = np.random.default_rng(7); im = Image.new('RGBA', (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for g in np.linspace(.2, 2 * np.pi, 9): d.line([(128, 140), (128 + 96 * np.cos(g), 134 + 88 * np.sin(g))], fill=(84, 70, 56, 255), width=4)
    _folhas(d, rng, [(128, 128, 78, 74), (72, 92, 50, 44), (186, 96, 48, 46), (90, 180, 52, 44), (172, 178, 52, 46), (128, 58, 50, 40)], cor, .3, 5); return _limpa(im)
def casca():
    rng = np.random.default_rng(8); a = np.array(CASCA) * (rng.normal(1, .1, (128, 64, 1)) + np.repeat(rng.normal(0, .13, (1, 64, 1)), 128, 0)); return Image.fromarray(np.dstack([np.clip(a, 0, 255), np.full((128, 64), 255)]).astype('u1'))
ATLAS = ['larga', 'alta', 'redonda', 'rala', 'arbusto', 'palmeira', 'buriti', *IPES]
def texturas(cores):
    """TXD bsbarv: casca, flores e o atlas (4x4) das árvores distantes."""
    at = Image.new('RGBA', (512, 512), (*VERDE, 0))
    for k, n in enumerate(ATLAS):  # 4 px de folga entre os quadros
        q = quadro('ipe', IPES[n]) if n in IPES else quadro(n); at.paste(q.resize((120, 124), Image.BOX), (k % 4 * 128 + 4, k // 4 * 128 + 4))
    return rw.txd([rw.tex_native('bsbarvl', at, True, corte=True), rw.tex_native('bsbcasca', casca(), False)] + [rw.tex_native('bsbflor' + c[:3], flores(IPES[c]), True, corte=True) for c in cores])

# --- modelos próprios --------------------------------------------------------------------------------------------
def ipe(nome, cor, porte):
    """DFF do ipê: tronco, galhos e tufos de flores em planos cruzados. Devolve também os limites, para a colisão."""
    alt, raio = PORTES[porte]; rng = np.random.default_rng([9, ord(porte)]); V, T = [], []
    def poe(p, uv, luz, t, mat):
        n = sum(len(v[0]) for v in V); V.append((np.array(p, 'f8'), np.array(uv, 'f8'), np.broadcast_to(np.array(luz, 'f8').reshape(-1, 1), (len(p), 1)))); T.extend((a + n, b + n, c + n, mat) for a, b, c in t)
    def galho(a, b, ra, rb, lados):
        a, b = np.array(a, 'f8'), np.array(b, 'f8'); e = (b - a) / np.linalg.norm(b - a); u = np.cross(e, [.3, .9, .1]); u /= np.linalg.norm(u); w = np.cross(e, u); g = np.arange(lados + 1) * 2 * np.pi / lados; anel = np.cos(g)[:, None] * u + np.sin(g)[:, None] * w
        poe(np.r_[a + anel * ra, b + anel * rb], np.r_[np.c_[g / 3, 0 * g], np.c_[g / 3, 0 * g + np.linalg.norm(b - a) / 2]], np.tile(.8 + .2 * anel[:, 0], 2), [t for k in range(lados) for t in ((k, k + 1, k + lados + 2), (k, k + lados + 2, k + lados + 1))], 0)
    forq = np.array([.15, -.1, alt * .33]); galho([0, 0, -.6], forq, .24, .17, 6); centro = np.array([0, 0, alt * .68]); eixo = np.array([raio * .6, raio * .6, alt * .19]); tufos = [centro + [0, 0, eixo[2] * .7]]
    for k in range(8): g = k * 2.4 + rng.uniform(-.3, .3); tufos.append(centro + eixo * [np.cos(g), np.sin(g), [-.55, .15, .6][k % 3] + rng.uniform(-.15, .15)])
    for t in tufos[:6]: galho(forq, t, .1, .035, 3)
    for t in tufos:
        l = raio * rng.uniform(.40, .50); giro = rng.uniform(0, np.pi)
        for k in range(3):  # dois planos em pé, cruzados, e um deitado
            g = giro + k * np.pi / 2; a = np.array([np.cos(g), np.sin(g), rng.uniform(-.2, .2)]); b = np.array([rng.uniform(-.25, .25), rng.uniform(-.25, .25), 1.]) if k < 2 else np.array([-np.sin(g), np.cos(g), rng.uniform(-.3, .3)])
            p = [t + l * (i * a + j * b * (.85 if k < 2 else 1)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; poe(p, [(0, 1), (1, 1), (1, 0), (0, 0)], [np.clip(.72 + .34 * (q[2] - centro[2]) / (alt * .3), .5, 1.05) for q in p], [(0, 1, 2), (0, 2, 3)], 1)
    P, uv, luz = (np.concatenate(x) for x in zip(*V)); T = np.array(T); rgba = lambda k: np.c_[np.clip(luz * k * 255, 0, 255).repeat(3, 1), np.full(len(P), 255)].round()
    return rw.dff(nome, P, uv, rgba(LUZ_IPE), rgba(LUZ_IPE * .32), T[:, :3].astype('u2'), T[:, 3].astype('u2'), ['bsbcasca', 'bsbflor' + cor[:3]]), P.min(0) - .1, P.max(0) + .1
LUZ_IPE, LUZ_LONGE = .5, .4
def longe(nome, plantas, esp, org):
    """DFF com dois planos cruzados por árvore, no tamanho da espécie."""
    rng = np.random.default_rng(10); P, U, D, T = [], [], [], []
    for n, x, y, z, g in plantas:
        if n in esp: e = esp[n]; larg, z0, z1, k = e['larg'], e['pe'], e['alt'], ATLAS.index(FORMAS[n])
        else: (z1, larg), z0, k = PORTES[n[-1]], 0, next(i for i, c in enumerate(ATLAS) if c in IPES and c[:3] == n[6:9])
        u0, v0 = (k % 4 * 128 + 4) / 512, (k // 4 * 128 + 4) / 512; luz = rng.uniform(.85, 1.1)
        for a in (g, g + np.pi / 2):
            c, s = np.cos(a) * larg, np.sin(a) * larg; b = 4 * len(P); T += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
            P.append([(x - c, y - s, z + z0), (x + c, y + s, z + z0), (x + c, y + s, z + z1), (x - c, y - s, z + z1)]); U.append([(u0, v0 + 124 / 512), (u0 + 120 / 512, v0 + 124 / 512), (u0 + 120 / 512, v0), (u0, v0)]); D.append([luz * .8, luz * .8, luz, luz])
    P = np.array(P).reshape(-1, 3) - org; D = np.array(D).reshape(-1, 1); rgba = lambda k: np.c_[np.clip(D * k * 255, 0, 255).repeat(3, 1), np.full(len(P), 255)].round()
    return rw.dff(nome, P, np.array(U).reshape(-1, 2), rgba(LUZ_LONGE), rgba(LUZ_LONGE * .3), np.array(T, 'u2'), np.zeros(len(T), 'u2'), ['bsbarvl'])

def gerar(arv, sa, cp, co, bx, obox, cell, livres, objetos=(), modelos={}, proprios=()):
    """Monta tudo: arquivos do IMG, linhas do IDE, IPLs de texto (desenho distante) e IPLs binários (as árvores).

    objetos: (id, x, y, z do chão, giro) de modelos do jogo que vão nos mesmos IPLs; modelos: id -> nome do DFF;
    proprios: ids dos modelos feitos aqui, que têm a origem no chão."""
    esp = especies(sa); livre = folga(arv, cp, co, bx, obox); pl = plantar(arv, esp, livre); files, objs, cols, ipes = [], [], [], {}
    nomes = sorted({p[0] for p in pl if p[0] not in esp}); cores = [c for c in IPES if any(n[6:9] == c[:3] for n in nomes)]; files.append(('bsbarv.txd', texturas(cores)))
    for n in nomes:
        i = next(livres); b, lo, hi = ipe(n, next(c for c in cores if c[:3] == n[6:9]), n[-1]); files.append((n + '.dff', b)); objs.append(f'{i}, {n}, bsbarv, {VISTA}, {FLAGS}'); ipes[n] = i
        cols.append(rw.col3(n, i, lo, hi, np.array([[-.25, -.25, -.5, .25, .25, PORTES[n[-1]][0] * .4, 43]]), np.zeros((0, 3)), np.zeros((0, 3), int), None))
    files.append(('bsbarv.col', b''.join(cols))); num = lambda n: esp[n]['id'] if n in esp else ipes[n]
    # desenho distante: um por célula, filho de um modelo vazio que o esconde de perto
    cel = collections.defaultdict(list); reg = collections.defaultdict(list); longes = {}; regcol = collections.defaultdict(list)
    for p in pl: cel[int(p[1] // cell), int(p[2] // cell)].append(p); reg[int(p[1] // BLOCO), int(p[2] // BLOCO)].append(p)
    for (cx, cy), v in sorted(cel.items()):
        tag = f'{cx + 64:02d}{cy + 64:02d}'; z = [p[3] for p in v]; org = np.array([(cx + .5) * cell, (cy + .5) * cell, round((min(z) + max(z)) / 2 + 6, 1)]); a, b = next(livres), next(livres)
        files += [(f'bsv{tag}.dff', rw.vazio('bsv' + tag)), (f'lov{tag}.dff', longe('lov' + tag, v, esp, org))]; objs += [f'{a}, bsv{tag}, bsbarv, {TROCA}, 0', f'{b}, lov{tag}, bsbarv, 1500, 2097152']
        q = np.array([p[1:4] for p in v]) - org; regcol[(cx + 64) // 4, (cy + 64) // 4].append(rw.col3('bsv' + tag, a, q.min(0) - 8, q.max(0) + [8, 8, 20], np.zeros((0, 7)), np.zeros((0, 3)), np.zeros((0, 3), int), None))
        longes[cx, cy] = ((a, 'bsv' + tag, org), (b, 'lov' + tag, org))
    pe = {n: float(V[:, 2].min()) for n, V in vertices(sa, set(modelos.values())).items()}; assert not objetos or len(pe) == len(modelos), sorted(set(modelos.values()) - set(pe))
    extras = collections.defaultdict(list)
    for i, x, y, z, g in objetos: extras[int(x // BLOCO), int(y // BLOCO)].append((i, (x, y, z - (0 if i in proprios else pe[modelos[i]])), (0, 0, np.sin(g / 2), np.cos(g / 2)))); reg[int(x // BLOCO), int(y // BLOCO)]
    # as regiões se dividem entre alguns IPLs de texto: ao abrir, o motor carrega de uma vez todos os binários de cada um
    ks = sorted(reg); pais = []
    for i, parte in enumerate(np.array_split(np.arange(len(ks)), 3)):
        for j, k in enumerate(parte):
            files.append((f'bsbarv{i}_stream{j}.ipl', rw.bnry([(num(n), (x, y, z), (0, 0, np.sin(g / 2), np.cos(g / 2))) for n, x, y, z, g in reg[ks[k]]] + extras[ks[k]])))
        l = [longes[c] for c in sorted(longes)][i::3]; pais.append('inst\n' + '\n'.join(f'{m}, {n}, 0, {o[0]:.3f}, {o[1]:.3f}, {o[2]:.3f}, 0, 0, 0, 1, {k}' for m, n, o, k in [(*a, len(l) + q) for q, (a, _) in enumerate(l)] + [(*b, -1) for _, b in l]) + '\nend\n')
    troncos = np.array([(x - .35, y - .35, z - .5, x + .35, y + .35, z + 3, 43) for x, y, z, *_ in arv])  # só para o batidas.py: a colisão de verdade é a do modelo
    print('espécies:', dict(collections.Counter(p[0] for p in pl).most_common()), f'{len(reg)} regiões, {len(cel)} células')
    return dict(files=files, objs=objs, pais=pais, regcol=regcol, plantas=pl, troncos=troncos, ids=sorted({esp[p[0]]['id'] for p in pl if p[0] in esp}))
