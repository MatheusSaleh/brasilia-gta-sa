"""Procura batidas sem causa visível dentro do jogo. Só para desenvolvimento (precisa de numpy).

Uso: python -X utf8 conversor/batidas.py <modo> <pasta do GTA original> <pasta da cópia>
instalar   põe na cópia um script que publica a posição do jogador na memória (instalar.py --script tira)
registrar  com o jogo aberto, anota as batidas enquanto alguém dirige; Ctrl+C termina
volta      com o jogo aberto, dirige sozinho pelos TRAJETOS e anota as batidas; aceita nomes (volta ... Eixão W3) ou uma lista em build/volta.json
mapa       desenha a colisão sobre o radar, com recorte opcional xmin ymin xmax ymax em metros
ponto      lista a colisão perto das coordenadas x y z
"""
import ctypes, json, math, os, struct, sys, time
from ctypes import wintypes as wt
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); import instalar, rotas
P = struct.pack; R = rotas.R; G0 = 4000  # variáveis globais livres do main.scm: o script original não roda
CAMPOS = ('quadro', 'x', 'y', 'z', 'vel', 'rumo', 'vida', 'carro', 'cmd', 'tx', 'ty', 'tz', 'trumo', 'empurra', 'gira', 'ref', 'arfa', 'rola')
INT = {'quadro', 'vida', 'carro', 'cmd', 'ref'}; V = {n: G0 + 4 * i for i, n in enumerate(CAMPOS)}
# (nome, x0, y0, x1, y1, m/s), sempre pela direita. 'meio-fio' anda com duas rodas na calçada
TRAJETOS = [('Eixo Monumental sul', -2450, -147, 1367, -147, 35), ('Eixo Monumental norte', 1367, 147, -2450, 147, 35), ('meio-fio sul', 20, -153.4, 640, -153.4, 20), ('meio-fio norte', 640, 153.4, 20, 153.4, 20),
    ('meio-fio sul, controle gramado', 820, -153.4, 885, -153.4, 20),
    ('Eixão para o norte', -1054, -2240, -1054, 2240, 25), ('Eixão para o sul', -1066, 2240, -1066, -2240, 25),
    ('W3 Sul', -1926, -165, -1926, -2240, 35), ('W3 Norte', -1914, 740, -1914, 2240, 35), ('L2 Sul', -406, -170, -406, -1680, 35), ('L2 Norte', -394, 170, -394, 2240, 35),
    ('superquadra norte, acesso', -1437, 812, -1437, 1180, 14), ('superquadra norte, interna', -1510, 1187, -1370, 1187, 14), ('superquadra sul, acesso', -1443, -812, -1443, -1180, 14), ('superquadra sul, interna', -1370, -1187, -1510, -1187, 14)]

def script(volta):
    """Laço do script: a cada quadro publica o estado e obedece aos comandos do programa."""
    b = instalar.script(streaming=instalar.modo_instalado(instalar.DST)); i = b.index(bytes.fromhex('010005fa00020001'), instalar_A0); base = struct.unpack_from('<i', b, i + 8)[0]; assert base == i
    O = lambda v: P('<H', v); I8 = lambda v: b'\x04' + P('<b', v); I16 = lambda v: b'\x05' + P('<h', v); F = lambda *v: b''.join(b'\x06' + P('<f', x) for x in v)
    g = lambda *n: b''.join(b'\x02' + P('<H', V[x]) for x in n); PL = bytes.fromhex('020c00'); J = lambda op, a: O(op) + b'\x01' + P('<i', a); C = g('ref'); s = b''
    if volta:
        x, y, z = instalar.info['spawn2']
        s += O(0x1EB) + F(0) + O(0x3DE) + F(0) + O(0xC0) + I8(12) + I8(0) + O(0x247) + I16(426) + O(0x38B) + O(0xA5) + I16(426) + F(x, y, z + 1) + C + O(0x36A) + PL + C + O(0x373)
    laco = base + len(s); s += O(1) + I8(0) + O(8) + g('quadro') + I8(1) + O(0xD6) + I8(0) + O(0xDF) + PL
    k = len(s); s += J(0x4D, 0)
    s += O(0x3C0) + PL + C + O(0xAA) + C + g('x', 'y', 'z') + O(0x2E3) + C + g('vel') + O(0x174) + C + g('rumo') + O(0x227) + C + g('vida') + O(0x77D) + C + g('arfa') + O(0x6BE) + C + g('rola') + O(4) + g('carro') + I8(1)
    def se(cond, corpo): nonlocal s; s += O(0xD6) + I8(0) + cond; s += J(0x4D, base + len(s) + 7 + len(corpo)) + corpo
    se(O(0x38) + g('cmd') + I8(1), O(0x3CB) + g('tx', 'ty', 'tz') + O(0xAB) + C + g('tx', 'ty', 'tz') + O(0x175) + C + g('trumo') + O(0x224) + C + I16(1000) + O(0xA30) + C + O(0x373) + O(4) + g('cmd') + I8(0))
    se(O(0x20) + g('empurra') + F(0), O(0x4BA) + C + g('empurra') + O(0x7DA) + C + F(0, 0) + g('gira') + O(5) + g('empurra') + F(0))
    s += J(2, laco); s = s[:k + 3] + P('<i', base + len(s)) + s[k + 7:]
    s += O(0xA0) + PL + g('x', 'y', 'z') + O(4) + g('carro') + I8(0) + J(2, laco)
    return b[:base] + s + b[base + len(s):]
instalar_A0 = 55976

class Jogo:
    """Lê e escreve as variáveis globais do script no processo do jogo."""
    def __init__(s, scm):
        k = s.k = ctypes.WinDLL('kernel32', use_last_error=True); k.OpenProcess.restype = wt.HANDLE; vp = ctypes.c_void_p
        k.ReadProcessMemory.argtypes = k.WriteProcessMemory.argtypes = [wt.HANDLE, vp, vp, ctypes.c_size_t, vp]
        class MBI(ctypes.Structure): _fields_ = [('base', vp), ('ab', vp), ('ap', wt.DWORD), ('part', wt.WORD), ('tam', ctypes.c_size_t), ('estado', wt.DWORD), ('prot', wt.DWORD), ('tipo', wt.DWORD)]
        k.VirtualQueryEx.argtypes = [wt.HANDLE, vp, vp, ctypes.c_size_t]
        import subprocess
        pid = [int(l.split('","')[1]) for l in subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace').stdout.splitlines() if l.lower().startswith(('"gta-sa.exe', '"gta_sa.exe'))]
        if len(pid) != 1: raise SystemExit(f'Abra o jogo da cópia antes (processos do GTA abertos: {len(pid)}).')
        s.h = k.OpenProcess(0x438, False, pid[0]); alvo = scm[instalar_A0:instalar_A0 + 64]; a = 0; s.base = None
        while s.base is None:
            m = MBI()
            if not k.VirtualQueryEx(s.h, a, ctypes.byref(m), ctypes.sizeof(m)) or a > 0xFFFFFFFF: raise SystemExit('Script de registro não encontrado: rode "batidas.py instalar" e comece um jogo novo.')
            if m.estado == 0x1000 and m.prot & 0xCC and not m.prot & 0x100:
                i = s.le(a, m.tam).find(alvo)
                if i >= 0: s.base = a + i - instalar_A0
            a = (m.base or 0) + m.tam
    def le(s, a, n):
        b = ctypes.create_string_buffer(n); q = ctypes.c_size_t(); s.k.ReadProcessMemory(s.h, a, b, n, ctypes.byref(q)); return b.raw[:q.value]
    def estado(s):
        b = s.le(s.base + G0, 4 * len(CAMPOS))
        if len(b) < 4 * len(CAMPOS): raise SystemExit('O jogo fechou.')
        return {n: struct.unpack_from('<i' if n in INT else '<f', b, 4 * i)[0] for i, n in enumerate(CAMPOS)}
    def poe(s, **k):
        for n, v in k.items():
            b = P('<i' if n in INT else '<f', v)
            if not s.k.WriteProcessMemory(s.h, s.base + V[n], b, 4, None): raise SystemExit('Sem acesso à memória do jogo.')
    def quadro(s, ant):
        """Espera o próximo quadro do script."""
        t = time.perf_counter()
        while True:
            e = s.estado()
            if e['quadro'] != ant: e['t'] = time.perf_counter(); return e
            if time.perf_counter() - t > 20: raise SystemExit('O script parou (jogo em pausa ou travado).')
            time.sleep(.002)

class Perto:
    """Colisão gerada pelo converter.py perto de um ponto, com a malha de origem."""
    def __init__(s):
        with np.load(R + '/build/colisao.npz') as d:
            if 'nomes' not in d:
                raise SystemExit('Gere build/colisao.npz novamente com converter.py.')
            s.t, s.b, s.o, s.ob, s.nomes = d['p'].astype('f8'), d['b'], d['o'], d['ob'], d['nomes']
            s.piso_duro = np.isin(d['s'], (1, 4))
        n = np.cross(s.t[:, 1] - s.t[:, 0], s.t[:, 2] - s.t[:, 0]); s.pe = np.abs(n[:, 2]) < .7 * np.linalg.norm(n, axis=1); s.lo, s.hi = s.t.min(1), s.t.max(1)
    def candidatos(s, x, y, z, r=3.5):
        a, b = (x - r, y - r, z - 1.2), (x + r, y + r, z + 1.5)
        return ((s.lo <= b).all(1) & (s.hi >= a).all(1),
                (s.b[:, :3] <= b).all(1) & (s.b[:, 3:6] >= a).all(1))

    def ponto(s, x, y, z):
        t, b = s.candidatos(x, y, z)
        return {
            'triângulos': [{'path': str(path), 'vértices': vertices.round(4).tolist()}
                           for path, vertices in zip(s.nomes[s.o[t]], s.t[t])],
            'caixas': [{'path': str(path), 'mín': caixa[:3].round(4).tolist(),
                        'máx': caixa[3:6].round(4).tolist()}
                       for path, caixa in zip(s.nomes[s.ob[b]], s.b[b])],
        }

    def __call__(s, x, y, z):
        k, c = s.candidatos(x, y, z)
        k &= s.pe
        r = {}
        for tipo, indices, alturas in (
            ('triângulo', s.o[k], s.hi[k, 2] - s.lo[k, 2]),
            ('caixa', s.ob[c], s.b[c, 5] - s.b[c, 2]),
        ):
            for nome, altura in zip(s.nomes[indices], alturas):
                por_tipo = r.setdefault(str(nome), {})
                por_tipo[tipo] = max(por_tipo.get(tipo, 0), round(float(altura), 2))
        return r

    def mapa(s, limites):
        from PIL import Image, ImageDraw
        xmin, ymin, xmax, ymax = limites
        if not (-3000 <= xmin < xmax <= 3000 and -3000 <= ymin < ymax <= 3000):
            raise SystemExit('Use xmin < xmax e ymin < ymax dentro de ±3000 m.')
        with Image.open(R + '/build/mapa.png') as base:
            k = base.width / 6000
            escala = 1536 / max(xmax - xmin, ymax - ymin)
            largura = max(1, round((xmax - xmin) * escala))
            altura = max(1, round((ymax - ymin) * escala))
            im = base.transform((largura, altura), Image.Transform.EXTENT,
                                ((xmin + 3000) * k, (3000 - ymax) * k,
                                 (xmax + 3000) * k, (3000 - ymin) * k))
        fundo = Image.blend(im, Image.new('RGB', im.size, (25, 25, 25)), .35)
        d = ImageDraw.Draw(fundo)
        def tela(p):
            return (float((p[0] - xmin) * largura / (xmax - xmin)),
                    float((ymax - p[1]) * altura / (ymax - ymin)))
        def recorte(lo, hi):
            return (hi[:, 0] >= xmin) & (lo[:, 0] <= xmax) & (hi[:, 1] >= ymin) & (lo[:, 1] <= ymax)
        visivel = recorte(s.lo, s.hi)
        if escala >= 2:
            piso = ImageDraw.Draw(fundo, 'RGBA')
            for t in s.t[s.piso_duro & ~s.pe & visivel]:
                pts = [tela(p) for p in t]
                piso.line(pts + pts[:1], fill=(0, 210, 255, 100))
        for t in s.t[s.pe & visivel]:
            pts = [tela(p) for p in t]
            d.line(pts + pts[:1], fill='#ff29bd', width=2)
        for b in s.b[recorte(s.b[:, :3], s.b[:, 3:6])]:
            d.rectangle((tela((b[0], b[4])), tela((b[3], b[1]))), outline='#ffe800', width=2)
        saida = R + '/build/mapa-colisao.png'
        fundo.save(saida)
        pisos = ', ciano: asfalto e concreto' if escala >= 2 else ''
        print(f'{saida} (rosa: faces íngremes, amarelo: caixas{pisos})')

class Detector:
    """Batida: o carro perde vida, ou perde 4 m/s em 0,15 s, ou ganha 3 m/s para cima no mesmo tempo onde a rua é plana."""
    def __init__(s, z): s.z = z; s.h = []; s.ate = 0; s.lista = []
    def limpa(s): s.h = []; s.ate = time.perf_counter() + 2
    def plana(s, e, a):
        """Não é rampa nem pouso: o carro vinha encostado numa rua sem subida por perto."""
        q = [s.z(e['x'] + (e['x'] - a['x']) * f, e['y'] + (e['y'] - a['y']) * f) for f in (-2, -1, 0, 1)]
        return None not in q and max(q) - min(q) < .3 and s.h[0]['z'] - q[0] < 1.2
    def __call__(s, e):
        if not e['carro']: s.h = []; return None
        s.h = [q for q in s.h if e['t'] - q['t'] < .45] + [e]; a = [q for q in s.h if .1 < e['t'] - q['t'] < .2]
        if not a or e['t'] < s.ate: return None
        a = a[0]; v = lambda p, q: math.hypot(q['x'] - p['x'], q['y'] - p['y'], q['z'] - p['z']) / max(q['t'] - p['t'], 1e-3); vz = lambda p, q: (q['z'] - p['z']) / max(q['t'] - p['t'], 1e-3)
        antes = v(s.h[0], a) if s.h[0] is not a else a['vel']; agora = v(a, e); sobe = vz(a, e) - (vz(s.h[0], a) if s.h[0] is not a else 0); dano = a['vida'] - e['vida']
        if dano > 2 or antes - agora > 4 and antes > 6 and a['vel'] - e['vel'] > 3 or sobe > 3 and s.plana(e, a):
            s.ate = e['t'] + .8; b = dict(x=round(e['x'], 1), y=round(e['y'], 1), z=round(e['z'], 1), rumo=round(e['rumo']), antes=round(antes, 1), agora=round(agora, 1), sobe=round(sobe, 1), dano=dano); s.lista.append(b); return b

RASTRO = []
def dirige(j, det, perto, z, nome, x0, y0, x1, y1, alvo=25.):
    """Uma reta com o acelerador preso. Se o carro trava, anota e recomeça 12 m adiante."""
    L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L; rumo = math.degrees(math.atan2(-ux, uy)) % 360; s = 0; n0 = len(det.lista)
    def leva(s):
        x, y = x0 + ux * s, y0 + uy * s; j.poe(empurra=0., tx=x, ty=y, tz=(z(x, y) or 0) + .1, trumo=rumo, cmd=1)
        e = j.estado()
        limite = time.perf_counter() + 20
        while e['cmd']:
            if time.perf_counter() >= limite:
                raise SystemExit('O jogo não posicionou o carro. Instale o registrador com a opção volta e comece um jogo novo.')
            e = j.quadro(e['quadro'])
        det.limpa(); return time.perf_counter()
    lev = leva(0); e = j.quadro(-1); v = 0; ant = e; parado = e['t']; melhor = 0
    while True:
        e = j.quadro(e['quadro']); dt = max(e['t'] - ant['t'], 1e-3); s = (e['x'] - x0) * ux + (e['y'] - y0) * uy; lat = -(e['x'] - x0) * uy + (e['y'] - y0) * ux
        if s >= L - 1: break
        b = det(e)
        if b: b['trajeto'] = nome; b['perto'] = perto(e['x'], e['y'], e['z']); print('  batida', b, flush=True)
        if s > melhor + 1: melhor = s; parado = e['t']
        if e['t'] - parado > 2.5 or abs(lat) > 9:
            evento = 'travou' if abs(lat) <= 9 else 'saiu da faixa'
            b = dict(trajeto=nome, evento=evento, x=round(e['x'], 1), y=round(e['y'], 1),
                     z=round(e['z'], 1), perto=perto(e['x'], e['y'], e['z']))
            print(' ', b, flush=True)
            det.lista.append(b)
            lev = leva(melhor + 12); melhor += 12; v = 0; e = j.quadro(-1); ant = e; parado = e['t']; continue
        erro = (rumo + max(-25, min(25, -lat * 4)) - e['rumo'] + 180) % 360 - 180; taxa = ((e['rumo'] - ant['rumo'] + 180) % 360 - 180) / dt
        RASTRO.append((round(e['t'], 3), *(round(e[k], 3) for k in ('x', 'y', 'z', 'vel', 'rumo', 'vida', 'arfa')), round(z(e['x'], e['y']) or -99, 2)))
        noar = e['t'] - lev > 2 and (z(e['x'], e['y']) or -99) + 1.6 < e['z']  # no ar não empurra: o carro cai como cairia. Logo depois de posto na rua ele fica suspenso até o primeiro empurrão
        v = min(alvo, v + 9 * dt, e['vel'] + 8)  # sem acelerador o jogo freia; 8 m/s acima da velocidade real vence o freio, mas não uma parede
        j.poe(gira=max(-.03, min(.03, math.radians(erro * 4 - taxa) / 50 * .5)), empurra=0. if noar or e['t'] - lev < .8 else v); ant = e
    print(f'{nome}: {L:.0f} m, {len(det.lista) - n0} batidas', flush=True)

def main():
    args = sys.argv[1:]
    if args[:1] == ['mapa'] and len(args) in (1, 5):
        Perto().mapa(tuple(map(float, args[1:])) or (-3000, -3000, 3000, 3000))
        return
    if args[:1] == ['ponto'] and len(args) == 4:
        print(json.dumps(Perto().ponto(*map(float, args[1:])), ensure_ascii=False, indent=2))
        return
    if len(args) < 3 or args[0] not in ('instalar', 'volta', 'registrar'):
        raise SystemExit(__doc__)
    modo, jogo, copia = args[:3]
    instalar.SA, instalar.DST = os.path.realpath(jogo), os.path.realpath(copia)
    marca = f'{instalar.DST}/{instalar.MARCA}'
    if os.path.normcase(instalar.SA) == os.path.normcase(instalar.DST) or not os.path.isfile(marca):
        raise SystemExit('A segunda pasta precisa ser a cópia com Brasília.')
    with open(marca, encoding='utf-8') as arquivo:
        if json.load(arquivo).get('estado') != 'instalado':
            raise SystemExit('A instalação de Brasília na cópia ainda não terminou.')
    instalar.info = json.load(open(instalar.MOD + 'info.json'))
    if modo == 'instalar': instalar.grava('data/script/main.scm', script('volta' in sys.argv[4:])); print('Script de registro instalado. Comece um jogo novo. Para tirar: instalar.py --script'); return
    j = Jogo(open(f'{copia}/data/script/main.scm', 'rb').read()); perto = Perto(); z = rotas.alturas(); det = Detector(z); saida = R + '/build/batidas.json'
    try:
        if modo == 'volta':
            p = R + '/build/volta.json'; tr = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else [t for t in TRAJETOS if any(q.lower() in t[0].lower() for q in sys.argv[4:] or [''])]
            if not tr: raise SystemExit('Nenhum trajeto encontrado.')
            for t in tr:
                print(f'Iniciando {t[0]}', flush=True)
                dirige(j, det, perto, z, *t)
        else:
            e = j.quadro(-1); print('Registrando. Dirija; Ctrl+C termina.')
            while True:
                e = j.quadro(e['quadro']); b = det(e)
                if b: b['perto'] = perto(e['x'], e['y'], e['z']); print('batida', b, flush=True)
    except KeyboardInterrupt: pass
    finally:
        if RASTRO: np.savetxt(R + '/build/rastro.csv', np.array(RASTRO), fmt='%.3f', delimiter=',', header='t,x,y,z,vel,rumo,vida,arfa,chao')
        json.dump(det.lista, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(len(det.lista), 'batidas em', saida)
if __name__ == '__main__': main()
