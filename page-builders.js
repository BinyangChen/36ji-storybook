// Mode B · 《三十六计》3D 立体绘本分页场景（数据驱动 · 108 页）
// 每页从 story-data 读取 scene 配方，按配方摆放独立 3D 立牌与折叠建筑。
import * as THREE from 'three';
import { makeCard, boxFold, prismFold } from 'papercraft/lib/paperkit-3d.js';
import { makeChineseWallPainter, makeThatchRoofPainter } from './paints-craft.js';
import { addSpritePop, addSmokePuffs, addFloatingGlyphs, updateSceneAnims } from './actor-choreo.js';
import { BOOK_PAGES } from './story-data.js';

const solid = (color) => (P) => P.fill(color);

// —— 真 3D 折叠建筑 ——
function cityGate(root, anims, { x, z, w = 4.4, scale = 1, rotY = 0, seed = 1, paper }) {
  const wall = makeChineseWallPainter({ seed, hasDoor: true });
  const roof = makeThatchRoofPainter({ seed: seed + 3, color: '#8c3f2b' });
  const g = boxFold({ w, d: 1.4, wallH: 2.9, roofH: 1.0, paper, seed,
    thickness: 0.1, paints: { front: wall, gable: wall, roof } });
  g.position.set(x, 0, z); g.rotation.y = rotY; g.scale.setScalar(scale);
  root.add(g);
  anims.push({ setFold(p) { g.scale.y = Math.max(0.05, p) * scale; }, update() {} });
}
function tent(root, anims, { x, z, scale = 1, rotY = 0, seed = 1, paper, color = '#d8c39a' }) {
  const roof = makeThatchRoofPainter({ seed: seed + 5, color });
  const g = prismFold([[0, 0], [1.8, 0], [1.8, 1.5], [0, 1.5]], {
    h: 1.5, roof: 'gable', roofH: 0.9, paper, seed, thickness: 0.09,
    paints: { wall: solid(color), roof },
  });
  g.position.set(x, 0, z); g.rotation.y = rotY; g.scale.setScalar(scale);
  root.add(g);
  anims.push({ setFold(p) { g.scale.y = Math.max(0.05, p) * scale; }, update() {} });
}
function pavilion(root, anims, { x, z, scale = 1, rotY = 0, seed = 1, paper }) {
  const roof = makeThatchRoofPainter({ seed: seed + 7, color: '#9c4a32' });
  const g = prismFold([[0, 0], [2.2, 0], [2.2, 2.0], [0, 2.0]], {
    h: 1.9, roof: 'hip', roofH: 1.1, paper, seed, thickness: 0.09,
    paints: { wall: solid('#e8dcc0'), roof },
  });
  g.position.set(x, 0, z); g.rotation.y = rotY; g.scale.setScalar(scale);
  root.add(g);
  anims.push({ setFold(p) { g.scale.y = Math.max(0.05, p) * scale; }, update() {} });
}
function watchtower(root, anims, { x, z, scale = 1, rotY = 0, seed = 1, paper }) {
  const wall = makeChineseWallPainter({ seed, hasDoor: false, stories: 2 });
  const roof = makeThatchRoofPainter({ seed: seed + 9, color: '#7c3a28' });
  const g = boxFold({ w: 1.9, d: 1.7, wallH: 3.4, roofH: 1.0, paper, seed,
    thickness: 0.1, paints: { front: wall, gable: wall, roof } });
  g.position.set(x, 0, z); g.rotation.y = rotY; g.scale.setScalar(scale);
  root.add(g);
  anims.push({ setFold(p) { g.scale.y = Math.max(0.05, p) * scale; }, update() {} });
}

// —— 立牌工具 ——
function prop(root, anims, key, { x, z, h = 2.6, delay = 0.3, flipX = false, rotY = 0, sway = 0.02, phase = 0 }) {
  return addSpritePop(root, anims, [], key, {
    x, z, height: h, delay, flipX, rotY, swayAmp: sway, swayPhase: phase,
    craftStyle: 'cardstock', thickness: 0.14, castShadow: true,
  });
}
function actor(root, anims, actors, key, opts) {
  return addSpritePop(root, anims, actors, key, {
    craftStyle: 'cardstock', thickness: 0.12, ...opts,
  });
}
function structure(root, anims, key, { x, z, h = 3, delay = 0.3, flipX = false, rotY = 0, phase = 0 }) {
  return addSpritePop(root, anims, [], key, {
    x, z, height: h, delay, flipX, rotY, swayAmp: 0.012, swayPhase: phase,
    craftStyle: 'cardstock', thickness: 0.2, castShadow: true,
  });
}
function repeatProp(root, anims, key, spots, baseH = 2.4) {
  spots.forEach(([x, z, h = baseH, flipX = false, rotY = 0], i) => {
    prop(root, anims, key, { x, z, h, flipX, rotY, delay: 0.25 + i * 0.12, phase: i * 0.8 });
  });
}
function ambience(root, anims, { smokeAt = null, glyphs = null } = {}) {
  if (smokeAt) addSmokePuffs(root, anims, { x: smokeAt[0], y: smokeAt[1], z: smokeAt[2], count: 4, color: '#f2e9d6' });
  if (glyphs) addFloatingGlyphs(root, anims, { x: glyphs[0], y: 4.6, z: glyphs[1], chars: glyphs[2], color: '#b63b2a' });
}

// —— 场景配方：每种 scene 一套专属建筑 + 人物 ——
const SCENES = {
  river: {
    build(r, a, paper, step) {
      structure(r, a, 'tower-ship', { x: -6.3, z: -2.4, h: 4.2, delay: 0.2, rotY: 0.25 });
      structure(r, a, 'tower-ship', { x: -2.6, z: -1.4, h: 3.6, delay: 0.45, rotY: -0.2, flipX: true });
      structure(r, a, 'dock', { x: 0.8, z: -0.2, h: 1.8, delay: 0.7, rotY: 0.3 });
      structure(r, a, 'palisade', { x: 4.6, z: -1.6, h: 2.0, delay: 0.85, rotY: -0.25 });
      structure(r, a, 'palisade', { x: 7.4, z: -1.2, h: 1.9, delay: 1.0, rotY: 0.3 });
      structure(r, a, 'command-tent', { x: 5.0, z: 0.4, h: 3.0, delay: 0.9, rotY: 0.2 });
      repeatProp(r, a, 'pine-tree', [[-8.4,-3.8,3.0,false,0.2],[7.8,-3.4,3.1,true,-0.3]]);
      repeatProp(r, a, 'army-banner', [[-0.6,-2.0,3.1,false,0.2],[3.4,-2.2,3.0,false,-0.25],[6.4,-1.8,2.9,false,0.3]]);
    },
    people: ['sui-general','soldier-spear','attendant'], smoke: [-6.3, 1.8, -2.4], glyph: ['瞒','天','过','海'],
  },
  siege: {
    build(r, a, paper, step) {
      structure(r, a, 'pass-gate', { x: -5.4, z: -3.2, h: 4.0, delay: 0.2, rotY: 0.3 });
      structure(r, a, 'arrow-tower', { x: 2.2, z: -3.0, h: 3.6, delay: 0.45, rotY: -0.3 });
      structure(r, a, 'wall-section', { x: 5.4, z: -2.6, h: 2.6, delay: 0.65, rotY: 0.25 });
      structure(r, a, 'wall-section', { x: 7.8, z: -2.3, h: 2.5, delay: 0.8, rotY: -0.2 });
      structure(r, a, 'siege-ladder', { x: 3.8, z: -0.8, h: 2.8, delay: 1.0, rotY: 0.2 });
      repeatProp(r, a, 'pine-tree', [[-8.4,-3.8,3.0,false,0.2],[8.6,-3.6,3.1,true,-0.3],[-1.0,-4.0,2.8,false,0.25]]);
      repeatProp(r, a, 'rock-cluster', [[-3.0,-2.4,1.6,false,0.3],[1.2,-2.6,1.7,false,-0.25],[6.6,-2.2,1.6,false,0.2]]);
      repeatProp(r, a, 'army-banner', [[-6.4,-2.0,3.1,false,0.2],[0.6,-2.2,3.0,false,-0.25],[5.0,-1.8,2.9,false,0.3]]);
    },
    people: ['wei-general','qi-general','soldier-shield'], smoke: [2.2, 1.6, -3.0], glyph: ['围','魏','救','赵'],
  },
  emptycity: {
    build(r, a, paper, step) {
      structure(r, a, 'pass-gate', { x: 2.4, z: -3.0, h: 4.6, delay: 0.2, rotY: -0.2 });
      structure(r, a, 'beacon-tower', { x: -3.6, z: -3.2, h: 3.8, delay: 0.45, rotY: 0.3 });
      structure(r, a, 'wall-section', { x: 6.6, z: -2.6, h: 2.6, delay: 0.7, rotY: -0.25 });
      repeatProp(r, a, 'pine-tree', [[-8.2,-3.8,3.1,false,0.25],[8.0,-3.6,3.2,true,-0.3]]);
      repeatProp(r, a, 'rock-cluster', [[-6.2,-2.2,1.6,false,0.3],[5.8,-2.4,1.7,false,-0.25]]);
    },
    people: ['tang-general','attendant','scout'], glyph: ['空'],
  },
  battle: {
    build(r, a, paper, step) {
      structure(r, a, 'command-tent', { x: -5.6, z: -2.6, h: 3.2, delay: 0.2, rotY: 0.3 });
      structure(r, a, 'palisade', { x: -1.4, z: -2.0, h: 2.0, delay: 0.45, rotY: -0.25 });
      structure(r, a, 'arrow-tower', { x: 4.6, z: -3.0, h: 3.4, delay: 0.65, rotY: 0.25 });
      structure(r, a, 'siege-ladder', { x: 7.0, z: -1.2, h: 2.6, delay: 0.85, rotY: -0.2 });
      repeatProp(r, a, 'pine-tree', [[-8.4,-3.8,3.0,false,0.2],[1.8,-4.0,3.1,true,-0.3]]);
      repeatProp(r, a, 'rock-cluster', [[-3.4,-2.4,1.6,false,0.3],[2.8,-2.6,1.7,false,-0.25]]);
      repeatProp(r, a, 'army-banner', [[-6.4,-2.2,3.1,false,0.2],[0.4,-2.4,3.0,false,-0.25],[5.4,-2.0,2.9,false,0.3]]);
    },
    people: ['qi-general','soldier-spear','soldier-shield'], smoke: [-5.6, 1.4, -2.6], glyph: ['奇','兵'],
  },
  mountain: {
    build(r, a, paper, step) {
      structure(r, a, 'pass-gate', { x: -5.8, z: -3.2, h: 3.8, delay: 0.2, rotY: 0.3 });
      structure(r, a, 'beacon-tower', { x: 4.8, z: -3.0, h: 3.6, delay: 0.5, rotY: -0.3 });
      repeatProp(r, a, 'pine-tree', [[-8.4,-4.0,3.2,false,0.25],[-2.4,-4.2,3.0,false,-0.25],[3.4,-4.3,3.3,true,0.3],[8.6,-3.8,2.9,false,-0.2]]);
      repeatProp(r, a, 'rock-cluster', [[-3.0,-2.4,1.8,false,0.3],[1.2,-2.6,1.7,false,-0.25],[6.4,-2.2,1.6,false,0.2]]);
      repeatProp(r, a, 'army-banner', [[-6.4,-2.0,3.1,false,0.2],[0.2,-2.4,3.0,false,-0.25],[6.2,-2.0,2.9,false,0.3]]);
    },
    people: ['sun-bin','soldier-spear','scout'], glyph: ['山','林'],
  },
  camp: {
    build(r, a, paper, step) {
      tent(r, a, { x: -6.0, z: -2.6, scale: 1.1, rotY: 0.3, seed: 30, paper });
      tent(r, a, { x: -2.8, z: -2.0, scale: 0.95, rotY: -0.25, seed: 35, paper });
      structure(r, a, 'command-tent', { x: 3.6, z: -2.2, h: 3.2, delay: 0.6, rotY: 0.25 });
      structure(r, a, 'watchtower', { x: 7.2, z: -3.0, h: 3.2, delay: 0.8, rotY: -0.3 });
      repeatProp(r, a, 'palisade', [[-7.4,-1.4,1.9,false,0.2],[6.6,-1.2,1.9,false,-0.25]]);
      repeatProp(r, a, 'army-banner', [[-4.6,-2.0,3.0,false,0.2],[1.2,-2.2,3.0,false,-0.25],[5.4,-2.0,2.9,false,0.3]]);
    },
    people: ['sui-general','attendant','soldier-spear'], smoke: [-6.0, 1.4, -2.6], glyph: ['营'],
  },
  city: {
    build(r, a, paper, step) {
      cityGate(r, a, { x: 3.4, z: -3.2, scale: 1.25, rotY: -0.25, seed: 21, paper });
      pavilion(r, a, { x: -5.4, z: -3.0, scale: 1.05, rotY: 0.4, seed: 25, paper });
      watchtower(r, a, { x: -7.8, z: -3.3, scale: 0.9, rotY: 0.3, seed: 29, paper });
      repeatProp(r, a, 'pine-tree', [[-2.4,-4.0,3.0,false,0.25],[8.2,-3.8,3.1,true,-0.3]]);
      repeatProp(r, a, 'rock-cluster', [[-6.0,-2.2,1.6,false,0.3],[6.8,-2.4,1.7,false,-0.25]]);
    },
    people: ['tang-general','soldier-spear','attendant'], glyph: ['城'],
  },
  palace: {
    build(r, a, paper, step) {
      pavilion(r, a, { x: -5.0, z: -3.1, scale: 1.15, rotY: 0.35, seed: 45, paper });
      pavilion(r, a, { x: 4.6, z: -3.0, scale: 1.0, rotY: -0.35, seed: 49, paper });
      cityGate(r, a, { x: 0.4, z: -3.6, scale: 1.0, rotY: 0.1, seed: 53, paper });
      repeatProp(r, a, 'pine-tree', [[-8.2,-3.8,3.0,false,0.25],[8.0,-3.6,3.1,true,-0.3]]);
      repeatProp(r, a, 'army-banner', [[-2.6,-2.0,3.0,false,0.2],[2.6,-2.2,2.9,false,-0.25]]);
    },
    people: ['qi-general','attendant','scout'], glyph: ['计'],
  },
  night: {
    build(r, a, paper, step) {
      structure(r, a, 'beacon-tower', { x: -5.4, z: -3.0, h: 3.8, delay: 0.2, rotY: 0.3 });
      structure(r, a, 'wall-section', { x: 2.4, z: -2.8, h: 2.8, delay: 0.5, rotY: -0.25 });
      structure(r, a, 'pass-gate', { x: 6.2, z: -3.0, h: 4.0, delay: 0.75, rotY: -0.3 });
      repeatProp(r, a, 'pine-tree', [[-8.4,-3.8,3.1,false,0.25],[0.2,-4.0,3.0,true,-0.3]]);
      repeatProp(r, a, 'rock-cluster', [[-3.0,-2.2,1.6,false,0.3],[4.2,-2.4,1.7,false,-0.25]]);
    },
    people: ['tang-general','scout','soldier-shield'], glyph: ['走'],
  },
};

export function buildPageScene(pageNum, { paper }) {
  const root = new THREE.Group();
  root.name = `page_${String(pageNum).padStart(2, '0')}`;
  const anims = [];
  const actors = [];

  const page = BOOK_PAGES[pageNum - 1] || BOOK_PAGES[0];
  const sceneKey = page.scene || 'battle';
  const recipe = SCENES[sceneKey] || SCENES.battle;
  const step = page.step || 1;

  recipe.build(root, anims, paper, step);

  // 人物：按 step 变化站位与朝向，第2页让人物走动形成剧情推进
  const people = recipe.people;
  const xs = [-3.6, 0.4, 4.6];
  people.forEach((key, i) => {
    const px = xs[i] + (step === 3 ? 0.4 : 0);
    if (step === 2 && i < 2) {
      actor(root, anims, actors, key, {
        x: px, z: 1.6 + i * 0.3, height: 3.1, delay: 0.45 + i * 0.2,
        rotY: i === 0 ? 0.2 : -0.2,
        motion: { type: 'walk', from: [px - 1.0, 1.6 + i * 0.3], to: [px + 1.0, 1.6 + i * 0.3], speed: 0.5, loop: 'cycle' },
        paraFocus: i,
      });
    } else {
      actor(root, anims, actors, key, {
        x: px, z: 1.7 + i * 0.3, height: 3.1, delay: 0.45 + i * 0.2,
        rotY: i === 0 ? 0.2 : -0.2, flipX: i === 1, paraFocus: i,
      });
    }
  });

  if (recipe.smoke) ambience(root, anims, { smokeAt: recipe.smoke });
  if (recipe.glyph) ambience(root, anims, { glyphs: [0, -3.0, recipe.glyph] });

  return {
    root,
    actors,
    setProgress(p) { for (const a of anims) a.setFold?.(p); },
    updateIdle(t, p, activePara = -1) { updateSceneAnims(anims, t, p, activePara); },
  };
}
