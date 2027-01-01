"""Relê uma cópia feita por instalar_ilha.py e confere rotas, ids, posições, água, zonas e limites. Uso: validar_ilha.py PASTA_DA_CÓPIA [GTA_1.0_ORIGINAL]

Com o original, confere também que as missões e os textos, a população e o clima de San Andreas não mudaram. Passar aqui não prova que o jogo funciona."""
import collections, filecmp, math, os, re, struct, sys
from instalar_ilha import BLOCO_VAZIO, FLA, LIMITES, MUNDO, NA, NR, OPCIONAIS, ROTA_OU_RADAR, indice, nome_de
U = struct.unpack_from; D = sys.argv[1]; erros = collections.defaultdict(list)
def img(p):
    f = open(p, 'rb'); return f, {nome_de(x): U('<IH', x) for x in indice(f)}
def pega(i, n): i[0].seek(i[1][n][0] * 2048); return i[0].read(i[1][n][1] * 2048)
def linhas(p): return [l.split('#')[0].strip() for l in open(f'{D}/{p}', encoding='latin1')]

# rotas: estrutura, bloco certo para a posição e ligações que vão e voltam
def rotas(blocos):
    nos = {}; trechos = {}
    for a, d in blocos.items():
        if d[:8] != b'\xff\xff\xff\xffFLA4': erros['rota sem FLA4'].append(a); continue
        n, carros, _, t, l = U('<5I', d, 8); ol = 28 + 44 * n + 24 * t; on = ol + 4 * l + 768; fim = ol + 10 * l + (1152 if n else 0); trechos[a] = t
        if d[fim:fim + 4] != b'EOF\0': erros['fim do bloco'].append(a)
        for i in range(n):
            q = 28 + 44 * i; liga, ba, bn = U('<3H', d, q + 16); quantas = U('<I', d, q + 24)[0] & 15; x, y, _ = (v / 8 for v in U('<3i', d, q + 28))
            if (ba, bn) != (a, i): erros['endereço do nó'].append((a, i))
            if max(abs((x + MUNDO / 2) / 750 - a % NA - .5), abs((y + MUNDO / 2) / 750 - a // NA - .5)) > .5 + 1 / 750: erros['nó fora do bloco'].append((a, i, x, y))
            nos[a, i] = x, y, i < carros, [(U('<2H', d, ol + 4 * k), U('<2H', d, on + 4 * k)[::-1]) for k in range(liga, liga + quantas)]
    for k, (x, y, carro, ls) in nos.items():
        for t, (b, n) in ls:
            if t not in nos: erros['ligação solta'].append((k, t)); continue
            if k not in [q[0] for q in nos[t][3]]: erros['ligação só de ida'].append((k, t))
            if math.dist(nos[t][:2], (x, y)) > 1000: erros['ligação longa'].append((k, t))
            if carro and n >= trechos.get(b, 0): erros['trecho inexistente'].append((k, b, n))
    return sum(n[2] for n in nos.values()), sum(not n[2] for n in nos.values())
def main():
    B = img(D + '/models/ilha.img'); G = img(D + '/models/gta3.img'); falta = [n for n in [f'nodes{a}.dat' for a in range(NA * NA)] + [f'radar{i:02d}.txd' for i in range(NR * NR)] if n not in B[1]]
    if falta: erros['rotas ou radar ausentes'] += falta
    pos = list(B[1].items()); erros['índice do ilha.img fora da ordem do disco'] += [n for (_, (o, t)), (n, (p, _)) in zip(pos, pos[1:]) if o + t != p]
    if sobra := [n for n in G[1] if ROTA_OU_RADAR.fullmatch(n)]: erros['rotas ou radar antigos no gta3.img'] += sobra
    carros, peds = rotas({a: pega(B, f'nodes{a}.dat') for a in range(NA * NA) if f'nodes{a}.dat' in B[1]})
    ids = collections.Counter(); nome = {}; ipls = []; da_ilha = set()
    for l in linhas('data/gta.dat') + ['IDE data/default.ide', 'IDE data/vehicles.ide', 'IDE data/peds.ide']:
        if l.startswith('IPL ') and '\\ilha\\' in l: ipls.append(l[4:])
        if not l.startswith('IDE '): continue
        s = None
        for q in linhas(l[4:].strip().replace('\\', '/')):
            if q == 'end': s = None
            elif s is None and q: s = q
            elif q and s in ('objs', 'tobj', 'anim', 'cars', 'peds', 'weap', 'hier'):
                c = [x.strip() for x in q.split(',')]; ids[int(c[0])] += 1; nome[int(c[0])] = c[1].lower()
                if '\\ilha\\' in l: da_ilha.add(int(c[0]))
    erros['id repetido'] += [k for k, v in ids.items() if v > 1]; erros['modelo ausente'] += [nome[i] for i in da_ilha if nome[i] + '.dff' not in B[1]]
    postos = 0; x0, y0, x1, y1 = next(tuple(float(v) for v in (c[2], c[3], c[5], c[6])) for c in (l.split(',') for l in linhas('data/info.zon')) if c[0] == 'BRASIL')
    def posto(i, x, y, onde):
        nonlocal postos; postos += 1
        if i not in nome or not (x0 <= x <= x1 and y0 <= y <= y1): erros['peça fora da ilha ou sem modelo'].append((onde, i, x, y))
    for p in ipls:
        L = [[x.strip() for x in l.split(',')] for l in linhas(p.replace('\\', '/'))]; L = [c for c in L if len(c) == 11]
        for c in L:
            posto(int(c[0]), float(c[3]), float(c[4]), p)
            if nome.get(int(c[0])) != c[1].lower() or not -1 <= int(c[10]) < len(L): erros['posição com nome ou LOD errado'].append(c)
    cols = {}
    for n in B[1]:
        if n.endswith('.ipl'):
            b = pega(B, n)
            for k in range(U('<I', b, 4)[0]): v = U('<7f3i', b, 76 + 40 * k); posto(v[7], v[0], v[1], n)
        elif n.endswith('.col'):
            b = pega(B, n); i = 0
            while b[i:i + 3] == b'COL': cols[U('<H', b, i + 30)[0]] = b[i + 8:i + 30].split(b'\0')[0].decode('latin1').lower(); i += 8 + U('<I', b, i + 4)[0]
        elif n.endswith(('.dff', '.txd')) and pega(B, n)[:1] not in (b'\x10', b'\x16'): erros['arquivo inválido'].append(n)
    erros['colisão com id errado'] += [(i, c, nome.get(i)) for i, c in cols.items() if nome.get(i) != c]
    for p in ('data/water.dat', 'data/water1.dat'): erros['água'] += [(p, l) for l in linhas(p)[1:] if l and len(l.split()) not in (21, 22, 28, 29)]  # 3 ou 4 cantos de 7 números e, às vezes, o tipo
    zonas = sum(l.count(',') > 8 for l in linhas('data/info.zon')) + 1
    if zonas > 380: erros['zonas demais'].append(zonas)
    ini = dict(m.groups() for m in (re.match(r'([^;#\[=]+?)\s*=\s*(\S+)', l) for l in open(f'{D}/{FLA[1]}', encoding='latin1')) if m); erros['limit adjuster'] += [k for k, v in LIMITES.items() if ini.get(k) != str(v) and not (k in OPCIONAIS and k not in ini)]
    if not os.path.isfile(f'{D}/{FLA[0]}'): erros['limit adjuster'].append('sem o .asi')
    if len(sys.argv) > 2: erros['San Andreas mudou'] += [p for p in ('data/script/main.scm', 'data/script/script.img', 'data/popcycle.dat', 'data/timecyc.dat', 'data/map.zon', 'stream.ini', 'models/gta_int.img', 'data/cargrp.dat', 'data/ped.dat') if not filecmp.cmp(f'{D}/{p}', f'{sys.argv[2]}/{p}', False)]
    print(f'{len(nome)} modelos ({len(da_ilha)} da ilha), {postos} peças na ilha, {carros} nós de carro e {peds} de pedestre em {sum(pega(B, f"nodes{a}.dat")[:32] != BLOCO_VAZIO for a in range(NA * NA))} blocos, {zonas}/380 zonas')
    r = {k: (len(v), v[:3]) for k, v in erros.items() if v}; print('ERROS', len(r), r); sys.exit(bool(r))
if __name__ == '__main__': main()
