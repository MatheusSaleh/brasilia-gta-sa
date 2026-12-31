"""Ruas do Supremo Motorista -> nodes0..63.dat (rotas de carros e pedestres do GTA SA)."""
import json, os, struct, collections, numpy as np
import mobiliario
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = struct.pack
def alturas():
    d = np.load(R + '/build/colisao.npz'); t = d['p'].astype('f8'); s = d['s']; flat = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); nz = np.abs(flat[:, 2]) / (np.linalg.norm(flat, axis=1) + 1e-12); ok = (nz > .6); t, s = t[ok], s[ok]
    g = collections.defaultdict(list); lo = np.floor(t[..., :2].min(1) / 32).astype(int); hi = np.floor(t[..., :2].max(1) / 32).astype(int)
    for i, (a, b) in enumerate(zip(lo.tolist(), hi.tolist())):
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1): g[x, y].append(i)
    def z(x, y, asf=False, perto=None):
        """Altura da superfície mais alta no ponto ou, com `perto`, da mais alta até 2,5 m acima dessa altura (rua sob viaduto)."""
        q = np.array(g.get((int(np.floor(x / 32)), int(np.floor(y / 32))), []), int)
        if asf: q = q[s[q] == 1]
        if not len(q): return None
        a, b, c = t[q, 0], t[q, 1], t[q, 2]; e, f = b - a, c - a; dt = e[:, 0] * f[:, 1] - f[:, 0] * e[:, 1]; px, py = x - a[:, 0], y - a[:, 1]
        u = (px * f[:, 1] - f[:, 0] * py) / dt; v = (e[:, 0] * py - px * e[:, 1]) / dt; k = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        if not k.any(): return None
        h = (a[:, 2] + u * e[:, 2] + v * f[:, 2])[k]; return float(h.max() if perto is None or h.min() > perto + 2.5 else h[h <= perto + 2.5].max())
    return z
def gerar():
    z = alturas(); S = mobiliario.ruas(json.load(open(R + '/build/geo/scene.json', encoding='utf-8'))); sinais = mobiliario.cruzamentos(S)
    cut = [[0., 1.] for _ in S]; tl = []
    def proj(s, p): d = s[1] - s[0]; t = (p - s[0]) @ d / (d @ d); return t, np.linalg.norm(s[0] + np.clip(t, 0, 1) * d - p)
    for i, a in enumerate(S):
        for j, b in enumerate(S):
            if i == j: continue
            if j > i:
                d, e = a[1] - a[0], b[1] - b[0]; k = d[0] * e[1] - d[1] * e[0]
                if abs(k) > 1e-6:
                    w = b[0] - a[0]; t = (w[0] * e[1] - w[1] * e[0]) / k; u = (w[0] * d[1] - w[1] * d[0]) / k
                    if 0 <= t <= 1 and 0 <= u <= 1: cut[i].append(t); cut[j].append(u)
            for end in (0, 1):
                t, dist = proj(a, b[end])
                if .001 < t < .999 and dist <= a[2] / 2 + 6: cut[i].append(t); tl.append((i, t, j, end))
    for c in sinais:  # o carro para antes do meio do trecho marcado: um corte a mais põe esse meio na linha de parada
        for a in c['chegadas']: cut[a['i']].append(proj(S[a['i']], c['p'] - a['d'] * a['longe'])[0])
    pts = []; 
    def node(p):
        for i, q in enumerate(pts):
            if abs(q[0] - p[0]) < 3 and abs(q[1] - p[1]) < 3: return i
        pts.append(p); return len(pts) - 1
    E = {}
    def link(a, b, w, um): 
        if a != b and (b, a) not in E: E.setdefault((a, b), (w, um))
    for i, s in enumerate(S):
        L = np.linalg.norm(s[1] - s[0]); c = sorted(set(round(min(1, max(0, t)), 6) for t in cut[i])); pr = None
        # Eixo Monumental: pista norte (y=+141) vai para oeste, a sul para leste
        eixo = mobiliario.mao(s)
        for t0, t1 in zip(c, c[1:]):
            n = max(1, int(np.ceil((t1 - t0) * L / 50)))
            for k in range(n + 1):
                q = node(s[0] + (s[1] - s[0]) * (t0 + (t1 - t0) * k / n))
                if pr is not None and pr != q:
                    a, b = pr, q
                    if eixo < 0: a, b = b, a
                    link(a, b, s[2], bool(eixo))
                pr = q
    for i, t, j, end in tl: link(node(S[i][0] + (S[i][1] - S[i][0]) * t), node(S[j][end]), S[j][2], False)
    farol = {}; no = lambda p: int(np.argmin(np.hypot(*(np.array(pts) - p).T)))
    for c in sinais:
        for a in c['chegadas']:
            m, n = no(c['p'] - a['d'] * a['longe']), no(c['p'] - a['d'] * a['perto']); assert (m, n) in E or (n, m) in E, (c['p'], a); farol[(m, n) if (m, n) in E else (n, m)] = (n, a['estado'])
    V = [(p, z(*p, True) if z(*p, True) is not None else z(*p) or 0) for p in pts]
    # pedestres: calçadas dos dois lados
    pp = []; PE = {}; onroad = lambda p, m=1.: any(proj(s, p)[1] < s[2] / 2 + m for s in S)
    for s in S:
        d = s[1] - s[0]; L = np.linalg.norm(d); d = d / L; nrm = np.array([-d[1], d[0]])
        for lado in (1, -1):
            pr = None; n = max(1, int(L // 28))
            for k in range(n + 1):
                p = s[0] + d * L * k / n + nrm * lado * (s[2] / 2 + 3); h = z(*p)
                if onroad(p) or h is None or h < 0: pr = None; continue
                pp.append((p, h)); q = len(pp) - 1
                if pr is not None: PE[pr, q] = 0
                pr = q
    A = np.array([p for p, _ in pp]); deg = collections.Counter(x for e in PE for x in e)
    for i in range(len(A)):
        if deg[i] >= 2: continue
        dd = np.linalg.norm(A - A[i], axis=1); c = 0
        for j in np.argsort(dd)[1:7]:
            j = int(j)
            if dd[j] > 48 or c >= 2 or deg[j] >= 5: break
            if (min(i, j), max(i, j)) in PE: continue
            q = (A[i] + A[j]) / 2; PE[min(i, j), max(i, j)] = int(onroad(q, 0)) * (3 if any(np.hypot(*(c['p'] - q)) < 32 for c in sinais) else 1); deg[j] += 1; c += 1
    # endereços
    ar = lambda p: int(np.clip((p[0] + 3000) // 750, 0, 7)) + 8 * int(np.clip((p[1] + 3000) // 750, 0, 7))
    def comp(n, ed):
        f = list(range(n))
        def r(x):
            while f[x] != x: f[x] = f[f[x]]; x = f[x]
            return x
        for a, b in ed: f[r(a)] = r(b)
        c = collections.Counter(r(i) for i in range(n)); o = {k: min(i + 1, 250) for i, (k, _) in enumerate(c.most_common())}; return [o[r(i)] for i in range(n)], c.most_common(3)
    fv, cv = comp(len(V), E); fp, cp_ = comp(len(pp), PE); T = [[[], []] for _ in range(64)]; adr = {}
    for t, L in ((0, V), (1, pp)):
        for i, (p, _) in enumerate(L): T[ar(p)][t].append(i)
    for a in range(64):
        for k, x in enumerate([(0, i) for i in T[a][0]] + [(1, i) for i in T[a][1]]): adr[x] = (a, k)
    navi = [[] for _ in range(64)]; adj = collections.defaultdict(list)
    for (a, b), (w, um) in E.items():
        x, y = adr[0, a], adr[0, b]; alvo, outro, ida = (a, b, False) if x < y else (b, a, True)  # ida: a->b aponta para o alvo
        d = pts[alvo] - pts[outro]; L = np.linalg.norm(d); d /= L; m = (pts[a] + pts[b]) / 2; n = 3 if um else (2 if w >= 24 else 1)
        mesmo, oposto = (n, 0) if um and ida else (0, n) if um else (n, n); g = adr[0, alvo]; fim, luz = farol.get((a, b), (None, 0))  # bit 6: o semáforo vale para quem vai para o alvo; no fim, 1 é norte-sul e 2 é leste-oeste
        navi[g[0]].append(P('<2hHH2bbBH', *(int(round(q * 8)) for q in m), *g, *(int(round(q * 100)) for q in d), 0, oposto | mesmo << 3 | (fim == alvo) << 6, luz)); k = g[0] << 10 | (len(navi[g[0]]) - 1); assert len(navi[g[0]]) <= 1024
        for i, j in ((a, b), (b, a)): adj[0, i].append(((0, j), k, L, 0))
    for (a, b), c in PE.items():
        L = np.linalg.norm(A[a] - A[b])
        for i, j in ((a, b), (b, a)): adj[1, i].append(((1, j), 0, L, c))
    out = []
    for a in range(64):
        N = b''; lk = []; ks = [(0, i) for i in T[a][0]] + [(1, i) for i in T[a][1]]
        for k, x in enumerate(ks):
            p, h = (V if x[0] == 0 else pp)[x[1]]; q = adj[x][:15]; fl = len(q) | 0xF0000 | (0x1000 if x[0] == 0 else 0) | (0x10 if x[0] == 0 and len(q) < 2 else 0)
            N += P('<II3hhhHHBBI', 0, 0, int(round(p[0] * 8)), int(round(p[1] * 8)), int(round(h * 8)), 32766, len(lk), a, k, 0 if x[0] == 0 else 16, (fv if x[0] == 0 else fp)[x[1]], fl); lk += q
        n = len(lk); b = P('<5I', len(ks), len(T[a][0]), len(T[a][1]), len(navi[a]), n) + N + b''.join(navi[a])
        if n: b += b''.join(P('<HH', *adr[q[0]]) for q in lk) + P('<HH', 65535, 0) * 192 + b''.join(P('<H', q[1]) for q in lk) + bytes(min(255, max(1, int(q[2]))) for q in lk) + bytes(192) + bytes(q[3] for q in lk) + bytes(192)
        out.append((f'nodes{a}.dat', b))
    print(f'rotas: {len(V)} nós de carro (grupos {[c for _, c in cv]}), {len(E)} trechos; {len(pp)} nós de pedestre (grupos {[c for _, c in cp_]}), {len(PE)} ligações, {sum(v > 0 for v in PE.values())} travessias; {len(sinais)} cruzamentos com semáforo, {len(farol)} chegadas; maior área {max(len(n) for n in navi)} trechos'); return out
if __name__ == '__main__': gerar()
