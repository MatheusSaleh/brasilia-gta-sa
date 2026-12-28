"""Monta build/brasilia-gta-sa-<versão>.zip: mapa pronto, instalador e Python oficial embutido (nenhum arquivo do GTA)."""
import json, os, urllib.request, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = open(R + '/VERSAO').read().strip()
i = json.load(open(R + '/build/mod/info.json')); i['versao'] = V; json.dump(i, open(R + '/build/mod/info.json', 'w'), indent=1)
PY = '3.12.10'; emb = f'{R}/build/python-{PY}-embed-amd64.zip'
if not os.path.exists(emb):
    urllib.request.urlretrieve(f'https://www.python.org/ftp/python/{PY}/python-{PY}-embed-amd64.zip', emb + '.tmp'); os.replace(emb + '.tmp', emb)
out = f'{R}/build/brasilia-gta-sa-{V}.zip'; raiz = f'brasilia-gta-sa-{V}/'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for a, b in (('conversor/instalar.py', 'instalar.py'), ('INSTALAR.bat', 'INSTALAR.bat'), ('LICENSE', 'LICENSE.txt'), ('CREDITS.md', 'CREDITS.md'), ('README.md', 'README.md')): z.write(f'{R}/{a}', raiz + b)
    for r, _, fs in os.walk(R + '/build/mod'):
        for f in fs: p = os.path.join(r, f); z.write(p, raiz + 'mod/' + os.path.relpath(p, R + '/build/mod').replace(os.sep, '/'))
    with zipfile.ZipFile(emb) as e:
        for n in e.namelist(): z.writestr(raiz + 'python/' + n, e.read(n))
print(out, f'{os.path.getsize(out) / 1e6:.0f} MB')
