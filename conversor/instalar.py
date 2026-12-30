"""Instala Brasília numa CÓPIA do GTA San Andreas. O jogo original só é lido, nunca alterado.

Uso: instalar.py [--jogo PASTA] [--destino PASTA] [--streaming residente|normal] [--script] [--passeio]
Sem argumentos, procura o jogo na Steam e pergunta o que faltar. Só usa a biblioteca padrão do Python.
--script   refaz só o início do jogo, os textos e o executável numa cópia já instalada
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

def mapa(streaming):
    # 1) mapa: sai San Andreas, entra Brasília
    drop = {d.lower() for d in info['drop']}; out = []; first = True
    for l in rd('data/gta.dat').splitlines():
        if l.startswith('IDE ') and l[4:].strip().lower() in drop: continue
        if l.startswith('IPL ') and '.zon' not in l.lower(): continue
        if l.startswith('IPL ') and 'info.zon' in l.lower(): continue
        if l.startswith('IPL ') and first: out.append('IDE DATA\\MAPS\\brasilia.IDE'); first = False
        out.append(l)
        if l.startswith('IMG ') and 'CUTSCENE' in l: out.append('IMG MODELS\\BRASILIA.IMG')
    out += [f'IPL DATA\\MAPS\\brasilia{i}.IPL' for i in range(info['nipl'])]; wr('data/gta.dat', '\n'.join(out) + '\n')
    for f in os.listdir(MOD + 'maps'): shutil.copy(MOD + 'maps/' + f, f'{DST}/data/maps/{f}')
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
    # 4) água: Lago Paranoá e a borda do mapa no mesmo nível
    q = lambda x0, y0, x1, y1: '    '.join(f'{x:.1f} {y:.1f} -0.80000 0.00000 0.00000 0.10000 0.10000' for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))) + '  1'
    w = 'processed\n' + '\n'.join(q(*r) for r in ((1450, -900, 2600, 2300), (2600, -3000, 3000, 3000), (-3000, -3000, -2500, 3000), (-2500, 2300, 2600, 3000), (-2500, -3000, 2600, -2300))) + '\n'
    wr('data/water.dat', w); wr('data/water1.dat', w)
    # 5) horizonte mais longe e mais memória de streaming
    for n in ('timecyc.dat', 'timecycp.dat'):
        o = []
        for l in rd('data/' + n).splitlines():
            t = l.split()
            if len(t) > 40 and not l.startswith('/'): t[27] = f'{max(float(t[27]) * 1.6, 900):.2f}'; l = ' '.join(t)
            o.append(l)
        wr('data/' + n, '\n'.join(o) + '\n')
    memoria = 409600 if streaming == 'residente' else 204800
    wr('stream.ini', re.sub(r'(?m)^(memory|devkit_memory)[ \t]+\d+',
                            lambda m: f'{m[1]} {memoria}', rd('stream.ini')))

def pre_carregar_modelos():
    """Pede os DFFs do IDE em lotes. O script principal fica ativo e nunca os libera."""
    ids = []
    with open(MOD + 'maps/brasilia.ide', encoding='latin1') as f:
        objetos = False
        for linha in f:
            linha = linha.split('#', 1)[0].strip()
            if linha == 'objs': objetos = True
            elif linha == 'end': objetos = False
            elif objetos and linha: ids.append(int(linha.split(',', 1)[0]))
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

def executavel():
    """Pasta de usuário própria (não toca nos saves e configurações do GTA original) e correção do mouse."""
    x = open(f'{SA}/{exe(SA)}', 'rb').read(); a = b'GTA San Andreas User Files'
    if a not in x: raise Erro('Este executável do GTA não é compatível (pasta de usuário não encontrada).')
    x = x.replace(a, b'GTA Brasilia User Files'.ljust(len(a), b'\0'))
    # Mouse: ao entrar e sair do menu em tela cheia, o jogo destrói e recria o mouse do DirectInput. No Windows atual o
    # registro do novo se perde e a câmera e os cliques param. Os 3 trechos são pulados (je -> jmp): vale o mouse da abertura.
    alvo = lambda m, g: m.end(g) + struct.unpack('<i', m[g])[0]
    m = list(re.finditer(rb'\x84\xc0(\x74).\xe8(....)(?:\x6a[\x00\x01]|[\x50-\x57])\xe8(....)\x83\xc4\x04', x, re.S))
    if len(m) != 3 or len({(alvo(q, 2), alvo(q, 3)) for q in m}) != 1: print('  aviso: correção do mouse não aplicada (executável diferente do testado)'); return x
    b = bytearray(x)
    for q in m: b[q.start(1)] = 0xEB
    return bytes(b)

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
            op = pergunta(f'Carregamento do mapa: [R]esidente (400 MiB) ou [N]ormal (200 MiB) [Enter = {streaming}]: ').lower()
            if not op: break
            if op in ('r', 'residente', 'n', 'normal'):
                streaming = 'residente' if op.startswith('r') else 'normal'
                break
    print('Conferindo a versão do jogo...')
    try: s, g, e = script(a.passeio, streaming), textos(), executavel()  # tudo em memória: se a versão não servir, nada é copiado
    except (AssertionError, ValueError, struct.error, FileNotFoundError) as q: raise Erro('Os arquivos deste GTA são diferentes dos esperados (outra versão ou jogo já modificado). Nada foi instalado. Detalhe: ' + repr(q))
    if not so: copia(streaming); print('Instalando Brasília...', flush=True); mapa(streaming); xinput()
    grava('data/script/main.scm', s); grava(exe(SA), e)
    for l, b in g.items(): grava(f'text/{l}.gxt', b)
    grava(MARCA, json.dumps({'estado': 'instalado', 'versao': info.get('versao'), 'streaming': streaming}).encode())
    print(f'\nPronto! Abra {os.path.join(DST, exe(SA))} e escolha Start Game.\nO GTA original não foi alterado. Para desinstalar, apague a pasta da cópia.')
if __name__ == '__main__':
    try: main()
    except Erro as e: sys.exit(f'\nERRO: {e}')
    except PermissionError as e: sys.exit(f'\nERRO: sem permissão para gravar {e.filename}. Feche o jogo e escolha uma pasta sua.')
