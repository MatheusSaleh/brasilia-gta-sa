"""Desenha o mapa visto de cima (12x12 blocos de 500 m) a partir de build/colisao.npz."""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rw
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COR = {16: (96, 128, 78), 1: (66, 68, 74), 4: (196, 192, 182), 43: (140, 110, 80), 53: None}
def draw(px=1536):
    d = np.load(R + '/build/colisao.npz'); p, s, b = d['p'], d['s'], d['b']; k = px / 6000
    img = np.full((px, px, 3), (70, 104, 132), 'u1'); zb = np.full((px, px), -.8)
    q = p[..., :2] * k; L = np.maximum(np.ptp(q[..., 0], 1), np.ptp(q[..., 1], 1))
    for n in (1, 2, 4, 8, 16, 32, 64):
        m = (L <= n) & (L > n // 2 if n > 1 else True); t, ss = p[m], s[m]
        if not len(t): continue
        g = 2 * n; u, v = np.meshgrid(np.arange(g + 1) / g, np.arange(g + 1) / g); w = u + v <= 1; u, v = u[w], v[w]
        for a in range(0, len(t), 20000):
            tt = t[a:a + 20000]; pt = tt[:, None, 0] * (1 - u - v)[None, :, None] + tt[:, None, 1] * u[None, :, None] + tt[:, None, 2] * v[None, :, None]
            x = ((pt[..., 0] + 3000) * k).astype(int).ravel(); y = ((3000 - pt[..., 1]) * k).astype(int).ravel(); z = pt[..., 2].ravel() + np.repeat(ss[a:a + 20000] == 1, len(u)) * .3; c = np.repeat(ss[a:a + 20000], len(u))
            o = np.argsort(z); x, y, z, c = (r[o] for r in (np.clip(x, 0, px - 1), np.clip(y, 0, px - 1), z, c)); f = z > zb[y, x]
            x, y, z, c = x[f], y[f], z[f], c[f]; zb[y, x] = z; pal = np.array([COR.get(i) or (196, 192, 182) for i in range(64)], 'u1'); img[y, x] = pal[c]
    for r in b[np.argsort(b[:, 5])]:
        if r[6] in (43, 53) or r[5] - r[2] < 2.5: continue
        x0, x1 = int((r[0] + 3000) * k), int((r[3] + 3000) * k); y0, y1 = int((3000 - r[4]) * k), int((3000 - r[1]) * k)
        if x1 - x0 < 400: img[y0:y1 + 1, x0:x1 + 1] = (228, 224, 214)
    return Image.fromarray(img)
def tiles(im):
    n = im.width // 12; return [(f'radar{i:02d}.txd', rw.txd([rw.tex_native(f'radar{i:02d}', im.crop((i % 12 * n, i // 12 * n, i % 12 * n + n, i // 12 * n + n)), False)])) for i in range(144)]
if __name__ == '__main__': draw().save(R + '/build/mapa.png')
