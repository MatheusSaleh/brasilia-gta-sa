// Gera a cidade e envia malhas (espaço do mundo, eixos do three.js), materiais e texturas ao servidor local.
import * as THREE from 'three';
import { createCity } from '@sm/world/city/index';
const post = (name, body) => fetch('/out/' + name, { method: 'POST', body }).then((r) => { if (!r.ok) throw new Error(name); });
const log = (s) => fetch('/log', { method: 'POST', body: String(s) });
async function main() {
  const t0 = performance.now();
  const level = createCity(1960, 7); // agosto: ipês em flor
  level.root.updateMatrixWorld(true);
  await log(`cidade gerada em ${Math.round(performance.now() - t0)} ms`);
  const mats = new Map(), texs = new Map(), meshes = [];
  const pending = [];
  const texId = (t) => {
    if (!t || !t.image) return -1;
    if (!texs.has(t.image)) {
      const id = texs.size; texs.set(t.image, id);
      pending.push(new Promise((r) => t.image.toBlob(r, 'image/png')).then((b) => post(`tex_${id}.png`, b)));
    }
    return texs.get(t.image);
  };
  // Nome estável: o da tabela de origem (vite.config.mjs) ou, para os avulsos, a malha onde o material aparece primeiro e a cor.
  const nomes = new Map();
  const nome = (m, path) => {
    const n = m.name || `${path.at(-1) ?? 'cidade'}#${m.color ? m.color.getHexString() : ''}${m.map ? '+tex' : ''}`, k = nomes.get(n) ?? 0;
    nomes.set(n, k + 1); return k ? `${n}~${k + 1}` : n;
  };
  const matId = (m, path) => {
    if (!mats.has(m)) mats.set(m, { id: mats.size, name: nome(m, path), color: m.color ? m.color.toArray() : [1, 1, 1], tex: texId(m.map), wrap: m.map ? [m.map.wrapS, m.map.wrapT] : null, flipY: m.map ? m.map.flipY : true,
      opacity: m.transparent ? m.opacity : 1, transparent: m.transparent, alphaTest: m.alphaTest, double: m.side === THREE.DoubleSide, back: m.side === THREE.BackSide, offset: m.polygonOffset ? m.polygonOffsetFactor : 0,
      vc: m.vertexColors, flat: m.flatShading, night: m.userData.nightGlow || 0, lamp: m.userData.lampGlow || 0, emissive: m.emissive ? m.emissive.toArray() : [0, 0, 0], ei: m.emissiveIntensity || 0 });
    return mats.get(m).id;
  };
  let chunk = [], size = 0, nChunk = 0, tris = 0;
  const flush = async () => { if (chunk.length) { await post(`geo_${nChunk++}.bin`, new Blob(chunk)); chunk = []; size = 0; } };
  const all = []; level.root.traverse((o) => { if (o.isMesh) all.push(o); });
  const m4 = new THREE.Matrix4(), c = new THREE.Color();
  for (const o of all) {
    const g = o.geometry, pos = g.attributes.position;
    if (!g.attributes.normal) g.computeVertexNormals();
    // Vários blocos do chão dividem um buffer enorme: grava só os vértices que este bloco usa.
    const start = Array.isArray(o.material) ? 0 : g.drawRange.start, total = g.index ? g.index.count : pos.count;
    const len = Array.isArray(o.material) ? total : Math.min(g.drawRange.count, total - start);
    const idx = new Uint32Array(len), remap = new Map(), used = [];
    for (let i = 0; i < len; i++) { const v = g.index ? g.index.getX(start + i) : start + i; let r = remap.get(v); if (r === undefined) { r = used.length; remap.set(v, r); used.push(v); } idx[i] = r; }
    const n = used.length;
    const F = (a, k) => { if (!a) return null; const r = new Float32Array(n * k); for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) r[i * k + j] = a.getComponent(used[i], j); return r; };
    const ms = [o.material].flat();
    const uvT = ms.map((m) => { if (m.map) { m.map.updateMatrix(); return m.map.matrix.elements.slice(); } return null; });
    const P = F(pos, 3), N = F(g.attributes.normal, 3), U = F(g.attributes.uv, 2), C = F(g.attributes.color, 3);
    const groups = g.groups.length && Array.isArray(o.material) ? g.groups.map((q) => [q.start, Math.min(q.count, idx.length - q.start), q.materialIndex]) : [[0, idx.length, 0]];
    const count = o.isInstancedMesh ? o.count : 1;
    const M = new Float32Array(count * 16), IC = o.instanceColor ? new Float32Array(count * 3) : null;
    for (let i = 0; i < count; i++) {
      if (o.isInstancedMesh) { o.getMatrixAt(i, m4); m4.premultiply(o.matrixWorld); } else m4.copy(o.matrixWorld);
      M.set(m4.elements, i * 16);
      if (IC) { o.getColorAt(i, c); IC.set([c.r, c.g, c.b], i * 3); }
    }
    let vis = true; for (let p = o; p; p = p.parent) vis &&= p.visible;
    const u = o.userData, path = []; for (let p = o; p; p = p.parent) if (p.name) path.unshift(p.name);
    const e = { path: path.join('/'), type: g.type, params: g.type === 'BoxGeometry' ? g.parameters : null, n, ni: idx.length, count, groups, mats: ms.map((m) => matId(m, path)), uvT, vis,
      noCol: !!u.noCollision, collider: u.collider, poleRadius: u.poleRadius, surface: u.surface, cull: u.cullDistance, breakKind: u.breakKind, hideOnMap: !!u.hideOnMap, chunk: nChunk, off: size, U: !!U, C: !!C, IC: !!IC };
    for (const a of [P, N, U, C, idx, M, IC]) if (a) { chunk.push(a); size += a.byteLength; }
    meshes.push(e); tris += (idx.length / 3) * count;
    if (size > 32e6) await flush();
  }
  await flush(); await Promise.all(pending);
  const pick = (a) => JSON.parse(JSON.stringify(a ?? null));
  await post('scene.json', JSON.stringify({ meshes, mats: [...mats.values()], ntex: texs.size, bounds: level.bounds, water: level.water, landmarks: level.landmarks, spawn: level.spawn, spawnYaw: level.spawnYaw, fleet: pick(level.fleetSpawns), roads: pick(level.roads), addresses: level.addresses, busStops: pick(level.busStops), keys: Object.keys(level) }));
  await log(`malhas ${meshes.length}, instâncias ${meshes.reduce((a, m) => a + m.count, 0)}, triângulos ${tris}, materiais ${mats.size}, texturas ${texs.size}`);
  await fetch('/done', { method: 'POST' });
}
main().catch(async (e) => { await log('ERRO ' + e.stack); await fetch('/done?fail', { method: 'POST' }); });
