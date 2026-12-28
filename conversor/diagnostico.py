"""Mede defeitos do mapa gerado: colisão de postes fora do lugar, objetos flutuando e degraus nas ruas.

Uso: python -X utf8 conversor/diagnostico.py "<pasta do GTA original>"   (depois do converter.py; ~1 min)
Coordenadas no sistema do GTA (x leste, y norte, z altura). Não altera nada.
"""
import collections, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); import rotas
FIM = '# triângulos visuais enormes'  # o converter até aqui só lê e transforma a geometria

def carrega(sa):
    """Roda a primeira parte do converter.py guardando, por malha, os limites de cada instância e a base dos postes."""
    s = open(AQUI + '/converter.py', encoding='utf-8').read(); assert s.count(FIM) == 1; s = s[:s.index(FIM)]
    a = "        if m.get('collider') == 'pole':\n"; b = "            boxes.append(np.c_[ce[:, 0] - r"; assert s.count(a) == s.count(b) == 1
    s = s.replace(a, "        if su != 'asphalt': OBJ.append((m['path'], lo, hi))\n" + a)
    s = s.replace(b, "            pe = w[:, P[:, 1] <= P[:, 1].min() + .6].reshape(cnt, -1, 3); POSTE.append((m['path'], np.hypot(*(np.c_[boxes_xy(ce)] - (pe.min(1) + pe.max(1))[:, :2] / 2).T)))\n" + b)
    g = {'__file__': AQUI + '/converter.py', '__name__': 'diag', 'OBJ': [], 'POSTE': [], 'boxes_xy': lambda c: c[:, :2]}
    v, sys.argv = sys.argv, ['converter.py', sa]
    try: exec(compile(s, 'converter.py', 'exec'), g)
    finally: sys.argv = v
    return g

def chao(cp):
    """Altura do terreno: a menor superfície sob o ponto que não seja o fundo do lago."""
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

def main():
    g = carrega(sys.argv[1]); n = m = 0
    print('\n1) POSTES: distância entre a colisão e a base visível')
    d = collections.defaultdict(list)
    for p, o in g['POSTE']: d[p.split('/')[1]].append(o)
    for k, v in d.items(): v = np.concatenate(v); n += int((v > .3).sum()); print(f'   {k}: {len(v)} objetos, pior {v.max():.2f} m, fora do lugar {int((v > .3).sum())}')
    print('\n2) FLUTUANDO: encosta no chão de um lado e fica mais de 0,4 m acima do outro')
    z = chao(np.concatenate([x[0] for x in g['cols']]).astype('f8')); fl = collections.defaultdict(list)
    for p, lo, hi in g['OBJ']:
        for a, b in zip(lo, hi):
            if not 5 < max(b[:2] - a[:2]) < 200 or b[2] - a[2] < 1: continue
            q = [z(x, y) for x in (a[0] + .3, b[0] - .3) for y in (a[1] + .3, b[1] - .3)]; q = [h for h in q if h is not None]
            if len(q) == 4 and a[2] - max(q) < .3 and a[2] - min(q) > .4: fl[p].append((round(a[2] - min(q), 1), *np.round((a[:2] + b[:2]) / 2).astype(int).tolist()))
    for k, v in sorted(fl.items(), key=lambda q: -max(q[1])[0]): m += len(v); print(f'   {k}: {len(v)} objetos, pior {max(v)[0]} m em x={max(v)[1]} y={max(v)[2]}')
    print('\n3) RUAS: desnível de 0,35 a 2 m em 1 m de pista (viadutos somam alarmes falsos)')
    h = rotas.alturas(); import json
    for r in json.load(open(rotas.R + '/build/geo/scene.json', encoding='utf-8'))['roads']:
        a, b = np.array([-r['z1'], -r['x1']], float), np.array([-r['z2'], -r['x2']], float); c = np.linalg.norm(b - a); u = (b - a) / c; w = np.array([-u[1], u[0]]); ex = []
        for o in (-r['width'] / 4, r['width'] / 4):
            ant = None
            for t in np.arange(0, c, 1.):
                p = a + u * t + w * o; y = h(*p, True)
                if None not in (y, ant) and .35 < abs(y - ant) < 2: ex.append((round(y - ant, 2), *np.round(p).astype(int).tolist()))
                ant = y
        if ex: print(f'   de {a.round().tolist()} a {b.round().tolist()}: {len(ex)} pontos, x de {min(q[1] for q in ex)} a {max(q[1] for q in ex)}, y de {min(q[2] for q in ex)} a {max(q[2] for q in ex)}')
    print(f'\nRESUMO postes fora do lugar: {n}; objetos flutuando: {m}')
if __name__ == '__main__': main()
