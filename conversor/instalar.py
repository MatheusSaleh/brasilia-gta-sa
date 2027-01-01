"""Instala Brasília numa CÓPIA do GTA San Andreas. O jogo original só é lido, nunca alterado.

Uso: instalar.py [--jogo PASTA] [--destino PASTA] [--streaming residente|normal] [--script] [--passeio]
Sem argumentos, procura o jogo na Steam e pergunta o que faltar. Só usa a biblioteca padrão do Python.
--script   refaz o início do jogo, textos, executável e ajustes de população numa cópia já instalada
--passeio  igual a --script, mais o passeio de teste de build/passeio.json (desenvolvimento, precisa de numpy)
"""
import argparse, json, math, os, re, shutil, struct, subprocess, sys, zlib
AQUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(AQUI)
MOD = next((p for p in (AQUI + '/mod/', R + '/build/mod/') if os.path.exists(p + 'info.json')), None)
MARCA = 'brasilia-mod.json'; EXES = ('gta-sa.exe', 'gta_sa.exe'); P = struct.pack
class Erro(Exception): pass
rd = lambda p: open(f'{SA}/{p}', encoding='latin1').read()
def wr(p, t):
    with open(f'{DST}/{p}', 'w', encoding='latin1', newline='\r\n') as f: f.write(t)
def grava(p, b):
    with open(f'{DST}/{p}', 'wb') as f: f.write(b)

def steam():
    """Pastas de biblioteca da Steam."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam') as k: s = winreg.QueryValueEx(k, 'SteamPath')[0]
    except (ImportError, OSError): return []
    r = [s]
    try: r += [x.replace('\\\\', '\\') for x in re.findall(r'"path"\s+"([^"]+)"', open(s + '/steamapps/libraryfolders.vdf', encoding='utf-8').read())]
    except OSError: pass
    return list(dict.fromkeys(os.path.normpath(x) for x in r))
def exe(d): return next((e for e in EXES if os.path.isfile(os.path.join(d, e))), None)
def pergunta(t):
    try: return input(t).strip().strip('"')
    except EOFError: raise Erro('Faltou informar uma pasta. Use --jogo e --destino.')

def modo_instalado(pasta):
    try:
        with open(os.path.join(pasta, MARCA), encoding='utf-8') as f:
            return json.load(f).get('streaming', 'normal')
    except (FileNotFoundError, ValueError):
        return 'normal'  # instalações anteriores à pré-carga e cópias ainda sem marca

def _bloco(c0, c1):
    """As quatro cores de um bloco DXT."""
    e = lambda c: ((c >> 11) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31); a, b = e(c0), e(c1)
    return (a, b, *(tuple((p * x + q * y) // d for x, y in zip(a, b)) for p, q, d in (((2, 1, 3), (1, 2, 3)) if c0 > c1 else ((1, 1, 2), (0, 0, 1)))))
def abre_dxt(d, w, h, dxt3):
    """Pontos (r, g, b, a) de uma imagem DXT1 ou DXT3, em linhas."""
    im = [[None] * w for _ in range(h)]; t = 16 if dxt3 else 8
    for n in range(w * h // 16):
        o = n * t; a = struct.unpack_from('<Q', d, o)[0] if dxt3 else -1; c0, c1, i = struct.unpack_from('<HHI', d, o + t - 8); c = _bloco(max(c0, c1 + 1) if dxt3 else c0, c1); x, y = n % (w // 4) * 4, n // (w // 4) * 4
        for k in range(16): im[y + k // 4][x + k % 4] = (*c[i >> 2 * k & 3], (a >> 4 * k & 15) * 17)
    return im
def fecha_dxt(im, dxt3):
    """O inverso de abre_dxt: em cada bloco, as pontas são o ponto mais escuro e o mais claro."""
    o = []; luz = lambda p: p[0] * 3 + p[1] * 6 + p[2]; cor = lambda p: (p[0] * 31 + 127) // 255 << 11 | (p[1] * 63 + 127) // 255 << 5 | (p[2] * 31 + 127) // 255
    for y in range(0, len(im), 4):
        for x in range(0, len(im[0]), 4):
            b = [im[j][i] for j in range(y, y + 4) for i in range(x, x + 4)]
            if dxt3: o.append(P('<Q', sum((p[3] + 8) // 17 << 4 * k for k, p in enumerate(b))))
            c1, c0 = sorted((cor(min(b, key=luz)), cor(max(b, key=luz)))); i = 0
            if c0 != c1:
                q = _bloco(c0, c1)
                for k, p in enumerate(b): i |= min(range(4), key=lambda j: sum((u - v) ** 2 for u, v in zip(q[j], p))) << 2 * k
            o.append(P('<HHI', c0, c1, i))
    return b''.join(o)
def itens(b, o, e):
    """Blocos RenderWare entre o e e: (tipo, início dos dados, tamanho)."""
    while o + 12 <= e:
        t, n = struct.unpack_from('<II', b, o)
        if not t: return
        yield t, o + 12, n; o += 12 + n
bloco = lambda t, d: P('<III', t, len(d), 0x1803FFFF) + d
def arquivos_img(caminho, nomes):
    """Lê de um IMG os arquivos pedidos (nomes em minúsculas)."""
    r = {}
    with open(caminho, 'rb') as f:
        for x in [f.read(32) for _ in range(struct.unpack('<4sI', f.read(8))[1])]:
            n = x[8:].split(b'\0')[0].decode('latin1').lower()
            if n in nomes: o, k = struct.unpack_from('<IH', x); f.seek(o * 2048); r[n] = f.read(k * 2048)
    return r
def junta_img(origem, destino, troca, novos=(), vagos=()):
    """Copia um IMG, trocando o conteúdo dos arquivos de `troca` ({nome: bytes}) e acrescentando `novos` ([(nome, bytes)]).

    Os `vagos` saem de onde estavam e vão para o fim do índice, sem conteúdo. A ordem no disco é sempre a do índice, sem buracos nem
    trechos em comum: o motor lê de uma vez arquivos vizinhos no índice, supondo que estejam em sequência, e pegaria dados trocados."""
    fora = set(vagos)
    with open(origem, 'rb') as f, open(destino, 'wb') as s:
        q = [(x[8:].split(b'\0')[0].decode('latin1').lower(), *struct.unpack_from('<IH', x), x[8:]) for x in [f.read(32) for _ in range(struct.unpack('<4sI', f.read(8))[1])]]
        q = [x for x in q if x[0] not in fora]; pos = (8 + 32 * (len(q) + len(novos) + len(vagos)) + 2047) // 2048; s.seek(pos * 2048); ent = []
        def poe(nome, d):
            nonlocal pos
            t = (len(d) + 2047) // 2048; s.write(d.ljust(t * 2048, b'\0')); ent.append(P('<IHH24s', pos, t, 0, nome)); pos += t
        for n, o, t, nome in q:
            if n in troca: poe(nome, troca[n])
            else: f.seek(o * 2048); poe(nome, f.read(t * 2048))
        for n, d in novos: poe(n.encode(), d)
        ent += [P('<IHH24s', pos, 0, 0, n.encode()) for n in vagos]; s.seek(0); s.write(P('<4sI', b'VER2', len(ent)) + b''.join(ent))
def texturas_de(b):
    """Texturas de um TXD: nome -> (fmt, fcc, largura, altura, bits, tipo, opções, níveis)."""
    r = {}
    for t, c, _ in itens(b, 28, len(b)):
        if t != 0x15: continue
        c += 12; n = b[c + 8:c + 40].split(b'\0')[0].decode('latin1').lower(); fmt, fcc, w, h, bits, lv, tipo, fl = struct.unpack_from('<I4sHHBBBB', b, c + 72); q = c + 88; niveis = []
        for _ in range(lv): k = struct.unpack_from('<I', b, q)[0]; niveis.append(b[q + 4:q + 4 + k]); q += 4 + k
        r[n] = (struct.unpack_from('<I', b, c)[0], fmt, fcc, w, h, bits, tipo, fl, niveis)
    return r
def textura(n, dados):
    """Refaz uma textura do jogo com todos os mipmaps: muitas vêm com um nível só e cintilariam ao longe."""
    plat, fmt, fcc, w, h, bits, tipo, fl, niveis = dados; bruta = fcc in (b'\x15\0\0\0', b'\x16\0\0\0') and bits == 32
    if plat != 9 or not bruta and fcc not in (b'DXT1', b'DXT3') or w % 4 or h % 4: raise ValueError('formato da textura ' + n)
    if bruta: d = niveis[0]; im = [[(d[k + 2], d[k + 1], d[k], 255) for k in range(4 * w * y, 4 * w * (y + 1), 4)] for y in range(h)]; fmt, fcc, bits, fl = 0x200, b'DXT1', 16, 8; niveis = [fecha_dxt(im, False)]
    elif len(niveis) == 1: im = abre_dxt(niveis[0], w, h, fcc == b'DXT3')
    if len(niveis) == 1:
        while min(len(im), len(im[0])) > 4:
            im = [[tuple(sum(v) // 4 for v in zip(l[i], l[i + 1], m[i], m[i + 1])) for i in range(0, len(l), 2)] for l, m in zip(im[::2], im[1::2])]; niveis.append(fecha_dxt(im, fcc == b'DXT3'))
    niveis = [v for v in niveis if v]
    return bloco(0x15, bloco(1, P('<II', 9, 0x1106) + n.encode().ljust(32, b'\0') + b'\0' * 32 + P('<I4sHHBBBB', fmt | 0x8000, fcc, w, h, bits, len(niveis), tipo, fl) + b''.join(P('<I', len(v)) + v for v in niveis)) + bloco(3, b''))
def txd(r): return bloco(0x16, bloco(1, P('<HH', len(r), 2)) + b''.join(r) + bloco(3, b''))
def texturas():
    """TXD com as texturas do próprio jogo que os prédios usam, tiradas do gta3.img de quem instala."""
    quer = {}; r = []; falta = []
    for t, n in info.get('texturas', ()): quer.setdefault(t + '.txd', set()).add(n)
    tem = arquivos_img(f'{SA}/models/gta3.img', quer)
    for t, nomes in quer.items():
        d = texturas_de(tem[t]) if t in tem else {}; falta += sorted(nomes - set(d)); r += [textura(n, d[n]) for n in d if n in nomes]
    if falta: raise ValueError('texturas ausentes no jogo: ' + ', '.join(falta))
    return txd(r)

# --- carros parados vistos de longe ---------------------------------------------------------------------------------
SOL = (.4505, -.3504, .8209); LUZ_CARRO = .55, .30  # direção do sol e brilho de dia e de noite
ENCOLHE = .97  # o modelo parado fica por dentro do carro de verdade enquanto os dois aparecem juntos
def molde(b, textura_propria):
    """O chassis_vlo de um veículo, que o motor usa ao longe: [(textura, cor, vértices, triângulos)] e a altura do eixo das rodas."""
    (_, o, n), = [q for q in itens(b, 0, len(b)) if q[0] == 0x10][:1]; partes = list(itens(b, o, o + n)); lista = next(q for q in partes if q[0] == 0xE); q = list(itens(b, lista[1], lista[1] + lista[2])); k = struct.unpack_from('<i', b, q[0][1])[0]
    quadros = [struct.unpack_from('<12fi', b, q[0][1] + 4 + 56 * i) for i in range(k)]; nomes = [next((b[c:c + m].decode('latin1').lower() for t, c, m in itens(b, a, a + l) if t == 0x253F2FE), '') for _, a, l in q[1:]]
    def leva(i, p, direcao=False):
        while i >= 0:
            m = quadros[i]; p = [sum(p[l] * m[3 * l + c] for l in range(3)) + (0 if direcao else m[9 + c]) for c in range(3)]; i = m[12]
        return p
    geo = next(q for q in partes if q[0] == 0x1A); geo = [q for q in itens(b, geo[1], geo[1] + geo[2]) if q[0] == 0xF]
    f, g = next(v for v in (struct.unpack_from('<2i', b, a + 12) for t, a, _ in partes if t == 0x14) if nomes[v[0]] == 'chassis_vlo'); a, l = geo[g][1:]
    fl, uvs, _, nt, nv, _ = struct.unpack_from('<HBBiii', b, a + 12); uvs = uvs or (2 if fl & 0x80 else 1 if fl & 4 else 0); p = a + 28 + 4 * nv * bool(fl & 8); uv = struct.unpack_from(f'<{2 * nv}f', b, p); p += 8 * nv * uvs
    tri = struct.unpack_from(f'<{4 * nt}H', b, p); p += 8 * nt + 16; tem_p, tem_n = struct.unpack_from('<2i', b, p); pos = struct.unpack_from(f'<{3 * nv}f', b, p + 8); nor = struct.unpack_from(f'<{3 * nv}f', b, p + 8 + 12 * nv)
    if not (uvs and tem_p and tem_n): raise ValueError('modelo de veículo diferente do esperado')
    P_ = [leva(f, pos[3 * i:3 * i + 3]) for i in range(nv)]; N = [leva(f, nor[3 * i:3 * i + 3], True) for i in range(nv)]; meio = (min(v[2] for v in P_) + max(v[2] for v in P_)) / 2; r = []
    mats = next(q for q in itens(b, a, a + l) if q[0] == 8)
    for i, (_, c, m) in enumerate(q for q in itens(b, mats[1], mats[1] + mats[2]) if q[0] == 7):
        cor = struct.unpack_from('<3B', b, c + 16); tex = next((b[c2:c2 + m2].split(b'\0')[0].decode('latin1').lower() for t, c1, m1 in itens(b, c, c + m) if t == 6 for t2, c2, m2 in itens(b, c1, c1 + m1) if t2 == 2), '')
        fs = [(tri[4 * k + 1], tri[4 * k], tri[4 * k + 3]) for k in range(nt) if tri[4 * k + 2] == i]; us = sorted({v for x in fs for v in x}); novo = {v: k for k, v in enumerate(us)}
        cor = 0 if cor == (60, 255, 0) else 1 if cor == (255, 0, 175) else (255, 255, 255) if cor in ((255, 175, 0), (0, 255, 200), (185, 255, 0), (255, 60, 0)) else cor  # cores que o jogo troca: as da pintura e as das lanternas
        if fs: r.append((tex, cor, [(P_[v][0] * ENCOLHE, P_[v][1] * ENCOLHE, meio + (P_[v][2] - meio) * ENCOLHE, *N[v], uv[2 * v], uv[2 * v + 1]) for v in us], [tuple(novo[v] for v in x) for x in fs])); textura_propria.add(tex)
    return r, leva(nomes.index('wheel_lf_dummy'), (0, 0, 0))[2]
def monta_grupo(nome, origem, carros, moldes, paleta):
    """DFF com os carros parados de um grupo de vagas, já na posição, com a cor e a luz nos vértices."""
    V, U, dia, noite = [], [], [], []; T = {}; ox, oy, oz = origem
    for m, x, y, z, g, sobe, lado, c1, c2 in carros:
        partes, alto = moldes[m]; s, c = math.sin(g), math.cos(g); k = 1 / math.sqrt(1 + sobe * sobe); f = (-s * k, c * k, sobe * k); d = c * f[0] + s * f[1] + lado * f[2]; r = (c - f[0] * d, s - f[1] * d, lado - f[2] * d); k = 1 / math.sqrt(sum(v * v for v in r)); r = tuple(v * k for v in r)
        u = (r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]); luz = [sum(a * b for a, b in zip(e, SOL)) for e in (r, f, u)]; x, y, z = x - ox, y - oy, z + alto - oz
        for tex, cor, vs, fs in partes:
            cor = paleta[c1] if cor == 0 else paleta[c2] if cor == 1 else cor; n = len(V); T.setdefault(tex, []).extend((a + n, b + n, e + n) for a, b, e in fs)
            for px, py, pz, nx, ny, nz, uu, vv in vs:
                V.append((x + r[0] * px + f[0] * py + u[0] * pz, y + r[1] * px + f[1] * py + u[1] * pz, z + r[2] * px + f[2] * py + u[2] * pz)); U += (uu, vv)
                q = .60 + .42 * max(0, nx * luz[0] + ny * luz[1] + nz * luz[2]) + .06 * nz
                for lista, b, tom in ((dia, LUZ_CARRO[0], (1, 1, 1)), (noite, LUZ_CARRO[1], (.92, .94, 1.12))): lista += (min(255, int(cor[0] * q * b * tom[0])), min(255, int(cor[1] * q * b * tom[1])), min(255, int(cor[2] * q * b * tom[2])), 255)
    nv = len(V); nt = sum(map(len, T.values())); lo, hi = ([f(v[i] for v in V) for i in range(3)] for f in (min, max)); c = [(a + b) / 2 for a, b in zip(lo, hi)]; raio = max(math.dist(v, c) for v in V) + .01
    if nv > 65000: raise ValueError('grupo de vagas grande demais')
    geo = P('<HBBiii', 0x2E, 1, 0, nt, nv, 1) + bytes(dia) + P(f'<{2 * nv}f', *U) + b''.join(P('<4H', b, a, i, e) for i, t in enumerate(T.values()) for a, b, e in t) + P('<4fii', *c, raio, 1, 0) + P(f'<{3 * nv}f', *(w for v in V for w in v))
    texto = lambda s: bloco(2, s.encode('latin1') + b'\0' * (4 - len(s) % 4)); vazio = bloco(3, b'')
    mats = b''.join(bloco(7, bloco(1, P('<I4BIi3f', 0, 255, 255, 255, 255, 0, bool(t), 1, 0, 1)) + (bloco(6, bloco(1, P('<I', 0x1106)) + texto(t) + texto('') + vazio) if t else b'') + vazio) for t in T)
    faixas = b''.join(P('<II', 3 * len(t), i) + P(f'<{3 * len(t)}I', *(v for x in t for v in x)) for i, t in enumerate(T.values()))
    geo = bloco(0xF, bloco(1, geo) + bloco(8, bloco(1, P('<i', len(T)) + P('<i', -1) * len(T)) + mats) + bloco(3, bloco(0x50E, P('<III', 0, len(T), nt * 3) + faixas) + bloco(0x253F2F9, P('<I', 1) + bytes(noite))))
    quadro = bloco(0xE, bloco(1, P('<i12fiI', 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, -1, 0)) + bloco(3, bloco(0x253F2FE, nome.encode())))
    return bloco(0x10, bloco(1, P('<3i', 1, 0, 0)) + quadro + bloco(0x1A, bloco(1, P('<i', 1)) + geo) + bloco(0x14, bloco(1, P('<4i', 0, 0, 5, 0)) + vazio) + vazio)
def carros_parados():
    """Arquivos dos carros parados distantes, feitos com os veículos do jogo de quem instala. Ficam só na cópia dele."""
    with open(MOD + 'vagas.json') as f: v = json.load(f)
    nomes = {int(i): n for i, n in v['modelos'].items()}; tem = arquivos_img(f'{SA}/models/gta3.img', {n + e for n in nomes.values() for e in ('.dff', '.txd')}); usadas = set(); moldes = {}; roda = {}
    for l in rd('data/vehicles.ide').splitlines():
        c = [x.strip() for x in l.split('#')[0].split(',')]
        if len(c) >= 14 and c[0].isdigit(): roda[int(c[0])] = float(c[12]) / 2
    for i, n in nomes.items():
        if n + '.dff' not in tem or i not in roda: raise ValueError('veículo ausente no jogo: ' + n)
        partes, eixo = molde(tem[n + '.dff'], usadas); moldes[i] = partes, roda[i] - eixo
    paleta = []; dentro = False
    for l in rd('data/carcols.dat').splitlines():
        l = l.split('#')[0].strip()
        if l == 'col': dentro = True
        elif l == 'end': dentro = False
        elif dentro and l: paleta.append(tuple(int(x) for x in re.split(r'[,.\s]+', l)[:3]))  # uma linha do jogo traz ponto no lugar da vírgula
    with open(f'{SA}/models/generic/vehicle.txd', 'rb') as f: fontes = [texturas_de(f.read())]
    fontes += [texturas_de(tem[n + '.txd']) for n in nomes.values() if n + '.txd' in tem]; r = []
    for t in sorted(usadas - {''}):
        d = next((q[t] for q in fontes if t in q), None)
        if not d: raise ValueError('textura de veículo ausente no jogo: ' + t)
        r.append(textura(t, d))
    return {'bsbcar.txd': txd(r), **{n + '.dff': monta_grupo(n, o, c, moldes, paleta) for n, o, c in v['grupos']}}

# céu de Brasília na seca, nas oito horas do timecyc: alto do céu, horizonte, nuvens baixas, base das nuvens, filtros de cor 1 e 2
CEU = (((3, 6, 20), (10, 16, 38), (12, 16, 30), (6, 8, 16), (100, 106, 128), (62, 66, 84)),        # meia-noite
       ((10, 18, 44), (40, 42, 66), (32, 34, 52), (22, 24, 38), (98, 102, 122), (66, 68, 82)),      # 5h
       ((58, 98, 158), (214, 158, 112), (196, 140, 110), (120, 96, 96), (96, 90, 88), (96, 82, 66)),  # 6h
       ((66, 128, 206), (176, 200, 220), (208, 190, 168), (150, 146, 146), (92, 90, 86), (106, 98, 84)),  # 7h
       ((44, 106, 196), (142, 186, 222), (226, 228, 230), (176, 184, 194), (92, 92, 90), (112, 107, 96)),  # meio-dia
       ((62, 92, 160), (238, 158, 92), (240, 168, 112), (150, 104, 96), (100, 90, 82), (108, 84, 60)),   # 19h
       ((34, 42, 92), (190, 98, 70), (150, 88, 80), (78, 56, 70), (98, 92, 96), (92, 74, 66)),       # 20h
       ((6, 10, 30), (22, 26, 54), (20, 24, 42), (10, 12, 24), (100, 104, 124), (66, 68, 84)))       # 22h
def ceu(texto):
    """timecyc com horizonte mais longe e, nos climas de sol, o céu e a luz de Brasília, iguais em todas as regiões do mapa."""
    o = []; sol = False; hora = 0
    for l in texto.splitlines():
        t = l.split()
        if re.match(r'/{6,}\s*\w', l): sol = 'SUNNY' in l; hora = 0
        elif len(t) > 40 and not l.startswith('/'):
            t[27] = f'{max(float(t[27]) * 1.6, 900):.2f}'
            if sol and hora < 8:
                for i, c in zip((9, 12, 30, 33, 41, 45), CEU[hora]): t[i:i + 3] = map(str, c)
            hora += 1; l = ' '.join(t)
        o.append(l)
    return '\n'.join(o) + '\n'

def soltos():
    """Tabelas do jogo com os ajustes das árvores, dos postes e das placas. Devolve {arquivo: texto}, só para a cópia.

    O GTA some com as árvores a 150 m e com os postes a 60 m, e o poste que não é desenhado também não acende: na cópia, os
    usados em Brasília vão até onde começa o desenho distante. No object.dat entram as peças que ainda não caem ao serem
    atingidas: as do jogo copiam os parâmetros de uma parecida, e as nossas trazem a linha pronta. As que contam como dano passam
    a quebrar com a mesma batida que as arranca do chão, porque o contador não enxerga a peça que sai inteira."""
    vistas = {**{i: info['vista'] for i in info['arvores']}, **{int(i): d for i, d in info['vistas'].items()}}; r = {}; achadas = set(); contam = set()
    for arq in ('vegepart.IDE', 'dynamic.ide', 'dynamic2.ide'):
        ls = rd('data/maps/generic/' + arq).splitlines()
        for k, l in enumerate(ls):
            c = l.split(',')
            if len(c) != 5 or not c[0].strip().isdigit(): continue
            if (i := int(c[0])) in info['patrimonio']: contam.add(c[1].strip().lower())
            if i in vistas: achadas.add(i); c[3] = f' {vistas[i]}'; ls[k] = ','.join(c)
        r['data/maps/generic/' + arq] = '\n'.join(ls) + '\n'
    assert achadas == set(vistas), sorted(set(vistas) - achadas)
    ls = rd('data/object.dat').splitlines(); fim = next(i for i, l in enumerate(ls) if l.startswith('*'))  # o motor para de ler na primeira linha com asterisco
    par = {m[1].lower(): m[2] for m in (re.match(r'([^\s,;]+)[\s,]+(.+)', l) for l in ls[:fim]) if m}; novas = [f'{n}, {q if "," in q else par[q.lower()]}' for n, q in info['derruba'].items() if n.lower() not in par]
    linhas = ls[:fim] + novas
    for k, l in enumerate(linhas):  # o motor arranca a peça quando a batida passa de c[6] e a quebra quando batida x c[7] passa de 150
        c = re.findall(r'[^\s,]+', l)
        if len(c) > 8 and c[0].lower() in contam and float(c[6]) * float(c[7]) < 150: c[6] = str(max(100., float(c[6]))); c[7] = str(150 / float(c[6])); linhas[k] = ', '.join(c)
    r['data/object.dat'] = '\n'.join(linhas + ls[fim:]) + '\n'; return r

def mapa(feitos, tabelas):
    # 1) mapa: sai San Andreas, entra Brasília
    drop = {d.lower() for d in info['drop']}; out = []; first = True
    for l in rd('data/gta.dat').splitlines():
        if l.startswith('IDE ') and l[4:].strip().lower() in drop: continue
        if l.startswith('IPL ') and '.zon' not in l.lower(): continue
        if l.startswith('IPL ') and 'info.zon' in l.lower(): continue
        if l.startswith('IPL ') and first: out.append('IDE DATA\\MAPS\\brasilia.IDE'); first = False
        out.append(l)
        if l.startswith('IMG ') and 'CUTSCENE' in l: out.append('IMG MODELS\\BRASILIA.IMG')
    out += [f'IPL DATA\\MAPS\\{f}' for f in sorted(os.listdir(MOD + 'maps')) if f.endswith('.ipl')]; wr('data/gta.dat', '\n'.join(out) + '\n')
    for f in os.listdir(MOD + 'maps'): shutil.copy(MOD + 'maps/' + f, f'{DST}/data/maps/{f}')
    for p, t in tabelas.items(): wr(p, t)
    # 2) diretórios dos IMG: tira modelos, colisões, texturas, IPLs e rotas de San Andreas
    def ide(p):
        s = None; r = []
        for q in rd(p.replace('\\', '/')).splitlines():
            q = q.split('#')[0].strip()
            if q == 'end': s = None
            elif s is None and q: s = q
            elif q and s in ('objs', 'tobj', 'anim', 'hier', 'weap', 'cars', 'peds'): c = [x.strip().lower() for x in q.split(',')]; r.append((c[1], c[2]))
            elif q and s == 'txdp': r += [('', x.strip().lower()) for x in q.split(',')]
        return r
    ides = [l[4:].strip() for l in rd('data/gta.dat').splitlines() if l.startswith('IDE ')]
    dm = [x for p in ides if p.lower() in drop for x in ide(p)]; km = [x for p in ides + ['DATA\\DEFAULT.IDE', 'DATA\\VEHICLES.IDE', 'DATA\\PEDS.IDE'] if p.lower() not in drop for x in ide(p)]
    kd, kt = {a for a, _ in km}, {b for _, b in km}; dd, dt = {a for a, _ in dm} - kd, {b for _, b in dm} - kt
    for n in ('gta3.img', 'gta_int.img'):
        with open(f'{SA}/models/{n}', 'rb') as f:
            c = struct.unpack('<4sI', f.read(8))[1]; e = [f.read(32) for _ in range(c)]; keep = []
            for x in e:
                nm = x[8:].split(b'\0')[0].decode('latin1').lower(); b, _, t = nm.rpartition('.')
                if t == 'ipl' or re.fullmatch(r'nodes\d+\.dat|radar\d+\.txd', nm) or (t == 'dff' and b in dd) or (t == 'txd' and b in dt): continue
                if t == 'col':
                    o, s = struct.unpack_from('<IH', x); f.seek(o * 2048); d = f.read(s * 2048); i = 0; ms = []
                    while d[i:i + 3] == b'COL': ms.append(d[i + 8:i + 30].split(b'\0')[0].decode('latin1').lower()); i += 8 + struct.unpack_from('<I', d, i + 4)[0]
                    if ms and not any(m in kd for m in ms): continue
                keep.append(x)
        with open(f'{DST}/models/{n}', 'r+b') as f: f.write(P('<4sI', b'VER2', len(keep)) + b''.join(keep) + b'\0' * 32 * (c - len(keep)))
    # 3) mapa pronto, com radar e rotas
    junta_img(MOD + 'brasilia.img', f'{DST}/models/brasilia.img', feitos)  # o que é feito com recursos do jogo entra no lugar dos arquivos vazios que o mapa traz
    # 4) água: Lago Paranoá e a borda do mapa no mesmo nível
    q = lambda x0, y0, x1, y1: '    '.join(f'{x:.1f} {y:.1f} -0.80000 0.00000 0.00000 0.10000 0.10000' for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))) + '  1'
    w = 'processed\n' + '\n'.join(q(*r) for r in ((1450, -900, 2600, 2300), (2600, -3000, 3000, 3000), (-3000, -3000, -2500, 3000), (-2500, 2300, 2600, 3000), (-2500, -3000, 2600, -2300))) + '\n'
    wr('data/water.dat', w); wr('data/water1.dat', w)
    # 5) céu e horizonte
    for n in ('timecyc.dat', 'timecycp.dat'): wr('data/' + n, ceu(rd('data/' + n)))

MEMORIA = {'residente': 524288, 'normal': 204800}  # KiB para os modelos carregados
def configuracao_populacao(streaming, remendada, so_script):
    original = rd('stream.ini')
    vehicles = re.compile(r'(?mi)^([ \t]*vehicles[ \t]+)(\d+)')
    stream = re.sub(r'(?m)^(memory|devkit_memory)[ \t]+\d+',
                    lambda m: f'{m[1]} {MEMORIA[streaming]}', original)
    if so_script:
        try:
            with open(f'{DST}/stream.ini', encoding='latin1') as f:
                stream = f.read()
        except FileNotFoundError:
            pass
    entrada = vehicles.search(original)
    if entrada:
        quantidade = '22' if remendada else entrada[2]
        stream = vehicles.sub(lambda m: m[1] + quantidade, stream)
    ciclo = rd('data/popcycle.dat')
    if remendada:
        def densidade(m):
            peds, carros = int(m[2]), int(m[4])
            return f'{m[1]}{min(peds * 2, 70)}{m[3]}{min(carros * 2, 54)}'

        # As duas primeiras colunas são as quantidades. Preserve horários e distribuição por grupo.
        ciclo = re.sub(r'(?m)^([ \t]*)(\d+)([ \t]+)(\d+)(?=[ \t]+\d)', densidade, ciclo)
    return stream, ciclo

def pre_carregar_modelos():
    """Pede os DFFs do IDE em lotes. O script principal fica ativo e nunca os libera."""
    ids = [*info['arvores'], *map(int, info['vistas'])]
    with open(MOD + 'maps/brasilia.ide', encoding='latin1') as f:
        objetos = False
        for linha in f:
            linha = linha.split('#', 1)[0].strip()
            if linha == 'objs': objetos = True
            elif linha == 'end': objetos = False
            elif objetos and linha and linha.split(',')[1].strip()[:3] not in ('bsd', 'loc'): ids.append(int(linha.split(',', 1)[0]))  # o relevo fino e os carros parados carregam por distância
    if not ids or len(set(ids)) != len(ids) or any(not 0 <= i < 20000 for i in ids):
        raise Erro('A seção objs de brasilia.ide não contém uma lista válida de modelos.')

    codigo = bytearray()
    lote = 64
    for inicio in range(0, len(ids), lote):
        for modelo in ids[inicio:inicio + lote]:
            codigo += P('<HBh', 0x0247, 5, modelo)  # REQUEST_MODEL, inteiro de 16 bits
        codigo += P('<H', 0x038B)  # LOAD_ALL_MODELS_NOW
    return codigo

def passeio():
    """Só para teste: leva o CJ a cada ponto (x, y, alvo x, alvo y, hora) e espera 5 s."""
    import math, numpy as np
    I8 = lambda v: b'\x04' + P('<b', v); F = lambda *v: b''.join(b'\x06' + P('<f', x) for x in v)
    t = np.load(R + '/build/colisao.npz')['p'].astype('f8'); r = b''
    for x, y, tx, ty, h in json.load(open(R + '/build/passeio.json')):
        m = (t[..., 0].min(1) <= x) & (t[..., 0].max(1) >= x) & (t[..., 1].min(1) <= y) & (t[..., 1].max(1) >= y); z = -9
        for a, b_, c in t[m]:
            M = np.array([b_[:2] - a[:2], c[:2] - a[:2]]).T
            if abs(np.linalg.det(M)) > 1e-6:
                u, v = np.linalg.solve(M, np.array([x, y]) - a[:2])
                if u >= 0 and v >= 0 and u + v <= 1: z = max(z, a[2] + u * (b_ - a)[2] + v * (c - a)[2])
        g = math.degrees(math.atan2(-(tx - x), ty - y)) % 360; print('ponto', x, y, round(z, 1), round(g))
        r += bytes.fromhex('c000') + I8(h) + I8(0) + bytes.fromhex('cb03') + F(x, y, z + 1) + bytes.fromhex('a100020c00') + F(x, y, z + .2) + bytes.fromhex('7301020c00') + F(g) + bytes.fromhex('7303') + bytes.fromhex('0100058813')
    return r

PATRIMONIO = 5000  # variável global do script: quantos postes, semáforos, placas, paradas e lixeiras caíram perto do jogador
def monta(partes, inicio):
    """Junta partes de script a partir da posição inicio: bytes prontos, 'rótulo' ou (comando, 'rótulo') para saltar até ele."""
    pos, onde = inicio, {}
    for p in partes:
        if isinstance(p, str): onde[p] = pos
        else: pos += len(p) if isinstance(p, bytes) else 7
    return b''.join(p if isinstance(p, bytes) else P('<HBi', p[0], 1, onde[p[1]]) for p in partes if not isinstance(p, str))

def patrimonio(inicio, ids):
    """Script paralelo que conta o dano ao patrimônio: PATRIMONIO recebe 1 por peça, e a estatística 125 (danos em $), 30 a 60.

    O motor só mexe na 125 quando o carro bate noutro carro parado. Aqui, a cada quadro e para cada modelo de ids: se a peça mais
    próxima, até 6,5 m, está quebrada e no quadro anterior não havia quebrada até 10,5 m, ela acabou de cair. Voltar a passar
    por ela não conta de novo, porque o raio maior a vê antes."""
    n = len(ids); assert 0 < n < 128; x, y, z, i, custo = (PATRIMONIO + 4 * k for k in range(1, 6)); lista = PATRIMONIO + 24
    O = lambda op, *p: P('<H', op) + b''.join(p); I = lambda v: b'\x04' + P('<b', v); F = lambda v: b'\x06' + P('<f', v)
    V = lambda v: b'\x02' + P('<H', v); item = lambda v: b'\x07' + P('<HHBB', v, i, n, 0x80); se = O(0xD6, I(0)); modelo, vista = item(lista), item(lista + 4 * n)
    quebrada = lambda raio: se + O(0x716, V(x), V(y), V(z), F(raio), modelo, I(1), I(1))
    return monta([(0x4F, 'conta'), b'\0', (2, 'fim'),
        'conta', O(0x3A4, b'\x09PATRIMO\0'), O(0x111, I(0)),  # não para quando o jogador morre ou é preso
        'quadro', O(1, I(0)), se + O(0x256, V(8)), (0x4D, 'quadro'), O(0xA0, V(12), V(x), V(y), V(z)), O(9, V(z), F(2)), O(4, V(i), I(0)),  # a origem dos postes fica a 4 m do chão
        'modelo', quebrada(6.5), (0x4D, 'longe'), se + O(0x38, vista, I(0)), (0x4D, 'longe'),
        O(8, V(PATRIMONIO), I(1)), O(0x209, I(30), I(60), V(custo)), O(0xA10, I(125), V(custo)),
        'longe', O(4, vista, I(0)), quebrada(10.5), (0x4D, 'proximo'), O(4, vista, I(1)),
        'proximo', O(8, V(i), I(1)), se + O(0x28, V(i), I(n)), (0x4D, 'modelo'), (2, 'quadro'), 'fim'], inicio)

def script(com_passeio=False, streaming='normal'):
    """Devolve o main.scm com o começo trocado."""
    # 6) script inicial: CJ vestido na Esplanada, sem missões
    b = bytearray(open(f'{SA}/data/script/main.scm', 'rb').read()); A0 = 55976; e = b.find(bytes.fromhex('170404000100'), A0); i = b.find(bytes.fromhex('b60104017b080208'), A0); j = b.find(bytes.fromhex('0d07020800'), i) + 5; assert 0 < e - A0 < 1000 and 0 < j - i < 300
    F = lambda *v: b''.join(b'\x06' + P('<f', x) for x in v); x, y, z = info['spawn2']; rumo, hora = 270, 10
    I8 = lambda v: b'\x04' + P('<b', v)
    s = bytes(b[A0:e]).replace(F(struct.unpack('<f', bytes.fromhex('ff881b45'))[0], struct.unpack('<f', bytes.fromhex('aa5bd0c4'))[0]), F(x, y))
    assert s.count(F(x, y)) == 4
    s = s.replace(bytes.fromhex('06de025641'), F(z + 1)).replace(bytes.fromhex('06de024e41'), F(z + .3)).replace(bytes.fromhex('0600008343'), F(rumo)).replace(bytes.fromhex('c00004080400'), bytes.fromhex('c000') + I8(int(hora)) + I8(0))
    libera = bytes.fromhex('290605b5000400'); assert s.count(libera) == 1; s = s.replace(libera, bytes.fromhex('290605b5000404'))  # todas as 'cidades' liberadas: sem estrelas
    s += bytes(b[i:j]) + bytes.fromhex('d706') + I8(0) + bytes.fromhex('2309') + I8(0)
    for op in (0x16C, 0x16D): s += P('<H', op) + F(x, y, z + .5, 270) + I8(0)
    s += bytes.fromhex('b4010208000401') + bytes.fromhex('7303')
    if streaming == 'residente':
        s += pre_carregar_modelos()  # o fade de entrada só começa depois de carregar os modelos
    ids = info['patrimonio']; s += patrimonio(A0 + len(s), ids); lista = PATRIMONIO + 24; assert not any(b[PATRIMONIO:lista + 8 * len(ids)]); b[lista:lista + 4 * len(ids)] = P(f'<{len(ids)}i', *ids)
    s += bytes.fromhex('6a0105e8030401') + bytes.fromhex('010005fa00e603') * 30
    if com_passeio: s += passeio()
    loop = A0 + len(s); s += bytes.fromhex('010005fa00') + b'\x02\x00\x01' + P('<i', loop)
    if A0 + len(s) > min(len(b), 200000):
        raise Erro('O script de Brasília ultrapassou o espaço do script principal do GTA.')
    b[A0:A0 + len(s)] = s; return bytes(b)


def textos():
    """Nome da região na tela: chave SAN_AND dos GXT (hash = CRC32 sem inversão final)."""
    h = zlib.crc32(b'SAN_AND') ^ 0xFFFFFFFF
    out = {}
    for l in ('american', 'french', 'german', 'italian', 'spanish'):
        if not os.path.exists(f'{SA}/text/{l}.gxt'): continue
        g = bytearray(open(f'{SA}/text/{l}.gxt', 'rb').read()); k = g.find(P('<I', h)); assert k > 0, l
        o = struct.unpack_from('<I', g, k - 4)[0]; m = g.find(b'TKEY'); d = m + 8 + struct.unpack_from('<I', g, m + 4)[0]; assert g[d:d + 4] == b'TDAT'
        a = d + 8 + o; e = g.index(0, a); assert e - a >= 8, (l, bytes(g[a:e])); g[a:e] = b'Brasilia'.ljust(e - a, b'\0'); out[l] = bytes(g)

    return out

# Cada assinatura abrange o operando que muda e as instruções vizinhas.
# Os novos operandos apontam para constantes que já existem na .rdata.
# Tanto os operandos quanto as constantes antigas e novas são conferidos antes de escrever.
# Colunas: prefixo, endereço antigo, sufixo, ocorrências, endereço novo, valor antigo, valor novo.
# Compilação da Steam (5.971.456 bytes): as constantes são quase todas de precisão dupla.
DISTANCIAS_STEAM = (
    # CPopulation::GeneratePeds (a pé, antes dos multiplicadores de câmera e velocidade).
    ('a9ffff d9053cc5bf00 51 dc0d', 0x8B7508, 'dec9 d95dfc d945fc d91c24 e8e2ddffff', 1, 0x8A1E70, '<d', 42.5, 120.0),
    ('ffff d9053cc5bf00 8b16 dc0d', 0x8B7508, '8b4e04 83ec10 8bc4', 1, 0x8A1E70, '<d', 42.5, 120.0),
    ('a9ffff d9053cc5bf00 51 dc0d', 0x8B8028, 'dec9 d95dfc d945fc d91c24', 2, 0x8B0048, '<d', 50.5, 140.0),
    # CPopulation::AddToPopulation recalcula o intervalo ao criar um policial.
    ('007c1eb301 e827caffff dc0d', 0x8B7508, 'd95d08 e819caffff', 1, 0x8A1E70, '<d', 42.5, 120.0),
    ('8b00 d95d08 e819caffff dc0d', 0x8B8028, 'd95d0c e81b23e1ff', 1, 0x8B0048, '<d', 50.5, 140.0),
    # Remoção dos pedestres comuns e dos que têm a marca de retenção adicional.
    ('45fc dd5df4 e8c8f4ffff dc0d', 0x8A2498, 'd80d3cc5bf00 dc5d', 1, 0x8A3940, '<d', 54.5, 250.0),
    ('f8f4ffff d9053cc5bf00 dc0d', 0x8B13F8, 'dec9 dc5df4 dfe0f6', 1, 0x8A25B8, '<d', 65.0, 270.0),
    # CCarCtrl::GenerateOneRandomCar: raio de busca, teto por modelo e intervalo à vista.
    # O teto por modelo é max(distância do modelo, 170 m) no original.
    ('5df4 d945f4 dc15', 0x8A2370, 'dfe0 f6c405 7a08', 1, 0x8B0130, '<d', 170.0, 320.0),
    ('057a08 ddd8 d905', 0x8A236C, 'd95dfc d945ac d9', 1, 0x8AFEC0, '<f', 170.0, 320.0),
    ('d95c2404 d9053cc5bf00 dc0d', 0x8A1B18, 'd95dfc d945fc d91c', 1, 0x8A25B8, '<d', 160.0, 270.0),
    ('e0f6c405 0f8b88000000 dc0d', 0x8A24E8, 'ded9 dfe0 f6c44174', 1, 0x8A3940, '<d', 150.0, 250.0),
    ('a832fdff d9053cc5bf00 dc0d', 0x8A1E70, 'ded9 dfe0 f6c44174', 1, 0x8A3940, '<d', 120.0, 250.0),
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: os carros de vaga surgem a 100 m, por cima do modelo parado (carros.py).
    ('b301 d9053cc5bf00 dc0d', 0x8A1B18, 'd945f0 d8d1 dfe0 f6', 1, 0x8A2228, '<d', 160.0, 100.0),
    # CCarCtrl::PossiblyRemoveVehicle: os de vaga somem a 110 m. O desvio para este trecho está em LIMITES_STEAM.
    ('7a09 d905', 0x8A1FF0, 'd95d08 0fbf8ea6040000', 1, 0x8ADB18, '<f', 70.0, 110.0),
    # CCarGenerator::CheckForBlockage: raio de busca, no lugar do tamanho do carro, para aceitar vagas vizinhas ocupadas.
    ('8b4e14 d94124 eb06 d905', 0x8A1F38, '0fbf5304 d95df8', 1, 0x8A1DC8, '<f', 2.0, -1.0),
    # CCarCtrl::PossiblyRemoveVehicle: distância à vista, antes do fator do modelo.
    ('8a00eb0c d9053cc5bf00 dc0d', 0x8A2370, 'd95d08 d905d4cdbf', 1, 0x8A1C28, '<d', 170.0, 350.0),
    # CVisibilityPlugins::SetRenderWareCamera: LOD distante de veículos e LOD/fade de pedestres.
    ('d9c9 d91d4840d100 d9c9 dc0d', 0x8A24E8, 'dcc8 d95d08 d94508', 1, 0x8A1C28, '<d', 150.0, 350.0),
    ('d100 d91d4040d100 d9c1 dc0d', 0x8A1D30, 'dcc8 d91d3c40d100', 1, 0x8A31D8, '<d', 60.0, 225.0),
    ('dcc8 d91d4c40d100 d9c0 dd05', 0x8A30D0, 'dcc9 d9c1 deca d9c9', 1, 0x8A3940, '<d', 70.0, 250.0),
)

# Cada entrada traz uma assinatura e as posições dos limites a trocar dentro dela.
LIMITES_STEAM = (
    # CCarCtrl::GenerateRandomCars: 45 → 60 carros aleatórios.
    ('833dd40b9e00 2d d905fc0b9e00 d90550fdc000 dc35381d', ((6, 60),)),
    # Inicialização do jogo: 12 → 64 carros em uso e 25 → 55 pedestres civis.
    ('83c404 c705a84191000c000000 c705b85c940019000000 5ec3', ((9, 64), (19, 55))),
    # CPopulation::Initialise também reinicia o limite de pedestres civis.
    ('c705b45c9400ffffffff c705b85c940019000000 c705bc5c94', ((16, 55),)),
    # CCarCtrl::PossiblyRemoveVehicle: o teste de carro de vaga passa para antes do teste de visível e desvia para a distância
    # fixa de 110 m. À vista, quem fica no lugar dele é o modelo distante.
    ('e8e70a0f00 85c0 7451 80bea404000003 7448 0fb74622', ((0, 0x80), (1, 0xBE), (2, 0xA4), (3, 0x04), (4, 0x00), (5, 0x00), (6, 0x03), (7, 0x74), (8, 0x73), (9, 0xE8), (10, 0xDE), (11, 0x0A), (12, 0x0F), (13, 0x00), (14, 0x85), (15, 0xC0), (16, 0x74), (17, 0x48))),
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: alcance sem o fator do zoom (70 / campo de visão), que na mira passaria de 500 m
    # e encheria as 110 vagas de veículos. O endereço do fator passa a ser o de uma constante 1,0.
    ('b301 d9053cc5bf00 dc0d181b8a00 d945f0', ((4, 0xB4), (5, 0x1D), (6, 0x8A), (7, 0x00))),
    # CCarGenerator::CheckForBlockage: usa sempre o raio fixo (je -> jmp).
    ('837e1400 57 8bd9 7408 8b4e14 d94124', ((7, 0xEB),)),
    # CFileLoader::LoadCarGenerator (IPL binário): o motor passa "opções & 2" a quem só guarda o bit 0, e o gerador nunca
    # escapa do limite de 5 carros parados. Com "& 1", quem é prioritário também escapa.
    ('8ad1 80e202 0fb6d2 dc35', ((4, 1),)),
)

# Compilação 1.0 US: os mesmos ajustes, com constantes de precisão simples.
DISTANCIAS_1_0 = (
    # CPopulation::GeneratePeds: faixa à vista em AddToPopulation e GeneratePedsAtAttractors.
    ('d80d1cf1b600 51 d80d', 0x86C850, 'd91c24 e880dfffff', 1, 0x858BB0, '<f', 42.5, 120.0),
    ('d80d1cf1b600 8b06 8b4e04 83ec10 d80d', 0x86C850, '8bd4 d95c240c', 1, 0x858BB0, '<f', 42.5, 120.0),
    ('d80d1cf1b600 51 d80d', 0x86D284, 'd91c24 e8', 2, 0x865374, '<f', 50.5, 140.0),
    # CPopulation::AddToPopulation recalcula o intervalo ao criar um policial.
    ('b301 e835ceffff d80d', 0x86C850, 'd99c2440010000', 1, 0x858BB0, '<f', 42.5, 120.0),
    ('e823ceffff d80d', 0x86D284, 'd99c2444010000', 1, 0x865374, '<f', 50.5, 140.0),
    # CPopulation::ManagePed: remoção dos pedestres comuns e dos retidos por mais tempo.
    ('d80d1cf1b600 d80d', 0x858FF4, 'd85c2404 dfe0 f6c405 0f8b', 1, 0x859F80, '<f', 54.5, 250.0),
    ('d80d1cf1b600 d80d', 0x866C14, 'd85c2404 dfe0 f6c405 0f8b', 1, 0x859070, '<f', 65.0, 270.0),
    # CCarCtrl::GenerateOneRandomCar: raio de busca e mínimos do jogador e da câmera.
    ('d9051cf1b600 6a00 d80d', 0x858970, '50 8d44242c 50', 1, 0x859070, '<f', 160.0, 270.0),
    ('d9051cf1b600 d80d', 0x858A28, 'd85c2410 dfe0 f6c441 7472', 1, 0x859F80, '<f', 150.0, 250.0),
    ('d9051cf1b600 d80d', 0x858BB0, 'ded9 dfe0 f6c441 0f84', 1, 0x859F80, '<f', 120.0, 250.0),
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: os carros de vaga surgem a 100 m, por cima do modelo parado (carros.py).
    ('b301 d9051cf1b600 d80d', 0x858970, 'd95c241c d9442408', 1, 0x858628, '<f', 160.0, 100.0),
    # CCarCtrl::PossiblyRemoveVehicle: distância à vista, antes do fator do modelo.
    ('eb10 d9051cf1b600 d80d', 0x858F98, 'd95c2434 d905b4f9b600', 1, 0x858A4C, '<f', 170.0, 350.0),
    # CVisibilityPlugins::SetRenderWareCamera: LOD distante de veículos e LOD/fade de pedestres.
    ('d9051cf1b600 d80d', 0x858A28, 'd9c0 dec9 dcc0 d9153c80c800', 1, 0x858A4C, '<f', 150.0, 350.0),
    ('d90518f1b600 d80d', 0x858B34, 'd9c0 d8c9 dcc0 d91d3480c800', 1, 0x8599D4, '<f', 60.0, 225.0),
    ('d90518f1b600 d80d', 0x858CE0, 'd9c0 d8c9 dcc0 d91d3080c800', 1, 0x859F80, '<f', 70.0, 250.0),
)
# Só o que os estacionamentos cheios pedem. A ilha (instalar_ilha.py) usa apenas estes, para não mudar San Andreas.
VAGAS_1_0 = (
    # CCarGenerator::CheckForBlockage: raio de busca fixo (je -> jmp e 2.0f -> -1.0f), para aceitar vagas vizinhas ocupadas.
    ('85c0 57 8be9 740b 8bc8 8b5124 89542410 eb08 c744241000000040', ((5, 0xEB), (24, 0x80), (25, 0xBF))),
    # CFileLoader::LoadCarGenerator (IPL binário): idem, "opções & 2" -> "& 1" para escapar do limite de 5 carros parados.
    ('81e202ffffff 52 8b54240c 52 33d2 668b502c', ((2, 1),)),
)
LIMITES_1_0 = (
    # CCarCtrl::GenerateRandomCars: 45 → 60 carros aleatórios.
    ('a194909600 83f82d d80d388b8500 d82dbc909600', ((7, 60),)),
    # Inicialização do jogo: 25 → 55 pedestres civis e 12 → 64 carros em uso.
    ('83c404 c70538258d0019000000 c705245b8a000c000000 5ec3', ((9, 55), (19, 64))),
    # CPopulation::Initialise também reinicia o limite de pedestres civis.
    ('c70534258d00ffffffff c70538258d0019000000 c7053c258d00', ((16, 55),)),
    # CCarCtrl::GenerateOneRandomCar: teto por modelo à vista. O valor é um imediato (push 170.0f → push 320.0f)
    # e só um byte muda: 00 00 2A 43 → 00 00 A0 43.
    ('d91c24 6800002a43 e8fcedfeff d80d1cf1b600 d85c2418', ((6, 0xA0),)),
    # CCarCtrl::PossiblyRemoveVehicle: os carros de vaga somem a 110 m, à vista ou não (70.0f -> 110.0f, um byte).
    ('e8f75d0e00 85c0 744b 80bea404000003 7442 668b4622', ((0, 0x80), (1, 0xBE), (2, 0xA4), (3, 0x04), (4, 0x00), (5, 0x00), (6, 0x03), (7, 0x74), (8, 0x6E), (9, 0xE8), (10, 0xEE), (11, 0x5D), (12, 0x0E), (13, 0x00), (14, 0x85), (15, 0xC0), (16, 0x74), (17, 0x42))),
    ('c744243400008c42 0fbf8ea6040000', ((6, 0xDC),)),
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: alcance sem o fator do zoom, trocado pelo endereço de uma constante 1,0.
    ('b301 d9051cf1b600 d80d70898500 d95c241c', ((4, 0x24), (5, 0x86), (6, 0x85), (7, 0x00))),
) + VAGAS_1_0
POPULACAO = ((DISTANCIAS_STEAM, LIMITES_STEAM), (DISTANCIAS_1_0, LIMITES_1_0))

def remenda_populacao(x, conjuntos=POPULACAO):
    """Aplica todos os ajustes da compilação reconhecida juntos ou devolve None."""
    if x[:2] != b'MZ':
        return None
    pe, = struct.unpack_from('<I', x, 0x3c)
    if x[pe:pe + 6] != b'PE\0\0\x4c\x01':
        return None
    secoes, = struct.unpack_from('<H', x, pe + 6)
    tam_opcional, = struct.unpack_from('<H', x, pe + 20)
    opcional = pe + 24
    tipo, = struct.unpack_from('<H', x, opcional)
    if tipo != 0x10b:
        return None
    base, = struct.unpack_from('<I', x, opcional + 28)
    tabela = opcional + tam_opcional
    secoes_pe = {}
    for i in range(secoes):
        offset = tabela + 40 * i
        nome, virtual, rva, tamanho, inicio = struct.unpack_from('<8sIIII', x, offset)
        # O executável 1.0 "Hoodlum" repete .text e .data; o código do jogo está nas primeiras.
        secoes_pe.setdefault(nome.rstrip(b'\0'), (base + rva, inicio, min(virtual, tamanho)))
    if not {b'.text', b'.rdata'} <= secoes_pe.keys():
        return None
    _, inicio, tamanho = secoes_pe[b'.text']
    codigo = x[inicio:inicio + tamanho]
    rdata, inicio_dados, tamanho_dados = secoes_pe[b'.rdata']
    dados = x[inicio_dados:inicio_dados + tamanho_dados]
    for distancias, limites in conjuntos:
        alterado = aplica_populacao(x, codigo, inicio, dados, rdata, distancias, limites)
        if alterado:
            return alterado
    return None

def aplica_populacao(x, codigo, inicio, dados, rdata, distancias, limites_pop):
    alterado = bytearray(x)
    for antes, original, depois, total, destino, formato, de, para in distancias:
        prefixo = bytes.fromhex(antes)
        assinatura = prefixo + P('<I', original) + bytes.fromhex(depois)
        if codigo.count(assinatura) != total:
            return None
        for endereco, valor in ((original, de), (destino, para)):
            pos = endereco - rdata
            esperado = P(formato, valor)
            if pos < 0 or dados[pos:pos + len(esperado)] != esperado:
                return None
        for ocorrencia in re.finditer(re.escape(assinatura), codigo):
            pos = inicio + ocorrencia.start() + len(prefixo)
            alterado[pos:pos + 4] = P('<I', destino)

    for trecho, limites in limites_pop:
        assinatura = bytes.fromhex(trecho)
        if codigo.count(assinatura) != 1:
            return None
        pos = inicio + codigo.index(assinatura)
        for offset, limite in limites:
            alterado[pos + offset] = limite
    return bytes(alterado)

def executavel(streaming, pasta=b'GTA Brasilia User Files', conjuntos=POPULACAO):
    """Devolve o executável pronto e indica se recebeu o remendo de população. Sem streaming, a memória fica como está."""
    x = open(f'{SA}/{exe(SA)}', 'rb').read(); a = b'GTA San Andreas User Files'
    if a not in x: raise Erro('Este executável do GTA não é compatível (pasta de usuário não encontrada).')
    x = x.replace(a, pasta.ljust(len(a), b'\0'))
    # Mouse: ao entrar e sair do menu em tela cheia, o jogo destrói e recria o mouse do DirectInput. No Windows atual o
    # registro do novo se perde e a câmera e os cliques param. Os 3 trechos são pulados (je -> jmp): vale o mouse da abertura.
    alvo = lambda m, g: m.end(g) + struct.unpack('<i', m[g])[0]
    m = list(re.finditer(rb'\x84\xc0(\x74).\xe8(....)(?:\x6a[\x00\x01]|[\x50-\x57])\xe8(....)\x83\xc4\x04', x, re.S))
    if len(m) == 3 and len({(alvo(q, 2), alvo(q, 3)) for q in m}) == 1:
        b = bytearray(x)
        for q in m: b[q.start(1)] = 0xEB
        x = bytes(b)
    else:
        print('  aviso: correção do mouse não aplicada (executável diferente do testado)')
    # Memória: depois de ler o stream.ini, o CStreaming::Init2 volta o limite para 50 MB (e os veículos para 22). Com o mapa residente,
    # que passa disso, o motor descarta cada modelo de carro assim que ele chega.
    m = streaming and list(re.finditer(rb'\xc7\x05....(\x00\x00\x20\x03)\xc7\x05....\x16\x00\x00\x00', x, re.S))
    if m is None: pass  # quem ajusta é o limit adjuster
    elif len(m) == 1: x = x[:m[0].start(1)] + P('<I', MEMORIA[streaming] * 1024) + x[m[0].end(1):]
    else: print('  aviso: limite de memória do streaming não ajustado (executável diferente do testado)')
    try:
        populacao = remenda_populacao(x, conjuntos)
    except struct.error:
        populacao = None
    if populacao is None:
        print('  aviso: ajustes de trânsito e pedestres não aplicados (assinaturas diferentes das testadas)')
        return x, False
    return populacao, True

def copia(streaming):
    fs = [os.path.relpath(os.path.join(r, f), SA) for r, _, q in os.walk(SA) for f in q]
    tam = {f: os.path.getsize(os.path.join(SA, f)) for f in fs}
    falta = [f for f in fs if not os.path.exists(os.path.join(DST, f)) or os.path.getsize(os.path.join(DST, f)) != tam[f]]
    total = sum(tam[f] for f in falta); base = DST
    while not os.path.isdir(base): base = os.path.dirname(base)
    if shutil.disk_usage(base).free < total + 5e8: raise Erro(f'Espaço insuficiente: são necessários {(total + 5e8) / 1e9:.1f} GB livres em {base}.')
    os.makedirs(DST, exist_ok=True); grava(MARCA, json.dumps({'estado': 'instalando', 'streaming': streaming}).encode()); feito = 0; pct = -1
    for f in falta:
        d = os.path.join(DST, f); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(os.path.join(SA, f), d); os.chmod(d, 0o666)
        feito += tam[f]; n = int(feito * 10 / max(total, 1))
        if n != pct: pct = n; print(f'  copiando o jogo: {n * 10}%', flush=True)

def xinput():
    """O jogo da Steam precisa do XInput 1.3 (DirectX, 32 bits), que nem todo Windows tem."""
    w = os.environ.get('SystemRoot', 'C:/Windows')
    if any(os.path.exists(p) for p in (f'{w}/SysWOW64/xinput1_3.dll', f'{DST}/xinput1_3.dll')): return
    if b'xinput1_3.dll' not in open(f'{SA}/{exe(SA)}', 'rb').read().lower(): return
    for s in steam():
        c = os.path.join(s, 'steamapps', 'common', 'Steamworks Shared', '_CommonRedist', 'DirectX', 'Jun2010', 'APR2007_xinput_x86.cab')
        if os.path.exists(c): subprocess.run([f'{w}/System32/expand.exe', '-F:xinput1_3.dll', c, DST], stdout=subprocess.DEVNULL)
        if os.path.exists(f'{DST}/xinput1_3.dll'): print('  xinput1_3.dll copiada dos redistribuíveis da Steam'); return
    print('\nATENÇÃO: falta o DirectX de junho de 2010 (xinput1_3.dll). Sem ele o jogo não abre.\nBaixe da Microsoft: https://www.microsoft.com/download/details.aspx?id=8109\n')

def main():
    global SA, DST, info
    a = argparse.ArgumentParser(description='Instala Brasília numa cópia do GTA San Andreas.')
    a.add_argument('--jogo'); a.add_argument('--destino'); a.add_argument('--script', action='store_true'); a.add_argument('--passeio', action='store_true')
    a.add_argument('--streaming', choices=('residente', 'normal'), help='modo de carregamento do mapa (padrão em instalação nova: residente)')
    a = a.parse_args()
    if not MOD: raise Erro('Arquivos do mapa não encontrados. Baixe o pacote pronto na página de Releases ou gere o mapa (veja CONTRIBUTING.md).')
    info = json.load(open(MOD + 'info.json')); SA = a.jogo
    if not SA:
        SA = next((p for s in steam() for p in [os.path.join(s, 'steamapps', 'common', 'Grand Theft Auto San Andreas')] if exe(p)), None)
        print('GTA San Andreas encontrado em:', SA) if SA else None
        SA = SA or pergunta('Não achei o jogo. Cole a pasta onde está o gta_sa.exe ou gta-sa.exe: ')
    SA = os.path.realpath(SA)
    if not exe(SA) or not os.path.isfile(SA + '/models/gta3.img'): raise Erro(f'Não há um GTA San Andreas clássico em {SA}. A Definitive Edition não serve.')
    if os.path.exists(f'{SA}/{MARCA}') or os.path.exists(SA + '/models/brasilia.img'): raise Erro('Essa pasta já é uma cópia com Brasília. Informe o jogo original.')
    DST = a.destino
    if not DST:
        p = os.path.join(R if AQUI.endswith('conversor') else AQUI, 'GTA Brasilia'); DST = pergunta(f'Onde instalar a cópia com Brasília? [Enter = {p}]: ') or p
    DST = os.path.realpath(DST); x, y = SA.lower() + os.sep, DST.lower() + os.sep
    if x.startswith(y) or y.startswith(x) or f'{os.sep}steamapps{os.sep}' in y: raise Erro('O destino precisa ser uma pasta nova, fora do jogo original e da Steam.')
    if os.path.exists(DST + '/models/ilha.img'): raise Erro('Essa pasta tem Brasília como ilha. Use instalar_ilha.py ou escolha outra pasta.')
    ja = os.path.exists(f'{DST}/{MARCA}') or os.path.exists(DST + '/models/brasilia.img')
    if os.path.isdir(DST) and os.listdir(DST) and not ja: raise Erro(f'A pasta {DST} já tem outros arquivos. Escolha uma pasta nova.')
    so = a.script or a.passeio
    if so and not ja: raise Erro('--script e --passeio só funcionam numa cópia já instalada.')
    if so and a.streaming: raise Erro('Para mudar o modo de streaming, execute o instalador sem --script ou --passeio.')
    streaming = a.streaming or (modo_instalado(DST) if ja else 'residente')
    if not so and not a.destino and not a.streaming:
        while True:
            op = pergunta(f'Carregamento do mapa: [R]esidente (512 MiB) ou [N]ormal (200 MiB) [Enter = {streaming}]: ').lower()
            if not op: break
            if op in ('r', 'residente', 'n', 'normal'):
                streaming = 'residente' if op.startswith('r') else 'normal'
                break
    print('Conferindo a versão do jogo...')
    try:
        s, g = script(a.passeio, streaming), textos()
        e, remendada = executavel(streaming)
        stream, ciclo = configuracao_populacao(streaming, remendada, so); feitos = None if so else {'bsbgta.txd': texturas(), **carros_parados()}; tabelas = None if so else soltos()
    except (AssertionError, KeyError, ValueError, IndexError, StopIteration, struct.error, FileNotFoundError) as q: raise Erro('Os arquivos deste GTA são diferentes dos esperados (outra versão ou jogo já modificado). Nada foi instalado. Detalhe: ' + repr(q))
    if not so: copia(streaming); print('Instalando Brasília...', flush=True); mapa(feitos, tabelas); xinput()
    grava('data/script/main.scm', s); grava(exe(SA), e)
    wr('stream.ini', stream); wr('data/popcycle.dat', ciclo)
    for l, b in g.items(): grava(f'text/{l}.gxt', b)
    grava(MARCA, json.dumps({'estado': 'instalado', 'versao': info.get('versao'), 'streaming': streaming}).encode())
    print(f'\nPronto! Abra {os.path.join(DST, exe(SA))} e escolha Start Game.\nO GTA original não foi alterado. Para desinstalar, apague a pasta da cópia.')
if __name__ == '__main__':
    try: main()
    except Erro as e: sys.exit(f'\nERRO: {e}')
    except PermissionError as e: sys.exit(f'\nERRO: sem permissão para gravar {e.filename}. Feche o jogo e escolha uma pasta sua.')
