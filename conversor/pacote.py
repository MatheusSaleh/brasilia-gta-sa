"""Monta build/brasilia-gta-sa-<versão>.zip, para extrair na pasta do jogo: modloader/Brasilia e o Leia-me. Nenhum arquivo do GTA.

Rode depois de ilha.py. A pasta do mod é refeita por modloader.py, com a versão do arquivo VERSAO. Com --eagle, o ZIP
para o Project Eagle (rode antes ilha.py --eagle)."""
import os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modloader import R, pasta
from mundo import EAGLE
V = open(R + '/VERSAO').read().strip(); mod = pasta(V); out = f'{R}/build/brasilia-gta-sa-{V}{"-project-eagle" if EAGLE else ""}.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    with open(R + ('/plugin/LEIA-ME-EAGLE.txt' if EAGLE else '/plugin/LEIA-ME.txt'), encoding='utf-8') as f: z.writestr('Leia-me (Brasilia).txt', '\ufeff' + f.read().replace('VERSAO', V).replace('\n', '\r\n'))
    for a, b in (('LICENSE', 'LICENSE'), ('CREDITS.md', 'CREDITS.md')): z.write(f'{R}/{a}', 'modloader/Brasilia/' + b)
    for r, _, fs in os.walk(mod):
        for f in sorted(fs): p = os.path.join(r, f); z.write(p, 'modloader/Brasilia/' + os.path.relpath(p, mod).replace(os.sep, '/'))
print(out, f'{os.path.getsize(out) / 1e6:.0f} MB')
