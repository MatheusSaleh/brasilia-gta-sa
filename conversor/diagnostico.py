"""Mede defeitos do mapa gerado: colisão de postes fora do lugar, objetos flutuando e degraus nas ruas.

Uso: python -X utf8 conversor/diagnostico.py "<pasta do GTA original>"   (depois do converter.py; ~1 min)
Coordenadas no sistema do GTA (x leste, y norte, z altura). Não altera nada.
"""
import collections, json, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); import rotas, relevo, embasamento as emb, mobiliario as mob
FIM = '# triângulos visuais enormes'  # o converter até aqui só lê e transforma a geometria

def carrega(sa):
    """Roda a primeira parte do converter.py guardando, por malha, os vértices de cada instância e a base dos postes."""
    s = open(AQUI + '/converter.py', encoding='utf-8').read(); assert s.count(FIM) == 1; s = s[:s.index(FIM)]
    a = "        if m.get('collider') == 'pole':\n"; b = "            boxes.append(np.c_[ce[:, 0] - r"; assert s.count(a) == s.count(b) == 1
    # Continue medindo o apoio do bloco mesmo com a colisão separada no GLB.
    s = s.replace("    if monumentos.substituir(", "    if m['path'] == 'cidade/ministerios': OBJ.append((m['path'], lo, hi, w))\n    if monumentos.substituir(")
    s = s.replace(a, "        if su != 'asphalt': OBJ.append((m['path'], lo, hi, w))\n" + a)
    c = '    su = m.get('; assert s.count(c) == 1; s = s.replace(c, "    if m['path'].startswith('cidade/chao') and not m['noCol']: TERRA.append((w, I))\n" + c)
    s = s.replace(b, "            pe = w[:, P[:, 1] <= P[:, 1].min() + .6].reshape(cnt, -1, 3); POSTE.append((m['path'], np.hypot(*(np.c_[boxes_xy(ce)] - (pe.min(1) + pe.max(1))[:, :2] / 2).T)))\n" + b)
    g = {'__file__': AQUI + '/converter.py', '__name__': 'diag', 'OBJ': [], 'TERRA': [], 'POSTE': [], 'boxes_xy': lambda c: c[:, :2]}
    v, sys.argv = sys.argv, ['converter.py', sa]
    try: exec(compile(s, 'converter.py', 'exec'), g)
    finally: sys.argv = v
    return g

def bate(O, d, t, ate=3.):
    """Raios (origens O, direções d) contra os triângulos t: quais batem em algo antes de `ate` metros?"""
    if not len(t): return np.zeros(len(O), bool)
    e, f = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; r = np.zeros(len(O), bool)
    for i, (o, v) in enumerate(zip(O, d)):
        h = np.cross(v, f); a = (e * h).sum(1); ok = np.abs(a) > 1e-9; a = np.where(ok, a, 1); s = o - t[:, 0]; u = (s * h).sum(1) / a; q = np.cross(s, e); k = q @ v / a; l = (f * q).sum(1) / a
        r[i] = (ok & (u >= -1e-6) & (k >= -1e-6) & (u + k <= 1 + 1e-6) & (l > 0) & (l < ate)).any()
    return r

def caixas(b):
    """Caixas de colisão como triângulos."""
    v = np.stack([b[:, [i, j, k]] for k in (2, 5) for i, j in ((0, 1), (3, 1), (3, 4), (0, 4))], 1)
    return v[:, [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [4, 5, 6], [4, 6, 7], [0, 2, 1], [0, 3, 2]]].reshape(-1, 3, 3)

def flutuando(g):
    """Prédios que tocam o chão de um lado e, do outro, deixam mais de 0,4 m de vão que se atravessa com a vista ou a pé."""
    z = emb.chao(np.concatenate([w[:, I].reshape(-1, 3, 3) for w, I in g['TERRA']])); fl = collections.defaultdict(list)
    vis = np.concatenate([g['P'], g['modelo'].marcos['P'], *(x[0] for x in g['modelo'].tri)]).astype('f8')  # os materiais trocados ficam à parte, em Area.tri
    col = np.concatenate([x[0] for x in g['cols']] + [caixas(np.concatenate(g['boxes']))]).astype('f8')
    lim = [(t, t.min(1), t.max(1)) for t in (vis, col)]
    pil = np.concatenate([np.c_[(lo + hi)[:, :2] / 2, lo[:, 2], hi[:, 2]] for p, lo, hi, _ in g['OBJ'] if p.endswith('/pilotis')])
    for p, lo, hi, w in g['OBJ']:
        if p.startswith('cidade/embasamento') or p.endswith('/pilotis'): continue
        bloco = bool(emb.BLOCO.search(p))
        for a, b, v in zip(lo, hi, w):
            if not 5 < max(b[:2] - a[:2]) < 200 or b[2] - a[2] < 1: continue
            q = emb.base(v)
            if len(q) < 3: continue
            s = emb.borda(q); h = np.array([x if x is not None else np.nan for x in (z(*x) for x in s)]); vao = a[2] - h
            if np.isnan(h).any() or vao.max() <= .4 or not bloco and vao.min() >= .3: continue
            ruim = 0.
            if bloco:  # sobre pilotis: cada pilar vai da laje ao chão e a altura livre não passa de 6 m
                k = pil[emb.dentro(q, pil[:, :2].T)]; hp = np.array([z(*x[:2]) for x in k]); ruim = max(0, (a[2] - k[:, 3]).max(), (k[:, 2] - hp).max()) if len(k) else vao.max()
                alto = vao > 6
            else: alto = vao > .4
            if alto.any():
                n = np.roll(s, -1, 0) - np.roll(s, 1, 0); n = np.c_[n[:, 1], -n[:, 0]] / np.linalg.norm(n, axis=1)[:, None]; m = alto & (np.abs(n) < 2).all(1); teto = a[2] - (3 if bloco else 0)
                O = np.concatenate([np.c_[s + n * 1.5, h + f * (teto - h)][m] for f in (.1, .5, .9)]); d = np.tile(np.c_[-n, 0 * h][m], (3, 1)); f = np.ones(len(O), bool)
                A = np.c_[s + n * .1, 0 * h + a[2] + .1][m]; baixo = np.tile([0., 0, -1], (len(A), 1))
                for t, tl, th in lim:  # tem parede abaixo da base, ou a base está sobre um piso
                    t = t[((tl < b + 4) & (th > [a[0] - 4, a[1] - 4, h.min() - 1])).all(1)]; f &= bate(O, d, t) | np.tile(bate(A, baixo, t, .3), 3)
                if not f.all(): ruim = max(ruim, np.tile(vao[m], 3)[~f].max())
            if ruim > .1: fl[p].append((round(float(ruim), 1), *np.round((a[:2] + b[:2]) / 2).astype(int).tolist()))
    return fl

def perfis_corrigidos(h):
    """Confere se o asfalto é contínuo e se o perfil cabe no limite de 35%."""
    falhas = 0
    x_leste = np.arange(relevo.X0, relevo.X1, .1)
    trajetos = [(f'Eixo Monumental y={y}', x_leste, np.full_like(x_leste, y))
                for y in (-147, -141, -135, 135, 141, 147)]
    for centro in relevo.CENTROS:
        y = np.arange(centro - 55, centro + 55, .1)
        for x in (relevo.EIXO - 6, relevo.EIXO + 6):
            trajetos.append((f'Eixão x={x:g} y={centro}', np.full_like(y, x), y))
    for nome, x, y in trajetos:
        z = np.array([h(a, b, True) for a, b in zip(x, y)], dtype=float)
        lacunas = int(np.isnan(z).sum())
        inclinacao = float(np.nanmax(np.r_[np.abs(np.diff(z)) / .1, 0.]))
        falhas += bool(lacunas or inclinacao > .35)
        print(f'   {nome}: até {inclinacao:.1%} de inclinação, {lacunas} amostras sem asfalto')
    return falhas

def mobiliario(p, s, nomes, origens, h, g):
    """Postes e semáforos no chão, fora da pista e com o braço sobre ela; ruas com luz do começo ao fim."""
    d = json.load(open(rotas.R + '/build/mobiliario.json', encoding='utf-8')); chao = emb.chao(p[np.char.startswith(nomes, 'cidade/chao')[origens]]); pista = emb.chao(p[s == 1]); ruins = collections.defaultdict(list); luz = []
    for m, x, y, z, i, j in d['lampadas'] + d['semaforos']:
        v = chao(x, y); onde = (m, round(x), round(y))
        if v is None or abs(v - z) > .3 and abs((h(x, y) or -99) - z) > .3: ruins['fora do chão'].append(onde)
        if pista(x, y) is not None: ruins['no meio da pista'].append(onde)
    for m, x, y, z, i, j in d['lampadas']:
        a = mob.LUZ[m][0]; luz.append((x + i * a, y + j * a))
        if pista(x + i * (a + 1), y + j * (a + 1)) is None: ruins['braço fora da pista'].append((m, round(x), round(y)))
    luz = np.array(luz); total = escuro = 0
    for a, b, w in mob.ruas(g['sc']):
        c = np.linalg.norm(b - a)
        for t in np.arange(8, c - 8, 4.): total += 1; escuro += np.hypot(*(luz - a - (b - a) * t / c).T).min() > mob.ALCANCE + 4
    for k, v in ruins.items(): print(f'   {k}: {len(v)}, como {v[:4]}')
    print(f'   {len(luz)} lâmpadas; {escuro / total:.1%} das ruas a mais de {mob.ALCANCE + 4:.0f} m de uma'); return len(ruins['fora do chão']) + len(ruins['no meio da pista']) + max(0, len(ruins['braço fora da pista']) - 10), escuro / total

def acessos_marcos(p, nomes, origens, enderecos):
    """Filtro conservador em planta. Nenhuma face nova deve cobrir o ponto de chegada."""
    t = p[np.char.startswith(nomes, 'cidade/marcos/')[origens]]
    lo, hi = t[..., :2].min(1), t[..., :2].max(1)
    ruins = []
    for endereco in enderecos:
        x, y = -endereco['z'], -endereco['x']
        if ((lo[:, 0] < x+.5) & (hi[:, 0] > x-.5) & (lo[:, 1] < y+.5) & (hi[:, 1] > y-.5)).any():
            ruins.append(endereco['id'])
    return ruins


def rampa_congresso(p, nomes, origens, centro):
    """Piso mais alto da aproximação à laje, já quantizado e repartido em células do COL3."""
    x, y = centro
    perto = ((p[..., 0].max(1) >= x-104) & (p[..., 0].min(1) <= x-34)
             & (p[..., 1].max(1) >= y-3) & (p[..., 1].min(1) <= y+3))
    t = p[perto]
    marco = nomes[origens[perto]] == 'cidade/marcos/congresso'
    if not marco.any():
        return False
    # chao busca a superfície inferior. Inverter só a altura devolve o topo das faces viradas para cima.
    altura = emb.chao(t * (1, 1, -1))
    for dy in (-3, 0, 3):
        h = np.array([altura(a, y+dy) for a in np.linspace(x-104, x-34, 701)], float)
        if not np.isfinite(h).all() or h[0]-h[-1] < 8 or np.max(np.abs(np.diff(h))) > .12:
            return False
    return True


def main():
    g = carrega(sys.argv[1]); n = m = 0
    print('\n1) POSTES: distância entre a colisão e a base visível')
    d = collections.defaultdict(list)
    for p, o in g['POSTE']: d[p.split('/')[1]].append(o)
    for k, v in d.items(): v = np.concatenate(v); n += int((v > .3).sum()); print(f'   {k}: {len(v)} objetos, pior {v.max():.2f} m, fora do lugar {int((v > .3).sum())}')
    print('\n2) FLUTUANDO: toca no chão de um lado e, do outro, tem mais de 0,4 m de vão aberto; ou pilar que não liga o bloco ao chão')
    fl = flutuando(g)
    for k, v in sorted(fl.items(), key=lambda q: -max(q[1])[0]): m += len(v); print(f'   {k}: {len(v)} objetos, pior {max(v)[0]} m em x={max(v)[1]} y={max(v)[2]}')
    print('\n3) RUAS: degrau (mais de 0,12 m em 10 cm de pista) e ladeira (mais de 0,35 m por metro)')
    h = rotas.alturas(); nd = nl = 0
    for r in json.load(open(rotas.R + '/build/geo/scene.json', encoding='utf-8'))['roads']:
        a, b = np.array([-r['z1'], -r['x1']], float), np.array([-r['z2'], -r['x2']], float); c = np.linalg.norm(b - a); u = (b - a) / c; w = np.array([-u[1], u[0]]); de = []; la = []
        for o in (-r['width'] / 4, r['width'] / 4):
            ant = None
            for t in np.arange(.37, c, 1.):  # fora das emendas, onde o ponto pode cair entre dois triângulos
                p = a + u * t + w * o; y = h(*p, True, ant)
                if None not in (y, ant) and abs(y - ant) > .12:
                    f = [ant]
                    for k in np.arange(.1, 1.01, .1):
                        altura = h(*(p + u * (k - 1)), True, f[-1])
                        f.append(f[-1] if altura is None else altura)
                    s = np.diff(f); d = float(s[np.abs(s).argmax()])
                    if abs(d) > .12: de.append((round(d, 2), *np.round(p).astype(int).tolist()))
                    elif abs(y - ant) > .35: la.append((round(y - ant, 2), *np.round(p).astype(int).tolist()))
                ant = y
        nd += len(de); nl += len(la)
        for nome, ex in (('degrau', de), ('ladeira', la)):
            if ex: q = max(ex, key=lambda e: abs(e[0])); print(f'   {nome}, de {a.round().tolist()} a {b.round().tolist()}: {len(ex)} pontos, pior {q[0]} m em x={q[1]} y={q[2]}')
    print('\n4) COLISÃO: triângulos que viraram linha na resolução do COL3')
    with np.load(rotas.R + '/build/colisao.npz') as dados:
        # A origem de cada célula cancela ao subtrair os vértices.
        p = dados['p'].astype('f8')
        congresso = g['monumentos'].centros['Congresso Nacional']
        acessos = acessos_marcos(p, dados['nomes'], dados['o'], g['sc']['addresses'])
        rampa = rampa_congresso(p, dados['nomes'], dados['o'], congresso); piso, nomes, origens = dados['s'], dados['nomes'], dados['o']
    e = np.round((p[:, 1:] - p[:, :1]) * 128).astype('i8')
    planos = int((np.cross(e[:, 0], e[:, 1]) == 0).all(axis=1).sum())
    print('\n5) PERFIS: continuidade do asfalto na ladeira leste e nos quatro viadutos')
    perfis = perfis_corrigidos(h)
    print('\n6) MARCOS: rampa do Congresso e folga de 1 × 1 m nos endereços de missão')
    print('   Rampa:', 'piso contínuo' if rampa else 'FALHA no acesso à laje')
    print('   Endereços com possível obstáculo:', acessos)
    print('\n7) MOBILIÁRIO: postes e semáforos no chão, com o braço para a pista, e ruas iluminadas')
    soltos, escuro = mobiliario(p, piso, nomes, origens, h, g)
    print(f'\nRESUMO postes fora do lugar: {n}; objetos flutuando: {m}; degraus na pista: {nd}; '
          f'ladeiras bruscas: {nl}; faces sem área: {planos}; perfis com falha: {perfis}; '
          f'mobiliário fora do lugar: {soltos}; ruas no escuro: {escuro:.1%}')
    return bool(n or m or nd or nl or planos or perfis or acessos or not rampa or soltos or escuro > .03)
if __name__ == '__main__': sys.exit(main())
