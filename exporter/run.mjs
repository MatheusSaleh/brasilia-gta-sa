// Serve build/web em 127.0.0.1, abre um navegador sem janela e grava o que a página envia em build/geo.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { fileURLToPath } from 'node:url';
const B = fileURLToPath(new URL('../build/', import.meta.url));
fs.mkdirSync(path.join(B, 'geo'), { recursive: true });
const nav = [process.env.NAVEGADOR, 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find((p) => p && fs.existsSync(p));
if (!nav) { console.error('Edge ou Chrome não encontrado. Defina NAVEGADOR com o caminho do executável.'); process.exit(1); }
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
let child; const end = (c) => { child?.kill(); srv.close(); setTimeout(() => process.exit(c), 300); };
const srv = http.createServer((q, s) => {
  const u = new URL(q.url, 'http://x');
  if (q.method === 'POST') { const a = []; q.on('data', (d) => a.push(d)).on('end', () => { const b = Buffer.concat(a);
    if (u.pathname === '/log') console.log(b.toString()); else if (u.pathname === '/done') { s.end(); return end(u.search ? 1 : 0); }
    else fs.writeFileSync(path.join(B, 'geo', path.basename(u.pathname)), b); s.end(); }); return; }
  const f = path.join(B, 'web', u.pathname === '/' ? 'index.html' : path.normalize(u.pathname));
  if (!f.startsWith(path.join(B, 'web')) || !fs.existsSync(f)) { s.statusCode = 404; return s.end(); }
  s.setHeader('content-type', types[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(s);
}).listen(0, '127.0.0.1', () => {
  child = spawn(nav, ['--headless=new', '--disable-gpu', '--no-first-run', `--user-data-dir=${path.join(B, 'edge')}`, `http://127.0.0.1:${srv.address().port}/`], { stdio: 'ignore' });
});
setTimeout(() => { console.log('tempo esgotado'); end(2); }, 1000 * (process.env.LIMITE_S || 55));
