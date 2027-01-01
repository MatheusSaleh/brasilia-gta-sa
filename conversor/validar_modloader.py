"""Monta build/modloader/Brasilia sem abrir o jogo e confere com o que instalar_ilha.py faria. Uso: validar_modloader.py GTA_1.0_ORIGINAL

O montador é o mesmo código do plugin, compilado como programa. Trabalha numa cópia em build/modloader/conferencia; do GTA só lê."""
import collections, glob, json, os, re, shutil, struct, subprocess, sys
import instalar as I, instalar_ilha as L, modloader as M
R = M.R; C = R + '/build/modloader/conferencia'; erros = collections.defaultdict(list)
def abre(p): f = open(p, 'rb'); return f, {L.nome_de(x): struct.unpack_from('<IH', x) for x in L.indice(f)}
def pega(i, n): i[0].seek(i[1][n][0] * 2048); return i[0].read(i[1][n][1] * 2048)
def iguais(a, b):
    """Diferença só no último algarismo de float ou num tom de cor é da biblioteca de matemática, não do formato."""
    if len(a) != len(b): return False
    dif = [k for k in range(len(a)) if a[k] != b[k]]
    return all(abs(a[k] - b[k]) == 1 for k in dif) and len(dif) <= len(a) // 200
def texto(p): return [l.rstrip() for l in open(p, encoding='latin1').read().rstrip().splitlines()]
def main():
    sa = os.path.realpath(sys.argv[1]); shutil.rmtree(C, ignore_errors=True); shutil.copytree(M.PARA, C); exe = R + '/build/modloader/monta.exe'; M.compila(exe, '-DPROGRAMA')
    roda = lambda: subprocess.run([exe, C.replace('/', '\\'), sa], capture_output=True, text=True, encoding='utf-8')
    r = roda(); print(r.stdout.strip()); distribuido = os.path.getsize(M.PARA + 'models/ilha.img')
    if r.returncode or 'aviso' in r.stdout: erros['montagem'].append(r.stdout[-300:])
    # o que o instalador em Python faria
    I.MOD = M.DE; I.SA = sa; I.info = json.load(open(M.DE + 'info.json', encoding='utf-8')); feitos = {'bsbgta.txd': I.texturas(), **I.carros_parados()}
    A = abre(C + '/models/ilha.img'); D = abre(M.DE + 'ilha.img'); mundo = dict(L.mundo(sa, set(D[1]))); exatas = 0
    for n, b in {**feitos, **mundo}.items():
        solto = f'{C}/gta3.img/{n}'; a = open(solto, 'rb').read() if os.path.exists(solto) else pega(A, n); b = b.ljust(len(a) if len(a) - len(b) < 2048 else 0, b'\0')
        if a == b: exatas += 1
        elif not iguais(a, b): erros['peça diferente'].append(n)
    for n in D[1]:
        if n not in feitos and pega(A, n) != pega(D, n): erros['peça do mapa mudou'].append(n)
    with open(sa + '/models/gta3.img', 'rb') as f: do_jogo = {L.nome_de(x) for x in L.indice(f)}
    erros['nome repetido no gta3.img'] += [n for n in A[1] if n in do_jogo]; faltam = [n for n in list(D[1]) + list(mundo) if n not in A[1] and not os.path.exists(f'{C}/gta3.img/{n}')]; erros['peça ausente'] += faltam
    tabelas = {**{k.replace('data/', '', 1): v for k, v in I.soltos().items()}, 'water.dat': L.agua(I.rd('data/water.dat'), I.info['ilha'])}
    for p, t in tabelas.items():
        if texto(f'{C}/data/{p}') != [l.rstrip() for l in t.rstrip().splitlines()]: erros['tabela diferente'].append(p)
    with open(sa + '/data/Paths/ROADBLOX.DAT', 'rb') as f:
        if open(C + '/data/ROADBLOX.DAT', 'rb').read() != L.bloqueios(f.read()): erros['tabela diferente'].append('ROADBLOX.DAT')
    A[0].close(); D[0].close()
    pos = [A[1][n] for n in A[1]]; erros['índice fora da ordem do disco'] += [n for (o, t), (p, _), n in zip(pos, pos[1:], list(A[1])[1:]) if o + t != p]
    # abrir de novo não refaz; extrair o ZIP por cima refaz, sem o mapa crescer
    t = os.path.getsize(C + '/models/ilha.img')
    if 'já montado' not in roda().stdout: erros['remontou sem precisar'].append('')
    shutil.copyfile(M.PARA + 'data/object.dat', C + '/data/object.dat')
    if 'mapa montado' not in roda().stdout or os.path.getsize(C + '/models/ilha.img') != t: erros['não refez depois de extrair de novo'].append(os.path.getsize(C + '/models/ilha.img') - t)
    # nada do GTA na pasta distribuída: nenhum arquivo dela pode ser igual a um do gta3.img
    G = abre(sa + '/models/gta3.img'); B = abre(M.PARA + 'models/ilha.img'); tam = collections.defaultdict(list)
    for n, (_, k) in G[1].items(): tam[k].append(n)
    import hashlib; h = lambda b: hashlib.md5(b.rstrip(b'\0')).digest(); usados = {B[1][n][1] for n in B[1]}; do_gta = {h(pega(G, n)): n for k in usados for n in tam[k]}
    erros['arquivo do GTA na pasta'] += [n for n in B[1] if h(b := pega(B, n)) in do_gta and len(b.rstrip(b'\0')) > 40]  # os lugares vagos são TXDs sem textura, iguais a outros vazios do jogo
    print(f'{len(feitos) + len(mundo)} peças conferidas, {exatas} idênticas byte a byte; ilha.img {distribuido / 1e6:.0f} -> {t / 1e6:.0f} MB'); r = {k: (len(v), v[:3]) for k, v in erros.items() if v}; print('ERROS', len(r), r)
    G[0].close(); B[0].close(); shutil.rmtree(C); sys.exit(bool(r))
if __name__ == '__main__': main()
