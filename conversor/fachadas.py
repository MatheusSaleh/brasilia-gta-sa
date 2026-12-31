"""Prédios com relevo, gerados por regra: ministério, bloco residencial sobre pilotis, portaria, comércio local e, parede por
parede, torres, hotéis, escolas, quartéis e casas (ESTILOS).

Cada gerador recebe a caixa do prédio (lo, hi) e escreve quadros numa Obra. Nada passa mais de 1,6 m para fora da caixa,
e o que o jogador alcança a pé continua no plano da parede, porque a colisão é a da caixa original.
"""
import numpy as np
import materiais
PERTO, LONGE, AMBOS, DETALHE = 1, 2, 3, 4   # em que modelo o quadro entra: o próximo (até 299 m), o distante, os dois, ou o relevo fino, que só carrega a cerca de 100 m
SOL, CONC, ESC = (1.12, 1.1, 1.05), (1.0, .98, .94), (.62, .61, .6)

class Obra:
    def __init__(s): s.p, s.uv, s.cor, s.luz, s.noite, s.tex, s.nivel, s.luzes, s.caixas, s.objetos = ([] for _ in range(10))
    def quadro(s, p, uv, tex, cor=(1, 1, 1), luz=1., noite=0., nivel=AMBOS):
        s.p.append(p); s.uv.append(uv); s.cor.append(cor); s.luz.append(np.broadcast_to(luz, 4)); s.noite.append(np.broadcast_to(noite, 4)); s.tex.append(materiais.NOMES.index(tex)); s.nivel.append(nivel)
    def plano(s, x0, y0, x1, y1, z, tex, cor=(1, 1, 1), cima=True, passo=6., **k):
        """Retângulo horizontal dividido em pedaços de até `passo` metros (a luz é por vértice)."""
        if k.get('nivel', AMBOS) == AMBOS and max(x1 - x0, y1 - y0) > passo: k.pop('nivel', 0); s.plano(x0, y0, x1, y1, z, tex, cor, cima, 999., nivel=LONGE, **k); k['nivel'] = PERTO
        e = materiais.escala(tex); X, Y = (np.linspace(a, b, max(1, round((b - a) / passo)) + 1) for a, b in ((x0, x1), (y0, y1)))
        for a, b in zip(X, X[1:]):
            for c, d in zip(Y, Y[1:]):
                q = [(a, c), (b, c), (b, d), (a, d)]; q = q if cima else q[::-1]; s.quadro([(*v, z) for v in q], [(v[0] / e[0], -v[1] / e[1]) for v in q], tex, cor, **k)
    def cubo(s, lo, hi, tex, cor=(1, 1, 1), topo='telhado', nivel=AMBOS, colide=False, **k):
        for f in faces(s, lo, hi): f.parede(0, f.larg, 0, f.alt, 0, tex, cor, nivel=nivel, **k)
        if topo: s.plano(lo[0], lo[1], hi[0], hi[1], hi[2], topo, nivel=nivel)
        if colide: s.caixas.append((*lo, *hi))

class Face:
    """Uma parede vista de fora: u para a direita, v para cima, d para fora (negativo é recuo)."""
    def __init__(s, o, org, u, larg, alt): s.o, s.org, s.u, s.n, s.larg, s.alt = o, np.array(org, 'f8'), np.array([u[0], u[1], 0.]), np.array([u[1], -u[0], 0.]), larg, alt
    def p(s, u, v, d): return s.org + s.u * u + s.n * d + (0, 0, v)
    def parede(s, u0, u1, v0, v1, d, tex, cor=(1, 1, 1), passo=8., inteira=None, luz=(1, 1), noite=0., **k):
        """Retângulo na frente. inteira=(nu, nv): a textura cabe nu x nv vezes; sem isso, repete em metros. luz=(embaixo, em cima)."""
        if not inteira and k.get('nivel', AMBOS) in (AMBOS, LONGE) and max(u1 - u0, v1 - v0) > passo and passo < 999:
            s.parede(u0, u1, v0, v1, d, tex, cor, 999., None, luz, noite, **{**k, 'nivel': LONGE})
            if k.get('nivel', AMBOS) == LONGE: return
            k['nivel'] = PERTO
        e = materiais.escala(tex); n = max(1, int(np.ceil((u1 - u0) / passo))) if not inteira else 1; m = max(1, int(np.ceil((v1 - v0) / passo))) if not inteira else 1
        U, V = np.linspace(u0, u1, n + 1), np.linspace(v0, v1, m + 1); L = np.linspace(*luz, m + 1)
        for a, b in zip(U, U[1:]):
            for j in range(m):
                c, f = V[j], V[j + 1]; uv = [(a / e[0], -c / e[1]), (b / e[0], -c / e[1]), (b / e[0], -f / e[1]), (a / e[0], -f / e[1])] if not inteira else [(0, inteira[1]), (inteira[0], inteira[1]), (inteira[0], 0), (0, 0)]
                s.o.quadro([s.p(a, c, d), s.p(b, c, d), s.p(b, f, d), s.p(a, f, d)], uv, tex, cor, (L[j], L[j], L[j + 1], L[j + 1]), noite, **k)
    def deitado(s, u0, u1, v, d0, d1, tex, cor=(1, 1, 1), cima=True, passo=8., **k):
        if k.get('nivel', AMBOS) == AMBOS and u1 - u0 > passo: s.deitado(u0, u1, v, d0, d1, tex, cor, cima, 999., **{**k, 'nivel': LONGE}); k['nivel'] = PERTO
        e = materiais.escala(tex); U = np.linspace(u0, u1, max(1, int(np.ceil((u1 - u0) / passo))) + 1)
        for a, b in zip(U, U[1:]):
            q = [(a, d1), (b, d1), (b, d0), (a, d0)]; q = q if cima else q[::-1]; s.o.quadro([s.p(x, v, d) for x, d in q], [(x / e[0], d / e[1]) for x, d in q], tex, cor, **k)
    def lado(s, u, v0, v1, d0, d1, tex, cor=(1, 1, 1), direita=True, **k):
        """Face perpendicular à parede; direita: virada para +u."""
        e = materiais.escala(tex); a, b = (d1, d0) if direita else (d0, d1); q = [(a, v0), (b, v0), (b, v1), (a, v1)]; s.o.quadro([s.p(u, v, d) for d, v in q], [(d / e[0], -v / e[1]) for d, v in q], tex, cor, **k)
    def caixa(s, u0, u1, v0, v1, d0, d1, tex, cor=(1, 1, 1), partes='ftbed', frente=None, passo=8., noite=0., **k):
        """Volume que sai da parede. partes: frente, topo, base, esquerda, direita."""
        if 'f' in partes: s.parede(u0, u1, v0, v1, d1, *(frente or (tex, cor)), passo=passo, noite=noite, inteira=(1, 1) if frente else None, **k)
        if 't' in partes: s.deitado(u0, u1, v1, d0, d1, tex, cor, True, passo, **k)
        if 'b' in partes: s.deitado(u0, u1, v0, d0, d1, tex, tuple(c * .8 for c in cor), False, passo, **k)
        if 'e' in partes: s.lado(u0, v0, v1, d0, d1, tex, cor, False, **k)
        if 'd' in partes: s.lado(u1, v0, v1, d0, d1, tex, cor, True, **k)
    def vao(s, u0, u1, v0, v1, fundo, tex, cor=(1, 1, 1), reb='empena', cor_reb=(1, 1, 1), noite=0., inteira=(1, 1), chao=True, **k):
        """Abertura recuada: fundo com a textura e os quatro lados do recuo."""
        f = min(max(fundo, 0), .15) if fundo < .5 else 0; e = materiais.escala(tex); W, H = u1 - u0, v1 - v0; x0, x1, y0, y1 = u0 - f, u1 + f, v0 - f, v1 + f  # sobra atrás da parede: de longe, sem o recuo, não aparece fresta
        r = lambda u, v: ((u - u0) / W * inteira[0], (v1 - v) / H * inteira[1]) if inteira else (u / e[0], -v / e[1])
        s.o.quadro([s.p(u, v, -fundo) for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [r(x0, y0), r(x1, y0), r(x1, y1), r(x0, y1)], tex, cor, (.95, .95, .72, .72), noite, **k)
        k['nivel'] = PERTO if fundo >= .5 else DETALHE; q = tuple(c * .86 for c in cor_reb); n = noite * .25
        s.lado(u0, v0, v1, -fundo, 0, reb, q, True, noite=n, **k); s.lado(u1, v0, v1, -fundo, 0, reb, q, False, noite=n, **k); s.deitado(u0, u1, v1, -fundo, 0, reb, tuple(c * .7 for c in q), False, noite=n, **k)
        if chao: s.deitado(u0, u1, v0, -fundo, 0, reb, cor_reb, True, noite=n, **k)

def faces(o, lo, hi):
    """Sul, leste, norte e oeste."""
    lx, ly, h = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
    return [Face(o, (lo[0], lo[1], lo[2]), (1, 0), lx, h), Face(o, (hi[0], lo[1], lo[2]), (0, 1), ly, h), Face(o, (hi[0], hi[1], lo[2]), (-1, 0), lx, h), Face(o, (lo[0], hi[1], lo[2]), (0, -1), ly, h)]
def ar(f, u, v, rng, larg=.72):
    """Aparelho de ar-condicionado de janela, com o escorrido embaixo."""
    f.caixa(u, u + larg, v, v + .46, 0, .38, 'maquina', (1.25, 1.22, 1.15), frente=('ar', (1.3, 1.28, 1.2)), nivel=DETALHE)
def platibanda(o, lo, hi, z, alt, tex, cor, esp=.25):
    """Mureta em volta do telhado: topo e lado de dentro (o de fora é a própria fachada)."""
    a, b = np.array([lo[0] + esp, lo[1] + esp, z]), np.array([hi[0] - esp, hi[1] - esp, z + alt])
    for f, g in zip(faces(o, (*lo[:2], z), (*hi[:2], z + alt)), faces(o, a, b)): f.deitado(0, f.larg, alt, -esp, 0, tex, cor); g.o.quadro([g.p(g.larg, 0, 0), g.p(0, 0, 0), g.p(0, alt, 0), g.p(g.larg, alt, 0)], [(0, 1), (g.larg / 5, 1), (g.larg / 5, 0), (0, 0)], tex, tuple(c * .8 for c in cor), nivel=DETALHE)
def antena(o, x, y, z, alt, rng):
    m = (.5, .5, .52); o.cubo((x - .05, y - .05, z), (x + .05, y + .05, z + alt), 'liso', m, None, DETALHE)
    for k in range(4): c = z + alt - .25 - k * .35; l = .9 - k * .12; o.cubo((x - l, y - .025, c), (x + l, y + .025, c + .05), 'liso', m, 'liso', DETALHE)
def telhado(o, lo, hi, z, rng, cor, tanques=2):
    """Casa de máquinas, caixas d'água, condensadores e antenas sobre a laje."""
    lx, ly = hi[0] - lo[0], hi[1] - lo[1]; ao_longo = lx > ly; L, W = max(lx, ly), min(lx, ly); cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2; o.plano(lo[0], lo[1], hi[0], hi[1], z, 'telhado', (1.15, 1.13, 1.08))
    def caixa(t, s, a, b, h, z0=z, **k): e = (cx + t, cy + s) if ao_longo else (cx + s, cy + t); d = (a / 2, b / 2) if ao_longo else (b / 2, a / 2); o.cubo((e[0] - d[0], e[1] - d[1], z0), (e[0] + d[0], e[1] + d[1], z0 + h), k.pop('tex', 'escorrido'), k.pop('cor', cor), **k); return e
    for t in np.linspace(-L * .28, L * .28, tanques):
        caixa(t, 0, min(7, L * .12), min(5, W * .5), 2.8, colide=True); caixa(t + 1, 0, 3.4, min(3.4, W * .4), 1.7, z + 2.8, tex='concreto', cor=(.95, .97, 1.02)); e = (cx + t, cy) if ao_longo else (cx, cy + t); antena(o, e[0] - 1, e[1] - 1, z + 2.8, 3.6, rng)
    for t in rng.uniform(-L * .44, L * .44, int(L // 12)):
        if min(abs(t - q) for q in np.linspace(-L * .28, L * .28, tanques)) < 6: continue
        s = rng.choice([-1, 1]) * W * .22; caixa(t, s, 1.5, 1.1, 1.2, tex='maquina', cor=(1.2, 1.18, 1.12), topo='ventilador', nivel=DETALHE)

def ministerio(o, lo, hi, cor, rng, letra):
    """Bloco da Esplanada: moldura de concreto, vidro recuado, brises verticais no poente e montantes na outra face."""
    F = faces(o, lo, hi); g, topo, rec, terreo = .9, 1.9, .55, 4.2; H = F[0].alt; n = 28; fh = (H - topo - terreo) / 9
    for f, brise in ((F[1], False), (F[3], True)):
        W = f.larg; mw = (W - 2 * g) / n
        for u in (0, W - g): f.parede(u, u + g, 0, H + .8, 0, 'empena', SOL, luz=(.82, 1))
        f.parede(g, W - g, H - topo, H + .8, 0, 'empena', SOL); f.deitado(g, W - g, H - topo, -rec, 0, 'empena', ESC, False); f.lado(g, 0, H - topo, -rec, 0, 'empena', CONC, True); f.lado(W - g, 0, H - topo, -rec, 0, 'empena', CONC, False)
        recuo = 2.4
        f.caixa(g, W - g, terreo - .45, terreo, -recuo, 0, 'empena', SOL, 'ftb')
        f.lado(g, 0, terreo - .45, -recuo, -rec, 'empena', CONC, True)
        f.lado(W - g, 0, terreo - .45, -recuo, -rec, 'empena', CONC, False)
        # térreo envidraçado, aceso à noite, com pilares
        f.parede(g, W - g, 0, terreo - .45, -recuo, 'saguao', (.8, .84, .82), inteira=(n, 1), noite=.5, nivel=LONGE)
        for k in range(n): f.parede(g + k * mw, g + (k + 1) * mw, 0, terreo - .45, -recuo, 'saguao', (.95, 1, .97), inteira=(1, 1), luz=(.9, .7), noite=.62 if rng.random() < .8 else .1, nivel=PERTO)
        for k in range(2, n, 2):
            u = g + k * mw
            a, b = f.p(u-.3, 0, -.6), f.p(u+.3, terreo-.45, 0)
            o.cubo(np.minimum(a,b), np.maximum(a,b), 'empena', SOL, None, PERTO)
        for a in range(9):
            v = terreo + a * fh; aceso = rng.random(n) < .1; t = rng.integers(n)
            if rng.random() < .55: aceso[t:t + rng.integers(3, 10)] = True
            f.parede(g, W - g, v, v + fh, -rec, 'vidro', (.62, .76, .72) if brise else (.7, .86, .82), inteira=(n, 1), noite=.12, nivel=LONGE)
            for k in range(n): c = rng.uniform(.68, 1.0); f.parede(g + k * mw, g + (k + 1) * mw, v, v + fh, -rec, 'vidro', (.82 * c, 1.0 * c, .95 * c), inteira=(1, 1), luz=(1, .84), noite=rng.uniform(.6, .95) if aceso[k] else .05, nivel=PERTO)
            if brise: f.parede(g, W - g, v, v + .3, -.38, 'empena', CONC, nivel=AMBOS); f.deitado(g, W - g, v + .3, -rec, -.38, 'empena', SOL, nivel=PERTO)
            elif a: f.caixa(g, W - g, v - .18, v + .55, -rec, -.32, 'empena', SOL, 'ft', nivel=AMBOS)
        if brise:  # lâminas de alto a baixo
            for k in range(n * 3 + 1): u = min(g + k * mw / 3, W - g - .09); f.caixa(u, u + .09, terreo, H - topo, -.4, -.04, 'liso', (.62, .76, .68), 'fed', passo=99., nivel=DETALHE)
        else:
            for k in range(1, n): u = g + k * mw; f.caixa(u - .07, u + .07, terreo, H - topo, -rec, -.2, 'empena', SOL, 'fed', passo=99., nivel=PERTO)
            for _ in range(26): k, a = rng.integers(n), rng.integers(9); f.caixa(g + k * mw + .5, g + k * mw + 1.3, terreo + a * fh + .55, terreo + a * fh + 1.05, -rec, -.08, 'maquina', (1.25, 1.22, 1.15), frente=('ar', (1.3, 1.28, 1.2)), nivel=DETALHE)
    entrada = 0 if (lo[1] + hi[1]) > 0 else 2  # a empena virada para o Eixo
    for i in (0, 2):
        f = F[i]; f.parede(0, f.larg, 0, H + .8, 0, 'empena', SOL, passo=5.7, luz=(.86, 1))
        if i != entrada: f.parede(6.5, 8.6, 0, 2.6, .03, 'porta1', (.8, .8, .8), inteira=(1, 1), nivel=PERTO); continue
        f.parede(5, 12, 0, 3.2, .04, 'saguao', (.95, 1, .97), inteira=(2, 1), noite=.8, nivel=PERTO); f.caixa(3.6, 13.4, 3.3, 3.7, 0, 1.6, 'empena', SOL, nivel=AMBOS); c, l = letra % 4 / 4, letra // 4 / 4
        o.quadro([f.p(5.6, 4.6, .06), f.p(11.4, 4.6, .06), f.p(11.4, 6.05, .06), f.p(5.6, 6.05, .06)], [(c, l + .25), (c + .25, l + .25), (c + .25, l), (c, l)], 'blocos', noite=.55)
        for u in (6, 11): o.luzes.append((*f.p(u, 3.0, 1.2), 9, .8))
    for f in (F[1], F[3]):
        for u in np.arange(6, f.larg, 11): o.luzes.append((*f.p(u, 2.6, .8), 7, .4))
    platibanda(o, lo, hi, hi[2], .8, 'empena', CONC); telhado(o, lo + (.3, .3, 0), hi - (.3, .3, 0), hi[2] + .02, rng, CONC, 3)

def bloco(o, lo, hi, cor, rng, letra):
    """Bloco de superquadra: uma fachada de salas, com varandas, e outra de serviço, com cobogós."""
    F = faces(o, lo, hi); H = F[0].alt; and_ = round(H / 3); longas = (0, 2) if F[0].larg > F[1].larg else (1, 3); social = longas[rng.integers(2)]; cor = np.array(cor); par = tuple(np.clip(cor * 1.12, 0, 1.2)); viva = tuple(np.array([(.62, .72, .84), (.86, .66, .5), (.66, .78, .66), (.9, .84, .62)][rng.integers(4)]) * 1.1); jan = ['janela1', 'janela2', 'janela3', 'janela4']; pele = 'pastilha'
    for i in longas:
        f = F[i]; W = f.larg; n = round(W / 3); mw = W / n; tipo = 'JJJVVJJJ' if i == social else 'JCCbbCCJ'
        def acesa(): return rng.uniform(.55, .95) if rng.random() < .34 else .03
        for a in range(and_):
            v = 3 * a; k = 0
            f.caixa(0, W, v - (.02 if not a else .12), v + .16, 0, .14, 'empena', SOL, 'ftb', passo=36., nivel=PERTO)  # beira da laje
            f.parede(0, W, v + 1.05, v + 2.55, .01, jan[a % 2], (.8, .8, .8), inteira=(n, 1), noite=.2, nivel=LONGE); f.parede(0, W, v - .45 if a else v, v + 1.05, 0, pele, par, nivel=LONGE)
            alto = [(k * mw, (k + 1) * mw) for k in range(n) if tipo[k % 8] == 'J']; faixas = []
            for x, y in alto: faixas = faixas[:-1] + [(faixas[-1][0], y)] if faixas and abs(faixas[-1][1] - x) < .01 else faixas + [(x, y)]
            for x, y in faixas:
                for g, h, l in ((.16, 1.05, (.9, 1)), (2.55, 2.88, (1, .84))): f.parede(x, y, v + g, v + h, 0, pele, par, passo=12., luz=l, nivel=PERTO)
            while k < n:
                t = tipo[k % 8]; m = 1
                while k + m < n and tipo[(k + m) % 8] == t and t != 'J': m += 1
                u0, u1 = k * mw, (k + m) * mw; P = dict(nivel=PERTO)
                if t == 'J':
                    for x, y in ((u0, u0 + .3), (u1 - .3, u1)): f.parede(x, y, v + 1.05, v + 2.55, 0, pele, par, **P)
                    q = rng.uniform(.82, 1.12); f.vao(u0 + .3, u1 - .3, v + 1.05, v + 2.55, .24, jan[(k // 8 + (letra + k // 4) % 3) % 4], (q, q, q), cor_reb=SOL, noite=acesa(), **P); f.caixa(u0 + .2, u1 - .2, v + .98, v + 1.05, 0, .1, 'empena', SOL, 'ft', nivel=DETALHE)
                    if rng.random() < .16: ar(f, u0 + .5, v + .42, rng)
                elif t == 'V':  # varanda recuada com guarda-corpo colorido
                    ac = acesa(); f.vao(u0, u1, v + .16, v + 2.88, 1.35, 'varanda', (1.0, 1.0, .98), cor_reb=SOL, noite=ac, inteira=(m, 1), **P); f.caixa(u0, u1, v + .16, v + 1.12, -.1, .04, 'liso', viva, 'ftb', **P); None
                elif t == 'C':
                    f.vao(u0 + .15, u1 - .15, v + .4, v + 2.7, .16, 'cobogo', tuple(np.clip(cor * 1.15, 0, 1.25)), cor_reb=SOL, noite=.25 if rng.random() < .3 else .02, inteira=None, **P); f.parede(u0, u1, v + .16, v + .4, 0, pele, par, **P); f.parede(u0, u1, v + 2.7, v + 2.88, 0, pele, par, **P)
                    for x, y in ((u0, u0 + .15), (u1 - .15, u1)): f.parede(x, y, v + .4, v + 2.7, 0, pele, par, **P)
                    None
                else:  # banheiros: basculantes altos e ar-condicionado
                    f.parede(u0, u1, v + .16, v + 1.75, 0, pele, par, luz=(.88, 1), **P); f.parede(u0, u1, v + 2.45, v + 2.88, 0, pele, par, **P); x = u0
                    for q in range(m): c = u0 + (q + .5) * mw; f.parede(x, c - .5, v + 1.75, v + 2.45, 0, pele, par, **P); f.vao(c - .5, c + .5, v + 1.75, v + 2.45, .16, 'vidro_escuro', (1.5, 1.5, 1.5), cor_reb=SOL, noite=acesa() * .8, **P); x = c + .5; (rng.random() < .3) and ar(f, c - .3, v + .8, rng)
                    f.parede(x, u1, v + 1.75, v + 2.45, 0, pele, par, **P)
                k += m
        f.parede(0, W, H - .12, H + .7, 0, 'empena', SOL)
    for i in {0, 1, 2, 3} - set(longas):
        f = F[i]; f.parede(0, f.larg, 0, H + .7, 0, 'empena', tuple(cor * 1.12), passo=4., luz=(.92, 1)); c = f.larg / 2
        for a in range(and_): f.vao(c - .55, c + .55, 3 * a + 1.2, 3 * a + 2.3, -.02, 'vidro_escuro', (1.4, 1.4, 1.4), noite=.7 if rng.random() < .3 else .03, chao=False, nivel=PERTO)
    o.plano(lo[0], lo[1], hi[0], hi[1], lo[2], 'concreto', (.95, .93, .88), cima=False, passo=4)
    e = np.array([1, 0]) if longas[0] == 0 else np.array([0, 1]); c = (lo + hi)[:2] / 2; L = max(hi[0] - lo[0], hi[1] - lo[1])
    for t in np.arange(-L / 2 + 6, L / 2 - 3, 10):  # luminárias sob a laje
        q = c + e * t; d = np.array([.6, .12]) if longas[0] == 0 else np.array([.12, .6]); o.plano(*(q - d), *(q + d), lo[2] - .04, 'liso', (1.1, 1.1, 1.05), cima=False, noite=1.4, nivel=PERTO); o.luzes.append((*q, lo[2] - .5, 9, .75))
    platibanda(o, lo, hi, hi[2], .7, 'empena', CONC); telhado(o, lo + (.3, .3, 0), hi - (.3, .3, 0), hi[2] + .02, rng, CONC)

def portaria(o, lo, hi, cor, rng, letra):
    """Hall do bloco: azulejo de um lado, vidro e porta do outro."""
    F = faces(o, lo, hi); longas = (0, 2) if F[0].larg > F[1].larg else (1, 3)
    for i, f in enumerate(F):
        if i == longas[0]: f.parede(0, f.larg, 0, f.alt, 0, 'azulejo', (1.05, 1.05, 1.05), passo=3.4, noite=.25)
        elif i == longas[1]:
            f.parede(0, 3, 0, f.alt, 0, 'azulejo', (1.05, 1.05, 1.05), noite=.25); f.parede(3, f.larg, f.alt - .35, f.alt, 0, 'empena', SOL)
            f.vao(3, f.larg, 0, f.alt - .35, .3, 'saguao', (1.1, 1.1, 1.08), noite=.9, inteira=(2, 1), chao=False, nivel=AMBOS); o.luzes.append((*f.p(f.larg / 2, 2.2, 1.2), 7, .7))
        else: f.parede(0, f.larg, 0, f.alt, 0, 'pastilha', tuple(np.array(cor) * 1.05), passo=3.5)

def comercio(o, lo, hi, cor, rng, letra):
    """Comércio local: lojas recuadas sob marquise, letreiros, sobreloja com janelas e ar-condicionado."""
    F = faces(o, lo, hi); H = F[0].alt; longas = (0, 2) if F[0].larg > F[1].larg else (1, 3); frente = [(1.1, 1.06, .98), (1.0, .98, .9), (1.12, 1.02, .88), (.92, .98, 1.02)]; pinta = [frente[rng.integers(4)] for _ in range(40)]
    for i in longas:
        f = F[i]; W = f.larg; n = round(W / 5.15); mw = W / n; meio = min(24, W * .5) / 2 + .6
        for a in range(n):
            u, w = a * mw, (a + 1) * mw; c = pinta[a // 2]; P = dict(nivel=PERTO); aberta = rng.random() < .62; t = f'loja{rng.integers(1, 5)}' if aberta else f'porta{rng.integers(1, 4)}'; ac = rng.uniform(.75, 1.0) if aberta else .04; k = int(rng.integers(16))
            f.parede(u, u + .32, 0, 3.3, 0, 'empena', c, luz=(.78, .95), **P); f.vao(u + .32, w, 0, 3.05, .38, t, (1.05, 1.05, 1.03), cor_reb=c, noite=ac, chao=False, **P); f.parede(u + .32, w, 3.05, 3.3, 0, 'empena', c, **P)
            f.parede(u, w, 0, 3.3, 0, t, (.85, .85, .85), inteira=(1, 1), noite=ac * .8, nivel=LONGE)
            x, y = k % 2 / 2, k // 2 / 8; o.quadro([f.p(u + .25, 3.62, 1.52), f.p(w - .25, 3.62, 1.52), f.p(w - .25, 4.5, 1.52), f.p(u + .25, 4.5, 1.52)], [(x, y + .125), (x + .5, y + .125), (x + .5, y), (x, y)], 'placas', noite=.6 if aberta else .1); f.caixa(u + .25, w - .25, 3.62, 4.5, 1.36, 1.5, 'maquina', (.8, .8, .8), 'ted', nivel=DETALHE)
            if aberta: o.luzes.append((*f.p(u + mw / 2, 2.7, 1.3), 6.5, .75))
            # sobreloja: duas janelas por loja; no meio da face fica o letreiro grande do Supremo Motorista
            cego = abs(u + mw / 2 - W / 2) < meio + mw / 2; f.parede(u, w, 3.3, 5.05, 0, 'empena', c, luz=(.8, 1), **P); f.parede(u, w, 6.45, H + .6, 0, 'empena', c, **P)
            if not a: f.parede(0, W, 3.6, 5.05, 0, 'empena', c, passo=999., nivel=LONGE); f.parede(0, W, 6.45, H + .6, 0, 'empena', c, passo=999., nivel=LONGE)
            if cego: f.parede(u, w, 5.05, 6.45, 0, 'empena', c); continue
            f.parede(u, w, 5.05, 6.45, 0, 'janela1', (.8, .8, .8), inteira=(2, 1), noite=.15, nivel=LONGE); x = u; j = f'janela{1 + (a // 2) % 4}'
            for q in (.27, .73): m = u + q * mw; f.parede(x, m - .95, 5.05, 6.45, 0, 'empena', c, **P); f.vao(m - .95, m + .95, 5.05, 6.45, .2, j, cor_reb=SOL, noite=.7 if rng.random() < .2 else .03, **P); x = m + .95; (rng.random() < .3) and ar(f, m - .3, 4.55, rng)
            f.parede(x, w, 5.05, 6.45, 0, 'empena', c, **P)
        f.caixa(0, W, 3.3, 3.6, 0, 1.6, 'concreto', (1.1, 1.08, 1.02), passo=mw); f.caixa(0, W, H + .35, H + .6, 0, .12, 'concreto', SOL, 'ftb', nivel=DETALHE)
    for i in {0, 1, 2, 3} - set(longas): F[i].parede(0, F[i].larg, 0, H + .6, 0, 'escorrido', (1.25, 1.2, 1.1), passo=3.4, luz=(.85, 1))
    platibanda(o, lo, hi, hi[2], .6, 'empena', CONC); telhado(o, lo + (.3, .3, 0), hi - (.3, .3, 0), hi[2] + .02, rng, CONC, 4)

# --- prédios de qualquer planta, parede por parede ------------------------------------------------------------------
def retangulos(t):
    """Paredes verticais de uma casca (n, 3, 3) como faces retangulares: [(origem, direção, largura, altura)]. A direção deixa o lado de fora à direita."""
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); k = (a > 1e-3) & (np.abs(n[:, 2]) < .02 * a); t, n = t[k], n[k] / a[k, None]; r = []
    if not len(t): return r
    chave = np.c_[np.round(n[:, :2], 2), np.round((t[:, 0] * n).sum(1), 1)]
    for c in np.unique(chave, axis=0):
        q = t[(chave == c).all(1)]; m = n[(chave == c).all(1)][0]; d = np.array([-m[1], m[0]]); d /= np.linalg.norm(d); org = q[0, 0, :2]; u = (q[..., :2] - org) @ d; v = q[..., 2]; cortes = np.unique(np.round(u, 2)); faixas = []
        for x0, x1 in zip(cortes, cortes[1:]):
            if x1 - x0 < .05: continue
            x = (x0 + x1) / 2; vs = []
            for i in np.nonzero((u.min(1) < x) & (u.max(1) > x))[0]:
                h = [v[i, j] + (v[i, (j + 1) % 3] - v[i, j]) * (x - u[i, j]) / (u[i, (j + 1) % 3] - u[i, j]) for j in range(3) if (u[i, j] - x) * (u[i, (j + 1) % 3] - x) < 0]
                if len(h) == 2: vs.append((min(h), max(h)))
            if not vs: continue
            b, h = min(p[0] for p in vs), max(p[1] for p in vs)
            if faixas and abs(faixas[-1][1] - x0) < .06 and abs(faixas[-1][2] - b) < .3 and abs(faixas[-1][3] - h) < .3: faixas[-1][1] = x1; faixas[-1][2] = min(b, faixas[-1][2])
            else: faixas.append([x0, x1, b, h])
        for x0, x1, b, h in faixas: r.append(((*(org + d * x0), b), d, x1 - x0, h - b))
    return r
# vidro, cor, faixa entre andares (textura, cor), pé-direito, largura do módulo, chance de luz acesa
ESTILOS = dict(vidroAzul=('vidro', (.62, .86, 1.2), ('liso', (.30, .36, .44)), 3.6, 3.4, .22), vidroEscuro=('vidro', (.50, .56, .62), ('liso', (.22, .23, .25)), 3.6, 3.4, .2), vidroVerde=('vidro', (.72, 1.0, .9), ('liso', (.36, .44, .40)), 3.6, 3.4, .22),
    brise=('vidro_escuro', (1.5, 1.55, 1.5), ('empena', SOL), 3.6, 3.4, .2), pastilha=('janela2', (1, 1, 1), ('pastilha', (1.1, 1.04, .94)), 3.6, 3.2, .24), hotel=('varanda', (1.05, 1.05, 1), ('empena', (1.12, 1.06, .96)), 3.6, 3.8, .4),
    quartel=('janela1', (1, 1, 1), ('empena', (.98, 1.0, .84)), 3.6, 3.4, .15), escola=('janela3', (1.1, 1.08, 1.02), ('empena', SOL), 3.8, 3.4, .03), casa=('janela1', (1, 1, 1), None, 3., 4., .35), casa_frente=('janela4', (1, 1, 1), None, 3., 4., .5))
def fachada(o, f, estilo, cor, rng, chao):
    """Uma parede. chao: altura do terreno mais baixo junto dela, acima da base (o trecho enterrado vira embasamento)."""
    vidro, cv, faixa, pe, mod, luz = ESTILOS[estilo]; W, H = f.larg, f.alt; casa = faixa is None; cor = np.array(cor); pele, cp = faixa if faixa else ('empena', tuple(np.clip(cor * 1.1, 0, 1.25))); base = min(max(chao, 0), H * .6); n = max(1, round((H - base) / pe)) if H - base > 2 else 0; P, D = dict(nivel=PERTO), dict(nivel=DETALHE)
    if W < 1.6 or not n: f.parede(0, W, 0, H, 0, pele, cp); return
    if base > .05: f.parede(0, W, 0, base, 0, 'concreto', CONC, passo=12.)
    h = (H - base) / n; m = max(1, round(W / mod)); mw = W / m; pano = estilo.startswith('vidro'); brise = estilo == 'brise'; hotel = estilo == 'hotel'; esc = estilo == 'escola'
    pei, ver = (.5, h) if pano else (.75, h - .2) if brise else (.16, h - .3) if hotel else (1.0, h - .45); pilar = .0 if pano or brise else .45 if hotel else mw * .24 if casa else .4
    for a in range(n):
        v = base + a * h; terreo = not a and not casa and not esc and estilo != 'quartel'; b, t = (.1, h - .4) if terreo else (pei, ver); tx, cx = ('saguao', (.95, 1, .97)) if terreo else (vidro, cv); lz = .55 if terreo else luz
        # distante: três faixas inteiras
        f.parede(0, W, v, v + b, 0, pele, cp, 999., nivel=LONGE); f.parede(0, W, v + b, v + t, 0, tx, tuple(c * .85 for c in cx), inteira=(m, 1), noite=.3 if terreo else .16 if not esc else .03, nivel=LONGE); (t < h) and f.parede(0, W, v + t, v + h, 0, pele, cp, 999., nivel=LONGE)
        f.parede(0, W, v, v + b, 0, pele, cp, 14., luz=(.88, 1), **P); (t < h) and f.parede(0, W, v + t, v + h, 0, pele, cp, 14., **P); k = 0; seg = rng.random(m) < lz; i0 = rng.integers(m)
        if not casa and not hotel and rng.random() < .3: seg[i0:i0 + rng.integers(2, 7)] = True
        for k in range(m):
            u, w = k * mw, (k + 1) * mw; g = pilar / 2; q = rng.uniform(.8, 1.08); noite = rng.uniform(.55, .95) if seg[k] else .03; c = tuple(x * q for x in cx)
            if g: f.parede(u, u + g, v + b, v + t, 0, pele, cp, 99., **P); f.parede(w - g, w, v + b, v + t, 0, pele, cp, 99., **P)
            if casa and estilo == 'casa_frente' and not a and k == m // 2: x = (u + w) / 2; f.parede(u + g, x - 1, v + b, v + t, 0, pele, cp, **P); f.parede(x + 1, w - g, v + b, v + t, 0, pele, cp, **P); f.parede(x - 1, x + 1, v + b, v + t, 0, pele, cp, **P); f.parede(x - .95, x + .95, v, v + 2.25, .04, 'porta_casa', (1, 1, 1), inteira=(1, 1), **P); f.caixa(x - 1.4, x + 1.4, v + 2.4, v + 2.55, 0, .9, 'concreto', SOL, 'ftbed', **D); o.luzes.append((*f.p(x, v + 2.2, 1), 6, .6)); continue
            if hotel and not terreo: f.vao(u + g, w - g, v + b, v + t, .9, vidro, c, cor_reb=SOL, noite=noite, **P); f.caixa(u + g, w - g, v + b, v + b + .95, -.08, .04, 'vidro_escuro', (1.3, 1.45, 1.5), 'ft', **P); continue
            if esc and (k + a) % 5 == 2: f.vao(u + g, w - g, v + b, v + t, .16, 'cobogo', c, cor_reb=SOL, inteira=None, **P); continue
            f.vao(u + g, w - g, v + b, v + t, .06 if pano else .3 if brise else .2, tx, c, reb=pele, cor_reb=cp, noite=noite, chao=not pano, **P)
            if not (pano or brise or esc or terreo): f.caixa(u + g - .1, w - g + .1, v + b - .07, v + b, 0, .1, 'empena', SOL, 'ft', **D); (rng.random() < .16 and not casa) and ar(f, (u + w) / 2 - .3, v + .3, rng)
        if terreo and W > 9:
            o.luzes += [(*f.p(u, v + 2.7, 1), 7, .5) for u in np.arange(W / 2 % 12 if W > 24 else W / 2, W, 12)]; f.caixa(0, W, v + h - .42, v + h - .2, 0, .5, 'empena', SOL, 'ftbed', passo=40., **P)
        elif not pano and not casa: f.caixa(0, W, v + h - .1, v + h + .06 if a < n - 1 else v + h, 0, .3 if brise else .14, 'empena', SOL, 'ftb', passo=40., **P)
    if brise and H - base > pe * 1.4:
        for k in range(m * 2 + 1): u = min(k * mw / 2, W - .1); f.caixa(u, u + .1, base + h, H - .2, 0, .32, 'liso', (.78, .77, .72), 'fed', passo=99., **D)
    if pano:
        for k in range(m + 1): u = min(k * mw, W - .1); f.caixa(u, u + .1, base + h, H, 0, .12, 'liso', faixa[1], 'fed', passo=99., **D)
    if esc: f.parede(0, W, base, base + 1.0, .02, 'liso', (.55, .68, .88), 14., luz=(.8, 1), **P)
def cobertura(o, t, rng):
    """Casa de máquinas, caixa d'água, condensadores e antena sobre uma laje (triângulos horizontais de um prédio)."""
    lo, hi = t.min((0, 1)), t.max((0, 1)); z = hi[2]
    def cabe(x, y, r):
        for p in ((x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r), (x, y)):
            a, e, f = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; d = e[:, 0] * f[:, 1] - f[:, 0] * e[:, 1]; d = np.where(np.abs(d) < 1e-9, 1e-9, d); u = ((p[0] - a[:, 0]) * f[:, 1] - f[:, 0] * (p[1] - a[:, 1])) / d; v = (e[:, 0] * (p[1] - a[:, 1]) - (p[0] - a[:, 0]) * e[:, 1]) / d
            if not ((u > -.001) & (v > -.001) & (u + v < 1.001)).any(): return False
        return True
    area = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]).sum() / 2; postos = []; n = int(np.clip(area / 260, 1, 9))
    for i in range(n * 5):
        x, y = rng.uniform(lo[:2], hi[:2]) if i else (lo[:2] + hi[:2]) / 2; g = not postos; r = 3.4 if g else 1.3
        if len(postos) >= n or not cabe(x, y, r + .8) or any(np.hypot(x - a, y - b) < r + c + 1 for a, b, c in postos): continue
        postos.append((x, y, r))
        if g: o.cubo((x - 3, y - 2.4, z), (x + 3, y + 2.4, z + 2.8), 'escorrido', CONC, colide=True); o.cubo((x - 1.4, y - 1.4, z + 2.8), (x + 1.4, y + 1.4, z + 4.3), 'concreto', (.95, .97, 1.02), nivel=PERTO); antena(o, x + 2.2, y + 1.6, z + 2.8, 3.6, rng)
        else: o.cubo((x - .8, y - .6, z), (x + .8, y + .6, z + 1.2), 'maquina', (1.2, 1.18, 1.12), 'ventilador', DETALHE)
GERADORES = dict(ministerio=ministerio, bloco=bloco, portaria=portaria, comercio=comercio)
