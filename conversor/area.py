"""Aplica o padrão do GTA à cidade (`materiais.AREAS`): troca materiais, refaz prédios, pinta ruas, põe meio-fio, objetos e luz.

O converter.py entrega aqui os triângulos e prédios que caem nas áreas; `monta` devolve triângulos prontos, no mesmo formato.
"""
import numpy as np
import embasamento, fachadas, luz, materiais, mobiliario
from fachadas import PERTO, LONGE, AMBOS, DETALHE
CELULA, PASSO, GRAMA, MEDIO, LARGO = 128, 5., 6.5, 8., 22.  # lado máximo dos triângulos do chão, em metros, perto de prédio ou árvore (na grama, um pouco mais), perto de poste e no resto: a sombra e a luz são por vértice
CLARO = 1.1, .78, .42  # cor da luz dos postes
MEIO_FIO, CAL = (.18, .14), (1.32, 1.3, 1.22)  # largura e altura; cor de concreto caiado
# objetos do jogo, citados por id: nome, distância mínima do chão tirada do DFF na conversão
OBJETOS = {1344: 'cj_dumpster2', 1345: 'cj_dumpster', 1337: 'binnt07_la', 1339: 'binnt09_la', 1280: 'parkbench1', 1256: 'stonebench1', 1216: 'phonebooth1', 1300: 'bin1', 1359: 'cj_bin1', 1340: 'chillidogcart', 1285: 'newstandnew5', 1257: 'bustopm', 1264: 'blackbag1', 1220: 'cardboardbox2'}
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
def normais(t): n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
def _parte(m, i, f, x):
    """Parte os triângulos m em dois, no ponto f da aresta i."""
    if x.ndim < 3: return np.concatenate([x[~m], x[m], x[m]])
    q = np.arange(m.sum()); y = x[m]; a, b, c = y[q, i], y[q, (i + 1) % 3], y[q, (i + 2) % 3]; h = a + (b - a) * f[:, None]
    return np.concatenate([x[~m], np.stack([a, h, c], 1), np.stack([h, b, c], 1)])
def divide(t, *r, lado):
    """Divide pela aresta maior até nenhuma passar de lado(t). Vizinhos dividem a aresta comum no mesmo ponto."""
    for _ in range(16):
        e = np.linalg.norm(np.roll(t, -1, 1) - t, axis=2); m = e.max(1) > lado(t)
        if not m.any(): break
        i = e.argmax(1)[m]; f = np.full(len(i), .5); t, r = _parte(m, i, f, t), [_parte(m, i, f, x) for x in r]
    return (t, *r)
def corta(t, *r):
    """Corta nas bordas das células: o modelo próximo de uma encosta no distante da vizinha sem buraco nem sobra."""
    for eixo in (0, 1):
        for _ in range(40):
            v = t[..., eixo]; L = (np.floor(v.min(1) / CELULA + 1e-4) + 1) * CELULA; m = v.max(1) > L + .01
            if not m.any(): break
            w = v[m] - L[m, None]; n = np.roll(w, -1, 1); i = (np.where(np.abs(w) < .002, 0, w) * np.where(np.abs(n) < .002, 0, n)).argmin(1); q = np.arange(len(i)); f = w[q, i] / (w[q, i] - n[q, i])
            t, r = _parte(m, i, f, t), [_parte(m, i, f, x) for x in r]
    return (t, *r)
def uv_mundo(t, n, tex):
    """UV em metros, pela direção para onde a face olha. tex: índice em materiais.NOMES por triângulo."""
    e = np.array([materiais.escala(x) for x in materiais.NOMES])[tex][:, None]; a = np.abs(n).argmax(1)[:, None]; x, y, z = t[..., 0], t[..., 1], t[..., 2]
    return np.stack([np.where(a == 0, y, x) / e[..., 0], -np.where(a == 2, y, z) / e[..., 1]], -1)

class Area:
    marcos = None
    def __init__(s): s.tri, s.predios, s.paredes, s.lajes, s.plataformas = [], [], [], [], []; s.borda = False
    def predio(s, m, material, lo, hi, cor):
        """Marca as instâncias que serão refeitas por regra. Devolve quais continuam como estão."""
        tipo = materiais.gerado(m['path'], material); fica = np.ones(len(lo), bool)
        if tipo:
            for i in np.nonzero(materiais.dentro((lo + hi)[:, :2] / 2))[0]: s.predios.append((tipo, lo[i].copy(), hi[i].copy(), (1, 1, 1) if cor is None else tuple(srgb(cor[i])))); fica[i] = False
        return fica
    def guarda(s, m, material, t, uv, cor, lod, cnt):
        """Separa os triângulos da área com material conhecido; t traz as cnt instâncias em sequência. Devolve a máscara do que fica no conversor."""
        if material.startswith('limites#'): s.borda = True; return np.zeros(len(t), bool)  # o paredão vira encosta
        e = materiais.estilo(m['path'], material); r = ('telhado', (1.2, 1.2, 1.2), False, None) if e else materiais.regra(material, m['path'])
        if e or material == 'roof' and not materiais.TELHA.search(m['path']):
            fica = np.ones(len(t), bool); n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9)
            for k in np.arange(len(t)).reshape(cnt, -1):
                if not materiais.dentro(t[k, :, :2].mean((0, 1))): continue
                if e: s.paredes.append((e, t[k][np.abs(n[k]) < .02], tuple(cor[k].mean((0, 1))))); fica[k[n[k] < .3]] = False
                if e and e.startswith('casa'): continue  # casa não tem casa de máquinas
                teto = t[k][n[k] > .98]
                for h in np.unique(np.round(teto[:, 0, 2])): s.lajes.append(teto[np.round(teto[:, 0, 2]) == h])
            if e:
                if fica.any(): s.guarda({**m, 'path': '/laje'}, 'roof', t[fica], uv[fica], cor[fica], lod[fica], 1)
                return ~materiais.dentro(t[..., :2].mean(1))
        if 'embasamento/plataforma' in m['path']: s.plataformas.append(t)
        if not r: return np.ones(len(t), bool)
        k = materiais.dentro(t[..., :2].mean(1))
        if k.any():
            tex, c, propria, pintura = r; base = np.broadcast_to(np.array(c), (k.sum(), 3, 3)) * (cor[k] if propria else 1)
            s.tri.append((t[k], uv[k], base, np.full(k.sum(), materiais.NOMES.index(tex)), np.full(k.sum(), materiais.NOMES.index(pintura) if pintura else -1), lod[k], np.full(k.sum(), 'embasamento/' in m['path'] and 'plataforma' not in m['path'] or 'pilotis' in m['path']), np.full(k.sum(), 'pista' in m['path'] or 'estacionamento' in m['path'])))
        return ~k
    def monta(s, chao_col, arvores, postes, fora, sol, brilho):
        """chao_col: triângulos do terreno; postes: (modelo, x, y, z do pé, lado do braço); fora: triângulos vizinhos, que só fazem sombra. Devolve (arrays, caixas de colisão, objetos)."""
        rng = np.random.default_rng(8); T, U, B, X, F, L, I, R = corta(*(np.concatenate(x) for x in zip(*s.tri))); o = fachadas.Obra(); z = embasamento.chao(chao_col); zr = embasamento.chao(T[R])
        ordem = sorted(range(len(s.predios)), key=lambda i: (s.predios[i][0], *s.predios[i][1].round().tolist())); conta = {}; blocos = []
        norte = sorted((p for p in s.predios if p[0] == 'ministerio'), key=lambda p: (p[1][1] < 0, -p[1][0])); letras = {id(p): (k if p[1][1] > 0 else 8 + k - sum(q[1][1] > 0 for q in norte)) for k, p in enumerate(norte)}
        for i in ordem:
            p = s.predios[i]; tipo, lo, hi, cor = p; conta[tipo] = conta.get(tipo, 0) + 1; fachadas.GERADORES[tipo](o, lo, hi, cor, np.random.default_rng([8, *np.abs(lo).round().astype(int).tolist()]), letras.get(id(p), i))
            if tipo == 'bloco': blocos.append((lo, hi))
        for e, t, cor in s.paredes:
            c = t.mean((0, 1)); r = np.random.default_rng([8, *np.abs(c).round().astype(int).tolist()]); conta[e] = conta.get(e, 0) + 1
            for org, d, larg, alt in fachadas.retangulos(t):
                f = fachadas.Face(o, org, d, larg, alt); h = [z(*f.p(u, 0, .5)[:2]) for u in (.2, larg / 2, larg - .2)]; h = [v - org[2] for v in h if v is not None]; fachadas.fachada(o, f, e, cor, r, min(h) if h else 0)
        for t in s.lajes:
            h = z(*t.mean((0, 1))[:2])
            if h is not None and t[0, 0, 2] > h + 4 and np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]).sum() > 300: fachadas.cobertura(o, t, np.random.default_rng([9, *np.abs(t[0, 0]).round().astype(int).tolist()]))
        altos = np.concatenate(s.plataformas)[..., :2].mean(1) if s.plataformas else np.zeros((0, 2)); livres = [(lo, hi) for lo, hi in blocos if not ((altos > lo[:2]) & (altos < hi[:2])).all(1).any()]  # sobre plataforma já há piso
        s.borda and s.encosta(o, z, chao_col); s.pisos(o, livres, z); s.remendos(o, T[R], zr, rng); s.meio_fio(o, T[R], T[X == materiais.NOMES.index('calcada')], z, zr); s.mobiliario(o, z, zr, {tuple(lo) for lo, _ in livres}, rng)
        # --- triângulos dos materiais trocados: o distante fica como veio, o próximo é dividido para receber a sombra
        n = normais(T); lod = dict(P=T, B=B, X=X, U=uv_mundo(T, n, X), nivel=np.where(L, LONGE, 0), g=np.zeros(T.shape[:2]), l=np.ones(T.shape[:2]), dec=R)
        postes = [p for p in postes if materiais.dentro(np.array(p[1:3]))]; mobiliario.desenha_longe(o, postes); postes = mobiliario.lampadas(postes)
        # mapas do que está perto de prédio ou árvore (fino) e de poste (médio), em quadrados de 4 m; a soma acumulada responde por retângulo
        quad = lambda v: np.clip(np.floor((np.asarray(v) + 3000) / 4).astype(int), 0, 1499)
        def mapa(caixas):
            G = np.zeros((1501, 1501), 'i4')
            for i, j, k, l in quad(caixas): G[i + 1:k + 2, j + 1:l + 2] = 1
            return G.cumsum(0).cumsum(1)
        w = [t for _, t, _ in s.paredes if len(t)]; w = np.concatenate(w) if w else np.zeros((0, 3, 3))
        fino = mapa(np.concatenate([[(*(p[1][:2] - 6), *(p[2][:2] + 6)) for p in s.predios], np.c_[w[..., :2].min(1) - 6, w[..., :2].max(1) + 6], [(q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3) for q in arvores]])); medio = mapa([(q[0] - 12, q[1] - 12, q[0] + 12, q[1] + 12) for q in postes])
        def lado(t, passo=PASSO):
            """Fino onde a sombra muda depressa, médio na luz dos postes; no resto, largo."""
            i, j = quad(t[..., :2].min(1)).T; k, l = quad(t[..., :2].max(1)).T + 1; tem = lambda G: G[k, l] - G[i, l] - G[k, j] + G[i, j] > 0; return np.where(tem(fino), passo, np.where(tem(medio), MEDIO, LARGO))
        I = I | np.isin(X, [materiais.NOMES.index(m) for m in ('telhado', 'telha')]) & (np.linalg.norm(np.roll(T, -1, 1) - T, axis=2).max(1) < 60)  # sobre a laje quase não há sombra
        v = X == materiais.NOMES.index('grama'); parte = lambda k: (T[k], B[k], X[k], R[k].astype('u1'))
        t, b, x, r = (np.concatenate(q) for q in zip(divide(*parte(~I & ~v), lado=lado), divide(*parte(~I & v), lado=lambda t: lado(t, GRAMA)), parte(I)))  # pedestais e pilotis ficam inteiros
        n = normais(t); hd = dict(P=t, B=b, X=x, U=uv_mundo(t, n, x), nivel=np.full(len(t), PERTO), g=np.zeros(t.shape[:2]), l=np.ones(t.shape[:2]), dec=r > 0)
        k = F >= 0; t, u, x = T[k] + (0, 0, .03), U[k], F[k]; pin = dict(P=t, B=np.ones(t.shape), X=x, U=u, nivel=np.full(len(t), AMBOS), g=np.zeros(t.shape[:2]), l=np.ones(t.shape[:2]), dec=np.ones(len(t), bool))
        # --- quadros das fachadas
        q = lambda v: np.array(v, 'f8')[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3, *np.array(v[0]).shape[1:]); p = q(o.p); N = len(p); d2 = lambda v: np.repeat(np.array(v), 2, 0)
        ob = dict(P=p, B=np.repeat(d2(o.cor)[:, None].astype('f8'), 3, 1), X=d2(o.tex), U=q(o.uv), nivel=d2(o.nivel), g=q(o.noite), l=q(o.luz), dec=np.zeros(N, bool))
        if s.marcos is not None:
            # Não deixe uma face grande cruzar várias células sem vértices intermediários.
            m = s.marcos
            p, u, b, i = divide(m['P'], m['U'], m['B'], np.arange(len(m['P'])), lado=lambda t: 90)
            extras = dict(P=p, U=u, B=b)
            for c in ('g','l','X','nivel','dec'): extras[c] = m[c][i]
            ob = {c: np.concatenate([ob[c], extras[c]]) for c in ob}
        a = {c: np.concatenate([v[c] for v in (lod, hd, pin, ob)]) for c in lod}; k = (a['nivel'] > 0) & (np.linalg.norm(np.cross(a['P'][:, 1] - a['P'][:, 0], a['P'][:, 2] - a['P'][:, 0]), axis=1) > 1e-5); a = {c: v[k] for c, v in a.items()}
        # --- luz; o modelo distante e a pintura da rua têm triângulos grandes, em que a mancha do poste viraria uma ponta clara: levam a luz média
        P = a['P'].reshape(-1, 3); nt = normais(a['P']); N = np.repeat(nt, 3, 0); opaco = ~np.array([materiais.alfa(m) for m in materiais.NOMES])[a['X']]; 
        ceu, g, rua = luz.calcula(P, N, np.concatenate([T, ob['P'][(ob['nivel'] & PERTO > 0) & ~np.array([materiais.alfa(m) for m in materiais.NOMES])[ob['X']]], fora]), arvores, o.luzes, postes, np.repeat((a['nivel'] == LONGE) | a['dec'] & (a['nivel'] == AMBOS), 3))
        ceu = ceu.reshape(-1, 3) * a['l']; g = g.reshape(-1, 3); nt = np.round(nt * 24) / 24; dl = (.66 + .34 * np.clip(nt @ sol, 0, 1) + .05 * nt[:, 2])[:, None] * ceu; b = a['B']
        dia = b * dl[..., None] * brilho * 1.12; noite = b * (np.array([.17, .20, .29]) * dl[..., None] + np.array([1, .84, .58]) * (a['g'] + .5 * g)[..., None] + np.array(CLARO) * rua.reshape(-1, 3)[..., None]) * .6
        print(f'padrão GTA: {conta}, {len(o.p)} quadros, {len(a["P"])} triângulos (próximo {int((a["nivel"] & PERTO > 0).sum())}, distante {int((a["nivel"] & LONGE > 0).sum())}, relevo {int((a["nivel"] & DETALHE > 0).sum())}), {len(o.luzes)} lâmpadas, {len(o.objetos)} objetos')
        return dict(P=a['P'], U=a['U'], D=dia, NG=noite, X=a['X'], perto=a['nivel'] & PERTO > 0, longe=a['nivel'] & LONGE > 0, detalhe=a['nivel'] & DETALHE > 0, dec=a['dec'], alfa=~opaco), o.caixas, o.objetos
    def encosta(s, o, z, chao_col):
        """Serra em volta do mapa, no lugar do paredão liso: sobe do limite para fora. A colisão continua a parede vertical."""
        lo, hi = (np.round(f(chao_col[..., :2], (0, 1)) / 100) * 100 for f in (np.min, np.max)); rng = np.random.default_rng(80); cantos = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]; col = []
        for a, b in zip(cantos, cantos[1:] + cantos[:1]):
            a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); d = (b - a) / L; f = np.array([d[1], -d[0]]); n = round(L / 25)
            for k in range(n): p = a + d * L * k / n; col.append((p, f if k else (f + np.array([-d[0], -d[1]])), z(*(p - f * 2 + d * (0 if k else 2)))))
        N = len(col); x = np.arange(N) * 2 * np.pi / N; alt = 46 + sum(A * np.sin(q * x + rng.uniform(0, 7)) for q, A in ((9, 9), (23, 6), (61, 4))) + rng.uniform(-3, 3, N); g0 = next(c[2] for c in col if c[2] is not None); h = []
        for c in col: g0 = c[2] if c[2] is not None else g0; h.append(g0)
        perfil = [(0, -1.5), (.09, .2), (.22, .5), (.40, .78), (.62, 1.)]; tex = ['rocha', 'rocha', 'crista', 'mato']; P = []; U = np.arange(N + 1) * 25 / 14.
        for (p, f, _), g, a in zip(col, h, alt): P.append([(*(p + f * (q * a + (rng.uniform(-2, 2) if q else 0))), g + (v if v < 0 else v * a + rng.uniform(-1.5, 1.5) * (v < 1))) for q, v in perfil])
        for i in range(N):
            a, b = P[i], P[(i + 1) % N]
            for k, t in enumerate(tex): v0, v1 = (1, 0) if t == 'crista' else (-a[k][2] / 14, -a[k + 1][2] / 14); o.quadro([a[k + 1], b[k + 1], b[k], a[k]], [(U[i], v1), (U[i + 1], v1), (U[i + 1], v0), (U[i], v0)], t, (1.05, 1.03, .96))
    def pisos(s, o, blocos, z):
        """Piso de cimento sob os pilotis, colado no terreno."""
        for lo, hi in blocos:
            X, Y = (np.linspace(a - .8, b + .8, max(2, round((b - a) / 3)) + 1) for a, b in zip(lo[:2], hi[:2])); h = np.array([[(z(x, y) or -99) + .05 for y in Y] for x in X]); e = materiais.escala('calcada')
            for i in range(len(X) - 1):
                for j in range(len(Y) - 1):
                    if h[i:i + 2, j:j + 2].min() < -50 or h[i:i + 2, j:j + 2].max() > lo[2] - .5: continue
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; o.quadro([(X[a], Y[b], h[a, b]) for a, b in q], [(X[a] / e[0], -Y[b] / e[1]) for a, b in q], 'calcada', (.96, .92, .86))
    def remendos(s, o, ruas, zr, rng):
        """Remendos e rachaduras no asfalto."""
        c = ruas.mean(1); ar = np.linalg.norm(np.cross(ruas[:, 1] - ruas[:, 0], ruas[:, 2] - ruas[:, 0]), axis=1) / 2; n = int(ar.sum() / 260)
        for k in rng.choice(len(c), n, p=ar / ar.sum()):
            w = rng.dirichlet([1, 1, 1]); x, y, _ = w @ ruas[k]; rach = rng.random() < .4; a, b = (rng.uniform(2.5, 4.5),) * 2 if rach else (rng.uniform(1.2, 5), rng.uniform(.8, 2.2)); gira = rng.random() < .5; a, b = (b, a) if gira else (a, b)
            q = [(x - a / 2, y - b / 2), (x + a / 2, y - b / 2), (x + a / 2, y + b / 2), (x - a / 2, y + b / 2)]; h = [zr(*v) for v in q]
            if None in h: continue
            o.quadro([(*v, i + .045) for v, i in zip(q, h)], [(0, 1), (1, 1), (1, 0), (0, 0)], 'rachado' if rach else 'remendo', (1, 1, 1) if rach else (1.25, 1.22, 1.18), nivel=PERTO)
    def meio_fio(s, o, ruas, calcadas, z, zr):
        """Meio-fio na beira do asfalto que dá para a grama. Só visual: a pista continua sem degrau na colisão."""
        v, i = np.unique(np.round(ruas.reshape(-1, 3), 2), axis=0, return_inverse=True); i = i.reshape(-1, 3); e = np.concatenate([i[:, [0, 1]], i[:, [1, 2]], i[:, [2, 0]]]); _, prim, q = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True); zc = embasamento.chao(calcadas); L, H = MEIO_FIO
        beira = {}
        for a, b in e[prim[q == 1]]: beira.setdefault(a, []).append(b)
        trechos = []
        while beira:  # emenda as arestas em linha reta: a pista vem picada em pedaços curtos
            a = next(iter(beira)); i = a; b = beira[a].pop(); beira[a] or beira.pop(a); d = (v[b] - v[a]) / np.linalg.norm(v[b] - v[a])
            while len(beira.get(b, ())) == 1 and np.linalg.norm(v[b] - v[i]) < 60:
                c = beira[b][0]; g = (v[c] - v[b]) / (np.linalg.norm(v[c] - v[b]) + 1e-9)
                if g @ d < .9998: break
                del beira[b]; b = c
            trechos.append((v[i], v[b]))
        for a, b in trechos:
            n = max(1, int(np.ceil(np.linalg.norm(b - a) / 9))); d = (b - a)[:2] / (np.linalg.norm((b - a)[:2]) + 1e-9); f = np.array([d[1], -d[0]])  # para fora: a rua fica à esquerda da aresta
            for k in range(n):
                p, r = a + (b - a) * k / n, a + (b - a) * (k + 1) / n; m = (p + r)[:2] / 2 + f * .5
                if zr(*m) is not None or zc(*m) is not None or not materiais.dentro(m): continue
                w = np.linalg.norm(r - p); fora = np.array([*f * L, 0]); alto = np.array([0, 0, H]); u = [(0, 0), (w / 5, 0), (w / 5, .1), (0, .1)]
                o.quadro([r - (0, 0, .05), p - (0, 0, .05), p + alto, r + alto], u, 'concreto', CAL, nivel=PERTO); o.quadro([p + alto, p + alto + fora, r + alto + fora, r + alto], u, 'concreto', CAL, nivel=PERTO); o.quadro([p + fora - (0, 0, .15), r + fora - (0, 0, .15), r + fora + alto, p + fora + alto], u, 'concreto', CAL, nivel=PERTO)
    def mobiliario(s, o, z, zr, livres, rng):
        """Lixeiras, bancos, orelhões e carrinhos, com modelos do jogo citados por id."""
        def poe(i, x, y, g):
            h = z(x, y)
            if h is not None and zr(x, y) is None: o.objetos.append((i, x, y, h, g))  # nunca sobre a pista
        for tipo, lo, hi, _ in s.predios:
            c = (lo + hi) / 2; lx, ly = (hi - lo)[:2]
            if tipo == 'bloco':
                x = lx > ly; v = lambda a, b: (c[0] + a, c[1] + b) if x else (c[0] + b, c[1] + a); g = 0 if x else np.pi / 2; L = max(lx, ly) / 2
                poe(int(rng.choice([1344, 1345])), *v(L + 2.2, 2), g + np.pi / 2); poe(int(rng.choice([1337, 1339])), *v(L + 1.6, -1.5), g + rng.uniform(-.4, .4)); tuple(lo) in livres and (poe(1256, *v(-14, 0), g), poe(1256, *v(15, 0), g), poe(1300, *v(9, 3.6), g))
                if rng.random() < .6: poe(1264, *v(L + 2.6, -2.9), rng.uniform(0, 6))
            elif tipo == 'comercio':
                x = lx > ly; L, W = max(lx, ly), min(lx, ly)
                for a in rng.uniform(-L / 2 + 6, L / 2 - 6, 5): b = rng.choice([-1, 1]) * (W / 2 + 2.0); poe(int(rng.choice([1359, 1300, 1216, 1220])), *((c[0] + a, c[1] + b) if x else (c[0] + b, c[1] + a)), (0 if rng.random() < .5 else np.pi) + (0 if x else np.pi / 2))
            elif tipo == 'ministerio':
                q = np.sign(c[1]); b = c[1] - q * ly / 2 - q * 4; poe(1280, c[0] + 7, b, 0); poe(1359, c[0] + 9, b, 0); poe(1337, c[0] - 7, c[1] + q * (ly / 2 + 2.5), 0)
        for x in (455, 610): poe(1340, x, 158.5, np.pi / 2); poe(1340, x + 30, -158.5, -np.pi / 2)
