"""Instala Brasília como uma ilha a leste de San Andreas, numa CÓPIA do GTA. San Andreas e as missões ficam como são.

Uso: instalar_ilha.py --jogo PASTA --fla PASTA --destino PASTA
--jogo  GTA San Andreas 1.0 US sem mods de mapa. Só é lido.
--fla   pasta com o fastman92 limit adjuster (o .asi e o .ini), as DLLs que ele pede e um carregador de ASI. Tudo o que
        houver nela vai para a cópia. Não distribuímos esses arquivos.
Só usa a biblioteca padrão do Python. Os formatos e as decisões estão em docs/ILHA.md.
"""
import argparse, json, os, re, shutil, struct, sys, zlib
import instalar as I
from instalar import Erro
P, U = struct.pack, struct.unpack_from
MUNDO = 24000              # lado do mundo, em metros; San Andreas fica nos 6.000 do meio
NA, NR = MUNDO // 750, MUNDO // 500  # blocos de rota (750 m) e de radar (500 m) por lado
PASTA = b'GTA Brasilia Ilha'  # saves e configurações próprios, em Documentos
FLA = '$fastman92limitAdjuster.asi', 'fastman92limitAdjuster_GTASA.ini'
CARREGADORES = 'vorbisHooked.dll', 'dinput8.dll', 'd3d9.dll', 'dsound.dll', 'winmm.dll', 'version.dll'

# --- rotas ------------------------------------------------------------------------------------------------------------
BLOCO_VAZIO = b'\xff' * 4 + b'FLA4' + bytes(20) + b'EOF\0'
def bloco_novo(a, dx=0, dy=0):
    """Número, no mundo grande, do bloco de rota a (0 a 63) do mapa de 6 km deslocado em dx, dy metros."""
    meio = (NA - 8) // 2
    return a % 8 + meio + dx // 750 + NA * (a // 8 + meio + dy // 750)
def fla4(d, dx=0, dy=0, dz=0):
    """Converte um nodesN.dat do jogo no formato do limit adjuster, que guarda posições de 32 bits, e o desloca em metros."""
    nos, carros, peds, trechos, ligacoes = U('<5I', d); o = 20; b = P('<4s4s5I', b'\xff' * 4, b'FLA4', nos, carros, peds, trechos, ligacoes)
    de_carro = set()  # só as ligações dos nós de carro apontam para um trecho
    curto = lambda v: P('<h', (v + 32768) % 65536 - 32768)  # o campo antigo continua lá, truncado
    for i in range(nos):
        x, y, z, h, liga, a, n, largura, faixa, fl = U('<hhhhHHHBBI', d, o + 8); o += 28; x += dx * 8; y += dy * 8; z += dz * 8
        if i < carros: de_carro.update(range(liga, liga + (fl & 15)))
        b += bytes(8) + curto(x) + curto(y) + curto(z) + P('<hHHHBBI', h, liga, bloco_novo(a, dx, dy), n, largura, faixa, fl) + P('<iiiI', x, y, z, 0)
    for _ in range(trechos):
        x, y, a, n = U('<hhHH', d, o); x += dx * 8; y += dy * 8
        b += curto(x) + curto(y) + P('<HH', bloco_novo(a, dx, dy), n) + d[o + 8:o + 14] + bytes(2) + P('<ii', x, y); o += 14
    if not ligacoes: return b + bytes(1152 if nos else 0) + b'EOF\0'
    for i in range(ligacoes): a, n = U('<HH', d, o + 4 * i); b += P('<HH', bloco_novo(a, dx, dy) if a < 64 else a, n)
    o += 4 * ligacoes; b += d[o:o + 768]; o += 768
    for i in range(ligacoes): k, = U('<H', d, o + 2 * i); b += P('<I', bloco_novo(k >> 10, dx, dy) << 16 | k & 1023 if i in de_carro else 0)
    o += 2 * ligacoes; n = ligacoes + 192
    return b + d[o:o + n] + d[o + n:o + 2 * n].ljust(n, b'\0') + b'EOF\0'
def bloqueios(b):
    """ROADBLOX.DAT com os endereços dos nós no mundo grande."""
    b = bytearray(b)
    for o in range(4, len(b) - 3, 4):
        a, = U('<H', b, o)
        if a < 64: struct.pack_into('<H', b, o, bloco_novo(a))
    return bytes(b)
def radar_novo(i): return i % 12 + NR // 2 - 6 + NR * (i // 12 + NR // 2 - 6)

# --- arquivos IMG -----------------------------------------------------------------------------------------------------
ROTA_OU_RADAR = re.compile(r'nodes\d+\.dat|radar\d+\.txd')
nome_de = lambda x: x[8:].split(b'\0')[0].decode('latin1').lower()
def indice(f): return [f.read(32) for _ in range(struct.unpack('<4sI', f.read(8))[1])]
def junta_img(origem, destino, troca, novos):
    """Copia um IMG, trocando o conteúdo dos arquivos de `troca` e acrescentando os de `novos` ([(nome, bytes)])."""
    with open(origem, 'rb') as f, open(destino, 'wb') as s:
        q = indice(f); f.seek(0, 2); fim = f.tell() // 2048; ini = min(U('<I', x)[0] for x in q); cab = (8 + 32 * (len(q) + len(novos)) + 2047) // 2048; anda = cab - ini
        ent = []; dados = []; pos = fim + anda; pronto = {}
        def poe(nome, d):
            nonlocal pos
            if d not in pronto: pronto[d] = pos, (len(d) + 2047) // 2048; dados.append(d); pos += pronto[d][1]  # os blocos vazios e o mar são um só
            ent.append(P('<IHH24s', *pronto[d], 0, nome.encode()))
        for x in q:
            o, t = U('<IH', x)
            if nome_de(x) in troca: poe(nome_de(x), troca[nome_de(x)])
            else: ent.append(P('<IH', o + anda, t) + x[6:])
        for n, d in novos: poe(n, d)
        s.write((P('<4sI', b'VER2', len(ent)) + b''.join(ent)).ljust(cab * 2048, b'\0')); f.seek(ini * 2048); shutil.copyfileobj(f, s, 1 << 22); s.seek((fim + anda) * 2048)
        for d in dados: s.write(d.ljust((len(d) + 2047) // 2048 * 2048, b'\0'))
def mundo(sa, da_ilha):
    """Rotas e radar de todo o mundo grande que não vieram com o mapa da ilha: [(nome, bytes)]."""
    with open(sa + '/models/gta3.img', 'rb') as f:
        r = {}
        for x in indice(f):
            if ROTA_OU_RADAR.fullmatch(nome_de(x)): o, t = U('<IH', x); f.seek(o * 2048); r[nome_de(x)] = f.read(t * 2048)
    rotas = {bloco_novo(a): fla4(r[f'nodes{a}.dat']) for a in range(64)}; radar = {radar_novo(i): r[f'radar{i:02d}.txd'] for i in range(144)}; mar = r['radar00.txd']  # canto noroeste do mapa: só água
    t = [(f'nodes{a}.dat', rotas.get(a, BLOCO_VAZIO)) for a in range(NA * NA)] + [(f'radar{i:02d}.txd', radar.get(i, mar)) for i in range(NR * NR)]
    return [q for q in t if q[0] not in da_ilha]

# --- textos, zonas e água ---------------------------------------------------------------------------------------------
def acrescenta_texto(g, chave, texto):
    """GXT com mais uma entrada na tabela principal. As chaves ficam em ordem de CRC32, porque o jogo faz busca binária."""
    n, = U('<I', g, 8); tab = [(g[12 + i:20 + i], U('<I', g, 20 + i)[0]) for i in range(0, n, 12)]; o = tab[0][1]
    if g[4:8] != b'TABL' or tab[0][0] != b'MAIN\0\0\0\0' or g[o:o + 4] != b'TKEY': raise ValueError('GXT diferente do esperado')
    k, = U('<I', g, o + 4); d = o + 8 + k; t, = U('<I', g, d + 4); ch = [U('<II', g, o + 8 + i) for i in range(0, k, 8)]; h = zlib.crc32(chave.encode()) ^ 0xFFFFFFFF; dados = g[d + 8:d + 8 + t]
    if any(c == h for _, c in ch): raise ValueError('a chave já existe: ' + chave)
    novos = dados + texto.encode('latin1') + b'\0'; ch = sorted(ch + [(len(dados), h)], key=lambda c: c[1]); fim = min((q for _, q in tab[1:]), default=len(g)); resto = g[fim:]
    principal = b'TKEY' + P('<I', 8 * len(ch)) + b''.join(P('<II', *c) for c in ch) + b'TDAT' + P('<I', len(novos)) + novos; principal += b'\0' * (-(o + len(principal)) % 4); anda = o + len(principal) - fim
    return g[:12] + b''.join(a + P('<I', q + anda * (i > 0)) for i, (a, q) in enumerate(tab)) + g[12 + n:o] + principal + resto
def zonas(texto, novas):
    """info.zon com as zonas da ilha antes do 'end'."""
    a, s, b = texto.rpartition('end')
    if not s: raise ValueError('info.zon diferente do esperado')
    return a + ''.join(f'{n}, 0, {x0}, {y0}, {z0}, {x1}, {y1}, {z1}, 1, {n}\n' for n, x0, y0, z0, x1, y1, z1 in novas) + s + b
def placa(x0, y0, x1, y1, z, onda):
    return '    '.join(f'{x:.1f} {y:.1f} {z:.5f} {onda}' for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))) + '  1'
def agua(texto, ilha):
    """water.dat com o mar até a borda do mundo grande, um vão no lugar da ilha, e o lago de Brasília."""
    m = MUNDO // 2; x0, y0, x1, y1 = ilha['limites']; xs = sorted({-m, -3000, 3000, x0, x1, m}); ys = sorted({-m, -3000, 3000, y0, y1, m}); r = []
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            x, y = (a + b) / 2, (c + d) / 2
            if not (abs(x) < 3000 and abs(y) < 3000 or x0 < x < x1 and y0 < y < y1): r.append(placa(a, c, b, d, 0, '0.00000 0.00000 1.00000 0.00000'))
    return texto.rstrip() + '\n' + '\n'.join(r + [placa(*ilha['lago'], '0.00000 0.00000 0.10000 0.10000')]) + '\n'

# --- limit adjuster ---------------------------------------------------------------------------------------------------
LIMITES = {'ColModels': 40000, 'rwObjectInstances': 8000, 'Matrices': 4000, 'PtrNode Singles': 400000, 'PtrNode Doubles': 32000, 'EntryInfoNodes': 4000, 'QuadTreeNodes': 2000, 'Collision links': 500,
    'Vehicles': 250, 'Objects': 700, 'Buildings': 40000, 'Dummies': 8000, 'Entity index array': 128, 'IDE Objects Type 1': 30000,
    'Paths map size': MUNDO, 'Radar map size': MUNDO, 'Water map size': MUNDO, 'Renderware world map size': MUNDO, 'World map size': MUNDO, 'World sector size': 50, 'World LOD sector size': 200,
    'Apply paths limit patch': 1, 'Enable pickup limit patch': 1, 'Water quads': 1000, 'Water vertices': 3000, 'Water quads and triangles list': 1500, 'Car generators': 2000, 'Use extended format for car generators': 1,
    'Memory available': 512, 'Visible LOD pointers': 4000, 'Visible entity pointers': 4000, 'Invisible entity pointers': 1000, 'Alpha entity list limit': 1000,
    'Apply ID limit patch': 1, 'FILE_TYPE_DFF': 30000, 'FILE_TYPE_TXD': 8000, 'FILE_TYPE_COL': 1000, 'FILE_TYPE_IPL': 1024, 'Fix crashes on newer systems': 1}
MANTEM = 'author', 'FLA main window disable code', 'Enable plugin patches', 'Enable CLEO loading', 'Enable CLEO patches'  # ficam como o jogador deixou
def ajusta_fla(texto):
    """fastman92limitAdjuster_GTASA.ini com LIMITES ligados e o resto no padrão do jogo (comentado)."""
    r = []; falta = set(LIMITES)
    for l in texto.splitlines():
        m = re.match(r'^(#?)([^;#\[=]+?)\s*=', l)
        if m and m[2] in falta: l = f'{m[2]} = {LIMITES[m[2]]}'; falta.discard(m[2])
        elif m and not m[1] and m[2] not in MANTEM: l = '#' + l
        r.append(l)
    if falta: raise Erro('Esta versão do fastman92 limit adjuster não tem as opções: ' + ', '.join(sorted(falta)) + '. Use a 7.7 ou mais nova.')
    return '\n'.join(r) + '\n'

def dependencias(x):
    """DLLs que um executável ou .asi de 32 bits importa."""
    pe, = U('<I', x, 0x3c); n, = U('<H', x, pe + 6); op = pe + 24; tab = op + U('<H', x, pe + 20)[0]; sec = [U('<4I', x, tab + 40 * i + 8) for i in range(n)]
    def onde(rva): return next(rva - v + o for t, v, m, o in sec if v <= rva < v + max(t, m))
    r = []
    for dado, passo, campo in ((1, 20, 12), (13, 32, 4)):  # importação comum e adiada
        rva, = U('<I', x, op + 96 + 8 * dado); o = rva and onde(rva)
        while rva and (nome := U('<I', x, o + campo)[0]): c = onde(nome); r.append(x[c:x.index(0, c)].decode('latin1')); o += passo
    return r
def dlls_ausentes(fla, sa):
    """O que falta para os .asi da pasta abrirem. Sem isso o jogo os ignora calado e cai ao ler o mapa."""
    w = os.environ.get('SystemRoot', 'C:/Windows'); pastas = fla, sa, w + '/SysWOW64' if os.path.isdir(w + '/SysWOW64') else w + '/System32'; r = set(); ver = [f for f in os.listdir(fla) if f.lower().endswith('.asi')]; vistos = set()
    while ver:
        f = ver.pop(); vistos.add(f.lower())
        with open(f'{fla}/{f}', 'rb') as q: nomes = dependencias(q.read())
        for d in nomes:
            if not d.lower().startswith(('api-ms-', 'ext-ms-')) and not any(os.path.isfile(f'{p}/{d}') for p in pastas): r.add(d)
            if os.path.isfile(f'{fla}/{d}') and d.lower() not in vistos: ver.append(d)
    return sorted(r)

# --- instalação -------------------------------------------------------------------------------------------------------
def lista_de_arquivos(texto, ipls):
    """gta.dat com o IMG, os modelos e as posições da ilha depois dos de San Andreas."""
    ls = texto.splitlines(); ult = max(i for i, l in enumerate(ls) if l.startswith('IDE ')); img = max(i for i, l in enumerate(ls) if l.startswith('IMG ')); r = []
    for i, l in enumerate(ls):
        r.append(l)
        if i == img: r.append('IMG MODELS\\ILHA.IMG')
        if i == ult: r.append('IDE DATA\\MAPS\\ilha\\brasilia.ide')
    return '\n'.join(r + [f'IPL DATA\\MAPS\\ilha\\{f}' for f in ipls]) + '\n'
def prepara(fla):
    """Confere tudo e monta em memória o que não é o mapa pronto. Nada é gravado aqui."""
    ilha = I.info['ilha']
    with open(I.MOD + 'ilha.img', 'rb') as f: da_ilha = {nome_de(x) for x in indice(f)}
    x, ok = I.executavel(None, PASTA, (((), I.VAGAS_1_0),))
    if not ok: raise Erro('A ilha precisa do GTA San Andreas 1.0 US. A versão da Steam tem de passar antes por um downgrade.')
    with open(f'{fla}/{FLA[1]}', encoding='latin1') as f: textos = {FLA[1]: ajusta_fla(f.read())}
    ipls = sorted(f for f in os.listdir(I.MOD + 'maps') if f.endswith('.ipl')); gxt = {}
    textos |= {'data/gta.dat': lista_de_arquivos(I.rd('data/gta.dat'), ipls), 'data/info.zon': zonas(I.rd('data/info.zon'), ilha['zonas']), **{f'data/{n}': agua(I.rd('data/' + n), ilha) for n in ('water.dat', 'water1.dat')}, **I.soltos()}
    for l in ('american', 'french', 'german', 'italian', 'spanish'):
        if not os.path.exists(f'{I.SA}/text/{l}.gxt'): continue
        with open(f'{I.SA}/text/{l}.gxt', 'rb') as f: g = f.read()
        for chave, texto in ilha['textos'].items(): g = acrescenta_texto(g, chave, texto)
        gxt[f'text/{l}.gxt'] = g
    with open(I.SA + '/data/Paths/ROADBLOX.DAT', 'rb') as f: gxt['data/Paths/ROADBLOX.DAT'] = bloqueios(f.read())
    return {**gxt, I.exe(I.SA): x}, textos, {'bsbgta.txd': I.texturas(), **I.carros_parados()}, mundo(I.SA, da_ilha)
def tira_rotas():
    """Tira do índice do gta3.img da cópia as rotas e o radar de 6 km, trocados pelos do mundo grande. Lê do original: serve para reinstalar."""
    with open(I.SA + '/models/gta3.img', 'rb') as f: q = indice(f)
    fica = [x for x in q if not ROTA_OU_RADAR.fullmatch(nome_de(x))]
    with open(I.DST + '/models/gta3.img', 'r+b') as f: f.write((P('<4sI', b'VER2', len(fica)) + b''.join(fica)).ljust(8 + 32 * len(q), b'\0'))
def main():
    a = argparse.ArgumentParser(description='Instala Brasília como ilha numa cópia do GTA San Andreas 1.0.')
    for n, t in (('jogo', 'pasta do GTA San Andreas 1.0 US'), ('fla', 'pasta com o fastman92 limit adjuster e o carregador de ASI'), ('destino', 'pasta nova para a cópia')): a.add_argument('--' + n, help=t)
    a = a.parse_args(); I.MOD = next((p for p in (I.AQUI + '/mod-ilha/', I.R + '/build/mod-ilha/') if os.path.exists(p + 'info.json')), None)
    if not I.MOD: raise Erro('Mapa da ilha não encontrado. Rode conversor/ilha.py (veja docs/ILHA.md).')
    with open(I.MOD + 'info.json', encoding='utf-8') as f: I.info = json.load(f)
    I.SA = os.path.realpath(a.jogo or I.pergunta('Pasta do GTA San Andreas 1.0 US: ')); fla = os.path.realpath(a.fla or I.pergunta('Pasta do fastman92 limit adjuster: '))
    if not I.exe(I.SA) or not os.path.isfile(I.SA + '/models/gta3.img'): raise Erro(f'Não há um GTA San Andreas clássico em {I.SA}.')
    if any(os.path.exists(f'{I.SA}/{p}') for p in (I.MARCA, 'models/brasilia.img', 'models/ilha.img')): raise Erro('Essa pasta já é uma cópia com Brasília. Informe o jogo original.')
    if falta := [f for f in FLA if not os.path.isfile(f'{fla}/{f}')]: raise Erro(f'Faltam em {fla}: ' + ', '.join(falta))
    if falta := dlls_ausentes(fla, I.SA): raise Erro(f'O limit adjuster não abre sem estas DLLs. Ponha-as em {fla}: ' + ', '.join(falta))
    if not any(os.path.isfile(f'{p}/{c}') for p in (fla, I.SA) for c in CARREGADORES): raise Erro('Falta um carregador de ASI, o arquivo que faz o jogo abrir o limit adjuster.')
    I.DST = os.path.realpath(a.destino or I.pergunta('Pasta nova para a cópia: ')); x, y = I.SA.lower() + os.sep, I.DST.lower() + os.sep
    if x.startswith(y) or y.startswith(x) or f'{os.sep}steamapps{os.sep}' in y: raise Erro('O destino precisa ser uma pasta nova, fora do jogo original e da Steam.')
    if os.path.exists(I.DST + '/models/brasilia.img'): raise Erro('Essa pasta tem Brasília no lugar de San Andreas. Escolha outra.')
    marca = f'{I.DST}/{I.MARCA}'; ja = os.path.exists(marca) and b'"ilha"' in open(marca, 'rb').read()
    if os.path.isdir(I.DST) and os.listdir(I.DST) and not ja: raise Erro(f'A pasta {I.DST} já tem outros arquivos. Escolha uma pasta nova.')
    print('Conferindo o jogo e montando rotas, radar e carros parados...', flush=True)
    try: binarios, textos, feitos, resto = prepara(fla)
    except (AssertionError, KeyError, ValueError, IndexError, StopIteration, struct.error, FileNotFoundError) as q: raise Erro('Os arquivos deste GTA são diferentes dos esperados. Nada foi instalado. Detalhe: ' + repr(q))
    I.copia('ilha'); print('Instalando Brasília...', flush=True)
    for f in os.listdir(fla):
        if os.path.isfile(f'{fla}/{f}'): shutil.copyfile(f'{fla}/{f}', f'{I.DST}/{f}')
    if os.path.isdir(I.DST + '/data/maps/ilha'): shutil.rmtree(I.DST + '/data/maps/ilha')
    shutil.copytree(I.MOD + 'maps', I.DST + '/data/maps/ilha'); tira_rotas(); junta_img(I.MOD + 'ilha.img', I.DST + '/models/ilha.img', feitos, resto)
    for p, b in binarios.items(): I.grava(p, b)
    for p, t in textos.items(): I.wr(p, t)
    I.grava(I.MARCA, json.dumps({'estado': 'instalado', 'versao': I.info.get('versao'), 'streaming': 'ilha'}).encode())
    print(f'\nPronto! Abra {os.path.join(I.DST, I.exe(I.SA))}.\nO GTA original não foi alterado. Os saves ficam em Documentos\\{PASTA.decode()}. Para desinstalar, apague a pasta da cópia.')
if __name__ == '__main__':
    try: main()
    except Erro as e: sys.exit(f'\nERRO: {e}')
    except PermissionError as e: sys.exit(f'\nERRO: sem permissão para gravar {e.filename}. Feche o jogo e escolha uma pasta sua.')
