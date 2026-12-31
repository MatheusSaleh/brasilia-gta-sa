"""Substituições locais do Supremo Motorista. Cada GLB tem cenas de perto, longe e colisão."""

import json
import struct
from functools import lru_cache
from pathlib import Path

import embasamento
import materiais
import numpy as np

MODELOS = Path(__file__).resolve().parents[1] / 'modelos'
OESTE = 'cidade/cidade-densa/oeste/'
# Só caminhos inteiros. Ruas, saguões, praças e as caixas de garagem têm de sobreviver.
TROCAS = {
    'cidade/congresso': 'congresso',
    'cidade/congresso/torre': 'congresso',
    'cidade/congresso/plataforma': 'congresso',
    'cidade/catedral': 'catedral',
    'cidade/rodoviaria': 'rodoviaria',
    'cidade/teatro': 'teatro',
    'cidade/setor-cultural-sul': 'museu',
    'cidade/setor-cultural-sul/biblioteca': 'biblioteca',
    'cidade/setor-cultural-sul/brises-biblioteca': 'biblioteca',
    'cidade/alvorada': 'alvorada',
    'cidade/alvorada/colunas-palacio': 'alvorada',
    'cidade/estadio/pilares-estadio': 'estadio',
    OESTE + 'buriti/buriti': 'buriti',
    OESTE + 'buriti/buriti-colunas': 'buriti',
    'cidade/praca-tres-poderes/colunas-palacio': 'planalto',
    'cidade/praca-tres-poderes/colunas-tribunal': 'stf',
}
NOMES = {
    'congresso': 'Congresso Nacional',
    'catedral': 'Catedral',
    'rodoviaria': 'Rodoviária',
    'teatro': 'Teatro Nacional',
    'museu': 'Museu Nacional',
    'biblioteca': 'Biblioteca Nacional',
    'alvorada': 'Palácio da Alvorada',
    'estadio': 'Estádio Nacional',
    'buriti': 'Palácio do Buriti',
    'planalto': 'Palácio do Planalto',
    'stf': 'Tribunal',
    'praca': 'Praça dos Três Poderes',
    'itamaraty': 'Itamaraty',
    'justica': 'Palácio da Justiça',
    'torre_tv': 'Torre de TV',
    'memorial_jk': 'Memorial JK',
    'qg': 'Quartel-General do Exército',
    'ponte_jk': 'Ponte JK',
}


@lru_cache(None)
def ler(nome):
    """Perfil produzido por modelos/malha.py, sem índices, matrizes nem buffers externos."""
    dados = (MODELOS / (nome + '.glb')).read_bytes()
    magic, versao, tam, n, tipo = struct.unpack_from('<4sIII4s', dados)
    if (magic, versao, tam, tipo) != (b'glTF', 2, len(dados), b'JSON') or (
        struct.unpack_from('<I4s', dados, 20 + n) != (len(dados) - 28 - n, b'BIN\0')
    ):
        raise ValueError(f'{nome}: cabeçalho GLB inválido')
    gl = json.loads(dados[20 : 20 + n])
    perto, longe, col = [set(c.get('nodes', [])) for c in gl['scenes']]
    partes, fisica = [], []
    for i, node in enumerate(gl['nodes']):
        (prim,) = gl['meshes'][node['mesh']]['primitives']

        def atributo(chave, largura, prim=prim):
            a = gl['accessors'][prim['attributes'][chave]]
            v = gl['bufferViews'][a['bufferView']]
            if (
                a['componentType'] != 5126
                or v['byteLength'] != a['count'] * largura * 4
                or a['count'] % 3
                or 'byteStride' in v
                or 'indices' in prim
            ):
                raise ValueError(f'{nome}: atributo incompatível {chave}')
            return np.frombuffer(dados, '<f4', a['count'] * largura, 28 + n + v['byteOffset']).reshape(
                -1, 3, largura
            )

        p = atributo('POSITION', 3)[:, :, [0, 2, 1]] * (1, -1, 1)
        if i in col:
            fisica.append(p)
        nivel = int(i in perto) + 2 * int(i in longe)
        if nivel:
            tex = gl['materials'][prim['material']]['name']
            partes.append(
                {
                    'P': p,
                    'U': atributo('TEXCOORD_0', 2),
                    'B': atributo('COLOR_0', 3) * 2,
                    'X': np.full(len(p), materiais.NOMES.index(tex)),
                    'nivel': np.full(len(p), nivel),
                    'g': atributo('_NOITE', 1)[..., 0],
                    'l': np.ones(p.shape[:2]),
                    'dec': np.zeros(len(p), bool),
                }
            )
    visual = {k: np.concatenate([q[k] for q in partes]) for k in partes[0]}
    for nivel, limite in ((1, 15000), (2, 1500)):
        if not 0 < np.count_nonzero(visual['nivel'] & nivel) <= limite:
            raise ValueError(f'{nome}: quantidade fora do limite no nível {nivel}')
    return visual, np.concatenate(fisica) if fisica else np.empty((0, 3, 3))


class Marcos:
    def __init__(self, cena):
        self.centros = {q['name']: (-q['z'], -q['x']) for q in cena['landmarks']}
        self.unicos = set()
        self.visuais = []
        self.colisoes = []

    def colocar(self, nome, origem, escala=(1, 1, 1), angulo=0):
        visual, col = ler(nome)
        c, s = np.cos(angulo), np.sin(angulo)
        rot = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        passo = -1 if np.prod(escala) < 0 else 1

        def mundo(p):
            return (p[:, ::passo] * escala) @ rot + origem

        self.visuais.append(
            {k: mundo(v) if k == 'P' else v[:, ::passo] if v.ndim > 1 else v for k, v in visual.items()}
        )
        if len(col):
            self.colisoes.append((mundo(col), np.full(len(col), 4, 'u1'), 'cidade/marcos/' + nome))

    def substituir(self, path, material, lo, hi):
        """True retira a geometria e a colisão juntas. Complementos mantêm o prédio original."""
        nome = TROCAS.get(path)
        x, y, _ = (lo[0] + hi[0]) / 2
        if path == 'cidade/ministerios':
            for a, b in zip(lo, hi):
                x, y = (a[:2] + b[:2]) / 2
                self.colocar('ministerios', (x, y, a[2]), (b - a) / (17, 100 * np.sign(y), 38))
        elif path == 'cidade/cidade-densa/blocos-pilotis-18':
            for a, b in zip(lo, hi):
                u, v, h = b - a
                self.colocar(
                    'superquadra',
                    (*((a[:2] + b[:2]) / 2), a[2]),
                    (max(u, v) / 72, min(u, v) / 12, h / 18),
                    np.pi / 2 if v > u else 0,
                )
        elif path == 'cidade/palacios':
            nome = 'itamaraty' if y < 0 else 'justica'
        elif path == 'cidade/palacios/colunatas':
            self.unicos.update(('itamaraty', 'justica'))
            return True
        elif path == 'cidade/praca-tres-poderes':
            if material == 'metal' and hi[0, 2] - lo[0, 2] > 50:
                nome = 'praca'
            elif material in ('white', 'glass', 'yellow') and 1100 < x < 1200 and abs(y) > 160:
                nome = 'planalto' if y > 0 else 'stf'
        elif path == 'cidade/torre-tv' and material != 'plaza':
            nome = 'torre_tv'
        elif path == 'cidade/ponte-jk' and material.startswith('ponte-jk#'):
            nome = 'ponte_jk'
        elif path == 'cidade/estadio' and material == 'whiteDouble':
            nome = 'estadio'
        elif path == 'cidade/qg' and material in ('white', 'whiteDouble'):
            nome = 'qg'
        elif path == OESTE + 'memorial-jk' and material != 'plaza':
            nome = 'memorial_jk'
        elif path == OESTE + 'buriti' and material in ('glass', 'white'):
            nome = 'buriti'
        if nome:
            self.unicos.add(nome)
            return True
        return False

    def montar(self, cols):
        chao = embasamento.chao(np.concatenate([t for t, _, p in cols if p.startswith('cidade/chao')]))
        for nome in sorted(self.unicos):
            x, y = self.centros[NOMES[nome]]
            if nome == 'qg':
                y += 170  # praça cívica, além do arco dos quartéis
            ponte = nome == 'ponte_jk'
            z = 0 if ponte else chao(x, y)
            if z is None:
                raise ValueError(f'{nome} sem terreno em {x}, {y}')
            self.colocar(nome, (x, y, z), angulo=np.arctan2(-520, 550) if ponte else 0)
        cols.extend(self.colisoes)
        print(f'Marcos: {len(self.unicos)} conjuntos únicos, {len(self.visuais)} modelos com repetições')
        if self.visuais:
            return {k: np.concatenate([q[k] for q in self.visuais]) for k in self.visuais[0]}
