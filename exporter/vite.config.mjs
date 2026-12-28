// Empacota o gerador da cidade do Supremo Motorista SEM escrever nada no projeto dele.
import { fileURLToPath } from 'node:url';
const SM = process.env.SM_DIR;
if (!SM) throw new Error('Defina SM_DIR com a pasta do supremo-motorista.');
export default {
  root: fileURLToPath(new URL('.', import.meta.url)),
  base: './', envDir: false, publicDir: false,
  cacheDir: fileURLToPath(new URL('../build/.vite', import.meta.url)),
  resolve: { alias: [{ find: '@sm', replacement: SM + '/src' }, { find: /^three$/, replacement: SM + '/node_modules/three/build/three.module.js' }] },
  build: { outDir: fileURLToPath(new URL('../build/web', import.meta.url)), emptyOutDir: true, target: 'esnext', minify: false },
};
