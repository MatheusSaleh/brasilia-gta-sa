"""Geometria em metros nos eixos do GTA. GLB em glTF 2.0, eixo Y para cima."""

import itertools
import json
import struct
from collections import defaultdict
from math import cos, sin, tau
from pathlib import Path

import numpy as np

PERTO, LONGE, AMBOS, COL = 1, 2, 3, 0
BRANCO = ('empena', (1.24, 1.24, 1.22))
CIMENTO = ('concreto', (1.18, 1.15, 1.08))
VIDRO = ('vidro', (0.68, 0.92, 0.94))
ACO = ('liso', (0.52, 0.58, 0.59))
BRONZE = ('liso', (0.28, 0.26, 0.20))
AGUA = ('liso', (0.25, 0.68, 0.75))


class Malha:
    def __init__(self):
        self.grupos = defaultdict(list)

    def face(self, pontos, mat=BRANCO, nivel=AMBOS, col=False, luz=0):
        """Triângulo ou quadrilátero anti-horário, com UV projetado na face dominante."""
        p = np.array(pontos, float)
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        eixo = np.argmax(abs(normal))
        u, v = (1 if eixo == 0 else 0), (1 if eixo == 2 else 2)
        tex, cor = mat
        uv = p[:, [u, v]] / (3.5 if tex in ('vidro', 'saguao') else 6)
        uv[:, 1] *= -1
        vertices = np.c_[p, uv, np.tile(cor, (len(p), 1)), np.full(len(p), luz)]
        for idx in [[0, 1, 2], [0, 2, 3]] if len(p) == 4 else [[0, 1, 2]]:
            a, b, c = p[idx]
            if np.linalg.norm(np.cross(b - a, c - a)) < 1e-5:
                continue
            if nivel:
                self.grupos[nivel, tex].append(vertices[idx])
            if col or nivel == COL:
                self.grupos[COL, 'liso'].append(vertices[idx])

    def prisma(self, base, topo, mat=BRANCO, nivel=AMBOS, col=False, luz=0):
        for i in range(len(base)):
            self.face([base[i - 1], base[i], topo[i], topo[i - 1]], mat, nivel, col, luz)
        for i in range(1, len(base) - 1):
            self.face([base[0], base[i + 1], base[i]], mat, nivel, col)
            self.face([topo[0], topo[i], topo[i + 1]], mat, nivel, col)

    def caixa(self, x, y, a, b, z, h, mat=BRANCO, nivel=AMBOS, col=False, luz=0):
        """Centro em planta, largura, profundidade, cota inferior, altura."""

        def anel(t):
            return [(x + i * a / 2, y + j * b / 2, t) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

        self.prisma(anel(z), anel(z + h), mat, nivel, col, luz)

    def haste(self, a, b, raio, mat=ACO, nivel=PERTO, col=False, lados=6, fim=None):
        eixo = np.subtract(b, a, dtype=float)
        eixo /= np.linalg.norm(eixo)
        u = np.cross(eixo, (0, 0, 1) if abs(eixo[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(eixo, u)
        aro = np.array([cos(i * tau / lados) * u + sin(i * tau / lados) * v for i in range(lados)])
        self.prisma(a + raio * aro, b + (raio if fim is None else fim) * aro, mat, nivel, col)

    def rampa(self, a, b, largura, esp=0.28, mat=BRANCO, nivel=AMBOS, col=True):
        d = np.subtract(b, a)
        e = np.array([-d[1], d[0], 0]) * (largura / (2 * np.linalg.norm(d[:2])))
        topo = np.array([a - e, b - e, b + e, a + e])
        self.prisma(topo - (0, 0, esp), topo, mat, nivel, col)

    def giro(self, x, y, perfil, n, mat=BRANCO, nivel=PERTO, col=False):
        """Superfície de revolução, perfil (raio, cota) de baixo para cima."""

        def ponto(a, r, z):
            return (x + r * cos(a), y + r * sin(a), z)

        for i in range(n):
            a, b = tau * i / n, tau * (i + 1) / n
            for p, q in itertools.pairwise(perfil):
                self.face([ponto(a, *p), ponto(b, *p), ponto(b, *q), ponto(a, *q)], mat, nivel, col)

    def gravar(self, nome):
        gl = {
            'asset': {'version': '2.0'},
            'scene': 0,
            'scenes': [{'nodes': []}, {'nodes': []}, {'nodes': []}],
            'nodes': [],
            'meshes': [],
            'materials': [],
            'accessors': [],
            'bufferViews': [],
        }
        dados = bytearray()

        def atributo(v, pos=False):
            v = np.ascontiguousarray(v, '<f4')
            k = len(gl['accessors'])
            gl['bufferViews'].append({'buffer': 0, 'byteOffset': len(dados), 'byteLength': v.nbytes})
            dados.extend(v.tobytes())
            a = {
                'bufferView': k,
                'count': len(v),
                'componentType': 5126,
                'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3'}[v.shape[1]],
            }
            if pos:
                a.update(min=v.min(0).tolist(), max=v.max(0).tolist())
            gl['accessors'].append(a)
            return k

        totais = [0, 0, 0]
        for (nivel, tex), faces in sorted(self.grupos.items()):
            v = np.concatenate(faces)
            atributos = {'POSITION': atributo(v[:, [0, 2, 1]] * (1, 1, -1), True)}
            if nivel:
                atributos.update(
                    TEXCOORD_0=atributo(v[:, 3:5]), COLOR_0=atributo(v[:, 5:8] / 2), _NOITE=atributo(v[:, 8:9])
                )
            k = len(gl['nodes'])
            gl['materials'].append({'name': tex, 'pbrMetallicRoughness': {'metallicFactor': 0}})
            gl['meshes'].append({'primitives': [{'material': k, 'attributes': atributos}]})
            gl['nodes'].append({'name': tex, 'mesh': k})
            for j, entra in enumerate((nivel & PERTO, nivel & LONGE, nivel == COL)):
                if entra:
                    gl['scenes'][j]['nodes'].append(k)
                    totais[j] += len(faces)
        if not 0 < totais[0] <= 15000 or not 0 < totais[1] <= 1500:
            raise ValueError((nome, totais))
        for cena in gl['scenes']:
            if not cena['nodes']:
                del cena['nodes']
        gl['buffers'] = [{'byteLength': len(dados)}]
        meta = json.dumps(gl, separators=(',', ':')).encode()
        meta += b' ' * (-len(meta) % 4)
        cab = struct.pack('<4sIII4s', b'glTF', 2, 28 + len(meta) + len(dados), len(meta), b'JSON')
        Path(__file__).with_name(nome + '.glb').write_bytes(
            cab + meta + struct.pack('<I4s', len(dados), b'BIN\0') + dados
        )
        print(nome, *totais)
