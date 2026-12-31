"""Troca as caixas dos estacionamentos por carros do GTA: reais perto do jogador, parados e simples ao longe.

`coletar` tira as caixas da cena. `ocupar` escolhe que vagas têm carro e qual. `gerar` escreve os geradores de carros, em
IPLs binários por região, e um modelo distante por grupo de vagas. Esse modelo sai vazio daqui: o instalador o monta com os
carros do GTA de quem instala, a partir de vagas.json. Nada do jogo é copiado; os carros são citados por id.
Coordenadas no sistema do GTA (x leste, y norte, z altura).
"""
import collections, json
import numpy as np
import rw
OCUPACAO = .45     # fração das vagas sorteadas; o teto abaixo derruba parte delas nos pátios densos
SURGE = 100        # a esta distância do jogador o carro de verdade aparece (instalar.py ajusta o executável)
SOME = 110         # e a esta ele some
TETO = 38          # carros de vaga vivos ao mesmo tempo: 110 do motor - 8 de folga - 64 do trânsito
TROCA = 44         # distância de desenho do modelo vazio: enquanto ele aparece, o motor esconde os carros parados do grupo. A opção
                   # "distância de visão" multiplica por até 1,8, e 44 x 1,8 + RAIO ainda fica dentro de SURGE
VISTA = 600        # até onde se veem os carros parados; acima de 300 o motor os trata como LOD
RAIO = 20.         # raio máximo de um grupo de vagas
REGIAO = (100, 700.)  # carros e lado máximos da região de cada IPL binário: 80 regiões, e nunca mais de 500 geradores carregados
QUADRA = {426: .16, 445: .13, 529: .15, 547: .15, 410: .12, 404: .13, 422: .09, 478: .07}  # Premier, Admiral, Willard, Primo, Manana, Perennial, Bobcat, Walton
MINISTERIO = {421: .30, 445: .28, 426: .27, 579: .15}  # Washington, Admiral, Premier, Huntley
ESPLANADA = (-320, -420, 1400, 420)  # os estacionamentos ficam atrás dos ministérios
FROTA = [409, 420, 560, 426, 551, 411]  # garagem do Supremo Motorista: Stretch, Taxi, Sultan, Premier, Merit, Infernus
MODELOS = {404: 'peren', 409: 'stretch', 410: 'manana', 411: 'infernus', 420: 'taxi', 421: 'washing', 422: 'bobcat', 426: 'premier', 445: 'admiral', 478: 'walton', 529: 'willard', 547: 'primo', 551: 'merit', 560: 'sultan', 579: 'huntley'}
# cor da caixa no Supremo Motorista -> cores parecidas da tabela do jogo (carcols.dat)
CORES = {(35, 68, 110): (79, 103, 94), (43, 45, 49): (0, 36, 25), (91, 107, 74): (16, 51, 44), (141, 145, 150): (23, 26, 111), (158, 28, 28): (3, 17, 43), (201, 204, 208): (8, 90, 63), (216, 207, 184): (46, 57, 89), (242, 242, 242): (1, 14)}

def coletar(sc, arr):
    """Tira as caixas de sc['meshes']. Devolve [(x, y, z do piso, rumo em radianos, cor sRGB)]."""
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055); r = []; fica = []
    for m in sc['meshes']:
        if '/carros-parados/' not in m['path']: fica.append(m); continue
        n, o, c = m['n'], m['off'], m['chunk']; base = arr(c, o, n * 3, '<f4').reshape(-1, 3)[:, 1].min(); o += n * (24 + 8 * bool(m['U']) + 12 * bool(m['C'])) + 4 * m['ni']
        M = arr(c, o, m['count'] * 16, '<f4').reshape(-1, 4, 4).astype('f8'); K = srgb(arr(c, o + m['count'] * 64, m['count'] * 3, '<f4').reshape(-1, 3).astype('f8'))
        r += [(-q[3, 2], -q[3, 0], q[3, 1] + base, float(np.arctan2(q[2, 2], -q[2, 0])), tuple((k * 255).round().astype(int).tolist())) for q, k in zip(M, K)]
    sc['meshes'] = fica; assert len(r) > 15000, len(r); return r

def vizinhanca(lado=10., limite=2700):
    """Contador de carros em volta de cada ponto de uma grade: diz se cabe mais um sem passar do teto."""
    g = np.arange(-limite, limite, lado); C = np.zeros((len(g), len(g)), int)
    def cabe(x, y, raio, teto, poe=True):
        a, b = (slice(max(0, int((v - raio + limite) // lado)), int((v + raio + limite) // lado) + 2) for v in (x, y)); m = (g[a][:, None] - x) ** 2 + (g[b][None] - y) ** 2 <= raio * raio
        if (C[a, b][m] >= teto).any(): return False
        if poe: C[a, b] += m
        return True
    cabe.C = C; return cabe

def desimpedidas(vagas, t, b, troncos):
    """Tira as vagas com tronco, banca, ponto de ônibus ou parede dentro: ali o carro nasceria em cima do obstáculo.

    t: triângulos de colisão que não são piso; b: caixas (mínimo e máximo); troncos: (x, y) das árvores e dos objetos."""
    lo, hi = np.r_[t.min(1), b[:, :3]], np.r_[t.max(1), b[:, 3:6]]; caixa = np.arange(len(lo)) >= len(t); bloco = collections.defaultdict(list); r = []
    for v in vagas: bloco[int(v[0] // 64), int(v[1] // 64)].append(v)
    u, w = (q.ravel() for q in np.meshgrid(np.linspace(0, 1, 16), np.linspace(0, 1, 16))); k = u + w <= 1; u, w = u[k, None], w[k, None]
    for (i, j), g in sorted(bloco.items()):
        x0, y0 = i * 64 - 3, j * 64 - 3; k = np.where((lo[:, 0] < x0 + 70) & (hi[:, 0] > x0) & (lo[:, 1] < y0 + 70) & (hi[:, 1] > y0))[0]; tr = troncos[(np.abs(troncos - (x0 + 35, y0 + 35)) < 35).all(1)]
        for v in g:
            c, s = np.cos(v[3]), np.sin(v[3]); dentro = lambda p, a, l: (np.abs(c * (p[:, 1] - v[1]) - s * (p[:, 0] - v[0])) < a) & (np.abs(c * (p[:, 0] - v[0]) + s * (p[:, 1] - v[1])) < l); ruim = dentro(tr, 2.9, 1.35).any()
            for q in k[(lo[k, 0] < v[0] + 2.5) & (hi[k, 0] > v[0] - 2.5) & (lo[k, 1] < v[1] + 2.5) & (hi[k, 1] > v[1] - 2.5) & (hi[k, 2] > v[2] + .6) & (lo[k, 2] < v[2] + 2.5)]:
                if ruim: break
                p = np.stack(np.meshgrid(*np.linspace(lo[q], hi[q], 12).T), -1).reshape(-1, 3) if caixa[q] else t[q][0] * (1 - u - w) + t[q][1] * u + t[q][2] * w
                ruim = (dentro(p, 2.3, .95) & (p[:, 2] > v[2] + .6) & (p[:, 2] < v[2] + 2.5)).any()
            if not ruim: r.append(v)
    print(f'{len(vagas) - len(r)} vagas com obstáculo'); return r

def ocupar(vagas, frota):
    """Escolhe as vagas com carro. Semente fixa. Devolve [(modelo, x, y, z, rumo, cor 1, cor 2)]."""
    rng = np.random.default_rng(7); cabe = vizinhanca(); r = []
    for m, x, y, z, g in frota: cabe(x, y, SOME + 7, TETO); r.append((m, x, y, z, g, *((6, 1) if m == 420 else (0, 0) if m == 409 else (int(rng.choice([1, 8, 36, 53])),) * 2)))
    for k in rng.permutation(len(vagas))[:int(len(vagas) * OCUPACAO)]:
        x, y, z, g, cor = vagas[k]
        if any((x - q[1]) ** 2 + (y - q[2]) ** 2 < 9 for q in r[:len(frota)]) or not cabe(x, y, SOME + 7, TETO): continue
        p = MINISTERIO if ESPLANADA[0] < x < ESPLANADA[2] and ESPLANADA[1] < y < ESPLANADA[3] else QUADRA; m = int(rng.choice(list(p), p=np.array(list(p.values())) / sum(p.values())))
        perto = min(CORES, key=lambda c: sum((a - b) ** 2 for a, b in zip(c, cor))); c = int(rng.choice(CORES[perto])); r.append((m, x, y, z, g, c, 1 if m == 410 else c))
    print(f'carros: {len(r)} em {len(vagas) + len(frota)} vagas ({len(r) / (len(vagas) + len(frota)):.0%}), no máximo {cabe.C.max()} perto do jogador;', dict(collections.Counter(MODELOS[q[0]] for q in r).most_common())); return r

def agrupar(xy):
    """Divide as vagas em grupos de raio até RAIO, cortando no maior vão perto do meio."""
    fila = collections.defaultdict(list); pronto = []
    for i, (x, y) in enumerate(xy): fila[int(x // 128), int(y // 128)].append(i)
    fila = [np.array(fila[k]) for k in sorted(fila)]
    while fila:
        k = fila.pop(); p = xy[k]; c = (p.min(0) + p.max(0)) / 2
        if np.hypot(*(p - c).T).max() <= RAIO: pronto.append((k, c)); continue
        e = int(np.ptp(p, axis=0).argmax()); o = np.argsort(p[:, e], kind='stable'); v = p[o, e]; t = (v[1:] + v[:-1]) / 2
        i = int(((v[1:] - v[:-1]) - np.abs(t - (v[0] + v[-1]) / 2) * .5).argmax()) + 1; fila += [k[o[:i]], k[o[i:]]]
    return pronto

def regioes(c, n):
    """Divide os grupos (centros c, com n carros cada) em regiões, ao meio, até caberem em REGIAO."""
    fila = [np.arange(len(c))]; pronto = []
    while fila:
        k = fila.pop(); s = np.ptp(c[k], axis=0); largo = s.max() > REGIAO[1]
        if not largo and n[k].sum() <= REGIAO[0] or len(k) == 1: pronto.append(k); continue
        e = int(s.argmax()); k = k[np.argsort(c[k, e], kind='stable')]; w = np.cumsum(n[k]); i = np.searchsorted(c[k, e], c[k[0], e] + s[e] / 2) if largo else np.searchsorted(w, w[-1] / 2) + 1
        i = int(np.clip(i, 1, len(k) - 1)); fila += [k[:i], k[i:]]
    return pronto

def gerar(carros, chao, livres):
    """Monta os arquivos do IMG, as linhas do IDE, o IPL de texto dos carros distantes, a colisão e o conteúdo de vagas.json."""
    n3 = lambda v: v / np.linalg.norm(v); pose = []
    for m, x, y, z, g, *_ in carros:  # o carro acompanha a ladeira: altura do piso na frente, atrás e dos lados
        f, l = np.array([-np.sin(g), np.cos(g)]), np.array([np.cos(g), np.sin(g)]); p = np.array([x, y]); h = [chao(*(p + d)) for d in (f * 1.6, -f * 1.6, l * .9, -l * .9)]; c = chao(x, y); c = z if c is None or abs(c - z) > 1.5 else c
        h = [c if v is None or abs(v - c) > .5 else v for v in h]; a, b = (h[0] - h[1]) / 3.2, (h[2] - h[3]) / 1.8; pose.append((sum(h) / 4, a, b))
    xy = np.array([q[1:3] for q in carros]); grupos = agrupar(xy); vazio = next(livres); files, objs, longe, ger = [('bsbcar.txd', rw.txd([])), ('bsbvag.dff', rw.vazio('bsbvag'))], [f'{vazio}, bsbvag, bsbcar, {TROCA}, 0'], [], []
    q = np.array([RAIO + 3, RAIO + 3, 4.]); col = ('bsbvag.col', rw.col3('bsbvag', vazio, -q, q, np.zeros((0, 7)), np.zeros((0, 3)), np.zeros((0, 3), int), None)); files.append(col)
    for i, (k, c) in enumerate(grupos):
        nm = f'loc{i:04d}'; d = next(livres); o = [round(float(v), 3) for v in (*c, np.mean([pose[j][0] for j in k]) + 1)]; files.append((nm + '.dff', rw.vazio(nm))); objs.append(f'{d}, {nm}, bsbcar, {VISTA}, 0'); longe.append((d, nm, o))
        ger.append([nm, o, [[carros[j][0], round(float(xy[j][0]), 3), round(float(xy[j][1]), 3), round(pose[j][0], 3), round(float(carros[j][4]), 4), round(pose[j][1], 4), round(pose[j][2], 4), *carros[j][5:]] for j in k]])
    reg = regioes(np.array([c for _, c in grupos]), np.array([len(k) for k, _ in grupos]))
    for r, g in enumerate(reg):
        files.append((f'bsbcar0_stream{r}.ipl', rw.bnry([(vazio, longe[i][2], (0, 0, 0, 1), i) for i in g], [(m, x, y, z + .4, u, a, b) for i in g for m, x, y, z, u, _, _, a, b in ger[i][2]])))
    texto = 'inst\n' + '\n'.join(f'{d}, {n}, 0, {o[0]:.3f}, {o[1]:.3f}, {o[2]:.3f}, 0, 0, 0, 1, -1' for d, n, o in longe) + '\nend\n'
    print(f'{len(grupos)} grupos de vagas, {len(reg)} regiões'); usados = sorted({q[0] for q in carros})
    return dict(files=files, objs=objs, texto=texto, vagas=json.dumps(dict(modelos={i: MODELOS[i] for i in usados}, grupos=ger), separators=(',', ':')), n=len(carros))
