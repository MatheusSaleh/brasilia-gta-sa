"""Gera os marcos de Brasília. Execute com python modelos/gerar.py."""

from itertools import pairwise
from math import cos, pi, sin, sqrt, tau

import numpy as np
from malha import (
    ACO,
    AGUA,
    AMBOS,
    BRANCO,
    BRONZE,
    CIMENTO,
    COL,
    LONGE,
    PERTO,
    VIDRO,
    Malha,
)


def escada(m, a, b, largura, n):
    """Pisos e espelhos visuais, com um único plano contínuo para a física."""
    p = np.linspace(a, b, n + 1)
    for u, v in pairwise(p):
        m.rampa((*u[:2], v[2]), v, largura, v[2] - u[2] + 0.08, nivel=PERTO, col=False)
    m.rampa(a, b, largura, nivel=LONGE)


def ministerios(m):
    # Complemento da fachada de fachadas.ministerio, com a entrada voltada para -Y.
    # Colisão da lâmina e do térreo recuado, inclusive os pilares soltos da fachada.
    m.caixa(0, 0, 17, 100, 3.75, 34.25, nivel=COL)
    m.caixa(0, 0, 12.2, 100, 0, 3.75, nivel=COL)
    for s in (-1, 1):
        m.caixa(0, 49.55 * s, 17, 0.9, 0, 3.75, nivel=COL)
        for k in range(2, 28, 2):
            m.caixa(8.2 * s, -49.1 + k * 98.2 / 28, 0.6, 0.6, 0, 3.75, nivel=COL)
    m.caixa(0, 72, 30, 12, -9, 22, CIMENTO, col=True)
    for s in (-1, 1):
        for z in (1, 5, 9):
            m.caixa(0, 72 + s * 6, 29, 0.15, z, 3.1, VIDRO, luz=0.18)
            m.caixa(0, 72 + s * 6, 30, 1, z + 3.1, 0.17, nivel=PERTO)
    m.caixa(0, 58, 4.4, 16, 4.2, 3.3, VIDRO, col=True, luz=0.25)
    for z in (4, 7.5):
        m.caixa(0, 58, 5, 16, z, 0.2)
    for y in range(51, 66, 2):
        for s in (-1, 1):
            m.caixa(2.23 * s, y, 0.1, 0.1, 4.2, 3.3, ACO, PERTO)
    # Escada de emergência em dois lances com patamares e guarda-corpos.
    for x in (9, 12.4):
        for y in (25, 35):
            m.caixa(x, y, 0.3, 0.3, -6, 44, ACO, col=True)
    for andar in range(10):
        z = andar * 3.8
        for j, (x, y, d) in enumerate(((9.9, 26, 1), (11.5, 34, -1))):
            h = z + j * 1.9
            m.caixa(10.7, y - d, 4.4, 2, h - 0.18, 0.18, CIMENTO, col=True)
            escada(m, (x, y, h), (x, y + 8 * d, h + 1.9), 1.6, 11)
            for k in (0, 4, 8):
                m.haste(
                    (x + 0.75, y + k * d, h + 0.2375 * k),
                    (x + 0.75, y + k * d, h + 0.2375 * k + 1),
                    0.05,
                    ACO,
                    lados=4,
                )
            m.haste((x + 0.75, y, h + 1), (x + 0.75, y + 8 * d, h + 2.9), 0.07, ACO)
    m.caixa(10.7, 25, 4.4, 2, 37.82, 0.18, CIMENTO, col=True)


def concha(m, x, y, r, z, h):
    for n, k, nivel in ((64, 14, PERTO), (20, 5, LONGE)):
        perfil = [(r * cos(a), z + h * sin(a)) for a in np.linspace(0, pi / 2, k + 1)]
        m.giro(x, y, perfil, n, BRANCO, nivel, nivel == LONGE)


def lago(m, x, y, a, b, h):
    m.caixa(x, y, a, b, h - 8, 8, CIMENTO, col=True)
    m.caixa(x, y, a - 0.8, b - 0.8, h, 0.05, AGUA, luz=0.08)


def congresso(m):
    # Cota zero no centro do terreno. A calçada do Eixo termina 3,02 m acima dessa cota.
    m.caixa(0, 0, 80, 240, -7, 18.2, VIDRO, col=True, luz=0.18)
    for y in np.arange(-118, 119, 4):
        m.caixa(-40, y, 0.7, 0.22, -6, 17.2, ACO, PERTO)
    m.caixa(0, 0, 81, 241, 11.2, 0.8, col=True)
    m.rampa((-100, 0, 3.02), (-40.5, 0, 12), 10, 0.55)
    for s in (-1, 1):
        m.rampa((-100, 5 * s, 3.32), (-40.5, 5 * s, 12.3), 0.25, 0.65)
        lago(m, -63, 52 * s, 42, 85, 4.8)
        y = s * 15
        m.caixa(25, y, 10, 22, 12, 88, col=True)
        for f in (-1, 1):
            m.caixa(25 + 5 * f, y, 0.15, 21, 12.8, 85.4, VIDRO, luz=0.17)
            for i in range(1, 25):
                m.caixa(25 + 5 * f, y, 0.4, 21, i * 3.5 + 12, 0.16, BRANCO, PERTO)
            for dy in range(-10, 11, 2):
                m.caixa(25 + 5 * f, y + dy, 0.35, 0.1, 12.8, 85.4, ACO, PERTO)
    m.caixa(25, 0, 8, 8, 51, 6, VIDRO, col=True)
    concha(m, -3, 60, 20, 12, 12.8)
    m.giro(-3, -60, [(8, 12), (8, 14.5)], 24, CIMENTO, col=True)
    for n, k, nivel in ((72, 16, PERTO), (20, 6, LONGE)):
        perfil = [(31 * t, 14 + 15 * t * t) for t in np.linspace(0, 1, k + 1)]
        perfil += [(r * 0.98, h + 0.55) for r, h in reversed(perfil)]
        m.giro(-3, -60, perfil, n, BRANCO, nivel, nivel == LONGE)


def figura(m, x, y, z, h, braco=0):
    def p(u, v):
        return (x + u * h, y, z + v * h)

    m.haste(p(0, 0.4), p(0, 0.82), 0.10 * h, BRONZE, AMBOS, fim=0.075 * h)
    m.haste(p(0, 0.82), p(0, 1), 0.061 * h, BRONZE, AMBOS, fim=0.055 * h)
    for s in (-1, 1):
        m.haste(p(s * 0.06, 0), p(s * 0.035, 0.45), 0.036 * h, BRONZE, AMBOS)
        m.haste(p(0, 0.78), p(s * 0.16, 0.5 + (braco if s == 1 else 0)), 0.028 * h, BRONZE, AMBOS)
    m.caixa(x, y, h * 0.22, h * 0.18, z, h, CIMENTO, COL)


def catedral(m):
    vitral = [
        (0.2, 0.52, 0.82),
        (0.25, 0.72, 0.8),
        (0.76, 0.91, 1),
        (0.12, 0.32, 0.72),
        (0.24, 0.63, 0.54),
        (0.87, 0.85, 0.71),
    ]
    for i in range(16):

        def p(t, u=0, dr=0, i=i):
            a = tau * (i + u) / 16
            r = sqrt(6**2 + (40 * (t - 0.74)) ** 2) + dr
            return (r * cos(a), r * sin(a), -1 + 41 * t)

        for nivel, n in ((PERTO, 20), (LONGE, 4)):
            for j in range(n):
                t, v = j / n, (j + 1) / n
                a, b = p(t), p(v)
                if nivel == PERTO:
                    m.haste(a, b, 1.1 - 0.56 * t, BRANCO, nivel, lados=6, fim=1.1 - 0.56 * v)
                else:
                    m.haste(a, b, 0.88, BRANCO, nivel, True, lados=3)
                if v > 0.8:
                    continue
                k = 4 if nivel == PERTO else 1
                for l in range(k):
                    u, w = l / k, (l + 1) / k
                    cor = vitral[(i + l + int(3 * sin(j * 0.6 + i))) % 6]
                    m.face(
                        [p(t, u, -0.45), p(t, w, -0.45), p(v, w, -0.45), p(v, u, -0.45)],
                        ('liso', cor),
                        nivel,
                        nivel == LONGE,
                        0.34,
                    )
    m.giro(0, 0, [(31, -3), (31, 0.45), (0, 0.45)], 32, CIMENTO, col=True)
    m.giro(0, 0, [(6, 31), (0, 31.4)], 24, BRANCO)
    m.haste((0, 0, 31), (0, 0, 46), 0.23, ACO, AMBOS)
    m.haste((-2.5, 0, 43), (2.5, 0, 43), 0.21, ACO, AMBOS)
    concha(m, 41, 8, 9, 0.1, 5)
    m.giro(41, 8, [(9, -2), (9, 0.1)], 20, CIMENTO, col=True)
    # Campanário com pé alargado e quatro caixas abertas no alto.
    for i in range(12):

        def pe(t):
            w = 0.56 + 5 * (1 - t) ** 3
            return [(x - 37, y, 22 * t - 3) for x, y in ((-w, 19), (w, 19), (w, 21), (-w, 21))]

        m.prisma(pe(i / 12), pe((i + 1) / 12), BRANCO, PERTO)
    m.caixa(-37, 20, 1.25, 2, -3, 22, BRANCO, LONGE, True)
    m.caixa(-37, 20, 13, 2, 19, 1, col=True)
    for x in np.linspace(-41.8, -32.2, 5):
        m.caixa(x, 20, 0.24, 2, 20, 2.7, BRANCO, PERTO)
    for i in range(4):
        x = -40.6 + 2.4 * i
        m.haste((x, 20, 20), (x, 20, 22), 0.83, BRONZE, PERTO, fim=0.35)
        figura(m, (-1 if i % 2 else 1) * (5 + 2 * (i // 2)), 34 + i // 2 * 3, -0.3, 3.3, 0.35 * i / 3)


def palacio(m, tipo):
    # Planalto, STF e Alvorada usam ritmos e orientações diferentes dos apoios.
    alvorada, stf = tipo == 'alvorada', tipo == 'stf'
    a, b, h = (110, 30.5, 9) if alvorada else (88, 64, 13)
    m.caixa(0, 0, a + 2, b + 2, -1, 1.35, col=True)
    m.caixa(0, 0, a - 12, b - 14, 0.35, h - 0.35, VIDRO, col=True, luz=0.21)
    m.caixa(0, 0, a, b, h, 1.3, col=True)
    for z in np.linspace(0.5, h, 4)[1:-1]:
        m.caixa(0, 0, a - 11, b - 13, z, 0.24, BRANCO, PERTO)
    for s in (-1, 1):
        for x in np.arange(-a / 2 + 6, a / 2 - 5, 2):
            m.caixa(x, s * (b / 2 - 7), 0.12, 0.35, 0.35, h - 0.35, ACO, PERTO)
        l = (b if stf else a) / 2
        for x in np.linspace(-l + 5, l - 5, 11 if alvorada else 8):
            if abs(x) < 10 and not alvorada:
                continue

            def p(t, u, d, x=x, s=s):
                if alvorada:
                    w = 0.23 + 4.58 * (1 - sqrt(max(0, 1 - (2 * t - 1) ** 2)))
                    c = (x + u * w, s * (b / 2 - 0.5) + d)
                else:
                    # Na praça a curva dos apoios se vê de perfil.
                    borda = (a if stf else b) / 2
                    recuo = 7 * sqrt(max(0, 1 - (1 - t) ** 2)) if not stf else 7 * (1 - (1 - t) ** 4)
                    c = (x + d, s * (borda - (recuo + 0.4) * (1 - u) / 2))
                return (*(c[::-1] if stf else c), 0.35 + (h - 0.35) * t)

            for nivel, n in ((PERTO, 16), (LONGE, 4)):
                for i in range(n):

                    def anel(t, s=s):
                        pts = [p(t, u, d) for u, d in ((-1, -0.44), (1, -0.44), (1, 0.44), (-1, 0.44))]
                        return pts[::-1] if not alvorada and ((s > 0) != stf) else pts

                    q, r = anel(i / n), anel((i + 1) / n)
                    for j in range(4):
                        m.face([q[j - 1], q[j], r[j], r[j - 1]], BRANCO, nivel, nivel == LONGE)
    if stf:
        escada(m, (0, 46, 0), (0, 32, 4.5), 16, 26)
        m.caixa(0, 28.5, 16, 7, 0.35, 4.15, col=True)
    elif not alvorada:
        m.rampa((0, -64, -0.06), (0, -32, 6), 9, 0.55)
        m.caixa(0, -28.5, 9, 7, 5.45, 0.55, col=True)
        for s in (-1, 1):
            lago(m, 26 * s, -41, 33, 14, 0.21)
    else:
        lago(m, 0, -36, 96, 24, 0.16)


def praca(m):
    for i in range(24):
        a = tau * i / 24
        m.haste((3 * cos(a), 3 * sin(a), -0.3), (0.6 * cos(a), 0.6 * sin(a), 92), 0.17, ACO, PERTO, lados=4)
    m.haste((0, 0, -0.2), (0, 0, 100), 0.64, ACO, AMBOS, True)
    # Duas faces da bandeira, onduladas.
    for lado in (-1, 1):

        def ponto(x, z, lado=lado):
            return (x, 1.2 * sin(x * 0.38) + lado * 0.03, z + 0.8 * sin(0.26 * x))

        for i in range(20):
            for z in range(86, 100):
                dx, dz = abs(i - 9.5), abs(z - 92.5)
                cor = (0.04, 0.58, 0.27)
                if dx / 8.6 + dz / 5.8 < 1:
                    cor = (1, 0.81, 0.07)
                if dx * dx + dz * dz < 11:
                    cor = (0.1, 0.26, 0.63) if z != 93 else (1, 1, 1)
                q = [ponto(i, z), ponto(i + 1, z), ponto(i + 1, z + 1), ponto(i, z + 1)]
                m.face(q[::lado], ('liso', cor), luz=0.15)
    # Pombal vazado e os dois guerreiros com lanças.
    for x in (44, 47):
        m.caixa(x, 65, 0.47, 3.3, -0.2, 15, col=True)
    for z in np.arange(0.2, 15, 0.53):
        m.caixa(45.5, 65, 2.8, 3.3, z, 0.15, CIMENTO, PERTO)
    m.caixa(45.5, 65, 3.5, 3.5, 14.8, 0.45, col=True)
    m.caixa(-65, -38, 7, 3, -0.1, 0.6, CIMENTO, col=True)
    for x in (-66.4, -63.6):
        figura(m, x, -38, 0.5, 8)
        m.haste((x + 1, -38, 0.5), (x + 1, -38, 10), 0.07, BRONZE, AMBOS)


def arcos(m, justica):
    # As arcadas são vazadas. As caixas de colisão ficam apenas nos pilares.
    base = 3.6 if justica else 2.3
    lago(m, 0, 0, 88, 90, base)
    m.caixa(0, 0, 68, 68, base, 14, VIDRO, col=True, luz=0.18)
    m.caixa(0, 0, 84, 84, base + 14, 1, CIMENTO, col=True)
    for lado in range(4):
        n = 8 if justica and lado == 0 else 14

        def p(u, d, z, lado=lado):
            x, y = u, -41 + d
            for _ in range(lado):
                x, y = -y, x
            return x, y, z + base

        for i in range(n):
            a, b = -41 + 82 * i / n, -41 + 82 * (i + 1) / n
            x, y, z = p(a, 0, 0)
            m.caixa(x, y, 1, 1, z, 14, CIMENTO, AMBOS, True)
            for j in range(10):

                def curva(k, a=a, b=b):
                    t = pi * k / 10
                    return (a + b) / 2 - (b - a - 1) * cos(t) / 2, 13.8 - (b - a - 1) * (1 - sin(t)) / 2

                u, h = curva(j)
                v, k = curva(j + 1)
                for d in (-0.5, 0.5):
                    q = [p(u, d, h), p(v, d, k), p(v, d, 14), p(u, d, 14)]
                    m.face(q if d < 0 else q[::-1], CIMENTO, PERTO)
                m.face([p(u, -0.5, h), p(u, 0.5, h), p(v, 0.5, k), p(v, -0.5, k)], CIMENTO, PERTO)
    if justica:
        for i, x in enumerate(np.linspace(-25, 25, 6)):
            z = base + 6 + (i * 3) % 7
            m.caixa(x, -39, 3, 10, z, 0.65, CIMENTO, col=True)
            for j in range(7):
                m.caixa(
                    x + j * 0.4 - 1.2,
                    -44,
                    0.39,
                    0.13,
                    base,
                    z - base + 0.6,
                    ('liso', (0.55 + j % 3 * 0.1, 0.81, 0.88)),
                    PERTO,
                    luz=0.32,
                )
            m.caixa(x, -44, 2.8, 0.12, base, z - base, AGUA, LONGE)
    s = 1 if justica else -1
    m.rampa((0, 57 * s, 0.25), (0, 45 * s, base + 0.3), 6)
    m.caixa(0, 39.5 * s, 6, 11, base, 0.3, col=True)


def torre_tv(m):
    # Base triangular, mezanino, mirante e treliça metálica.
    def p(i, z):
        r = np.interp(z, [0, 75, 185], [20, 5.5, 1.5])
        return (r * cos(tau * i / 3), r * sin(tau * i / 3), z)

    for i in range(3):
        for a, b in ((-3, 75), (75, 185)):
            m.haste(p(i, a), p(i, b), 1.4 if a < 0 else 0.64, ACO, AMBOS, True)
        for z in range(5, 185, 6):
            m.haste(p(i, z), p(i + 1, z), 0.21, ACO, lados=4)
            m.haste(p(i, z), p(i + 1, z + 6), 0.19, ACO, lados=4)
            m.haste(p(i + 1, z), p(i, z + 6), 0.19, ACO, lados=4)
    for z, r in ((14, 24), (75, 10)):
        m.giro(0, 0, [(0, z - 4), (r, z), (r, z + 1), (0, z + 1)], 12, BRANCO, col=True)
        m.giro(0, 0, [(r - 0.7, z + 1), (r - 0.7, z + 4)], 12, VIDRO)
        m.giro(0, 0, [(r, z + 4), (r, z + 4.5), (0, z + 4.5)], 12, BRANCO, col=True)
    m.haste((0, 0, 184), (0, 0, 224), 0.87, BRANCO, AMBOS, fim=0.31)
    for z in range(186, 222, 6):
        m.haste((0, 0, z), (0, 0, z + 3), 0.94, ('liso', (0.98, 0.22, 0.12)), AMBOS)


def rodoviaria(m):
    m.caixa(0, 0, 60, 240, 7, 0.8, CIMENTO, col=True)
    m.caixa(0, 0, 58, 238, 7.8, 2.8, VIDRO, col=True, luz=0.26)
    m.caixa(0, 0, 61, 241, 10.6, 0.7, col=True)
    for y in range(-116, 117, 10):
        for x in (-24, 0, 24):
            m.caixa(x, y, 1.1, 1.1, -4, 11, CIMENTO, col=True)
            m.caixa(x, y, 6, 1.1, 6, 1, CIMENTO, PERTO)
        m.caixa(0, y, 29, 0.45, 5.7, 0.25, ('liso', (1, 0.92, 0.73)), PERTO, luz=0.8)
    m.rampa((75, 0, -3.1), (30, 0, 7.8), 12, 0.65)


def teatro(m):
    def q(t, u, s):
        return (u * (65 - 50 * t), (32 - 22 * t) * s, 46 * t)

    for s in (-1, 1):
        m.face([q(0, -1, s), q(0, 1, s), q(1, 1, s), q(1, -1, s)][::-s], BRANCO, col=True)
        m.face([q(0, s, -1), q(0, s, 1), q(1, s, 1), q(1, s, -1)][::s], VIDRO, col=True, luz=0.18)
        for i in range(16):
            t = (i + 0.5) / 16
            for x in range(-60, 62, 3):
                if abs(x) > 63 - 50 * t:
                    continue
                w = 1 + ((i * 17 + x * 7) % 9) * 0.19
                m.caixa(x, s * (32 - 22 * t), w, w + 1, 46 * t - w / 2, w, BRANCO, PERTO)
    m.caixa(0, 0, 30, 20, 46, 0.35, col=True)


def museu(m):
    concha(m, 0, 0, 38, 0, 26.25)
    m.giro(0, 0, [(38, -3), (38, 0)], 48, BRANCO, col=True)
    for a, b in pairwise(np.linspace(-pi * 0.82, pi * 0.42, 49)):

        def p(t):
            r = 32 + 13 * sin((t + 0.82 * pi) / 1.24)
            return (r * cos(t), r * sin(t), 13 + 4 * sin(t))

        m.rampa(p(a), p(b), 3, 0.85)
    m.rampa((0, -45, -0.3), (0, -34, 6), 5)
    m.rampa((45, 0, -0.6), (32, 0, 10), 4)


def biblioteca(m):
    m.caixa(0, 0, 86, 25, -3, 6.8, VIDRO, col=True)
    m.caixa(0, 0, 90, 30, 3.8, 21.2, col=True)
    for s in (-1, 1):
        m.caixa(0, s * 15, 87, 0.2, 5, 19, VIDRO, luz=0.24)
        for x in (-41, 0, 41):
            m.caixa(x, 16 * s, 4.2, 3, -3, 29, col=True)
        for z in np.arange(5, 24, 0.56):
            m.caixa(0, s * 15.5, 87, 1, z, 0.12, BRANCO, PERTO)
        for x in range(-42, 43, 6):
            m.caixa(x, s * 15.5, 0.22, 1, 5, 19, BRANCO, PERTO)
            m.caixa(x, s * 14, 0.6, 0.6, -3, 6.8, CIMENTO, PERTO, True)


def ponte_jk(m):
    # Vãos de 200 m. Os estais encontram as duas bordas externas do tabuleiro.
    for i in range(3):

        def p(t, i=i):
            return ((i - 1) * 250 + 100 * t, (-1) ** i * 20 * t, 63 * (1 - t * t) - 0.6)

        for n, nivel in ((40, PERTO), (12, LONGE)):
            for j in range(n):
                a, b = p(j * 2 / n - 1), p((j + 1) * 2 / n - 1)
                m.haste(a, b, 1.85, BRANCO, nivel, lados=8 if nivel == PERTO else 4)
        for t in np.linspace(-0.91, 0.91, 19):
            x, y, z = p(t)
            for s in (-1, 1):
                m.haste((x, y, z), (x, 12.4 * s, 1), 0.105, BRANCO, lados=4)


def memorial_jk(m):
    m.caixa(0, 0, 48, 48, -4, 13, col=True)
    m.caixa(0, -24, 19, 1, -2, 6, VIDRO, col=True)
    m.haste((0, -26, -2), (0, -26, 28), 1.7, BRANCO, AMBOS, True, fim=1)
    # Faixa de concreto em balanço à esquerda da estátua.
    for j in range(28):

        def secao(t):
            x = -6 * sin(3.42 * t)
            h = 28 + 10 * (0.5 - 0.5 * cos(pi * t))
            return [(x, y, h + d * (0.65 + 1.65 * t)) for d, y in ((-1, -27), (-1, -25), (1, -25), (1, -27))]

        m.prisma(secao(j / 28), secao((j + 1) / 28), BRANCO, AMBOS)
    m.caixa(0, -26, 5, 2, 28, 0.5)
    figura(m, 0, -26, 28.5, 4.5, 0.48)


def estadio(m):
    for j in range(3):
        for i in range(96):
            a = tau * i / 96
            x, y = (117 + j * 3.25) * cos(a), (146 + j * 3.25) * sin(a)
            m.haste((x, y, -10), (x, y, 36), 0.6, BRANCO, PERTO, True, lados=6)
            if j == 2 and i % 2 == 0:
                m.haste((x, y, -10), (x, y, 36), 1, BRANCO, LONGE, lados=4)
    for nivel, n in ((PERTO, 96), (LONGE, 40)):
        perfil = [(125, 154, 36), (125, 154, 41), (78, 102, 43), (78, 102, 41), (125, 154, 36)]
        for i in range(n):

            def p(k, q, n=n):
                return (q[0] * cos(tau * k / n), q[1] * sin(tau * k / n), q[2])

            for a, b in pairwise(perfil):
                m.face([p(i, a), p(i + 1, a), p(i + 1, b), p(i, b)], BRANCO, nivel, nivel == LONGE)
            if nivel == PERTO:
                m.haste(p(i, perfil[1]), p(i, perfil[2]), 0.33, ACO)


def buriti(m):
    m.caixa(0, 0, 112, 16, -4, 9, VIDRO, col=True)
    m.caixa(0, 0, 120, 22, 5, 12.6, VIDRO, col=True, luz=0.16)
    m.caixa(0, 0, 124, 26, 17.6, 1.1, col=True)
    for s in (-1, 1):
        for x in range(-57, 58, 6):
            m.caixa(x, s * 10, 0.62, 0.62, -4, 9, col=True)
        for z in np.arange(5, 18, 3.1):
            m.caixa(0, 11 * s, 120, 1.6, z, 0.26)
        for x in range(-59, 60):
            m.caixa(x, 11.4 * s, 0.15, 1.2, 5, 12.6, BRANCO, PERTO)


def qg(m):
    # Concha da Praça Cívica e obelisco em forma de lâmina.
    m.prisma(
        [(-2, -2, -2), (2, -2, -2), (0, 2, -2)], [(-0.3, -0.2, 42), (0.3, -0.2, 42), (0, 0.2, 42)], col=True
    )
    for i in range(48):

        def p(k, r, y):
            return (r * cos(pi * k / 48), y, r * 0.38 * sin(pi * k / 48) - 1.2)

        for r, d in ((40, 1), (38, -1)):
            m.face([p(i, r, 64), p(i, r, 80), p(i + 1, r, 80), p(i + 1, r, 64)][::d], BRANCO, col=True)
        for y, d in ((64, 1), (80, -1)):
            m.face([p(i, 40, y), p(i + 1, 40, y), p(i + 1, 38, y), p(i, 38, y)][::d], BRANCO, col=True)


def superquadra(m):
    # Painel vazado nos dois núcleos de circulação. Bloco de referência de 72 × 12 m.
    for s in (-1, 1):
        m.caixa(36.2 * s, 0, 0.19, 3.2, 0, 18, ('cobogo', (1.24, 1.2, 1.14)))
        for y in (-1.7, 1.7):
            m.caixa(36.2 * s, y, 0.42, 0.2, 0, 18)
        for z in range(0, 19, 3):
            m.caixa(36.2 * s, 0, 0.42, 3.6, z, 0.14, BRANCO, PERTO)


GERADORES = {
    'ministerios': ministerios,
    'congresso': congresso,
    'catedral': catedral,
    'planalto': lambda m: palacio(m, 'planalto'),
    'stf': lambda m: palacio(m, 'stf'),
    'praca': praca,
    'itamaraty': lambda m: arcos(m, False),
    'justica': lambda m: arcos(m, True),
    'torre_tv': torre_tv,
    'rodoviaria': rodoviaria,
    'teatro': teatro,
    'museu': museu,
    'biblioteca': biblioteca,
    'ponte_jk': ponte_jk,
    'memorial_jk': memorial_jk,
    'estadio': estadio,
    'buriti': buriti,
    'qg': qg,
    'alvorada': lambda m: palacio(m, 'alvorada'),
    'superquadra': superquadra,
}


if __name__ == '__main__':
    print('Modelo, próximo, distante, colisão')
    for nome, gerar in GERADORES.items():
        m = Malha()
        gerar(m)
        m.gravar(nome)
