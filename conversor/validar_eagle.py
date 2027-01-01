"""Monta uma cópia de build/modloader-eagle/Brasilia com os arquivos de um Project Eagle e confere. Uso: validar_eagle.py --eagle PASTA_DO_PROJECT_EAGLE

Do jogo só lê. Procura choques com o mapa do Eagle (ids, nomes, peças, rotas, água) e relê o que o plugin montou. Passar aqui não prova
que o jogo funciona."""
import collections, glob, os, re, shutil, subprocess, sys
import modloader as M, validar_ilha as V
from instalar_ilha import BLOCO_VAZIO, LIMITES, MUNDO, NA, OPCIONAIS, ROTA_OU_RADAR
from mundo import EAGLE
U = V.U; erros = V.erros; C = f'{M.R}/build/{M.PRONTA}/conferencia'
def linhas(p): return [l.split('#')[0].strip() for l in open(p, encoding='latin1')]
def ids(p):
    r = {}; s = None
    for l in linhas(p):
        c = [x.strip() for x in l.split(',')]
        if len(c) == 1 and l: s = None if l.lower() == 'end' else l.lower()
        elif s in ('objs', 'tobj', 'anim', 'hier', 'cars', 'peds', 'weap') and c[0].isdigit(): r[int(c[0])] = c[1].lower()
    return r
def pecas(p):
    """(id, x, y) da seção inst de um IPL de texto."""
    s = None
    for l in linhas(p):
        c = l.split(',')
        if len(c) == 1 and l: s = l.lower()
        elif s == 'inst' and len(c) >= 7: yield int(c[0]), float(c[3]), float(c[4])
def binarias(b): return [U('<2f5fi', b, 76 + 40 * k) for k in range(U('<I', b, 4)[0])] if b[:4] == b'bnry' else []
def placas(p): return [v for v in ([float(x) for x in l.split()] for l in linhas(p)[1:] if l) if len(v) >= 28]
def area(v, r): return max(0, min(v[7], r[2]) - max(v[0], r[0])) * max(0, min(v[15], r[3]) - max(v[1], r[1]))
def main():
    assert EAGLE, 'use --eagle'; J = os.path.realpath(next(a for a in sys.argv[1:] if a != '--eagle')); shutil.rmtree(C, ignore_errors=True); shutil.copytree(M.PARA, C); exe = f'{M.R}/build/{M.PRONTA}/monta.exe'; M.compila(exe, '-DPROGRAMA')
    def roda(): r = subprocess.run([exe, C.replace('/', '\\'), J], capture_output=True, text=True, encoding='utf-8'); return r.stdout if not r.returncode else 'ERRO ' + r.stdout
    r = roda(); print(r.strip())
    if 'ERRO' in r or 'aviso' in r: erros['montagem'].append(r[-300:])
    do = {'IMG': [], 'IDE': [], 'IPL': []}
    for p in ('default.dat', 'gta.dat'):
        for l in linhas(f'{J}/data/{p}'):
            if l[:3].upper() in do and os.path.isfile(q := f'{J}/{l[4:].strip()}'): do[l[:3].upper()].append(q)
    arquivos = {}; x0, y0, x1, y1 = f = [float(x) for l in open(C + '/brasilia.dat', encoding='latin1') if l.startswith('furo') for x in l.split()[1:]]; dentro = lambda x, y: x0 < x < x1 and y0 < y < y1
    for p in do['IMG'] + [J + '/models/gta3.img']:
        i = V.img(p)
        for n in i[1]:
            if n in arquivos: continue
            arquivos[n] = p
            if n.endswith('.ipl'):
                erros['peça do Eagle no lugar da ilha'] += [(n, v[7]) for v in binarias(V.pega(i, n)) if dentro(*v[:2])]
            elif (m := re.fullmatch(r'nodes(\d+)\.dat', n)) and dentro((int(m[1]) % NA + .5) * 750 - MUNDO / 2, (int(m[1]) // NA + .5) * 750 - MUNDO / 2) and V.pega(i, n)[:32] != BLOCO_VAZIO: erros['rota do Eagle no lugar da ilha'].append(n)
        i[0].close()
    B = V.img(C + '/models/ilha.img'); pos = list(B[1].items()); erros['índice fora da ordem do disco'] += [n for (_, (o, t)), (n, (p, _)) in zip(pos, pos[1:]) if o + t != p]
    erros['nome repetido'] += [n for n in B[1] if n in arquivos and not ROTA_OU_RADAR.fullmatch(n)]
    E = {}; [E.update(ids(p)) for p in do['IDE']]; I = ids(C + '/data/maps/ilha/brasilia.ide'); erros['id repetido'] += [k for k in I if k in E]; nomes = set(E.values()); erros['modelo com nome repetido'] += [n for n in I.values() if n in nomes]; erros['modelo sem arquivo'] += [n for n in I.values() if n + '.dff' not in B[1]]
    for p in do['IPL']: erros['peça do Eagle no lugar da ilha'] += [(os.path.basename(p), i) for i, x, y in pecas(p) if dentro(x, y)]
    nossas = [(p, *q) for p in glob.glob(C + '/data/maps/ilha/*.ipl') for q in pecas(p)] + [(n, v[7], *v[:2]) for n in B[1] if n.endswith('.ipl') for v in binarias(V.pega(B, n))]
    erros['peça nossa sem modelo'] += [q for q in nossas if q[1] not in I and q[1] not in E]; erros['peça nossa fora da ilha'] += [q for q in nossas if not (x0 - 300 < q[2] < x1 + 300 and y0 - 300 < q[3] < y1 + 300)]
    carros, peds = V.rotas({int(n[5:-4]): V.pega(B, n) for n in B[1] if n.startswith('nodes')}); cols = {}; por_nome = {n: i for i, n in I.items()}
    for n in [n for n in B[1] if n.endswith('.col')]:
        b = V.pega(B, n); i = 0
        while b[i:i + 3] == b'COL': cols[b[i + 8:i + 30].split(b'\0')[0].decode('latin1').lower()] = U('<H', b, i + 30)[0]; i += 8 + U('<I', b, i + 4)[0]
    erros['colisão com id errado'] += [(n, i) for n, i in cols.items() if n in por_nome and i != por_nome[n] & 0xFFFF] + [(n, i) for n, i in cols.items() if n not in por_nome]
    # o mar: a mesma área de antes, menos o vão da ilha
    tudo = (-MUNDO, -MUNDO, MUNDO, MUNDO); a, b = placas(J + '/data/water.dat'), placas(C + '/data/water.dat'); retas = lambda q: [v for v in q if v[8] == v[1] and v[14] == v[0]]
    antes, no_vao, depois = (sum(area(v, r) for v in retas(q)) for q, r in ((a, tudo), (a, f), (b[:-1], tudo)))
    if abs(antes - no_vao - depois) > 1 or any(area(v, f) for v in retas(b[:-1])): erros['mar'].append((antes, no_vao, depois))
    ini = dict(m.groups() for m in (re.match(r'([^;#\[=]+?)\s*=\s*(\S+)', l) for l in open(J + '/fastman92limitAdjuster_GTASA.ini', encoding='latin1')) if m)
    erros['limit adjuster'] += [(k, ini.get(k), v) for k, v in LIMITES.items() if k not in OPCIONAIS and (float(ini.get(k, 0)) != v if k in M.EXATOS else float(ini.get(k, 0)) < v)]
    if open(C + '/data/default.dat', encoding='latin1').readline().strip().lower() != 'img modloader\\brasilia\\models\\ilha.img': erros['IMG fora do começo do default.dat'].append('')
    print(f'{len(arquivos)} arquivos e {len(E)} modelos do Eagle; {len(I)} modelos, {len(nossas)} peças, {carros} nós de carro e {peds} de pedestre nossos'); B[0].close()
    r = {k: (len(v), v[:3]) for k, v in erros.items() if v}; print('ERROS', len(r), r); shutil.rmtree(C); sys.exit(bool(r))
if __name__ == '__main__': main()
