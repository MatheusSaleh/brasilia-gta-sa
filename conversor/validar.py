"""Relê os arquivos instalados e confere estrutura, referências e limites do motor."""
import math, struct, sys, re, os, collections
D = sys.argv[1]; U = struct.unpack_from; err = []
def img(p):
    f = open(p, 'rb'); c = U('<4sI', f.read(8))[1]; r = {}
    for _ in range(c): o, a, _, n = struct.unpack('<IHH24s', f.read(32)); r[n.split(b'\0')[0].decode('latin1').lower()] = (o, a)
    return f, r
def get(i, n): f, r = i; o, a = r[n]; f.seek(o * 2048); return f.read(a * 2048)
def walk(b, o, e, path=()):
    while o + 12 <= e:
        t, s, v = U('<III', b, o)
        if not t: return
        assert o + 12 + s <= e, (path, hex(t), s); yield path + (t,), b[o + 12:o + 12 + s]
        if t in (0x10, 0xE, 0x1A, 0xF, 0x14, 8, 7, 6, 3, 0x16, 0x15): yield from walk(b, o + 12, o + 12 + s, path + (t,))
        o += 12 + s
B = img(D + '/models/brasilia.img'); G = img(D + '/models/gta3.img'); I = img(D + '/models/gta_int.img')
seq = list(B[1].values()); q = sum(a[0] + a[1] != b[0] for a, b in zip(seq, seq[1:]))  # o motor lê vizinhos do índice de uma vez
if q: err.append(('brasilia.img', f'{q} arquivos fora da sequência do índice'))
tex = {}
for n in B[1]:
    if n.endswith('.txd'):
        b = get(B, n); tex[n[:-4]] = {d[8:40].split(b'\0')[0].decode() for p, d in walk(b, 0, len(b)) if p == (0x16, 0x15, 1)}
if len(tex.get('bsbgta', ())) < 10: err.append(('bsbgta.txd', 'texturas do jogo não montadas'))
ARV = set(range(600, 1000)); nome = {}; veiculos = set(); SOME, TRANSITO, FOLGA = 110, 64, 8  # carro parado some a 110 m; o trânsito e a folga do motor dividem as 110 vagas de veículos
atom = 0; objs = {}; vista = {}; par = {}; ids = collections.Counter()
for l in open(D + '/data/gta.dat', encoding='latin1').read().splitlines() + ['IDE data/default.ide', 'IDE data/vehicles.ide', 'IDE data/peds.ide']:
    if not l.startswith('IDE '): continue
    s = None
    for q in open(D + '/' + l[4:].strip().replace('\\', '/'), encoding='latin1'):
        q = q.split('#')[0].strip()
        if q == 'end': s = None
        elif s is None and q: s = q
        elif q:
            c = [x.strip() for x in q.split(',')]
            if s in ('objs', 'tobj', 'anim', 'cars', 'peds', 'weap', 'hier'): ids[int(c[0])] += 1; atom += s == 'objs'
            if s == 'cars': veiculos.add(int(c[0]))
            if s == 'objs': vista[int(c[0])] = float(c[3]); nome[int(c[0])] = c[1].lower()
            if 'brasilia' in l and s == 'objs': objs[int(c[0])] = c
            if 'brasilia' in l and s == 'txdp': par[c[0]] = c[1]
err += [f'id repetido {k}' for k, v in ids.items() if v > 1][:5]
for i, c in objs.items():
    b = get(B, c[1] + '.dff'); have = set(); q = c[2]
    while q: have |= tex.get(q, set()); q = par.get(q)  # o motor sobe pela cadeia de TXDs pais
    for p, d in walk(b, 0, len(b)):
        if p[-2:] == (6, 2) and d.strip(b'\0') and d.split(b'\0')[0].decode() not in have: err.append((c[1], 'sem textura', d))
        if p[-2:] == (0xF, 1):
            _, _, _, t, v, _ = U('<HBBiii', d)
            f = memoryview(d)[16 + 12 * v:16 + 12 * v + 8 * t]
            if not v and c[1].startswith('loc'): err.append((c[1], 'carros distantes não montados'))
            if 16 + 12 * v + 8 * t + 24 + 12 * v != len(d) or max(struct.unpack(f'<{4*t}H', f), default=0) >= 65535:
                err.append((c[1], 'geometria'))
col = {}; planos = 0
for n in B[1]:
    if n.endswith('.col'):
        b = get(B, n); o = 0
        while b[o:o + 4] == b'COL3':
            s, nm, m = U('<I22sH', b, o + 4); h = U('<10f3H2BI6I', b, o + 32); col[m] = nm.split(b'\0')[0].decode(); nf, ofv, off = h[12], h[19], h[20]
            if nf:
                if not (116 <= ofv < off and o + 4 + off + nf * 8 <= min(o + 8 + s, len(b))):
                    err.append((nm, 'colisão'))
                    o += 8 + s
                    continue
                nv = 1 + max(max(U('<3H', b, o + 4 + off + 8 * k)) for k in range(nf))
                if ofv + nv * 6 > off:
                    err.append((nm, 'colisão'))
                    o += 8 + s
                    continue
                vs = struct.unpack_from(f'<{3 * nv}h', b, o + 4 + ofv)
                for k in range(nf):  # face que virou linha: normal nula, que o motor troca por um plano invisível no meio da rua
                    i, j, l = (vs[3 * q:3 * q + 3] for q in U('<3H', b, o + 4 + off + 8 * k)); x, y, z = (j[q] - i[q] for q in range(3)); u, v, w = (l[q] - i[q] for q in range(3))
                    planos += not (y * w - z * v or z * u - x * w or x * v - y * u)
            o += 8 + s
if planos: err.append(('planos invisíveis na colisão', planos))
inst = 0; fixos = {}; linhas = {}
for f in sorted(os.listdir(D + '/data/maps')):
    if re.fullmatch(r'(brasilia|bsbarv|bsbcar)\d+\.ipl', f):
        L = open(D + '/data/maps/' + f).read().split('inst\n')[1].split('\nend')[0].split('\n'); inst += len(L); fixos[f[:-4]] = len(L); linhas[f[:-4]] = L
        if len(L) > 4096: err.append((f, 'instâncias demais'))
        for q in L:
            c = [x.strip() for x in q.split(',')]; k = int(c[10])
            if objs[int(c[0])][1] != c[1]: err.append(('ipl', q))
            if k >= 0 and not L[k].split(',')[1].strip().startswith(('lod', 'lov')): err.append(('lod', q))
            if not c[1].startswith(('lod', 'lov', 'loc')) and col.get(int(c[0])) != c[1]: err.append(('sem COL', c[1]))
# objetos soltos: quem tem linha no object.dat nasce como "dummy" e, perto do jogador, vira objeto de verdade, que cai ao ser atingido
queda = {}
for q in open(D + '/data/object.dat', encoding='latin1'):
    if q.startswith('*'): break
    c = re.findall(r'[^\s,]+', q)
    if len(c) > 12 and q[0] not in ';#' and c[0].lower() in nome.values(): c += ['0'] * (24 - len(c)); v = [float(k) for k in c[1:16] + c[17:24]]; queda[c[0].lower()] = (*v, c[16] if v[11] > 0 else '')  # o nome do efeito só conta quando há efeito
tipos = len({v for v in queda.values() if (v[0], v[6], v[7]) != (99999, 1, 0) or v[8] not in (0, 2)}) + 5  # os iguais dividem a mesma vaga; os dois primeiros casos usam as 5 fixas
if tipos > 160: err.append(('parâmetros de objeto demais', tipos))
SOLTO = {i for i, n in nome.items() if n in queda}; POSTES = {1294: 1, 1226: 1, 1350: 2}; FAROIS = {1350, 1352}  # brilhos acesos por modelo; o do semáforo soma a cor da vez
conta = []; b = open(D + '/data/script/main.scm', 'rb').read()  # modelos que o contador de danos do script vigia: a lista fica em instalar.PATRIMONIO + 24
while v := U('<i', b, 5024 + 4 * len(conta))[0]: conta.append(v)
for i, n in nome.items():  # ele só enxerga o que quebra (200) ou troca de modelo (1), o que pede batida x multiplicador acima de 150; com limite menor, a peça é arrancada inteira antes
    if (i in conta or i in POSTES or i in FAROIS or n.startswith(('bsbplaca', 'bsbponto'))) and (i not in conta or i not in SOLTO or not queda[n][7] or queda[n][5] * queda[n][6] < 150): err.append(('não cai ou não conta como dano', n))
err += [('poste some antes do desenho distante', nome[i], vista[i]) for i in POSTES if not 250 < vista[i] < 300]
# árvores e carros: IPLs binários, que o motor carrega quando o jogador entra no retângulo da região, alargado em 350 m (vista > 150 m) ou 200 m
reg = []; vagas = []; moveis = []; plantas = 0
for n in B[1]:
    if n.endswith('.ipl'):
        b = get(B, n); t, q, *z = U('<4s6I12I', b); pai = n.split('_stream')[0]; car = pai.startswith('bsbcar'); ok = t == b'bnry' and not any(z[:3]) and bool(z[3]) == car and z[5] == 76 and z[6] == q * 40 and 76 + q * 40 + z[3] * 48 <= len(b) and (not car or z[13] == 76 + q * 40)
        if not ok or pai not in fixos or len(n) > 21: err.append((n, 'IPL binário')); continue  # o nome, sem .ipl, cabe em 17 letras
        I_ = [U('<7f3i', b, 76 + 40 * k) for k in range(q)]
        if car:  # vazios que escondem o modelo distante, cada um ligado ao seu, e os geradores dos carros de verdade
            for v in I_:
                l = linhas[pai][v[9]].split(',') if 0 <= v[9] < fixos[pai] else ['', '']
                if col.get(v[7]) != 'bsbvag' or not l[1].strip().startswith('loc') or max(abs(float(l[3 + k]) - v[k]) for k in range(3)) > .01 or vista[int(l[0])] <= 300 or vista[v[7]] * 1.8 + 20 > 100: err.append((n, 'vaga', v)); break
            C_ = [U('<4f8i', b, z[13] + 48 * k) for k in range(z[3])]; vagas += C_
            for v in C_:
                if v[4] not in veiculos or v[7] != 3 or max(map(abs, v[:2])) > 3000 or abs(v[3]) > 6.3: err.append((n, 'gerador de carro', v)); break
        for v in () if car else I_:
            if not (150 if v[7] in ARV else 20) < vista.get(v[7], 0) < 301 or v[9] != -1 or abs(sum(k * k for k in v[3:7]) - 1) > 1e-3 or max(map(abs, v[:2])) > 3000: err.append((n, 'árvore', v)); break
        s = [] if car else [v for v in I_ if v[7] in SOLTO]; moveis += s; plantas += sum(v[7] in ARV or nome[v[7]].startswith('bsbipe') for v in I_); q -= len(s)  # os soltos ocupam vaga de dummy, e não de prédio
        m = 200 if car else 350; reg.append((pai, q, min(v[0] for v in I_) - m, min(v[1] for v in I_) - m, max(v[0] for v in I_) + m, max(v[1] for v in I_) + m, z[3], len(s)))
arv = sum(r[1] for r in reg if not r[6]); junto = [[sum(r[k] for r in reg if r[2] <= x <= r[4] and r[3] <= y <= r[5]) for k in (1, 6, 7)] for x in range(-3000, 3001, 50) for y in range(-3000, 3001, 50)]
perto, ger, bon = (max(q[k] for q in junto) for k in (0, 1, 2))
abre, abre_bon = (max(sum(r[k] for r in reg if r[0] == p) for p in fixos) for k in (1, 7))  # ao abrir, os binários de cada IPL de texto entram juntos
pico = inst + max(2 * perto, abre)  # 2 regiões: a do jogador e a de destino num teletransporte
if ger > 500: err.append(('geradores de carros demais', ger))
if len(vagas) < 1000: err.append(('número de carros parados', len(vagas)))
quadra = collections.defaultdict(list)
for v in vagas: quadra[int(v[0] // SOME), int(v[1] // SOME)].append(v[:2])
vivos = max((sum((x - a) ** 2 + (y - b) ** 2 <= SOME ** 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in quadra.get((int(x // SOME) + i, int(y // SOME) + j), ())) for x in range(-2700, 2701, 10) for y in range(-2700, 2701, 10)), default=0)
if vivos + TRANSITO + FOLGA > 110: err.append(('veículos demais', vivos))
if pico >= 12600: err.append(('prédios demais', pico))
if not 7500 < plantas < 9500: err.append(('número de árvores', plantas))  # o limite de verdade é o pico de prédios, acima
dummies = max(2 * bon, abre_bon)
if dummies > 2300: err.append(('dummies demais', dummies))
def junta(pontos, raio, passo=10):
    """Maior soma dos pesos de (x, y, peso) a menos de `raio` de um ponto do mapa."""
    c = collections.Counter(); k = int(raio // passo) + 1; perto = [(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1) if (i * i + j * j) ** .5 * passo <= raio]
    for x, y, p in pontos:
        for i, j in perto: c[round(x / passo) + i, round(y / passo) + j] += p
    return max(c.values(), default=0)
reais = junta([(v[0], v[1], 1) for v in moveis], 80); brilhos = junta([(v[0], v[1], POSTES[v[7]]) for v in moveis if v[7] in POSTES], 100)
if reais > 250: err.append(('objetos demais', reais))  # sobra para o que as missões e os carros batidos criam
if brilhos > 40: err.append(('luzes demais', brilhos))  # sobra para os faróis dos carros
if sum(v[7] in POSTES for v in moveis) < 2000: err.append(('número de postes', sum(v[7] in POSTES for v in moveis)))
# semáforos: cada chegada marcada nas rotas tem um semáforo virado para quem chega, com a mesma vez, e vice-versa
def rumo(v): h = math.acos(max(-1, min(1, v[6]))) * (2 if v[5] < 0 else -2); return -math.sin(h), math.cos(h)  # como o motor lê o quatérnio
farois = [(v[0], v[1], *rumo(v)) for v in moveis if v[7] in FAROIS]; marcas = []; vez = lambda x, y: 1 if 60 < math.degrees(math.atan2(y, x)) % 360 < 150 or 240 < math.degrees(math.atan2(y, x)) % 360 < 330 else 2
for a in range(64):
    b = get(B, f'nodes{a}.dat'); t, _, _, q, _ = U('<5I', b)
    for k in range(q):
        x, y, _, _, i, j, _, faixas, luz = U('<2hHH2bbBH', b, 20 + 28 * t + 14 * k); s = 1 if faixas & 64 else -1
        if luz & 3: marcas.append((x / 8, y / 8, s * i / 100, s * j / 100, luz & 3))
casa = lambda m, f: f[2] * m[2] + f[3] * m[3] > .95 and abs((f[0] - m[0]) * m[2] + (f[1] - m[1]) * m[3]) < 12 and abs((f[0] - m[0]) * m[3] - (f[1] - m[1]) * m[2]) < 20
sem = [m for m in marcas if vez(m[2], m[3]) != m[4] or not any(casa(m, f) for f in farois)]; soltas = [f for f in farois if not any(casa(m, f) for m in marcas)]
if len(marcas) < 100 or soltas or len(sem) > len(marcas) * .05: err.append(('semáforos', len(marcas), 'sem objeto', sem[:3], 'sem marca', soltas[:3]))
if len(reg) > 254: err.append(('IPLs binários demais', len(reg)))
nc = sum(n.endswith('.col') for i in (B, G, I) for n in i[1]); nt = sum(n.endswith('.txd') for i in (B, G, I) for n in i[1])
print(f'atômicos {atom}/14000, prédios fixos {inst}, com árvores até {pico}/13000 (perto do jogador {inst + perto}), IPL binário {len(reg)}/254 com {plantas} árvores e {len(moveis)} objetos soltos, dummies {dummies}/2500, {len(conta)} modelos contam como dano, objetos perto {reais}/350, brilhos {brilhos}/64, tipos de objeto {tipos}/160, semáforos {len(farois)} em {len(marcas)} chegadas ({len(sem)} sem objeto), {len(vagas)} carros parados, geradores {ger}/500, veículos {vivos} parados + {TRANSITO} do trânsito + {FOLGA}/110, COL {nc}/255, TXD {nt}/5000, modelos Brasília {len(objs)}'); print('ERROS', len(err), err[:8]); sys.exit(bool(err))
