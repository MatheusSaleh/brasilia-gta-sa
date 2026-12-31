// Empacota o gerador da cidade do Supremo Motorista SEM escrever nada no projeto dele.
import { fileURLToPath } from 'node:url';
const SM = process.env.SM_DIR;
if (!SM) throw new Error('Defina SM_DIR com a pasta do supremo-motorista.');
// Os materiais do Supremo Motorista não têm nome. Aqui, só no pacote, cada um recebe o da tabela em que nasceu:
// a chave de createMaterials() ('roof'), a de kitMaterials() ('kit.lobby') ou estilo e andares ('kit.style.brise').
const NOMEAR = `
function __nomear(t, pre) {
  for (const [k, v] of Object.entries(t)) {
    if (v && v.isMaterial) v.name ||= pre + k;
    else if (typeof v === 'function') t[k] = function (...a) { const m = v.apply(this, a); if (m && m.isMaterial) m.name ||= pre + k + '.' + a.join('.'); return m; };
  }
  return t;
}
`;
const TABELAS = { 'world/city/materials.ts': ['createMaterials', ''], 'world/city/quadras.ts': ['kitMaterials', 'kit.'] };
const nomes = {
  name: 'nomes-dos-materiais', enforce: 'pre',
  transform(code, id) {
    const t = Object.entries(TABELAS).find(([f]) => id.replaceAll('\\', '/').split('?')[0].endsWith(f));
    if (!t) return null;
    const [fn, pre] = t[1], alvo = `function ${fn}() {`;
    if (code.split(alvo).length !== 2) throw new Error(`${fn}() mudou no Supremo Motorista: ajuste TABELAS.`);
    return { code: code.replace(alvo, `function ${fn}() { return __nomear(__${fn}(), '${pre}'); }\nfunction __${fn}() {`) + NOMEAR.replace('(t, pre)', '(t: any, pre: string)').replace('(...a)', '(this: any, ...a: any[])'), map: null };
  },
};
export default {
  plugins: [nomes],
  root: fileURLToPath(new URL('.', import.meta.url)),
  base: './', envDir: false, publicDir: false,
  cacheDir: fileURLToPath(new URL('../build/.vite', import.meta.url)),
  resolve: { alias: [{ find: '@sm', replacement: SM + '/src' }, { find: /^three$/, replacement: SM + '/node_modules/three/build/three.module.js' }] },
  build: { outDir: fileURLToPath(new URL('../build/web', import.meta.url)), emptyOutDir: true, target: 'esnext', minify: false },
};
