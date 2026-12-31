"""Materiais no padrão do GTA: que textura, escala e cor cada material do Supremo Motorista recebe.

As texturas do jogo são citadas só por TXD e nome (GTA, abaixo). O conversor não copia nenhuma: `instalar.py` monta o
`bsbgta.txd` na máquina do jogador, a partir do GTA dele. As que o GTA não tem são desenhadas aqui (PROPRIAS).
"""
import re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Onde o estilo vale (x0, y0, x1, y1 no GTA): o mapa todo. Um retângulo menor serve para testar uma quadra sem esperar o resto.
AREAS = ((-3000, -3000, 3000, 3000),)

# apelido -> (TXD do jogo, textura, metros por repetição na horizontal e na vertical)
GTA = {
    'asfalto': ('bigboxtemp1', 'tarmacplain_bank', 9, 9), 'grama': ('ce_ground03', 'sw_grass01', 7, 7), 'terra': ('a51_ext', 'des_dirt1', 6, 6),
    'calcada': ('airportgnd_sfse', 'sf_pave2', 4.5, 4.5), 'concreto': ('bigboxtemp1', 'sf_concrete1', 5, 5), 'empena': ('coast_apts', 'washapartwall1_256', 9, 9),
    'escorrido': ('ce_burbhouse', 'conc_wall2_128h', 6, 6), 'telhado': ('2notherbuildsfe', 'ws_rooftarmac1', 8, 8), 'pastilha': ('bendytunnel_sfse', 'bow_sub_walltiles', 1.6, 1.6),
    'vidro': ('cxrf_payspray', 'newindow4', 3.5, 3.5), 'saguao': ('eastbeach2a_lae2', 'airportwind02', 3.5, 3.5), 'vidro_escuro': ('eastbeach7_lae2', 'shopwindowlow2_256', 3, 3),
    'janela1': ('des_bighus', 'sw_wind09', 2.5, 1.6), 'janela2': ('ce_burbhouse', 'sw_wind10', 2.5, 1.6), 'janela3': ('bakerybit_sfse', 'windoresidential256', 2.5, 1.6),
    'janela4': ('bev_law2', 'comptwindo2', 2.5, 1.6), 'varanda': ('beachapts_lax', 'comptcowind1', 3, 2.6),
    'porta1': ('civic03_lan', 'sl_shopshttr1', 4.5, 3.2), 'porta2': ('ce_burbhouse', 'ws_garagedoor3_white', 4.5, 3.2), 'porta3': ('chicano10_lae', 'shutter02la', 4.5, 3.2),
    'loja1': ('cetown3cs_t', 'sw_wind15', 4.5, 3.2), 'loja2': ('desn2_truckstop', 'sw_wind17', 4.5, 3.2), 'loja3': ('ce_bankalley1', 'sw_storewin01', 4.5, 3.2), 'loja4': ('civic07_lan', 'downtshop10_lan', 4.5, 3.2),
    'ar': ('cw_roofbitcs_t', 'aroofbit1', 1, 1), 'maquina': ('cw_roofbitcs_t', 'aroofbit2', 2, 2), 'ventilador': ('cw_roofbitcs_t', 'aroofbit3', 1, 1),
    'telha': ('bdupshouse_lae', 'shingles3', 2.4, 2.4), 'deque': ('alleystuff', 'planks01', 2.5, 2.5), 'pista': ('airportgnd_sfse', 'ws_runwaytarmac', 9, 9), 'rocha': ('des_sw', 'rocktbrn128', 14, 14), 'crista': ('des_sw', 'grassbrn2rockbrn', 14, 14), 'mato': ('des_sw', 'desgrassbrn', 14, 14), 'porta_casa': ('boxhses_sfsx', 'ws_wood_doors1', 2, 2.3),
    'rachado': ('airportgnd_sfse', 'crackedgroundb', 5, 5)}
COM_ALFA = {'rachado'}

# material do Supremo Motorista -> (textura, cor que multiplica, usa a cor original do vértice?, pintura por cima)
MATERIAL = (
    (r'^chao#', 'grama', (1.02, 1.0, .86), True, None), (r'^road$', 'asfalto', (1.18, 1.16, 1.12), False, 'faixa6'), (r'^roadLocal$', 'asfalto', (1.24, 1.21, 1.16), False, 'faixa2'),
    (r'^kit\.parking$', 'asfalto', (1.32, 1.28, 1.2), False, 'vaga'), (r'^asphalt$', 'asfalto', (1.18, 1.16, 1.12), False, None), (r'^walk$|^plaza$', 'calcada', (1.02, .99, .94), False, None),
    (r'^concrete$', 'concreto', (1.1, 1.08, 1.03), False, None), (r'^runway$', 'pista', (1.1, 1.1, 1.1), False, None), (r'^concreteDark$', 'concreto', (.85, .84, .81), False, None), (r'^white$', 'empena', (1.08, 1.08, 1.06), False, None),
    (r'^whiteDouble$', 'empena', (1.12, 1.12, 1.1), False, None), (r'^asphaltSolid$', 'asfalto', (1.18, 1.16, 1.12), False, None), (r'^wood$', 'deque', (1.1, 1, .9), False, None),
    (r'^roof$', 'telhado', (1.2, 1.2, 1.2), False, None), (r'^caminho-de-terra#', 'terra', (1.0, .82, .68), False, None))
FORA = re.compile(r'/postes|/placas|/bandeiras|/mastros')  # mobiliário urbano (issue 10)
TELHA = re.compile(r'/casas-telhado')
# paredes refeitas uma a uma, qualquer que seja a planta: material (ou material e path) -> estilo de fachadas.ESTILOS
PAREDES = ((r'^kit\.style\.(\w+)$', '', None), (r'^kit\.office$', '', 'brise'), (r'^kit\.school$', '', 'escola'), (r'^blockFacade$', '', 'brise'), (r'^kit\.houseFront$', '', 'casa_frente'), (r'^concrete$', r'/casas$', 'casa'), (r'^(tinted|white)$', r'/lago/mansoes', 'casa'))
# prédios que perdem a casca lisa e são refeitos por fachadas.py. A colisão continua a original.
GERADOS = ((re.compile(r'/ministerios$'), 'ministerio'), (re.compile(r'/blocos-pilotis-\d+$'), 'bloco'), (re.compile(r'/portarias$'), 'portaria'), (re.compile(r'/comercio-local$'), 'comercio'))

def dentro(xy):
    return np.logical_or.reduce([(xy[..., 0] > a) & (xy[..., 0] < c) & (xy[..., 1] > b) & (xy[..., 1] < d) for a, b, c, d in AREAS])
def regra(material, caminho):
    material = re.sub(r'~\d+$', '', material)  # variantes do mesmo material
    if material == 'roof' and TELHA.search(caminho): return 'telha', (1.05, .95, .88), False, None
    return None if FORA.search(caminho) else next((r[1:] for r in MATERIAL if re.search(r[0], material)), None)
def gerado(caminho, material):
    if '/embasamento/' in caminho: return None  # os pedestais têm o mesmo nome dos prédios
    return next((t for r, t in GERADOS if r.search(caminho)), None)
def estilo(caminho, material):
    for r, c, e in PAREDES:
        m = re.search(r, material)
        if m and re.search(c, caminho): return e or m[1]

# --- texturas próprias -------------------------------------------------------------------------------------------
def _ruido(rng, h, w, passo):
    """Ruído suave que emenda nas bordas, em [0, 1]."""
    g = rng.random((max(1, h // passo), max(1, w // passo))); g = np.tile(g, (3, 3)); im = Image.fromarray((g * 255).astype('u1')).resize((w * 3, h * 3), Image.BICUBIC)
    return np.asarray(im)[h:2 * h, w:2 * w] / 255.
def _pintura(rng, w, h, riscos):
    """Tinta de rua gasta: riscos (x0, y0, x1, y1, cor) sobre fundo transparente."""
    a = np.zeros((h, w, 4), 'f4'); a[..., :3] = (205, 200, 186)
    for x0, y0, x1, y1, c in riscos: a[y0:y1, x0:x1, :3] = c; a[y0:y1, x0:x1, 3] = 1
    gasto = np.clip(.62 + .8 * _ruido(rng, h, w, 6) - .38 * (_ruido(rng, h, w, 24) > .68) - .35 * (rng.random((h, w)) > .85), 0, .92)
    a[..., 3] *= gasto * 255; return Image.fromarray(a.clip(0, 255).astype('u1'))
BRANCO, AMARELO = (214, 209, 196), (206, 160, 52)
def faixa6():  # 24 m de largura (6 faixas de 3,5 m e acostamento de 1,5 m) por 12 m
    m = 512 / 24; r = [(int(x * m) - 1, 0, int(x * m) + 2, 256, BRANCO) for x in (1.5, 22.5)] + [(int((1.5 + 3.5 * k) * m) - 1, 0, int((1.5 + 3.5 * k) * m) + 2, 85, BRANCO) for k in range(1, 6)]
    return _pintura(np.random.default_rng(1), 512, 256, r)
def faixa2():  # 12 m por 12 m: bordas brancas e eixo amarelo tracejado
    return _pintura(np.random.default_rng(2), 256, 256, [(20, 0, 23, 256, BRANCO), (233, 0, 236, 256, BRANCO), (126, 0, 130, 85, AMARELO)])
def vaga():  # 10 m por 16 m: vagas de 2,5 x 5 m nas duas pontas, como no original
    f = 256 / 16; t = int(5 * f); r = [(k * 64 - (2 if k else 0), a, k * 64 + 2, b, BRANCO) for k in range(4) for a, b in ((0, t), (256 - t, 256))]
    return _pintura(np.random.default_rng(3), 256, 256, r)
def remendo():
    rng = np.random.default_rng(4); n = 128; y, x = np.mgrid[:n, :n] / (n - 1); b = np.minimum.reduce([x, y, 1 - x, 1 - y]) + (_ruido(rng, n, n, 10) - .5) * .05
    c = 46 + 26 * _ruido(rng, n, n, 3) + rng.normal(0, 5, (n, n)) - 16 * (b < .07); return Image.fromarray(np.dstack([c, c, c * 1.02, np.clip((b - .015) * 40, 0, 1) * 225]).clip(0, 255).astype('u1'))
def cobogo():
    """Elemento vazado: 6 x 6 blocos de 40 cm."""
    im = Image.new('RGB', (256, 256), (196, 188, 172)); d = ImageDraw.Draw(im); p = 256 / 6
    for i in range(6):
        for j in range(6):
            x, y = i * p, j * p; d.rectangle([x + 1, y + 1, x + p - 1, y + p - 1], outline=(150, 142, 128))
            for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
                q = p / 2 - 5; u, v = x + 4 + a * (q + 2), y + 4 + b * (q + 2); d.rectangle([u, v, u + q, v + q], fill=(58, 52, 46)); d.polygon([(u, v), (u + q, v), (u + q, v + 4), (u, v + 4)], fill=(30, 27, 25))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.6))).astype('f4') * (.86 + .24 * _ruido(np.random.default_rng(5), 256, 256, 40))[..., None]; return Image.fromarray(a.clip(0, 255).astype('u1'))
def azulejo():
    """Painel geométrico azul e branco, desenho próprio: arcos e triângulos girados ao acaso em azulejos de 20 cm."""
    rng = np.random.default_rng(6); n, p, k = 8, 64, 4; im = Image.new('RGB', (n * p, n * p), (226, 228, 222)); d = ImageDraw.Draw(im); azul, claro = (34, 74, 138), (112, 156, 196)
    for i in range(n):
        for j in range(n):
            t = Image.new('RGB', (p, p), (226, 228, 222)); e = ImageDraw.Draw(t)
            if rng.random() < .6: e.pieslice([-p + 8, -p + 8, p - 8, p - 8], 0, 90, fill=azul); e.pieslice([-p // 2 + 8, -p // 2 + 8, p // 2 - 8, p // 2 - 8], 0, 90, fill=(226, 228, 222))
            else: e.polygon([(0, 0), (p, 0), (0, p)], fill=claro); e.polygon([(0, 0), (p // 2, 0), (0, p // 2)], fill=azul)
            im.paste(t.rotate(90 * int(rng.integers(4))), (i * p, j * p)); d.rectangle([i * p, j * p, i * p + p - 1, j * p + p - 1], outline=(176, 176, 168))
    a = np.asarray(im.resize((256, 256), Image.BOX)).astype('f4') * (.84 + .2 * _ruido(np.random.default_rng(7), 256, 256, 50))[..., None]; return Image.fromarray(a.clip(0, 255).astype('u1'))
def _fonte(t):
    try: return ImageFont.truetype('arialbd.ttf', t)
    except OSError: return ImageFont.load_default(t)
LOJAS = ('PADARIA', 'FARMÁCIA', 'CHAVEIRO', 'PAPELARIA', 'LOTÉRICA', 'PASTELARIA', 'ÓTICA', 'AÇOUGUE', 'BAR E LANCHES', 'CABELEIREIRO', 'SAPATARIA', 'LAVANDERIA', 'PET SHOP', 'ARMARINHO', 'VÍDEO LOCADORA', 'MATERIAL ELÉTRICO')
FUNDOS = ((150, 38, 30), (238, 226, 196), (28, 74, 132), (226, 178, 40), (34, 104, 62), (228, 228, 222), (92, 40, 96), (196, 92, 32))
def placas():
    """16 letreiros genéricos de loja, em 2 colunas de 8."""
    rng = np.random.default_rng(8); im = Image.new('RGB', (512, 512)); d = ImageDraw.Draw(im)
    for k, n in enumerate(LOJAS):
        x, y = k % 2 * 256, k // 2 * 64; f = FUNDOS[(k * 3 + k // 8) % 8]; clara = sum(f) > 430; d.rectangle([x, y, x + 255, y + 63], fill=f); d.rectangle([x + 3, y + 3, x + 252, y + 60], outline=tuple(int(v * .7) for v in f), width=2)
        t = 40
        while d.textlength(n, font=_fonte(t)) > 232: t -= 2
        d.text((x + 128, y + 33), n, font=_fonte(t), anchor='mm', fill=(120, 24, 20) if clara else (246, 240, 220))
    a = np.asarray(im).astype('f4') * (.8 + .26 * _ruido(rng, 512, 512, 30))[..., None]; return Image.fromarray(a.clip(0, 255).astype('u1'))
def blocos():
    """BLOCO A a P, branco sobre marrom, em 4 colunas de 4."""
    im = Image.new('RGB', (1024, 256), (72, 48, 34)); d = ImageDraw.Draw(im)
    for k in range(16): d.text((k % 4 * 256 + 128, k // 4 * 64 + 33), f'BLOCO {chr(65 + k)}', font=_fonte(44), anchor='mm', fill=(236, 232, 220))
    a = np.asarray(im).astype('f4') * (.86 + .2 * _ruido(np.random.default_rng(9), 256, 1024, 32))[..., None]; return Image.fromarray(a.clip(0, 255).astype('u1'))
def liso(): return Image.fromarray((np.repeat((222 + 26 * _ruido(np.random.default_rng(10), 64, 64, 8) + np.random.default_rng(11).normal(0, 4, (64, 64)))[..., None], 3, 2)).clip(0, 255).astype('u1'))
# nome no TXD -> (desenho, tem alfa, metros por repetição)
PROPRIAS = {'faixa6': (faixa6, True, 1), 'faixa2': (faixa2, True, 1), 'vaga': (vaga, True, 1), 'remendo': (remendo, True, 1), 'cobogo': (cobogo, False, 2.4), 'azulejo': (azulejo, False, 1.6), 'placas': (placas, False, 1), 'blocos': (blocos, False, 1), 'liso': (liso, False, 2)}
NOMES = [*GTA, *PROPRIAS]
def escala(n): return GTA[n][2:] if n in GTA else (PROPRIAS[n][2],) * 2
def alfa(n): return n in COM_ALFA or n in PROPRIAS and PROPRIAS[n][1]
def nome_txd(n): return GTA[n][1] if n in GTA else 'bsbp' + n
