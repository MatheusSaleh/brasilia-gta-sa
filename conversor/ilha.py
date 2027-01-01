"""build/mod -> build/mod-ilha: a mesma Brasília, deslocada para uma ilha a leste de San Andreas, com costa, radar e rotas do mundo grande.

Rode depois de converter.py. Não lê arquivos do GTA: o que vem do jogo é montado na instalação (instalar_ilha.py). Veja docs/ILHA.md."""
import json, os, re, shutil, struct, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import costa, radar, rw
from instalar_ilha import MAR, MUNDO, NR, ROTA_OU_RADAR, bloco_novo, fla4, indice, nome_de
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DE = R + '/build/mod/'; PARA = R + '/build/mod-ilha/'; U = struct.unpack_from
DX, DY, DZ = 6750, -750, 4  # múltiplos de 750, o lado do bloco de rota. A cidade tem chão a -1 m, e o mar do GTA fica em 0: daí os 4 m
ID0 = 20000                 # San Andreas usa ids abaixo de 20000
LAGO = 1450, -900, 2600, 2300, -.8      # coordenadas da cidade, como em instalar.mapa
ZONA = -2700, -2500, -100, 2800, 2500, 900
AVIAO = 593  # Dodo
# aviões para ir e voltar: (x, y, z, rumo em graus), no mundo. O jogo tem um Dodo no aeroporto de Los Santos, mas sem prioridade: nem sempre aparece
AVIOES = (1890., -2430., 14.2, 180), (-690. + DX, -2170. + DY, 12.4 + DZ, 270)

def ilha():
    assert not (DX % 750 or DY % 750); shutil.rmtree(PARA, ignore_errors=True); os.makedirs(PARA + 'maps'); novo = {}; ide = []; s = None
    for l in open(DE + 'maps/brasilia.ide', encoding='latin1').read().splitlines():
        c = l.split(',')
        if l in ('objs', 'txdp', 'end'): s = l
        elif s == 'objs': novo[int(c[0])] = ID0 + len(novo); l = ','.join([str(novo[int(c[0])]), *c[1:]])
        ide.append(l)
    por_nome = {c[1].strip().lower(): int(c[0]) for c in (l.split(',') for l in ide) if c[0].isdigit()}
    def id_de(i, nome=''): return por_nome.get(nome.strip().lower(), novo.get(i, i))  # modelos do próprio jogo mantêm o id
    files, linhas, pedacos = costa.gera(R, ID0 + len(novo), -DZ); fim = ide.index('end'); ide[fim:fim] = linhas; open(PARA + 'maps/brasilia.ide', 'w').write('\n'.join(ide) + '\n')
    lugar = lambda o: ', '.join(f'{float(a) + b:.3f}' for a, b in zip(o, (DX, DY, DZ)))
    longe = [f'{b}, csl{k:03d}, 0, {lugar(o)}, 0, 0, 0, 1, -1' for _, b, k, o in pedacos]; perto = [f'{a}, cst{k:03d}, 0, {lugar(o)}, 0, 0, 0, 1, {len(pedacos) + k}' for a, _, k, o in pedacos]
    open(PARA + 'maps/bsbcosta.ipl', 'w').write('inst\n' + '\n'.join(perto + longe) + '\nend\n')
    open(PARA + 'maps/bsbvoo.ipl', 'w').write('cars\n' + '\n'.join(f'{x}, {y}, {z}, {np.radians(g):.4f}, {AVIAO}, -1, -1, 1, 0, 0, 0, 10000' for x, y, z, g in AVIOES) + '\nend\n')
    origem = {}; n = dict(texto=0, binárias=0, carros=0, muro=0)
    for f in sorted(os.listdir(DE + 'maps')):
        if not f.endswith('.ipl'): continue
        r = []
        for l in open(DE + 'maps/' + f, encoding='latin1').read().splitlines():
            c = [x.strip() for x in l.split(',')]
            if len(c) == 11: origem[c[1]] = np.array([float(x) for x in c[3:6]]); l = f'{id_de(int(c[0]), c[1])}, {c[1]}, {c[2]}, {lugar(c[3:6])}, ' + ', '.join(c[6:]); n['texto'] += 1
            r.append(l)
        open(PARA + 'maps/' + f, 'w').write('\n'.join(r) + '\n')
    with open(DE + 'brasilia.img', 'rb') as f:
        for x in indice(f):
            nome = nome_de(x); o, t = U('<IH', x); f.seek(o * 2048); b = f.read(t * 2048)
            if m := re.fullmatch(r'nodes(\d+)\.dat', nome): nome = f'nodes{bloco_novo(int(m[1]), DX, DY)}.dat'; b = fla4(b, DX, DY, DZ)
            elif ROTA_OU_RADAR.fullmatch(nome): continue
            elif nome.endswith('.ipl'):
                b = bytearray(b); q, = U('<I', b, 4); g, = U('<I', b, 0x14); a, = U('<I', b, 0x1c); e, = U('<I', b, 0x3c); n['binárias'] += q; n['carros'] += g
                for p in [a + 40 * i for i in range(q)] + [e + 48 * i for i in range(g)]: struct.pack_into('<3f', b, p, *(v + w for v, w in zip(U('<3f', b, p), (DX, DY, DZ))))
                for i in range(q): struct.pack_into('<i', b, a + 40 * i + 28, id_de(U('<i', b, a + 40 * i + 28)[0]))
            elif nome.endswith('.col'):
                b, k = costa.tira_muro(b, origem); n['muro'] += k; b = bytearray(b); i = 0
                while b[i:i + 3] == b'COL': struct.pack_into('<H', b, i + 30, id_de(U('<H', b, i + 30)[0], bytes(b[i + 8:i + 30]).split(b'\0')[0].decode('latin1'))); i += 8 + U('<I', b, i + 4)[0]
            files.append((nome, bytes(b)))
    files += mapa_do_radar(); rw.write_img(PARA + 'ilha.img', files); shutil.copyfile(DE + 'vagas.json', PARA + 'vagas.json')
    info = json.load(open(DE + 'info.json')); info.update(patrimonio=[], objs=len(novo) + len(linhas),  # sem o contador de danos: ele mora no main.scm, que a ilha não muda
        ilha=dict(deslocamento=(DX, DY, DZ), limites=(DX - 2500, DY - 2300, DX + 2600, DY + 2300), lago=(LAGO[0] + DX, LAGO[1] + DY, LAGO[2] + DX, LAGO[3] + DY, LAGO[4] + DZ),
                  zonas=[('BRASIL', ZONA[0] + DX, ZONA[1] + DY, ZONA[2], ZONA[3] + DX, ZONA[4] + DY, ZONA[5])], textos={'BRASIL': 'Brasilia'}))
    json.dump(info, open(PARA + 'info.json', 'w'), indent=1)
    print(f'{len(novo)} modelos nos ids {ID0} a {ID0 + len(novo) - 1}, {len(linhas)} da costa; instâncias em texto {n["texto"]}, binárias {n["binárias"]}; {n["carros"]} vagas; {n["muro"]} faces do muro retiradas; ilha.img {len(files)} arquivos, {os.path.getsize(PARA + "ilha.img") // 2**20} MiB')
def mapa_do_radar():
    """Os blocos de radar da ilha. O desenho da cidade não casa com a grade de 500 m do mundo, então entra numa folha maior, recuado."""
    im = np.array(radar.draw().convert('RGB')); mar = (im == im[2, 2]).all(-1); im[mar] = MAR; T = im.shape[0] // 12  # a água na cor do mar de San Andreas, para não haver emenda
    y, x = (np.flatnonzero(~mar.all(e)) for e in (1, 0))  # a moldura de um ponto é o muro invisível do limite, que a ilha não tem
    im[y[0]] = im[y[0] + 1]; im[y[-1]] = im[y[-1] - 1]; im[:, x[0]] = im[:, x[0] + 1]; im[:, x[-1]] = im[:, x[-1] - 1]; im = Image.fromarray(im)
    oeste, norte = DX - 3000 + MUNDO // 2, MUNDO // 2 - (DY + 3000); folha = Image.new('RGB', (T * 13, T * 13), im.getpixel((2, 2))); folha.paste(im, (oeste % 500 * T // 500, norte % 500 * T // 500))
    return [(f'radar{oeste // 500 + i + NR * (norte // 500 + j):02d}.txd', rw.txd([rw.tex_native('radar', folha.crop((i * T, j * T, i * T + T, j * T + T)), False)])) for j in range(13) for i in range(13)]
if __name__ == '__main__': ilha()
