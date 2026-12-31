"""Testes independentes do GTA. Rode python -m unittest discover -s conversor."""

import unittest

import diagnostico
import marcos
import numpy as np


class TestMarcos(unittest.TestCase):
    def test_catalogo(self):
        for nome in [*marcos.NOMES, 'ministerios', 'superquadra']:
            with self.subTest(nome=nome):
                v, c = marcos.ler(nome)
                self.assertEqual(len({len(a) for a in v.values()}), 1)
                self.assertTrue(all(np.isfinite(a).all() for a in v.values()))
                self.assertLessEqual(np.count_nonzero(v['nivel'] & 1), 15000)
                self.assertLessEqual(np.count_nonzero(v['nivel'] & 2), 1500)
                if nome not in ('ponte_jk', 'superquadra'):
                    self.assertGreater(len(c), 0)
                for t in (v['P'], c):
                    area = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                    self.assertTrue((np.linalg.norm(area, axis=1) > 1e-5).all())

    def test_espelho(self):
        m = marcos.Marcos({'landmarks': []})
        m.colocar('ministerios', (0, 0, 0))
        m.colocar('ministerios', (10, -20, 30), (2, -1, 1))
        for a, b in ([p['P'] for p in m.visuais], [t for t, _, _ in m.colisoes]):
            np.testing.assert_allclose(b[:, ::-1], a * (2, -1, 1) + (10, -20, 30))
        np.testing.assert_array_equal(m.visuais[0]['U'], m.visuais[1]['U'][:, ::-1])

    def test_preserva_acessos(self):
        m = marcos.Marcos({'landmarks': []})
        for path, material, centro in (
            ('praca-tres-poderes', 'white', (1246, -197, 19)),
            ('praca-tres-poderes/saguao-anexo', 'glass', (1150, -236, 19)),
            ('praca-tres-poderes/pista-main', 'road', (1012, 0, 14)),
            ('ponte-jk/tabuleiro', 'concrete', (1725, -640, 0)),
            ('ponte-jk', 'metal', (1725, -640, 0)),
            ('ponte-jk', 'road', (1725, -640, 0)),
        ):
            p = np.array([centro])
            self.assertFalse(m.substituir('cidade/' + path, material, p - 1, p + 1))
        self.assertFalse(m.unicos)

    def test_enderecos(self):
        nomes = np.array(['cidade/marcos/planalto', 'cidade/chao'])
        p = np.array([[[9, 18, 0], [10, 19, 0], [10, 20, 8]], [[-1, -1, 0], [1, 1, 0], [-1, 1, 0]]])
        enderecos = [{'id': 'rua', 'x': 0, 'z': 0}, {'id': 'palacio', 'x': -20, 'z': -10}]
        self.assertEqual(diagnostico.acessos_marcos(p, nomes, np.array([0, 1]), enderecos), ['palacio'])

    def test_rampa(self):
        _, t = marcos.ler('congresso')
        terreno = [[[-115, -20, 3], [-90, -20, 3], [-100, 20, 3]]]
        p = np.concatenate([t, terreno])
        nomes = np.array(['cidade/marcos/congresso', 'cidade/chao'])

        def sobe(q):
            return diagnostico.rampa_congresso(q, nomes, np.r_[np.zeros(len(q) - 1, int), 1], (0, 0))

        self.assertTrue(sobe(p))
        self.assertFalse(sobe(p[(p[..., 0].min(1) > -99) | (p[..., 0].max(1) < -80)]))


if __name__ == '__main__':
    unittest.main()
