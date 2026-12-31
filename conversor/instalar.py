"""Instala Brasília numa CÓPIA do GTA San Andreas. O jogo original só é lido, nunca alterado.

Uso: instalar.py [--jogo PASTA] [--destino PASTA] [--streaming residente|normal] [--script] [--passeio]
Sem argumentos, procura o jogo na Steam e pergunta o que faltar. Só usa a biblioteca padrão do Python.
--script   refaz o início do jogo, textos, executável e ajustes de população numa cópia já instalada
--passeio  igual a --script, mais o passeio de teste de build/passeio.json (desenvolvimento, precisa de numpy)
"""
import argparse, json, os, re, shutil, struct, subprocess, sys, zlib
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
def texturas():
    """TXD com as texturas do próprio jogo que os prédios usam, tiradas do gta3.img de quem instala.

    Muitas vêm sem mipmaps e cintilariam nas fachadas: os níveis que faltam são feitos aqui."""
    quer = {}; r = []
    for t, n in info.get('texturas', ()): quer.setdefault(t + '.txd', set()).add(n)
    with open(f'{SA}/models/gta3.img', 'rb') as f:
        for x in [f.read(32) for _ in range(struct.unpack('<4sI', f.read(8))[1])]:
            nomes = quer.get(x[8:].split(b'\0')[0].decode('latin1').lower())
            if not nomes: continue
            o, s = struct.unpack_from('<IH', x); f.seek(o * 2048); b = f.read(s * 2048); p = 28
            while p + 12 <= len(b) and struct.unpack_from('<I', b, p)[0] == 0x15:
                fim = p + 12 + struct.unpack_from('<I', b, p + 4)[0]; c = p + 24; n = b[c + 8:c + 40].split(b'\0')[0].decode('latin1').lower(); fmt, fcc, w, h, bits, lv, tipo, fl = struct.unpack_from('<I4sHHBBBB', b, c + 72)
                if n in nomes:
                    if struct.unpack_from('<I', b, c)[0] != 9 or fcc not in (b'DXT1', b'DXT3') or w % 4 or h % 4: raise ValueError('formato da textura ' + n)
                    nomes.discard(n); q = c + 88; niveis = []
                    for _ in range(lv): k = struct.unpack_from('<I', b, q)[0]; niveis.append(b[q + 4:q + 4 + k]); q += 4 + k
                    if lv == 1:
                        im = abre_dxt(niveis[0], w, h, fcc == b'DXT3')
                        while min(len(im), len(im[0])) > 4:
                            im = [[tuple(sum(v) // 4 for v in zip(l[i], l[i + 1], m[i], m[i + 1])) for i in range(0, len(l), 2)] for l, m in zip(im[::2], im[1::2])]; niveis.append(fecha_dxt(im, fcc == b'DXT3'))
                    niveis = [v for v in niveis if v]; d = P('<II', 9, 0x1106) + n.encode().ljust(32, b'\0') + b'\0' * 32 + P('<I4sHHBBBB', fmt | 0x8000, fcc, w, h, bits, len(niveis), tipo, fl) + b''.join(P('<I', len(v)) + v for v in niveis)
                    r.append(P('<III', 0x15, len(d) + 24, 0x1803FFFF) + P('<III', 1, len(d), 0x1803FFFF) + d + P('<III', 3, 0, 0x1803FFFF))
                p = fim
    falta = sorted(n for v in quer.values() for n in v)
    if falta: raise ValueError('texturas ausentes no jogo: ' + ', '.join(falta))
    d = P('<III', 1, 4, 0x1803FFFF) + P('<HH', len(r), 2) + b''.join(r) + P('<III', 3, 0, 0x1803FFFF); return P('<III', 0x16, len(d), 0x1803FFFF) + d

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

def mapa(txd):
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
    # as árvores do jogo somem a 150 m: na cópia, as usadas em Brasília vão até onde começa o desenho distante
    usadas = set(info['arvores']); veg = []
    for l in rd('data/maps/generic/vegepart.IDE').splitlines():
        c = l.split(',')
        if len(c) == 5 and c[0].strip().isdigit() and int(c[0]) in usadas: c[3] = f' {info["vista"]}'; l = ','.join(c)
        veg.append(l)
    wr('data/maps/generic/vegepart.IDE', '\n'.join(veg) + '\n')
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
    shutil.copyfile(MOD + 'brasilia.img', f'{DST}/models/brasilia.img')
    with open(f'{DST}/models/brasilia.img', 'r+b') as f:  # as texturas do jogo entram no fim, no lugar do TXD vazio que o mapa traz
        n = struct.unpack('<4sI', f.read(8))[1]; k = next((i for i in range(n) if f.read(32)[8:].split(b'\0')[0] == b'bsbgta.txd'), None)
        if k is not None: s = (len(txd) + 2047) // 2048; f.seek(0, 2); o = f.tell(); f.write(txd.ljust(s * 2048, b'\0')); f.seek(8 + 32 * k); f.write(P('<IH', o // 2048, s))
    # 4) água: Lago Paranoá e a borda do mapa no mesmo nível
    q = lambda x0, y0, x1, y1: '    '.join(f'{x:.1f} {y:.1f} -0.80000 0.00000 0.00000 0.10000 0.10000' for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))) + '  1'
    w = 'processed\n' + '\n'.join(q(*r) for r in ((1450, -900, 2600, 2300), (2600, -3000, 3000, 3000), (-3000, -3000, -2500, 3000), (-2500, 2300, 2600, 3000), (-2500, -3000, 2600, -2300))) + '\n'
    wr('data/water.dat', w); wr('data/water1.dat', w)
    # 5) céu e horizonte
    for n in ('timecyc.dat', 'timecycp.dat'): wr('data/' + n, ceu(rd('data/' + n)))

def configuracao_populacao(streaming, remendada, so_script):
    original = rd('stream.ini')
    vehicles = re.compile(r'(?mi)^([ \t]*vehicles[ \t]+)(\d+)')
    memoria = 524288 if streaming == 'residente' else 204800
    stream = re.sub(r'(?m)^(memory|devkit_memory)[ \t]+\d+',
                    lambda m: f'{m[1]} {memoria}', original)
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
    ids = list(info['arvores'])
    with open(MOD + 'maps/brasilia.ide', encoding='latin1') as f:
        objetos = False
        for linha in f:
            linha = linha.split('#', 1)[0].strip()
            if linha == 'objs': objetos = True
            elif linha == 'end': objetos = False
            elif objetos and linha and linha.split(',')[1].strip()[:3] != 'bsd': ids.append(int(linha.split(',', 1)[0]))  # o relevo fino carrega por distância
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
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: faixa dos carros de vaga.
    ('b301 d9053cc5bf00 dc0d', 0x8A1B18, 'd945f0 d8d1 dfe0 f6', 1, 0x8A2428, '<d', 160.0, 300.0),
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
    # CCarGenerator::CheckIfWithinRangeOfAnyPlayers: faixa dos carros de vaga.
    ('b301 d9051cf1b600 d80d', 0x858970, 'd95c241c d9442408', 1, 0x858FD8, '<f', 160.0, 300.0),
    # CCarCtrl::PossiblyRemoveVehicle: distância à vista, antes do fator do modelo.
    ('eb10 d9051cf1b600 d80d', 0x858F98, 'd95c2434 d905b4f9b600', 1, 0x858A4C, '<f', 170.0, 350.0),
    # CVisibilityPlugins::SetRenderWareCamera: LOD distante de veículos e LOD/fade de pedestres.
    ('d9051cf1b600 d80d', 0x858A28, 'd9c0 dec9 dcc0 d9153c80c800', 1, 0x858A4C, '<f', 150.0, 350.0),
    ('d90518f1b600 d80d', 0x858B34, 'd9c0 d8c9 dcc0 d91d3480c800', 1, 0x8599D4, '<f', 60.0, 225.0),
    ('d90518f1b600 d80d', 0x858CE0, 'd9c0 d8c9 dcc0 d91d3080c800', 1, 0x859F80, '<f', 70.0, 250.0),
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
)
POPULACAO = ((DISTANCIAS_STEAM, LIMITES_STEAM), (DISTANCIAS_1_0, LIMITES_1_0))

def remenda_populacao(x):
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
    for distancias, limites in POPULACAO:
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

def executavel():
    """Devolve o executável pronto e indica se recebeu o remendo de população."""
    x = open(f'{SA}/{exe(SA)}', 'rb').read(); a = b'GTA San Andreas User Files'
    if a not in x: raise Erro('Este executável do GTA não é compatível (pasta de usuário não encontrada).')
    x = x.replace(a, b'GTA Brasilia User Files'.ljust(len(a), b'\0'))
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
    try:
        populacao = remenda_populacao(x)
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
        e, remendada = executavel()
        stream, ciclo = configuracao_populacao(streaming, remendada, so); txd = None if so else texturas()
    except (AssertionError, ValueError, struct.error, FileNotFoundError) as q: raise Erro('Os arquivos deste GTA são diferentes dos esperados (outra versão ou jogo já modificado). Nada foi instalado. Detalhe: ' + repr(q))
    if not so: copia(streaming); print('Instalando Brasília...', flush=True); mapa(txd); xinput()
    grava('data/script/main.scm', s); grava(exe(SA), e)
    wr('stream.ini', stream); wr('data/popcycle.dat', ciclo)
    for l, b in g.items(): grava(f'text/{l}.gxt', b)
    grava(MARCA, json.dumps({'estado': 'instalado', 'versao': info.get('versao'), 'streaming': streaming}).encode())
    print(f'\nPronto! Abra {os.path.join(DST, exe(SA))} e escolha Start Game.\nO GTA original não foi alterado. Para desinstalar, apague a pasta da cópia.')
if __name__ == '__main__':
    try: main()
    except Erro as e: sys.exit(f'\nERRO: {e}')
    except PermissionError as e: sys.exit(f'\nERRO: sem permissão para gravar {e.filename}. Feche o jogo e escolha uma pasta sua.')
