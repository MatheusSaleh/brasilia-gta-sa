"""build/mod-ilha -> build/modloader/Brasilia: a pasta que o jogador põe em modloader/. Nenhum arquivo do GTA entra nela.

Rode depois de ilha.py. O que depende do GTA do jogador fica como lugar vago e é montado por Brasilia.asi (plugin/brasilia.c) quando ele
abre o jogo, seguindo brasilia.dat. Veja docs/MODLOADER.md. Uso: modloader.py [--eagle] [--programa] (também compila o montador de linha de
comando). Com --eagle, a versão para o Project Eagle sai em build/modloader-eagle (docs/PROJECT-EAGLE.md)."""
import json, os, shutil, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mundo import EAGLE, MUNDO, PASTA, PRONTA
from instalar_ilha import BLOCO_VAZIO, LIMITES, NA, NR, OPCIONAIS, agua, bloco_de_mar, bloco_novo, indice, junta_img, nome_de, radar_novo
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DE = f'{R}/build/{PASTA}/'; PARA = f'{R}/build/{PRONTA}/Brasilia/'
SOLTOS = 'data/water.dat', 'data/object.dat', 'data/default.dat' if EAGLE else 'data/ROADBLOX.DAT', 'data/maps/generic/vegepart.IDE', 'data/maps/generic/dynamic.ide', 'data/maps/generic/dynamic2.ide'
# opções do limit adjuster que têm de ter exatamente este valor; nas outras, o jogador pode ter mais
EXATOS = {k for k in LIMITES if k.endswith(('map size', 'sector size')) or LIMITES[k] == 1}

def compila(saida, *opcoes):
    """32 bits, como o jogo. Precisa só do pacote ziglang do requirements.txt."""
    subprocess.run([sys.executable, '-m', 'ziglang', 'cc', '-target', 'x86-windows-gnu', '-mcpu=pentium4', '-O2', '-s', '-Wall', '-Wno-unused-function', *opcoes, '-o', saida, R + '/plugin/brasilia.c', '-luser32'], check=True)
def instrucoes(info, vagas, versao, base):
    """brasilia.dat: uma instrução por linha, com os campos separados por tabulação."""
    r = [('versao', versao), ('base', base)] + [('textura', *t) for t in info['texturas']] + [('vista', i, info['vista']) for i in info['arvores']] + [('vista', i, d) for i, d in info['vistas'].items()]
    # o mar do Eagle já vai até a borda do mundo: só se abre nele o vão da ilha. O nosso, na versão normal, já vem com o vão
    mar = agua('', info['ilha']).splitlines(); r += [('mundo', 'eagle' if EAGLE else 'sa', MUNDO)] + ([('furo', *info['ilha']['limites'])] if EAGLE else []); mar = mar[-1:] if EAGLE else mar
    r += [('cai', *q) for q in info['derruba'].items()] + [('agua', l) for l in mar if l] + [('carro', *m) for m in vagas['modelos'].items()]
    for nome, origem, carros in vagas['grupos']: r.append(('grupo', nome, *origem)); r += [('vaga', *c) for c in carros]
    return ''.join('\t'.join(map(str, l)) + '\n' for l in r + [('limite', 'opcional' if k in OPCIONAIS else 'exato' if k in EXATOS else 'minimo', k, v) for k, v in LIMITES.items()])
def pasta(versao):
    shutil.rmtree(PARA, ignore_errors=True)
    for d in ('models', 'data/maps/generic', *([] if EAGLE else ['gta3.img'])): os.makedirs(PARA + d)
    with open(DE + 'info.json', encoding='utf-8') as f: info = json.load(f)
    with open(DE + 'vagas.json', encoding='utf-8') as f: vagas = json.load(f)
    shutil.copytree(DE + 'maps', PARA + 'data/maps/ilha'); ilha = info['ilha']
    with open(PARA + 'data/maps/ilha/bsbzona.ipl', 'w') as f: f.write('zone\n' + ''.join(f'{n}, 0, {", ".join(map(str, c))}, 1, {n}\n' for n, *c in ilha['zonas']) + 'end\n')
    with open(PARA + 'brasilia.fxt', 'w', encoding='latin1') as f: f.write(''.join(f'{k} {t}\n' for k, t in ilha['textos'].items()))
    # o Mod Loader lê estas linhas de qualquer .txt da pasta e as acrescenta ao gta.dat. No Eagle o IMG entra pelo default.dat (plugin)
    ipls = sorted(f for f in os.listdir(PARA + 'data/maps/ilha') if f.endswith('.ipl'))
    with open(PARA + 'gta.dat.txt', 'w') as f: f.write('\n'.join(([] if EAGLE else ['IMG MODELS\\ILHA.IMG']) + ['IDE DATA\\MAPS\\ilha\\brasilia.ide'] + [f'IPL DATA\\MAPS\\ilha\\{p}' for p in ipls]) + '\n')
    for p in SOLTOS:
        with open(PARA + p, 'w') as f: f.write('; montado por Brasilia.asi\n')
    # rotas e radar do mundo inteiro. Os de San Andreas são lugares vagos. Os que repetem um nome do gta3.img precisam ir soltos numa pasta
    # gta3.img, porque num IMG novo vale o primeiro registrado. Com a numeração nova, esses caem todos na borda do mapa: vazio e mar
    with open(DE + 'ilha.img', 'rb') as f: tem = {nome_de(x) for x in indice(f)}
    mar = bloco_de_mar(); novos = []; mundo = [] if EAGLE else [(f'nodes{i}.dat', BLOCO_VAZIO, i, 64) for i in range(NA * NA)] + [(f'radar{i:02d}.txd', mar, i, 144) for i in range(NR * NR)]  # o Eagle já traz os dele
    # os lugares vagos ficam no fim, na ordem em que o plugin os preenche: no disco, a ordem tem de ser a do índice (instalar.junta_img)
    vagos = ['bsbgta.txd', 'bsbcar.txd'] + [g[0] + '.dff' for g in vagas['grupos']] + ([] if EAGLE else [f'nodes{bloco_novo(i)}.dat' for i in range(64)] + [f'radar{radar_novo(i):02d}.txd' for i in range(144)]); assert len(set(vagos)) == len(vagos)
    for n, d, k, do_jogo in mundo:
        if k < do_jogo:
            assert n not in tem and n not in vagos, n
            with open(PARA + 'gta3.img/' + n, 'wb') as f: f.write(d)
        elif n not in tem and n not in vagos: novos.append((n, d))
    junta_img(DE + 'ilha.img', PARA + 'models/ilha.img', {}, novos, vagos); t = os.path.getsize(PARA + 'models/ilha.img'); assert t % 2048 == 0
    with open(PARA + 'brasilia.dat', 'w', encoding='latin1') as f: f.write(instrucoes(info, vagas, versao, t // 2048))
    compila(PARA + 'Brasilia.asi', '-shared')
    for f in os.listdir(PARA):
        if f.endswith(('.lib', '.pdb')): os.remove(PARA + f)
    return PARA
if __name__ == '__main__':
    with open(R + '/VERSAO') as f: pasta(f.read().strip())
    if '--programa' in sys.argv: compila(f'{R}/build/{PRONTA}/monta.exe', '-DPROGRAMA')
    q = [os.path.join(r, f) for r, _, fs in os.walk(PARA) for f in fs]; print(f'{PARA}: {len(q)} arquivos, {sum(map(os.path.getsize, q)) / 1e6:.0f} MB')
