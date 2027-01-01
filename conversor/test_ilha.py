"""Testes da ilha, sem o GTA. Rode python -m unittest discover -s conversor."""
import os
import struct
import tempfile
import unittest
import zlib

import instalar_ilha as ilha

P, U = struct.pack, struct.unpack_from


def bloco(area, x, y):
    """nodesN.dat com dois nós de carro ligados um ao outro e um de pedestre, a partir de (x, y) metros."""
    def no(i, dx, liga, quantas): return P('<IIhhhhHHHBBI', 0, 0, (x + dx) * 8, y * 8, 80, 0x7FFE, liga, area, i, 8, 1, quantas)
    trecho = P('<hhHHbbBBH', x * 8, y * 8, area, 0, 100, 0, 8, 1, 0)
    ligacoes = P('<4H', area, 1, area, 0)
    return P('<5I', 3, 2, 1, 1, 2) + no(0, 0, 0, 1) + no(1, 50, 1, 1) + no(2, 5, 2, 0) + trecho + ligacoes + b'\x11' * 768 + P('<2H', area << 10, area << 10) + bytes([50, 50]) + b'\x22' * 192 + bytes([1, 2]) + b'\x33' * 192


def gxt(entradas, outra=b'MISSAO1\0TKEY'):
    dados = b''; chaves = []
    for c, t in entradas.items(): chaves.append((zlib.crc32(c.encode()) ^ 0xFFFFFFFF, len(dados))); dados += t + b'\0'
    chaves.sort(); tab = b'TKEY' + P('<I', 8 * len(chaves)) + b''.join(P('<II', o, h) for h, o in chaves) + b'TDAT' + P('<I', len(dados)) + dados; tab += b'\0' * (-len(tab) % 4)
    return b'\x04\0\x08\0TABL' + P('<I', 24) + b'MAIN\0\0\0\0' + P('<I', 36) + outra[:8] + P('<I', 36 + len(tab)) + tab + outra


def le_gxt(g, chave):
    """Busca binária, como o jogo faz."""
    o, = U('<I', g, 20); k, = U('<I', g, o + 4); h = zlib.crc32(chave.encode()) ^ 0xFFFFFFFF; a, b = 0, k // 8
    while a < b:
        m = (a + b) // 2; d, c = U('<II', g, o + 8 + 8 * m)
        if c == h: i = o + 16 + k + d; return g[i:g.index(0, i)]
        a, b = (m + 1, b) if c < h else (a, m)


class Rotas(unittest.TestCase):
    def test_san_andreas_fica_no_meio(self):
        self.assertEqual(ilha.bloco_novo(0), 12 + 12 * 32)  # canto sudoeste: x = y = -3000
        self.assertEqual(ilha.bloco_novo(63), 19 + 19 * 32)
        self.assertEqual(ilha.radar_novo(0), 18 + 18 * 48)

    def test_desloca_nos_e_enderecos(self):
        d = ilha.fla4(bloco(9, -2200, -2200), 6750, -750, 4); novo = ilha.bloco_novo(9, 6750, -750)  # bloco 9: x e y de -2250 a -1500
        self.assertEqual(U('<5I', d, 8), (3, 2, 1, 1, 2)); self.assertEqual(U('<2H', d, 28 + 18), (novo, 0))
        x, y, z = (v / 8 for v in U('<3i', d, 28 + 28)); self.assertEqual((x, y, z), (4550, -2950, 14))
        self.assertEqual(novo, int((x + 12000) // 750) + 32 * int((y + 12000) // 750))
        lig = 28 + 3 * 44 + 24; self.assertEqual(U('<4H', d, lig), (novo, 1, novo, 0)); self.assertEqual(U('<2I', d, lig + 8 + 768), (novo << 16, novo << 16)); self.assertTrue(d.endswith(b'EOF\0'))

    def test_bloco_vazio(self): self.assertEqual(ilha.fla4(bytes(20)), ilha.BLOCO_VAZIO)

    def test_bloqueios_mudam_so_o_bloco(self): self.assertEqual(ilha.bloqueios(P('<I4H', 2, 0, 7, 63, 9)), P('<I4H', 2, ilha.bloco_novo(0), 7, ilha.bloco_novo(63), 9))


class Textos(unittest.TestCase):
    def test_acrescenta_sem_estragar_o_resto(self):
        g = gxt({'AAA': b'um', 'ZZZ': b'dois', 'SAN_AND': b'San Andreas'}); n = ilha.acrescenta_texto(g, 'BRASIL', 'Brasilia')
        for c, t in (('AAA', b'um'), ('ZZZ', b'dois'), ('SAN_AND', b'San Andreas'), ('BRASIL', b'Brasilia')): self.assertEqual(le_gxt(n, c), t)
        o, = U('<I', n, 32); self.assertEqual(n[o:], b'MISSAO1\0TKEY'); self.assertEqual(o % 4, 0)
        with self.assertRaises(ValueError): ilha.acrescenta_texto(n, 'BRASIL', 'de novo')

    def test_zona_entra_antes_do_fim(self): self.assertEqual(ilha.zonas('zone\nA, 0\nend\n', [('BRASIL', 1, 2, 3, 4, 5, 6)]), 'zone\nA, 0\nBRASIL, 0, 1, 2, 3, 4, 5, 6, 1, BRASIL\nend\n')


class Agua(unittest.TestCase):
    def test_mar_cobre_tudo_menos_as_terras(self):
        i = dict(limites=(4250, -3050, 9350, 1550), lago=(8200, -1650, 9350, 1550, 3.2)); ls = ilha.agua('processed\n', i).splitlines()[1:]; self.assertTrue(all(len(l.split()) == 29 for l in ls)); area = 0
        for l in ls[:-1]: v = [float(x) for x in l.split()]; self.assertEqual(v[2], 0); area += (v[7] - v[0]) * (v[15] - v[1])
        self.assertEqual(area, 24000 ** 2 - 6000 ** 2 - 5100 * 4600)


class Fla(unittest.TestCase):
    def test_liga_so_o_necessario(self):
        base = '\n'.join(f'#{k} = 1' for k in ilha.LIMITES); r = ilha.ajusta_fla(base + '\nPeds = 3800\nauthor = x\n; Buildings = nota').splitlines()
        self.assertIn('Paths map size = 24000', r); self.assertIn('#Peds = 3800', r); self.assertIn('author = x', r); self.assertIn('; Buildings = nota', r)
        with self.assertRaises(ilha.Erro): ilha.ajusta_fla('author = x')
    def test_opcional_pode_faltar(self):
        r = ilha.ajusta_fla('\n'.join(f'#{k} = 1' for k in ilha.LIMITES if k not in ilha.OPCIONAIS)); self.assertNotIn('Fix crashes', r)


class Img(unittest.TestCase):
    def test_junta(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = d + '/a.img', d + '/b.img'; ent = [(b'um.dff', b'1' * 3000), (b'dois.txd', b'2' * 10)]; pos = 1; dirs = corpo = b''
            for n, c in ent: t = (len(c) + 2047) // 2048; dirs += P('<IHH24s', pos, t, 0, n); corpo += c.ljust(t * 2048, b'\0'); pos += t
            with open(a, 'wb') as f: f.write((b'VER2' + P('<I', 2) + dirs).ljust(2048, b'\0') + corpo)
            ilha.junta_img(a, b, {'dois.txd': b'novo'}, [(f'nodes{i}.dat', ilha.BLOCO_VAZIO) for i in range(200)] + [('fim.dat', b'fim')])
            with open(b, 'rb') as f:
                q = {ilha.nome_de(x): U('<IH', x) for x in ilha.indice(f)}
                def le(n): f.seek(q[n][0] * 2048); return f.read(q[n][1] * 2048).rstrip(b'\0')
                self.assertEqual(len(q), 203); self.assertEqual(le('um.dff'), b'1' * 3000); self.assertEqual(le('dois.txd'), b'novo'); self.assertEqual(le('nodes7.dat'), ilha.BLOCO_VAZIO.rstrip(b'\0')); self.assertEqual(le('fim.dat'), b'fim')
                pos = [U('<IH', x) for x in (f.seek(0), ilha.indice(f))[1]]
            for (o, t), (p, _) in zip(pos, pos[1:]): self.assertEqual(o + t, p)  # o motor lê vizinhos do índice de uma vez
            self.assertEqual(sum(pos[-1]) * 2048, os.path.getsize(b))

    def test_vagos_vao_para_o_fim(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = d + '/a.img', d + '/b.img'
            with open(a, 'wb') as f: f.write((b'VER2' + P('<I', 0)).ljust(2048, b'\0'))
            ilha.junta_img(a, b, {}, [('x.txd', b'x'), ('vago.txd', b'?'), ('y.dff', b'y')]); ilha.junta_img(b, a, {}, [('z.dat', b'z')], ['vago.txd', 'outro.txd'])
            with open(a, 'rb') as f: self.assertEqual([(ilha.nome_de(x), *U('<IH', x)) for x in ilha.indice(f)], [('x.txd', 1, 1), ('y.dff', 2, 1), ('z.dat', 3, 1), ('vago.txd', 4, 0), ('outro.txd', 4, 0)])


if __name__ == '__main__': unittest.main()
