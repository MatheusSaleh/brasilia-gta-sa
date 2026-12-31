"""Postes, semáforos, placas, paradas e bancas: saem da malha e viram objetos soltos, que acendem, piscam e caem.

`Mobiliario(sc, arr)` tira as peças da cena. `montar` põe no lugar delas os modelos do jogo, completa as ruas sem luz e
arma os semáforos. `modelos` faz as peças que o GTA não tem: placas de endereço e banca de jornal.
Os modelos do jogo são citados só por id e nome. A luz do poste (brilho, mancha no chão e luz nos carros) já vem no modelo
dele, e quem o derruba é o object.dat: `instalar.py` acrescenta lá as peças de DERRUBA. `instalar.py` também conta as quedas.
Coordenadas no sistema do GTA (x leste, y norte, z altura).
"""
import collections
import numpy as np
from PIL import Image, ImageDraw
import arvores, embasamento, relevo, rw
from materiais import _fonte, _ruido

POSTE_LARGO, POSTE_LOCAL, SEMAFORO, SEMAFORO_BAIXO, PARADA, PLACA_ONIBUS = 1294, 1226, 1350, 1352, 1257, 1229
JOGO = {POSTE_LARGO: 'mlamppost', POSTE_LOCAL: 'lamppost3', SEMAFORO: 'cj_traffic_light4', SEMAFORO_BAIXO: 'cj_traffic_light3', PARADA: 'bustopm', PLACA_ONIBUS: 'bussign1'}
PE = {POSTE_LARGO: (1.41, 0.), POSTE_LOCAL: (1.10, .15), SEMAFORO: (.02, .11), SEMAFORO_BAIXO: (.02, .1)}  # onde o pé fica no modelo, em relação à origem
LUZ = {POSTE_LARGO: (2.8, 8.6), POSTE_LOCAL: (2.5, 7.6), SEMAFORO: (2., 7.4)}  # do pé à lâmpada: na horizontal, para o lado do braço, e em altura
# até onde cada um é desenhado; o jogo usa 46 a 62 m, e fora disso o poste também não acende. De 300 em diante seria LOD
VISTAS = {POSTE_LARGO: 299, POSTE_LOCAL: 299, SEMAFORO: 299, SEMAFORO_BAIXO: 200, PARADA: 200, PLACA_ONIBUS: 120}
# peças do jogo sem linha no object.dat, que ficariam presas no chão -> peça de que copiam os parâmetros
DERRUBA = {'BinNt07_LA': 'BinNt01_LA', 'BinNt09_LA': 'BinNt01_LA', 'CJ_Dumpster': 'CJ_Dumpster2', 'CJ_BIN1': 'bin1'}
# linha das nossas placas no object.dat: leves, saem inteiras do chão como as de trânsito do jogo e ficam marcadas como danificadas
# (o 1 depois de 1.5), que é o que o contador de quedas enxerga
PLACA_CAI = '30.0, 50.0, 0.99, 0.05, 50.0, 100.0, 1.5, 1, 1, 1, 0, 0'
PATRIMONIO = (POSTE_LARGO, POSTE_LOCAL, SEMAFORO, SEMAFORO_BAIXO, PARADA, PLACA_ONIBUS, 1280, 1300, 1359)  # contam ao cair, junto com as nossas placas; os 3 últimos são o banco de madeira e as lixeiras de calçada
ALCANCE = 26.      # ponto do meio da rua mais longe que isto de uma lâmpada está no escuro
ALCANCE_MEIA = 22. # o mesmo para o meio de cada metade das pistas de 24 m, que precisam de poste dos dois lados
RECUO = 2.5        # do meio-fio ao poste, como no Supremo Motorista
FAIXA_PARADA = 4.  # o carro para no máximo isto antes do cruzamento (o motor aceita até 12 m antes do ponto marcado)
VERDE, MARROM = (0, 92, 58), (104, 58, 28)
TURISTICAS = ((720, 164), (720, -164), (-884, 174), (982, -157), (1396, 690), (-1102, -157), (-1156, 210), (-1156, -210))
# as de cima são as placas do Supremo Motorista que ficam marrons: Esplanada, Feira, Três Poderes, Restaurantes do Lago, Torre de TV e hotéis
# placas novas, marrons, antes de cada ponto turístico; o nome é o de landmarks no Supremo Motorista
PONTOS = ('Congresso Nacional', 'Catedral', 'Itamaraty', 'Palácio da Justiça', 'Palácio do Planalto', 'Museu Nacional', 'Biblioteca Nacional', 'Teatro Nacional', 'Torre de TV',
          'Estádio Nacional', 'Memorial JK', 'Palácio do Buriti', 'Centro de Convenções', 'Ponte JK', 'Palácio da Alvorada', 'Orla do Lago', 'Parque da Cidade', 'UnB')

def ruas(sc): return [(np.array([-r['z1'], -r['x1']], float), np.array([-r['z2'], -r['x2']], float), r['width']) for r in sc['roads']]
def mao(s):
    """Sentido único do Eixo Monumental: 1 segue o traçado, -1 vai contra ele, 0 é mão dupla. A pista norte vai para oeste."""
    if s[2] != 24 or abs(abs(s[0][1]) - 141) >= 1 or abs(s[0][1] - s[1][1]) >= 1: return 0
    return 1 if (s[1][0] - s[0][0]) * (1 if s[0][1] < 0 else -1) > 0 else -1
def estado(d):
    """1 (norte-sul) ou 2 (leste-oeste), pela mesma conta que o motor faz com o rumo do semáforo."""
    a = np.degrees(np.arctan2(d[1], d[0])) % 360; return 1 if 60 < a < 150 or 240 < a < 330 else 2
def cruzamentos(S):
    """Cruzamentos com semáforo: os que têm pista de 24 m, fora dos viadutos do Eixão.

    Devolve [dict(p, chegadas)]; cada chegada tem a rua i, o sentido d de quem chega, a meia largura h da rua cruzada e as
    distâncias do centro onde o trecho com semáforo começa (longe) e termina (perto), do lado de quem chega."""
    pontos = []; cortes = collections.defaultdict(list)
    for i, a in enumerate(S):
        for j in range(i + 1, len(S)):
            b = S[j]; La, Lb = np.linalg.norm(a[1] - a[0]), np.linalg.norm(b[1] - b[0]); d, e = (a[1] - a[0]) / La, (b[1] - b[0]) / Lb; k = d[0] * e[1] - d[1] * e[0]
            if abs(k) < .1: continue
            w = b[0] - a[0]; t, u = (w[0] * e[1] - w[1] * e[0]) / k, (w[0] * d[1] - w[1] * d[0]) / k
            if not (-b[2] / 2 - 6 <= t <= La + b[2] / 2 + 6 and -a[2] / 2 - 6 <= u <= Lb + a[2] / 2 + 6): continue
            p = a[0] + d * t; cortes[i].append(t); cortes[j].append(u); q = next((q for q in pontos if np.linalg.norm(q[0] - p) < 3), None)
            if q: q[1].update((i, j))
            else: pontos.append((p, {i, j}))
    r = []
    for p, rs in pontos:
        if max(S[i][2] for i in rs) < 24 or abs(p[0] - relevo.EIXO) < 30 and min(abs(p[1] - c) for c in relevo.CENTROS) < 70: continue
        ch = []
        for i in sorted(rs):
            a, b, w = S[i]; L = np.linalg.norm(b - a); d = (b - a) / L; t = (p - a) @ d; h = max(S[j][2] for j in rs if abs((S[j][1] - S[j][0]) @ d) < .9 * np.linalg.norm(S[j][1] - S[j][0])) / 2
            for lado in (1, -1):  # 1: chega no sentido do traçado
                if mao(S[i]) == -lado: continue
                resta = t if lado > 0 else L - t; perto = max(0., t - L if lado > 0 else -t); longe = 2 * (h + FAIXA_PARADA) - perto
                vizinho = min([(t - c) * lado for c in cortes[i] if (t - c) * lado > 1] + [1e9])
                if resta < longe + 8 or vizinho < longe + 8 or longe - perto < 6: continue
                ch.append(dict(i=i, d=d * lado, h=h, w=w, perto=perto, longe=longe, estado=estado(d * lado), unico=mao(S[i]) != 0))
        if len({c['estado'] for c in ch}) == 2: r.append(dict(p=p, chegadas=ch))
    return r

def giro(direita):
    """Giro de um objeto cujo eixo x local aponta para `direita`. O motor lê o quatérnio dos IPLs com o sinal trocado."""
    return -float(np.arctan2(direita[1], direita[0]))
def _origem(modelo, x, y, direita):
    """Origem do modelo para que o pé dele caia em (x, y)."""
    a, b = PE.get(modelo, (0., 0.)); c, s = direita; return x - (c * a - s * b), y - (s * a + c * b)

def desenha_longe(o, postes):
    """Postes do modelo distante: mastro, braço e uma cabeça que fica acesa à noite."""
    from fachadas import LONGE
    for m, x, y, z, u in postes:
        if m not in LUZ: continue
        a, h = LUZ[m]; f = np.array([x, y, z]); d, v = np.array([*u, 0.]), np.array([-u[1], u[0], 0.]); topo = f + (0, 0, h); cor = (.62, .64, .62)
        def barra(p, q, e1, e2, cor, noite=0.):  # prisma de base quadrada, sem as pontas
            c = [e1 + e2, e2 - e1, -e1 - e2, e1 - e2]
            for i in range(4): o.quadro([p + c[(i + 1) % 4], p + c[i], q + c[i], q + c[(i + 1) % 4]], [(0, 1), (1, 1), (1, 0), (0, 0)], 'liso', cor, nivel=LONGE, noite=noite)
        barra(topo, f, d * .09, v * .09, cor); barra(topo + d * (a - .3), topo, v * .07, np.array([0, 0, .07]), cor); barra(topo + d * (a + .4), topo + d * (a - .4), v * .25, np.array([0, 0, .2]), (.30, .22, .13), 6.)  # de dia, cinza; à noite, laranja
def lampadas(postes):
    """Onde fica a lâmpada de cada poste, para a luz pintada nas ruas e fachadas."""
    return [(x + u[0] * LUZ[m][0], y + u[1] * LUZ[m][0], z + LUZ[m][1]) for m, x, y, z, u in postes if m in LUZ]

class Mobiliario:
    def __init__(s, sc, arr):
        """Tira as peças de sc['meshes'] e guarda onde cada uma ficava."""
        s.ruas = ruas(sc); s.marcos = {l['name']: (-l['z'], -l['x']) for l in sc['landmarks']}; s.postes, s.placas, s.paradas, s.bancas = [], [], [], []; fica = []; caixas = collections.defaultdict(list)
        for m in sc['meshes']:
            p = m['path']
            if not (p == 'cidade/postes' or p.startswith('cidade/placas') or p.startswith(('cidade/vida/paradas', 'cidade/vida/bancas'))): fica.append(m); continue
            n, o, c = m['n'], m['off'], m['chunk']; P = arr(c, o, n * 3, '<f4').reshape(-1, 3); U = arr(c, o + n * 24, n * 2, '<f4').reshape(-1, 2) if m['U'] else None; o += n * (24 + 8 * bool(m['U']) + 12 * bool(m['C'])) + 4 * m['ni']
            M = arr(c, o, m['count'] * 16, '<f4').reshape(-1, 4, 4).astype('f8'); w = np.einsum('ni,cij->cnj', np.c_[P, np.ones(n)], M)[:, :, :3]; w = np.stack([-w[..., 2], -w[..., 0], w[..., 1]], -1); tex = sc['mats'][m['mats'][0]]['tex']
            if p == 'cidade/postes': s.postes += [(-q[3, 2], -q[3, 0], b, np.array([-q[2, 2], -q[2, 0]]) / np.hypot(q[2, 2], q[2, 0])) for q, b in zip(M, w[..., 2].min(1))]
            elif p == 'cidade/placas' and tex >= 0:
                q = w[0]; d = (q[U[:, 0] > .5].mean(0) - q[U[:, 0] < .5].mean(0))[:2]; s.placas.append((*q.mean(0)[:2], d / np.linalg.norm(d), tex))
            elif '/vida/' in p: caixas[p.rsplit('/', 1)[1]] += [(q.min(0) + q.max(0))[:2] / 2 for q in w]
        frente = lambda a, b: [(*q, (r - q) / np.linalg.norm(r - q)) for q, r in zip(caixas[a], caixas[b])]
        s.paradas = [(*(np.array(q[:2]) + q[2] * .5), q[2]) for q in frente('paradas-painel', 'paradas-banco')]; s.bancas = frente('bancas', 'bancas-toldo')
        sc['meshes'] = fica; assert len(s.postes) > 1000 and len(s.placas) > 50 and len(s.paradas) > 50 and len(s.bancas) > 10, [len(q) for q in (s.postes, s.placas, s.paradas, s.bancas)]
        s.largura = lambda x, y: min(s.ruas, key=lambda r: s._ate(r, (x, y)) - r[2] / 2)[2]
    @staticmethod
    def _ate(r, p): d = r[1] - r[0]; t = np.clip((p - r[0]) @ d / (d @ d), 0, 1); return np.linalg.norm(r[0] + d * t - p)

    def montar(s, cp, cs, co, bx, obox, arv):
        """Escolhe o lugar de cada peça. s.pecas recebe (modelo, x, y, z do chão, eixo x do modelo) e s.lampadas os postes."""
        chao = embasamento.chao(cp[np.char.startswith(co, 'cidade/chao')]); pista = embasamento.chao(cp[cs == 1]); s.pecas = []; troncos = np.array([a[:2] for a in arv])
        ocupado = lambda x, y, q, r: any(np.hypot(x - a[1], y - a[2]) < r for a in q); tronco = lambda x, y, r: bool((np.abs(troncos - (x, y)).max(1) < r).any())
        # --- semáforos: um à direita de quem chega; nas pistas de mão única de 24 m, outro à esquerda
        s.semaforos = []; s.cruzamentos = cruzamentos(s.ruas)
        for c in s.cruzamentos:
            for a in c['chegadas']:
                d = a['d']; r = np.array([d[1], -d[0]])
                for lado in (1, -1) if a['unico'] else (1,):
                    m = SEMAFORO if a['w'] == 24 and lado > 0 else SEMAFORO_BAIXO; vagos = [(x, y) for fora in np.arange(1.3, 4.5, .4) for volta in np.arange(3., 7.5, .75) for x, y in [c['p'] - d * (a['h'] + volta) + r * lado * (a['w'] / 2 + fora)] if pista(x, y) is None and chao(x, y) is not None and not tronco(x, y, .8)]
                    if vagos: s.semaforos.append((m, *vagos[0], chao(*vagos[0]), r))
        # --- postes: os do Supremo Motorista, menos os que ficam em cima de um semáforo
        s.lampadas = [(m, x, y, z, -r) for m, x, y, z, r in s.semaforos if m in LUZ]
        for x, y, z, u in s.postes:
            if ocupado(x, y, s.semaforos, 4): continue
            h = chao(x, y); s.lampadas.append((POSTE_LARGO if s.largura(x, y) >= 24 else POSTE_LOCAL, x, y, h if h is not None and abs(h - z) < 1 else z, u))
        originais = len(s.lampadas); s.completar(chao, pista, cp, co, bx, obox, arv, tronco)
        s.novos = len(s.lampadas) - originais
        s.pecas += [(m, *_origem(m, x, y, -u), z, -u) for m, x, y, z, u in s.lampadas if m in (POSTE_LARGO, POSTE_LOCAL)] + [(m, *_origem(m, x, y, r), z, r) for m, x, y, z, r in s.semaforos]
        # --- paradas, com a placa de ônibus ao lado, e bancas
        s.caixas = []
        for x, y, u in s.paradas:
            h = chao(x, y); s.pecas.append((PARADA, x, y, h, -u)); r = np.array([-u[1], u[0]]); s.caixas.append((x, y, 2.6, h)); a, b = (x, y) + r * 3.6 + u * .6
            if pista(a, b) is None and not tronco(a, b, .6): s.pecas.append((PLACA_ONIBUS, a, b, chao(a, b), u))
        for x, y, u in s.bancas: h = min(v for v in (chao(x + i, y + j) for i in (-1.5, 0, 1.5) for j in (-1.2, 0, 1.2)) if v is not None); s.pecas.append(('bsbbanca', x, y, h, np.array([-u[1], u[0]]))); s.caixas.append((x, y, 2.1, h))
        # --- placas de endereço, com a mesma figura uma vez só, e as novas dos pontos turísticos
        s.figuras = {}
        for x, y, d, tex in s.placas:
            marrom = any(np.hypot(x - a, y - b) < 60 for a, b in TURISTICAS); k = s.figuras.setdefault((tex, marrom), f'bsbplaca{len(s.figuras):02d}'); s.pecas.append((k, x, y, chao(x, y), d))
        s.turisticas = {}
        for n in PONTOS:
            q = s.indicar(np.array(s.marcos[n], float), chao, pista, tronco)
            if q: x, y, d, seta = q; k = f'bsbponto{len(s.turisticas):02d}'; s.turisticas[k] = (n, seta); s.pecas.append((k, x, y, chao(x, y), d))
        assert all(q[3] is not None for q in s.pecas), [q for q in s.pecas if q[3] is None][:5]
        print(f'mobiliário: {len(s.lampadas)} lâmpadas ({s.novos} novas), {len(s.semaforos)} semáforos em {len(s.cruzamentos)} cruzamentos, {len(s.paradas)} paradas, {len(s.bancas)} bancas, {len(s.placas)} placas de endereço e {len(s.turisticas)} de pontos turísticos')

    def completar(s, chao, pista, cp, co, bx, obox, arv, tronco):
        """Postes novos nos trechos escuros: ruas internas das superquadras, travessas e o lado de dentro do Eixo Monumental."""
        L = np.array([(x + u[0] * LUZ[m][0], y + u[1] * LUZ[m][0]) for m, x, y, _, u in s.lampadas]); longe = lambda p, r: not (np.hypot(*(L - p).T) < r).any(); C = []; faixas = []
        for a, b, w in s.ruas:
            n = np.linalg.norm(b - a); d = (b - a) / n; v = np.array([-d[1], d[0]])
            for lados in ((1,), (-1,)) if w >= 24 else ((1, -1),):
                meio = a + v * (lados[0] * w / 4 if w >= 24 else 0); alc = ALCANCE_MEIA if w >= 24 else ALCANCE; pontos = np.arange(2., n, 4.); escuro = np.array([t for t in pontos if longe(meio + d * t, alc)])
                if not len(escuro): continue
                faixas.append((meio, d, v, n, w, alc, escuro, k := len(faixas)))
                for t in np.arange(4., n - 3, 4.):
                    if np.abs(escuro - t).min() > alc: continue
                    for lado in lados:
                        x, y = a + d * t + v * lado * (w / 2 + RECUO); h = chao(x, y)
                        if h is not None and h > -.3 and pista(x, y) is None and pista(*((x, y) - v * lado * (RECUO + 1.5))) is not None and not tronco(x, y, 1.4): C.append((x, y, h, k, t, lado))
        livre = arvores.folga(C, cp, co, bx, np.array(obox)) if C else []; por = collections.defaultdict(list)
        for q, l in zip(C, livre):
            if l >= 1.5: por[q[3]].append(q)
        for meio, d, v, n, w, alc, escuro, k in faixas:
            lado = 1; m = POSTE_LARGO if w >= 24 else POSTE_LOCAL
            for t in escuro:
                if not longe(meio + d * t, alc): continue
                c = [q for q in por[k] if abs(q[4] - t) < alc - 3 and longe(np.array(q[:2]), 14)]
                if not c: continue
                x, y, h, _, _, z = min(c, key=lambda q: abs(q[4] - min(t + alc * .7, n - 4)) + 6 * (q[5] != lado)); u = -v * z; s.lampadas.append((m, x, y, h, u)); L = np.r_[L, [(x + u[0] * LUZ[m][0], y + u[1] * LUZ[m][0])]]; lado = -z

    def indicar(s, p, chao, pista, tronco):
        """Lugar de uma placa antes do ponto p: à direita de quem vem pela pista de 24 m mais próxima. Devolve (x, y, direita, seta)."""
        for a, b, w in sorted((r for r in s.ruas if r[2] == 24), key=lambda r: s._ate(r, p))[:3]:
            n = np.linalg.norm(b - a); d = (b - a) / n; t = np.clip((p - a) @ d, 0, n); k = mao((a, b, w)); r = np.array([d[1], -d[0]])
            for lado in (k,) if k else ((1, -1) if (p - a) @ r > 0 else (-1, 1)):
                e = d * lado; r = np.array([e[1], -e[0]])
                for antes in (*range(60, 160, 6), *range(54, 20, -6)):
                    q = a + d * t - e * antes; x, y = q + r * (w / 2 + 3.6)
                    if not 6 < (q - a) @ d < n - 6 or chao(x, y) is None: continue
                    pontas = [(x, y) + r * v for v in (-1.8, 0, 1.8)]
                    if any(pista(*v) is not None or tronco(*v, 1.2) or any(np.hypot(v[0] - l[1], v[1] - l[2]) < 2.5 for l in s.lampadas + s.semaforos) or any(np.hypot(v[0] - l[0], v[1] - l[1]) < (14 if len(l) == 4 else 5) for l in s.placas + s.paradas + s.bancas) or any(np.hypot(v[0] - l[1], v[1] - l[2]) < 8 for l in s.pecas if str(l[0]).startswith('bsbponto')) for v in pontas): continue
                    return x, y, r, 'direita' if (p - q) @ r > 0 else 'esquerda'

    def modelos(s, imgs, livres):
        """DFF, TXD, COL e linhas do IDE das peças próprias. s.objetos recebe (id, x, y, z, giro) de tudo."""
        files, objs, cols, s.ids = [], [], [], dict((k, k) for k in JOGO)
        def poe(nome, peca, tex, caixas, vista):
            i = next(livres); P = np.concatenate([q[0] for q in peca.q]); s.ids[nome] = i; files.extend([(nome + '.dff', peca.dff(nome)), (nome + '.txd', rw.txd([rw.tex_native(nome, tex, False)]))]); objs.append(f'{i}, {nome}, {nome}, {vista}, 0')
            cols.append(rw.col3(nome, i, P.min(0) - .05, P.max(0) + .05, np.array(caixas, float), np.zeros((0, 3)), np.zeros((0, 3), int), None))
        for (tex, marrom), n in s.figuras.items(): poe(n, *_placa(_pinta(imgs[tex], MARROM if marrom else VERDE, tex), 5., 1.95, 3.1), 200)
        for n, (nome, seta) in s.turisticas.items(): poe(n, *_placa(_ponto(nome, seta), 3.6, 1.35, 2.4), 200)
        poe('bsbbanca', *_banca(), 200)
        files.append(('bsbmob.col', b''.join(cols))); s.objetos = [(s.ids[m], x, y, z, giro(r)) for m, x, y, z, r in s.pecas]; placas = [n for n in s.ids if str(n).startswith(('bsbplaca', 'bsbponto'))]
        s.derruba = {**DERRUBA, **dict.fromkeys(placas, PLACA_CAI)}; s.patrimonio = [*PATRIMONIO, *(s.ids[n] for n in placas)]; return files, objs

class Peca:
    """Quadros com textura própria: quatro pontos em sentido anti-horário, vistos de fora."""
    def __init__(s): s.q = []
    def quadro(s, p, uv=(0, 0, 1, 1), luz=1.): a, b, c, d = uv; s.q.append((np.array(p, 'f8'), np.array([(a, d), (c, d), (c, b), (a, b)], 'f8'), np.broadcast_to(np.array(luz, 'f8'), 4)))
    def caixa(s, lo, hi, uv, luz=1., faces='fTedcb', **outro):
        """f: frente (-y), T: fundo, e: esquerda (-x), d: direita, c: cima, b: baixo. outro: uv de uma face pelo nome."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi; F = dict(f=([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 1.), T=([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], .85), e=([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], .9),
                                                      d=([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], .92), c=([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 1.08), b=([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], .55))
        for k in faces: s.quadro(F[k][0], outro.get(k, uv), F[k][1] * luz)
    def dff(s, nome, dia=.5, noite=.19):
        P, U, L = (np.concatenate(x) for x in zip(*s.q)); n = len(s.q); T = (np.arange(n)[:, None, None] * 4 + [[0, 1, 2], [0, 2, 3]]).reshape(-1, 3); c = lambda k: np.c_[np.clip(L[:, None] * k * 255, 0, 255).repeat(3, 1), np.full(len(P), 255)].round()
        return rw.dff(nome, P, U, c(dia), c(noite), T.astype('u2'), np.zeros(len(T), 'u2'), [nome])

METAL = (.02, .97, .98, .995)  # faixa cinza no pé da textura das placas: costas e postes
def _placa(im, larg, alt, base):
    """Placa sobre dois postes. Quem lê olha para +y; o verso é cinza. Devolve (peça, textura, caixas de colisão)."""
    p = Peca(); x = larg / 2; h = base + alt; pe = larg * .4
    p.quadro([(-x, 0, base), (x, 0, base), (x, 0, h), (-x, 0, h)], (0, 0, 1, .94)); p.quadro([(x, .05, base), (-x, .05, base), (-x, .05, h), (x, .05, h)], METAL, .8)
    for a, b in ((-x, h), (-x, base)): p.quadro([(-x, 0, b), (x, 0, b), (x, .05, b), (-x, .05, b)] if b == h else [(-x, .05, b), (x, .05, b), (x, 0, b), (-x, 0, b)], METAL, 1. if b == h else .5)
    for a in (-pe, pe): p.caixa((a - .06, .05, -.7), (a + .06, .17, h - .1), METAL, .75, 'fTed')
    return p, im, [(-x, -.03, base, x, .1, h, 53), *((a - .08, 0, -.7, a + .08, .2, base, 53) for a in (-pe, pe))]
def _gasta(a, rng, forca=.22):
    """Desbotado e sujeira escorrida."""
    h, w = a.shape[:2]; n = 1 - forca * .5 + forca * _ruido(rng, h, w, 48) - .10 * np.clip(_ruido(rng, h, w, 9) - .6, 0, 1) - .10 * np.linspace(0, 1, h)[:, None] * (_ruido(rng, 8, w, 5)[:1] > .62); return np.clip(a * n[..., None], 0, 255)
def _moldura(a, semente):
    """Leva o desenho para 512x256, com a faixa de metal embaixo."""
    rng = np.random.default_rng([10, semente]); t = np.full((256, 512, 3), (128, 130, 128), 'f8') * (1 + .05 * rng.normal(size=(256, 512, 1))); t[:241] = _gasta(np.asarray(Image.fromarray(a.clip(0, 255).astype('u1')).resize((512, 241), Image.LANCZOS)).astype('f8'), rng); return Image.fromarray(t.clip(0, 255).astype('u1'))
def _pinta(im, cor, semente):
    """Refaz as cores de uma placa do Supremo Motorista (letras brancas sobre verde), sem mexer no texto."""
    a = np.asarray(im.convert('RGB')).astype('f8'); f = a[a.shape[0] // 10, a.shape[1] // 2]; k = np.clip((a - f).sum(2) / (255 * 3 - f.sum()), 0, 1)[..., None]; return _moldura(np.array(cor) * (1 - k) + np.array((238, 236, 226)) * k, semente)
def _ponto(nome, seta):
    """Placa marrom de ponto turístico, com o nome em até duas linhas e uma seta."""
    im = Image.new('RGB', (1024, 384), MARROM); d = ImageDraw.Draw(im); b = (238, 236, 226); d.rounded_rectangle([12, 12, 1011, 371], 26, outline=b, width=9); p = nome.split(); linhas = [nome]
    if len(nome) > 12 and len(p) > 1: k = min(range(1, len(p)), key=lambda k: abs(len(' '.join(p[:k])) - len(' '.join(p[k:])))); linhas = [' '.join(p[:k]), ' '.join(p[k:])]
    t = 150
    while max(d.textlength(l, font=_fonte(t)) for l in linhas) > 690 or t * len(linhas) * 1.12 > 310: t -= 4
    dir_ = seta == 'direita'; cx = 420 if dir_ else 604
    for i, l in enumerate(linhas): d.text((cx, 192 + (i - (len(linhas) - 1) / 2) * t * 1.12), l, font=_fonte(t), anchor='mm', fill=b)
    k = 1 if dir_ else -1; x = 512 + 370 * k; d.polygon([(x + 78 * k, 192), (x - 4 * k, 110), (x - 4 * k, 164), (x - 78 * k, 164), (x - 78 * k, 220), (x - 4 * k, 220), (x - 4 * k, 274)], fill=b)
    return _moldura(np.asarray(im).astype('f8'), sum(nome.encode()))

def _banca():
    """Banca de jornal: caixa de metal com a frente aberta em prateleiras, faixa com letreiro e toldo."""
    rng = np.random.default_rng(24); im = Image.new('RGB', (512, 512), (36, 88, 60)); d = ImageDraw.Draw(im); tons = [(196, 48, 40), (232, 190, 60), (46, 92, 160), (226, 222, 210), (60, 134, 82), (206, 108, 44), (120, 66, 130), (40, 40, 44)]
    d.rectangle([0, 0, 511, 255], fill=(30, 28, 26))  # frente: prateleiras dos dois lados e o balcão no meio
    for x0, x1 in ((8, 168), (344, 504)):
        for j in range(5):
            y = 8 + j * 48; d.rectangle([x0, y + 42, x1, y + 45], fill=(120, 112, 98))
            for x in range(x0 + 1, x1 - 22, 27): c = tons[rng.integers(8)]; d.rectangle([x, y + 4, x + 23, y + 41], fill=c); d.rectangle([x + 2, y + 6, x + 21, y + 12], fill=tons[rng.integers(8)]); d.ellipse([x + 5, y + 17, x + 18, y + 35], fill=tuple(int(v * .6 + 60) for v in tons[rng.integers(8)]))
    d.rectangle([180, 150, 332, 255], fill=(38, 92, 62)); d.rectangle([176, 142, 336, 152], fill=(170, 160, 140))
    for x in range(184, 326, 18): d.rectangle([x, 126 - int(rng.integers(8)), x + 12, 141], fill=tons[rng.integers(8)])
    for i in range(6): d.rectangle([186 + i * 24, 12, 204 + i * 24, 50 + int(rng.integers(14))], fill=tons[rng.integers(8)])
    d.rectangle([0, 256, 511, 319], fill=(226, 186, 52)); d.text((256, 289), 'JORNAIS E REVISTAS', font=_fonte(40), anchor='mm', fill=(28, 66, 44))
    for x in range(0, 256, 32): d.rectangle([x, 320, x + 31, 383], fill=(38, 96, 64) if x // 32 % 2 else (222, 214, 190))  # toldo
    d.rectangle([256, 320, 511, 383], fill=(112, 112, 106))  # teto
    d.rectangle([0, 384, 511, 511], fill=(36, 88, 60))  # lados e fundo: chapa com frisos e cartazes
    for x in range(0, 512, 16): d.line([(x, 384), (x, 511)], fill=(26, 68, 46), width=2)
    for x, c in ((300, 3), (380, 0), (452, 1)): d.rectangle([x, 404, x + 44, 466], fill=tons[c]); d.rectangle([x + 6, 412, x + 38, 424], fill=tons[(c + 2) % 8]); d.line([(x + 6, 436), (x + 38, 436)], fill=(60, 56, 50), width=3)
    im = Image.fromarray(_gasta(np.asarray(im).astype('f8'), rng, .3).astype('u1')); y = lambda v: v / 512; lado, fundo, teto = (.02, y(386), .5, y(510)), (.02, y(386), .98, y(510)), (.52, y(324), .98, y(380)); p = Peca()
    p.caixa((-1.7, -1.1, -.6), (1.7, 1.1, 2.7), lado, faces='Tedc', T=fundo, c=teto); p.quadro([(-1.7, -1.1, .12), (1.7, -1.1, .12), (1.7, -1.1, 2.2), (-1.7, -1.1, 2.2)], (0, 0, 1, y(255)), [.75, .75, .95, .95]); p.quadro([(-1.7, -1.1, -.6), (1.7, -1.1, -.6), (1.7, -1.1, .12), (-1.7, -1.1, .12)], fundo, .7)
    p.caixa((-1.78, -1.2, 2.2), (1.78, -1.1, 2.75), (0, y(258), 1, y(318)), faces='fedc', c=teto, e=lado, d=lado); t = (0, y(322), .5, y(382)); a, b = [(-1.7, -2.2, 1.95), (1.7, -2.2, 1.95), (1.7, -1.2, 2.3), (-1.7, -1.2, 2.3)], (.02, y(322), .48, y(382))
    p.quadro(a, t, 1.05); p.quadro([a[1], a[0], a[3], a[2]], b, .6)
    return p, im, [(-1.7, -1.1, -.6, 1.7, 1.1, 2.7, 53)]
