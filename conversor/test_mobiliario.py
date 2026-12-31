"""Testes independentes do GTA. Rode python -m unittest discover -s conversor."""
import math
import os
import struct
import tempfile
import unittest

import instalar
import mobiliario as mob
import numpy as np
from fachadas import Obra


def rua(x0, y0, x1, y1, largura):
    return np.array([x0, y0], float), np.array([x1, y1], float), largura


def frente(giro):
    """Eixo y do modelo no mundo, lendo o quatérnio (0, 0, sen, cos) como o motor lê."""
    z, w = math.sin(giro / 2), math.cos(giro / 2)
    rumo = math.acos(w) * (2 if z < 0 else -2)
    return np.array([-math.sin(rumo), math.cos(rumo)])


class TestGiro(unittest.TestCase):
    def test_eixo_x_aponta_para_a_direita(self):
        for a in np.linspace(-3.1, 3.1, 25):
            direita = np.array([math.cos(a), math.sin(a)])
            f = frente(mob.giro(direita))
            np.testing.assert_allclose((f[1], -f[0]), direita, atol=1e-6)

    def test_pe_do_modelo_cai_no_lugar(self):
        for modelo, (a, b) in mob.PE.items():
            for r in ((1., 0.), (0., 1.), (-.6, .8)):
                x, y = mob._origem(modelo, 50., -20., r)
                np.testing.assert_allclose((x + r[0] * a - r[1] * b, y + r[1] * a + r[0] * b), (50., -20.))


class TestCruzamentos(unittest.TestCase):
    def test_cruz_tem_quatro_chegadas(self):
        c, = mob.cruzamentos([rua(-200, 0, 200, 0, 24), rua(0, -200, 0, 200, 12)])
        self.assertEqual(len(c['chegadas']), 4)
        for a in c['chegadas']:
            self.assertEqual(a['estado'], 1 if abs(a['d'][1]) > .5 else 2)
            self.assertEqual(a['h'], 6 if a['w'] == 24 else 12)
            meio = (a['perto'] + a['longe']) / 2  # onde o motor põe a linha de parada
            self.assertAlmostEqual(meio, a['h'] + mob.FAIXA_PARADA)

    def test_ruas_locais_nao_tem_semaforo(self):
        self.assertEqual(mob.cruzamentos([rua(-200, 0, 200, 0, 12), rua(0, -200, 0, 200, 12)]), [])

    def test_mao_unica_so_recebe_de_um_lado(self):
        sul, travessa = rua(-300, -141, 300, -141, 24), rua(0, -400, 0, -153, 12)
        self.assertEqual((mob.mao(sul), mob.mao(rua(-300, 141, 300, 141, 24)), mob.mao(travessa)), (1, -1, 0))
        c, = mob.cruzamentos([sul, travessa])
        self.assertEqual(sorted(tuple(a['d'].round().astype(int).tolist()) for a in c['chegadas']), [(0, 1), (1, 0)])

    def test_viaduto_do_eixao_fica_livre(self):
        x, y = mob.relevo.EIXO, mob.relevo.CENTROS[0]
        self.assertEqual(mob.cruzamentos([rua(x, y - 300, x, y + 300, 24), rua(x - 300, y, x + 300, y, 12)]), [])


class TestModelos(unittest.TestCase):
    def test_faces_viradas_para_fora(self):
        peca = mob.Peca()
        peca.caixa((-1, -2, 0), (1, 2, 3), (0, 0, 1, 1))
        centro = np.array([0, 0, 1.5])
        for p, _, _ in peca.q:
            n = np.cross(p[1] - p[0], p[2] - p[0])
            self.assertGreater(n @ (p.mean(0) - centro), 0)

    def test_poste_distante_virado_para_fora(self):
        o = Obra()
        mob.desenha_longe(o, [(mob.POSTE_LARGO, 0., 0., 0., np.array([0., 1.]))])
        self.assertEqual(len(o.p), 12)
        for k in range(0, 12, 4):
            peca = np.array(o.p[k:k + 4], float)
            centro = peca.mean((0, 1))
            for p in peca:
                self.assertGreater(np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(0) - centro), 0)
        self.assertGreater(np.array(o.p)[8:, :, 1].min(), 2)  # a cabeça fica na ponta do braço


class TestTabelas(unittest.TestCase):
    def test_tabelas_do_jogo(self):
        """Só muda a distância dos modelos citados, as linhas novas do object.dat entram antes do asterisco, e o que conta como dano quebra ao ser arrancado."""
        resto = '0.05, 50.0, '
        with tempfile.TemporaryDirectory() as pasta:
            os.makedirs(pasta + '/data/maps/generic')
            for nome, texto in (('maps/generic/vegepart.IDE', 'objs\n615, arvore, t, 150, 0\nend\n'), ('maps/generic/dynamic.ide', 'objs\n1294, mlamppost, t, 55, 128\n1295, outro, t, 55, 0\nend\n'),
                                ('maps/generic/dynamic2.ide', 'objs\n1229, Banco, t, 46, 128\n1300, forte, t, 41, 0\n1301, livre, t, 41, 0\nend\n'),
                                ('object.dat', f'; nota\nbase, 30.0, 50.0 0.99, 1\nja_cai 1, 2\nbanco\t50.0,\t100.0  0.99, {resto}5.0, 1.0, 200, 0\nforte, 600.0, 4000.0, 0.99, {resto}240.0, 1.0, 200\nlivre, 1, 2, 0.99, {resto}5.0, 1.0, 200\n****armas\nfim, 1\n')):
                with open(f'{pasta}/data/{nome}', 'w', encoding='latin1') as f:
                    f.write(texto)
            instalar.SA, instalar.info = pasta, dict(arvores=[615], vista=299, vistas={'1294': 290}, derruba={'nova': 'BASE', 'Ja_Cai': 'base', 'placa': '9.0, 8.0, 1'}, patrimonio=[1294, 1229, 1300])
            r = instalar.soltos()
        self.assertIn('615, arvore, t, 299, 0', r['data/maps/generic/vegepart.IDE'])
        self.assertEqual(r['data/maps/generic/dynamic.ide'], 'objs\n1294, mlamppost, t, 290, 128\n1295, outro, t, 55, 0\nend\n')
        self.assertEqual(r['data/object.dat'].splitlines()[2:9], ['ja_cai 1, 2', f'banco, 50.0, 100.0, 0.99, {resto}100.0, 1.5, 200, 0', f'forte, 600.0, 4000.0, 0.99, {resto}240.0, 1.0, 200',
                                                                  f'livre, 1, 2, 0.99, {resto}5.0, 1.0, 200', 'nova, 30.0, 50.0 0.99, 1', 'placa, 9.0, 8.0, 1', '****armas'])


class Script:
    """Executa só os comandos do contador de quedas, num mundo com peças [modelo, x, y, z, quebrada]."""
    PARAMETROS = {0x02: 1, 0x3A4: 1, 0x111: 1, 0x01: 1, 0xD6: 1, 0x256: 1, 0x4D: 1, 0xA0: 4, 0x09: 2, 0x04: 2, 0x716: 7, 0x38: 2, 0x08: 2, 0x209: 3, 0xA10: 2, 0x28: 2}

    def __init__(self, pecas, ids):
        self.pecas, self.carro, self.dano = pecas, (0., 0., 0.), 0
        lista = instalar.PATRIMONIO + 24
        codigo = instalar.patrimonio(9000, ids)
        self.b = bytearray(9000) + codigo
        self.b[lista:lista + 4 * len(ids)] = struct.pack(f'<{len(ids)}i', *ids)
        # START_NEW_SCRIPT com o endereço do contador e, em seguida, um salto por cima dele: o script principal continua
        abre, contador, sem_parametros, salta, depois = struct.unpack_from('<3siB3si', self.b, 9000)
        assert (abre, sem_parametros, salta, depois) == (b'\x4f\0\1', 0, b'\2\0\1', len(self.b))
        self.pc = contador

    def le(self, formato):
        v = struct.unpack_from('<' + formato, self.b, self.pc)
        self.pc += struct.calcsize('<' + formato)
        return v if len(v) > 1 else v[0]

    def parametro(self):
        """(valor inteiro ou real, endereço da variável)."""
        tipo = self.le('B')
        if tipo in (1, 4, 5, 6):
            return self.le({1: 'i', 4: 'b', 5: 'h', 6: 'f'}[tipo]), None
        if tipo == 9:
            return self.le('8s'), None
        if tipo == 7:
            base, indice, tamanho, marca = self.le('HHBB')
            k = struct.unpack_from('<i', self.b, indice)[0]
            assert marca == 0x80 and 0 <= k < tamanho
            return struct.unpack_from('<i', self.b, base + 4 * k)[0], base + 4 * k
        assert tipo == 2, tipo
        a = self.le('H')
        return struct.unpack_from('<i', self.b, a)[0], a

    def quadro(self):
        """Roda até o próximo wait."""
        real = lambda p: struct.unpack_from('<f', self.b, p[1])[0]
        poe = lambda p, v: struct.pack_into('<f' if isinstance(v, float) else '<i', self.b, p[1], v)
        verdade = None
        while True:
            comando = self.le('H')
            p = [self.parametro() for _ in range(self.PARAMETROS[comando])]
            if comando == 0x01:
                return
            if comando == 0x02 or comando == 0x4D and not verdade:
                self.pc = p[0][0]
            elif comando == 0x256:
                verdade = True
            elif comando == 0xA0:
                for q, v in zip(p[1:], self.carro):
                    poe(q, float(v))
            elif comando == 0x09:
                poe(p[0], real(p[0]) + p[1][0])
            elif comando == 0x04:
                poe(p[0], p[1][0])
            elif comando == 0x08:
                poe(p[0], p[0][0] + p[1][0])
            elif comando == 0x716:
                centro = [real(q) for q in p[:3]]
                perto = [(d, q[4]) for q in self.pecas if q[0] == p[4][0] and (d := np.linalg.norm(np.subtract(q[1:4], centro))) <= p[3][0]]
                verdade = bool(perto) and min(perto)[1]
            elif comando == 0x38:
                verdade = p[0][0] == p[1][0]
            elif comando == 0x28:
                verdade = p[0][0] >= p[1][0]
            elif comando == 0x209:
                poe(p[2], p[0][0])
            elif comando == 0xA10:
                assert p[0][0] == 125
                self.dano += p[1][0]

    def dirige(self, x0, x1, velocidade, quadros_por_segundo=20):
        """Anda em linha reta sobre o eixo x; o que o carro toca quebra."""
        passos = int(abs(x1 - x0) / velocidade * quadros_por_segundo)
        for x in np.linspace(x0, x1, passos):
            self.carro = (x, 0., .5)
            for q in self.pecas:
                if abs(q[1] - x) < 2.6 and abs(q[2]) < 1.5:
                    q[4] = True
            self.quadro()

    @property
    def caidos(self):
        return struct.unpack_from('<i', self.b, instalar.PATRIMONIO)[0]


class TestPatrimonio(unittest.TestCase):
    POSTE, PLACA = 1294, 18000

    def cena(self, *pecas):
        s = Script([[*q, False] for q in pecas], [self.POSTE, 1226, self.PLACA, 18001])
        s.quadro()
        return s

    def test_cada_poste_conta_uma_vez(self):
        s = self.cena(*[(self.POSTE, 40. + 20 * k, 0., 4.3) for k in range(5)], (self.PLACA, 52., 0., 1.2), (18001, 52., 9., 1.2))
        for velocidade in (8, 35, 60):
            s.dirige(0, 200, velocidade)
            self.assertEqual(s.caidos, 6)   # os 5 postes e a placa atropelada; a do lado continua de pé
            s.dirige(200, 0, velocidade)    # a volta passa pelos mesmos, ainda no chão
            self.assertEqual((s.caidos, s.dano), (6, 180))
            for q in s.pecas:
                q[4] = False
            s.dirige(-200, -150, velocidade)
            s.b[instalar.PATRIMONIO:instalar.PATRIMONIO + 4] = bytes(4)
            s.dano = 0

    def test_o_que_caiu_longe_nao_conta(self):
        s = self.cena((self.POSTE, 60., 0., 4.3))
        s.pecas[0][4] = True
        s.dirige(0, 120, 35)
        self.assertEqual((s.caidos, s.dano), (0, 0))

    def test_placa_que_voa_com_o_carro(self):
        s = self.cena((self.PLACA, 40., 0., 1.2))
        s.dirige(0, 40, 20)
        for k in range(60):                 # sai voando na frente e o carro a alcança de novo
            s.pecas[0][1] = 40 + min(k, 30) * 1.2
            s.carro = (40. + k * .7, 0., .5)
            s.quadro()
        self.assertEqual(s.caidos, 1)


if __name__ == '__main__':
    unittest.main()
