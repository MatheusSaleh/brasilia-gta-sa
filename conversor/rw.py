"""Escritores dos formatos do GTA SA: DFF, TXD (DXT1/DXT5), COL3, IMG v2."""
import io, struct
import numpy as np
from PIL import Image
V = 0x1803FFFF
S = struct.pack
def ch(t, d): return S('<III', t, len(d), V) + d
def cstr(s): b = s.encode('latin1') + b'\0'; return ch(2, b + b'\0' * (-len(b) % 4))

def dff(name, pos, uv, day, night, tris, tmat, mats):
    """mats: nome da textura ou None. tris (n,3) uint16; tmat (n,) uint16. Coordenadas locais."""
    nv, nt = len(pos), len(tris)
    f = np.empty((nt, 4), '<u2'); f[:, 0] = tris[:, 1]; f[:, 1] = tris[:, 0]; f[:, 2] = tmat; f[:, 3] = tris[:, 2]
    c = (pos.min(0) + pos.max(0)) / 2; r = float(np.sqrt(((pos - c) ** 2).sum(1).max())) + .01
    g = S('<HBBiii', 0x2E, 1, 0, nt, nv, 1) + day.astype('u1').tobytes() + uv.astype('<f4').tobytes() + f.tobytes() + S('<4fii', *c, r, 1, 0) + pos.astype('<f4').tobytes()
    ml = b''
    for t in mats:
        tx = ch(6, ch(1, S('<I', 0x1106)) + cstr(t) + cstr('') + ch(3, b'')) if t else b''
        ml += ch(7, ch(1, S('<I4BIi3f', 0, 255, 255, 255, 255, 0, 1 if t else 0, 1, 0, 1)) + tx + ch(3, b''))
    ml = ch(8, ch(1, S('<i', len(mats)) + S('<i', -1) * len(mats)) + ml)
    bm = b''; k = 0
    for i in range(len(mats)):
        q = tris[tmat == i]
        if len(q): bm += S('<II', q.size, i) + q.astype('<u4').tobytes(); k += 1
    ext = ch(0x50E, S('<III', 0, k, nt * 3) + bm) + ch(0x253F2F9, S('<I', 1) + night.astype('u1').tobytes())
    geo = ch(0xF, ch(1, g) + ml + ch(3, ext))
    fr = ch(0xE, ch(1, S('<i12fiI', 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, -1, 0)[:60]) + ch(3, ch(0x253F2FE, name.encode())))
    return ch(0x10, ch(1, S('<3i', 1, 0, 0)) + fr + ch(0x1A, ch(1, S('<i', 1)) + geo) + ch(0x14, ch(1, S('<4i', 0, 0, 5, 0)) + ch(3, b'')) + ch(3, b''))

def _dxt(im, fmt):
    b = io.BytesIO(); im.save(b, 'DDS', pixel_format=fmt); return b.getvalue()[128:]
def tex_native(name, im, alpha, corte=False):
    """Textura d3d9 com mipmaps. corte: alfa tudo ou nada, com a mesma área coberta em todos os níveis (folhagem)."""
    im = im.convert('RGBA'); fmt = 'DXT5' if alpha else 'DXT1'; w, h = im.size; lv = []; cobre = (np.array(im)[..., 3] > 127).mean()
    while True:
        a = im.resize((w, h), Image.BOX if lv else Image.LANCZOS)
        if not alpha: a.putalpha(255)
        if corte:
            q = np.array(im.getchannel('A').resize((w, h), Image.BOX)); a = im.convert('RGB').resize((w, h), Image.BOX)
            a.putalpha(Image.fromarray(np.where(q >= max(1, np.quantile(q, 1 - cobre)), 255, 0).astype('u1')))
        d = _dxt(a, fmt); lv.append(S('<I', len(d)) + d)
        if min(w, h) <= 4: break
        w //= 2; h //= 2
    n = lambda s: s.encode('latin1').ljust(32, b'\0')
    head = S('<II', 9, 0x1106) + n(name) + n('') + S('<I4sHHBBBB', (0x8300 if alpha else 0x8200), fmt.encode(), im.size[0], im.size[1], 16, len(lv), 4, 9 if alpha else 8)
    return ch(0x15, ch(1, head + b''.join(lv)) + ch(3, b''))
def txd(tex): return ch(0x16, ch(1, S('<HH', len(tex), 2)) + b''.join(tex) + ch(3, b''))

def tem_area(verts, faces):
    """Mantém faces com altura maior que meio passo de 1/128 m após quantizar."""
    q = np.round(verts * 128).astype('i8')[faces]
    arestas = q[:, [1, 2, 0]] - q
    area_dupla = np.linalg.norm(np.cross(arestas[:, 0], arestas[:, 1]), axis=1)
    lado_maior = np.sqrt((arestas ** 2).sum(2)).max(1)
    return area_dupla > .5 * lado_maior
def col3(name, mid, lo, hi, boxes, verts, faces, fsurf):
    """boxes: (n,6)+superfície; verts em metros locais; faces (n,3); fsurf (n,)."""
    if len(faces): k = tem_area(verts, faces); faces, fsurf = faces[k], fsurf[k]
    c = (lo + hi) / 2; r = float(np.linalg.norm(hi - c))
    body = b''; base = 116; ob = ov = of = 0; flags = 0
    if len(boxes): ob = base; body += b''.join(S('<6f4B', *b[:6], int(b[6]), 0, 0, 0xFF) for b in boxes); flags |= 2
    if len(faces):
        flags |= 2; ov = base + len(body); body += np.round(verts * 128).astype('<i2').tobytes(); body += b'\0' * (-len(body) % 4)
        if len(faces) > 80:   # grupos: ordena por célula para caixas compactas
            ce = verts[faces].mean(1); o = np.lexsort((ce[:, 0] // 16 * 1000 + ce[:, 0] % 16 // 4, ce[:, 1] // 16)); faces = faces[o]; fsurf = fsurf[o]; gs = []
            for a in range(0, len(faces), 40):
                q = verts[faces[a:a + 40]].reshape(-1, 3); gs.append(S('<6fHH', *q.min(0), *q.max(0), a, min(a + 40, len(faces)) - 1))
            body += b''.join(gs) + S('<I', len(gs)); flags |= 8
        of = base + len(body); f = np.zeros(len(faces), [('v', '<u2', 3), ('m', 'u1'), ('l', 'u1')]); f['v'] = faces; f['m'] = fsurf; f['l'] = 0xFF; body += f.tobytes()
    h = S('<22sH', name.encode()[:21], mid & 0xFFFF) + S('<10f', *lo, *hi, *c, r) + S('<HHHBBI6I', 0, len(boxes), len(faces), 0, 0, flags, 0, ob, 0, ov, of, 0) + S('<3I', 0, 0, 0)
    d = h + body; return b'COL3' + S('<I', len(d)) + d

def vazio(name):
    """DFF com um triângulo que não se vê, para objetos que só têm colisão ou só servem de par a um LOD."""
    return dff(name, np.array([[0, 0, 0], [.01, 0, 0], [0, .01, 0]]), np.zeros((3, 2)), np.zeros((3, 4)), np.zeros((3, 4)), np.array([[0, 1, 2]], 'u2'), np.zeros(1, 'u2'), [None])
def bnry(insts, carros=()):
    """IPL binário, que o motor carrega e descarrega conforme a posição.

    insts: (id, (x, y, z), quatérnio (x, y, z, w)[, linha do LOD no IPL de texto]); carros: geradores (modelo, x, y, z, rumo em radianos, cor 1, cor 2).
    Os geradores levam 3 nas opções: aparecem a qualquer distância dentro do alcance (1) e escapam do limite de 5 carros
    parados (2, que o motor ignora por um defeito; instalar.py ajusta o executável para o 1 valer pelos dois)."""
    b = b''.join(S('<7f3i', *q[1], *(max(-1., min(1., v)) for v in q[2]), q[0], 0, q[3] if len(q) > 3 else -1) for q in insts)
    c = b''.join(S('<4f8i', *q[1:5], q[0], *q[5:7], 3, 0, 0, 0, 10000) for q in carros)
    return S('<4s6I12I', b'bnry', len(insts), 0, 0, 0, len(carros), 0, 76, len(b), *[0] * 6, 76 + len(b), len(c), 0, 0) + b + c

def write_img(path, files):
    pos = (8 + 32 * len(files) + 2047) // 2048; d = b''
    with open(path, 'wb') as f:
        for n, b in files:
            assert len(n) < 24 and len(b) < 65535 * 2048, n
            s = (len(b) + 2047) // 2048; d += S('<IHH24s', pos, s, 0, n.encode()); pos += s
        f.write(S('<4sI', b'VER2', len(files)) + d); f.write(b'\0' * (-f.tell() % 2048))
        for n, b in files: f.write(b); f.write(b'\0' * (-len(b) % 2048))
