"""Costa da ilha: liga a serra do limite da cidade ao mar, com colisão dos dois lados, e tira o muro invisível que havia no limite."""
import struct
import numpy as np
import area, embasamento, rw
U = struct.unpack_from
LIMITES = (0, -2500), (0, 2600), (1, -2300), (1, 2300)  # muro do Supremo Motorista: (eixo, posição), com 1 m para cada lado
# Encosta de fora: distância da crista e fração da altura dela que sobra. A última linha fica debaixo d'água.
FORA = (0, 1.), (14, .86), (34, .52), (58, .2), (84, 0.), (110, None)
TEXTURAS = 'desgrassbrn', 'grassbrn2rockbrn', 'rocktbrn128', 'rocktbrn128', 'rocktbrn128'
SOL = np.array([-.4, -.45, .8]) / np.linalg.norm([-.4, -.45, .8]); ROCHA = 16; POR_MODELO = 10

class Captura:
    """Recebe os quadros de area.Area.encosta, que normalmente vão para o modelo da célula."""
    def __init__(s): s.q = []
    def quadro(s, p, *_, **__): s.q.append(np.array(p, float))
def serra(raiz):
    """A mesma serra que o conversor desenhou (semente fixa): perfis [n, 5, 3], do limite da cidade até a crista."""
    d = np.load(raiz + '/build/colisao.npz'); c = d['p'][d['o'] == list(d['nomes']).index('cidade/chao')].astype('f8'); o = Captura(); area.Area.encosta(None, o, embasamento.chao(c), c)
    return np.array([[*(o.q[i + k][3] for k in range(4)), o.q[i + 3][0]] for i in range(0, len(o.q), 4)])

def tira_muro(col, origem):
    """Tira as faces do muro de um arquivo COL. Devolve (arquivo, quantas).

    Cada uma vira cópia de uma face vizinha do mesmo modelo: assim os índices e os grupos de faces continuam valendo."""
    b = bytearray(col); i = n = 0
    while b[i:i + 3] == b'COL':
        nome = bytes(b[i + 8:i + 30]).split(b'\0')[0].decode('latin1'); nf, = U('<H', b, i + 76); ov, of = U('<2I', b, i + 96)
        if nf and nome in origem:
            f = np.frombuffer(bytes(b[i + 4 + of:i + 4 + of + 8 * nf]), [('v', '<u2', 3), ('m', 'u1'), ('l', 'u1')]).copy(); nv = int(f['v'].max()) + 1
            p = (np.frombuffer(bytes(b[i + 4 + ov:i + 4 + ov + 6 * nv]), '<i2').reshape(-1, 3) / 128 + origem[nome])[f['v']]; muro = np.zeros(nf, bool)
            for e, l in LIMITES: muro |= (np.abs(np.abs(p[..., e] - l) - 1) < .02).all(1)  # os três cantos na face de dentro ou na de fora do muro
            ficam = np.nonzero(~muro)[0]; n += int(muro.sum())
            if not len(ficam): struct.pack_into('<H', b, i + 76, 0)
            elif muro.any(): f[muro] = f[ficam[np.clip(np.searchsorted(ficam, np.nonzero(muro)[0]), 0, len(ficam) - 1)]]; b[i + 4 + of:i + 4 + of + 8 * nf] = f.tobytes()
        i += 8 + U('<I', b, i + 4)[0]
    return bytes(b), n

def encosta(dentro, mar):
    """Perfis da encosta de fora, da crista até o fundo do mar."""
    rng = np.random.default_rng(12); d = dentro[:, 4, :2] - dentro[:, 0, :2]; d /= np.linalg.norm(d, axis=1)[:, None]; r = []
    for c, u in zip(dentro[:, 4], d):
        r.append([c] + [np.array([*(c[:2] + u * (q + rng.uniform(-3, 3))), mar - 7 if h is None else mar + 1.2 + (c[2] - mar - 1.2) * h + (rng.uniform(-2, 2) if h else 0)]) for q, h in FORA[1:]])
    return np.array(r)
def quadros(perfis, trecho):
    """Triângulos entre perfis vizinhos, virados para cima: (3 pontos, 3 (u, v), faixa)."""
    for n, (i, j) in enumerate(zip(trecho, trecho[1:])):
        for k in range(perfis.shape[1] - 1):
            q = [(perfis[i, k], n, k), (perfis[j, k], n + 1, k), (perfis[j, k + 1], n + 1, k + 1), (perfis[i, k + 1], n, k + 1)]
            if np.cross(q[1][0] - q[0][0], q[3][0] - q[0][0])[2] < 0: q = [q[1], q[0], q[3], q[2]]
            for t in ((0, 1, 2), (0, 2, 3)): yield [q[x][0] for x in t], [q[x][1:] for x in t], k
def gera(raiz, id0, mar):
    """Modelos da costa em coordenadas da cidade. mar: altura do mar nessas coordenadas.

    Devolve (arquivos, linhas do IDE, [(id próximo, id distante, número, origem)]). O próximo leva a colisão das duas encostas."""
    dentro = serra(raiz); fora = encosta(dentro, mar); N = len(dentro); arquivos = []; ide = []; inst = []; col = b''; nomes = sorted(set(TEXTURAS))
    for k, a in enumerate(range(0, N, POR_MODELO)):
        trecho = [(a + j) % N for j in range(min(POR_MODELO, N - a) + 1)]; q = list(quadros(fora, trecho)); T = np.array([t for t, _, _ in q])
        uv = [((a + n) * 25 / 14, 1 - (l - f) if TEXTURAS[f] == 'grassbrn2rockbrn' else -p[2] / 14) for t, c, f in q for p, (n, l) in zip(t, c)]
        C = np.concatenate([T, [t for t, _, _ in quadros(dentro, trecho)]]); org = np.round((C.min((0, 1)) + C.max((0, 1))) / 2, 1)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; luz = np.repeat(.30 + .24 * np.clip(n @ SOL, 0, 1), 3)[:, None]; dia = luz * [255, 247, 230]; opaco = np.full((len(dia), 1), 255.)
        pos = T.reshape(-1, 3) - org; f = np.arange(len(pos)).reshape(-1, 3).astype('u2'); mat = np.array([nomes.index(TEXTURAS[c]) for _, _, c in q], 'u2')
        for p in ('cst', 'csl'): arquivos.append((f'{p}{k:03d}.dff', rw.dff(f'{p}{k:03d}', pos, np.array(uv), np.c_[dia, opaco], np.c_[dia * [.2, .23, .32], opaco], f, mat, nomes)))
        v, i = np.unique(np.round(C.reshape(-1, 3) - org, 3), axis=0, return_inverse=True); i = i.reshape(-1, 3); perto, longe = id0 + 2 * k, id0 + 2 * k + 1
        col += rw.col3(f'cst{k:03d}', perto, v.min(0) - .1, v.max(0) + .1, np.zeros((0, 7)), v, i, np.full(len(i), ROCHA))
        ide += [f'{perto}, cst{k:03d}, bsbcom, 299, 0', f'{longe}, csl{k:03d}, bsbcom, 1500, 0']; inst.append((perto, longe, k, org))
    return arquivos + [('bsbcosta.col', col)], ide, inst
