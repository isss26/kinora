
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import {
  hasWebGL, getQuality, bindQualityToggle, createRenderer, createLoop, flyTo, fade, makeLabel, textTexture,
  gradientTexture, DragLook, bindFullscreen, loadingOverlay, showFallback, disposeOnUnload, bindHelp, isTouch,
} from './common.js';

const root = document.querySelector('[data-tour]');
const T = document.getElementById('tour-i18n').dataset;
const EYE = 1.65;
const RADIUS = 0.3;

const ZONE_COLORS = {
  entrance: '#e8b04b', lobby: '#3a3550', tickets: '#2f6f8f', waiting: '#4d6b45',
  corridor: '#3b3b46', stairs: '#77707f', hall: '#22212b',
};
const KIND_LABEL = {
  entrance: T.entrance, lobby: T.lobby, tickets: T.tickets, waiting: T.waiting,
  corridor: T.corridor, stairs: T.stairs, hall_entry: T.hallEntry,
};

const num = (...vals) => vals.find((v) => typeof v === 'number' && v > 0);

function normalize(data) {
  const s = data.scene || {};
  const b = s.building || {};
  const width = num(b.width, b.width_m) || 40;
  const depth = num(b.depth, b.depth_m) || 30;
  const floorH = num(b.floor_height, b.floor_height_m) || 4.5;

  let floors = (data.floors || []).map((f) => ({ number: f.number, id: f.id, name: f.name }));
  if (!floors.length && Array.isArray(s.floors)) {
    floors = s.floors.map((f, i) => ({ number: typeof f.number === 'number' ? f.number : i + 1, id: null, name: '' }));
  }
  if (!floors.length) {
    const n = num(b.floors, data.cinema.floors_count) || 1;
    floors = Array.from({ length: n }, (_, i) => ({ number: i + 1, id: null, name: '' }));
  }
  floors.sort((a, c) => a.number - c.number);
  floors.forEach((f) => {
    const sf = Array.isArray(s.floors) ? s.floors.find((x) => x && x.number === f.number) : null;
    f.rooms = ((sf && sf.rooms) || []).filter((r) => r && typeof r === 'object' && num(r.width) && num(r.depth));
    f.stairs = ((sf && sf.stairs) || []).filter((st) => st && typeof st.x === 'number' && typeof st.z === 'number');
    f.halls = [];
  });

  const doors = data.halls.map((h) => ({ id: h.id, name: h.name, floor: h.floor, placeholder: false }));
  const hint = num(s.halls_count, data.cinema.halls_count) || 0;
  for (let i = doors.length; i < Math.max(hint, 1); i++) {
    doors.push({ id: null, name: T.hallPlaceholder, floor: null, placeholder: true });
  }
  const loose = [];
  doors.forEach((d) => {
    const f = floors.find((x) => x.number === d.floor);
    (f ? f.halls : loose).push(d);
  });
  loose.forEach((d, i) => floors[i % floors.length].halls.push(d));

  const side = { back: Math.PI, north: Math.PI, left: Math.PI / 2, west: Math.PI / 2, right: -Math.PI / 2, east: -Math.PI / 2 };
  const color = typeof b.facade_color === 'string' && CSS.supports('color', b.facade_color) ? b.facade_color : '#4a4f5e';
  return {
    width, depth, floorH, floors,
    storeys: Math.max(num(b.floors) || 0, floors.length, ...floors.map((f) => f.number), 1),
    facade: color,
    turn: side[String(b.entrance_side || '').toLowerCase()] || 0,
    name: data.cinema.name,
  };
}

function layoutFloor(S, f, idx) {
  const W = S.width;
  const D = S.depth;
  const many = S.floors.length > 1;
  const zones = [];

  if (f.rooms.length) {
    let hallIdx = 0;
    f.rooms.forEach((r) => {
      const z = { kind: r.kind || 'lobby', x: r.x || 0, z: r.z || 0, w: r.width, d: r.depth };
      if (z.kind === 'hall') z.hall = f.halls[hallIdx++] || { id: null, name: T.hallPlaceholder, placeholder: true };
      zones.push(z);
    });
    f.stairs.forEach((st) => zones.push({ kind: 'stairs', x: st.x, z: st.z, w: 4, d: 6 }));
    if (idx === 0 && !zones.some((z) => z.kind === 'entrance')) zones.push({ kind: 'entrance', x: 0, z: -D / 2 + 2, w: 6, d: 4 });
    return zones;
  }

  const hallDepth = Math.min(12, D * 0.4);
  const backZ = D / 2 - hallDepth / 2;
  const stairsW = many ? 5 : 0;
  const usable = W - stairsW - 1;
  const n = f.halls.length;
  f.halls.forEach((hall, i) => {
    const w = usable / n;
    zones.push({ kind: 'hall', hall, x: -W / 2 + 0.5 + w * i + w / 2, z: backZ, w: w - 0.4, d: hallDepth, facesFront: true });
  });
  const corridorZ = D / 2 - hallDepth - 1.6;
  zones.push({ kind: 'corridor', x: 0, z: corridorZ, w: W - 1, d: 3 });
  if (many) zones.push({ kind: 'stairs', x: W / 2 - stairsW / 2 - 0.5, z: backZ, w: stairsW - 0.4, d: hallDepth });
  const lobbyFront = idx === 0 ? -D / 2 + 4 : -D / 2 + 1;
  const lobbyBack = corridorZ - 1.5;
  zones.push({ kind: 'lobby', x: 0, z: (lobbyFront + lobbyBack) / 2, w: W * 0.36, d: lobbyBack - lobbyFront });
  if (idx === 0) {
    zones.push({ kind: 'entrance', x: 0, z: -D / 2 + 2, w: 6, d: 4 });
    zones.push({ kind: 'tickets', x: -W / 2 + 5, z: -D / 2 + 8, w: 7, d: 5 });
  }
  zones.push({ kind: 'waiting', x: W / 2 - 6, z: -D / 2 + 8, w: 9, d: 7 });
  return zones;
}

async function main() {
  if (!hasWebGL()) { showFallback(root, 'no webgl'); return; }
  const stage = root.querySelector('[data-stage]');
  const loading = loadingOverlay(root);
  const quality = getQuality();
  const high = quality === 'high';
  let renderer;
  try { renderer = createRenderer(stage, quality); } catch (e) { showFallback(root, e); return; }

  loading.set(0.1);
  let data;
  try {
    const resp = await fetch(root.dataset.sceneUrl, { credentials: 'same-origin' });
    if (!resp.ok) throw new Error(resp.status);
    data = await resp.json();
  } catch (e) {
    root.querySelector('[data-loading-text]').textContent = T.loadError;
    console.error('[tour] scene load failed', e);
    return;
  }
  loading.set(0.4);

  const S = normalize(data);
  const hallLinks = {};
  root.querySelectorAll('[data-hall-link]').forEach((a) => { hallLinks[a.dataset.hallId] = a.href; });

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, stage.clientWidth / stage.clientHeight, 0.05, 1500);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const look = new DragLook(camera, renderer.domElement, () => loop.wake());
  const pointerLock = isTouch ? null : new PointerLockControls(camera, renderer.domElement);

  const skyTex = gradientTexture([[0, '#1f2b63'], [0.45, '#5b4a8c'], [0.7, '#c97b6a'], [1, '#f0a35e']]);
  const indoorBg = new THREE.Color('#0d0c12');
  scene.background = skyTex;

  const hemi = new THREE.HemisphereLight('#c9d4ff', '#3a3040', 1.8);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight('#ffd9b0', 1.6);
  sun.position.set(-30, 60, -70);
  sun.castShadow = high;
  if (high) {
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, far: 200 });
  }
  scene.add(sun);

  const exterior = new THREE.Group();
  const extPick = [];
  const H = S.storeys * S.floorH;
  scene.add(exterior);

  const mat = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.85, ...extra });
  const box = (w, h, d, material) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
    m.castShadow = high;
    m.receiveShadow = high;
    return m;
  };

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(500, 500), mat('#2b2d33'));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = high;
  exterior.add(ground);
  const plaza = box(S.width + 16, 0.15, S.depth + 16, mat('#5a5a62'));
  plaza.position.y = 0.075;
  exterior.add(plaza);

  const roadZ = -S.depth / 2 - 18;
  const road = new THREE.Mesh(new THREE.PlaneGeometry(500, 12), mat('#1c1d22'));
  road.rotation.x = -Math.PI / 2;
  road.position.set(0, 0.02, roadZ);
  exterior.add(road);
  const dashGeo = new THREE.PlaneGeometry(3, 0.25);
  const dashMat = new THREE.MeshBasicMaterial({ color: '#e7e2d0' });
  const dashes = new THREE.InstancedMesh(dashGeo, dashMat, 40);
  const tmp = new THREE.Object3D();
  for (let i = 0; i < 40; i++) {
    tmp.position.set(-200 + i * 10, 0.03, roadZ);
    tmp.rotation.set(-Math.PI / 2, 0, 0);
    tmp.updateMatrix();
    dashes.setMatrixAt(i, tmp.matrix);
  }
  exterior.add(dashes);

  const building = new THREE.Group();
  building.rotation.y = S.turn;
  exterior.add(building);

  function proceduralBuilding() {
    const body = box(S.width, H, S.depth, mat(S.facade));
    body.position.y = H / 2;
    building.add(body);

    const winMat = new THREE.MeshStandardMaterial({ color: '#1a2030', emissive: '#ffcf8a', emissiveIntensity: 0.55, roughness: 0.3 });
    for (let i = 1; i < S.storeys; i++) {
      const y = i * S.floorH + S.floorH * 0.55;
      const front = new THREE.Mesh(new THREE.PlaneGeometry(S.width * 0.9, S.floorH * 0.4), winMat);
      front.position.set(0, y, -S.depth / 2 - 0.02);
      front.rotation.y = Math.PI;
      building.add(front);
      [-1, 1].forEach((sgn) => {
        const sideWin = new THREE.Mesh(new THREE.PlaneGeometry(S.depth * 0.85, S.floorH * 0.4), winMat);
        sideWin.position.set(sgn * (S.width / 2 + 0.02), y, 0);
        sideWin.rotation.y = sgn * Math.PI / 2;
        building.add(sideWin);
      });
    }
    const roof = box(S.width + 0.6, 0.5, S.depth + 0.6, mat('#2a2b30'));
    roof.position.y = H + 0.25;
    building.add(roof);
  }

  const entranceMat = new THREE.MeshStandardMaterial({ color: '#fff1c8', emissive: '#ffb347', emissiveIntensity: 1.4 });
  const entrance = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 3), entranceMat);
  entrance.position.set(0, 1.5, -S.depth / 2 - 0.05);
  entrance.rotation.y = Math.PI;
  entrance.userData.entrance = true;
  building.add(entrance);
  extPick.push(entrance);
  const canopy = box(7, 0.3, 2.6, mat('#202128', { metalness: 0.4 }));
  canopy.position.set(0, 3.4, -S.depth / 2 - 1.3);
  building.add(canopy);
  if (high) {
    const glow = new THREE.PointLight('#ffb347', 18, 14);
    glow.position.set(0, 2.6, -S.depth / 2 - 2);
    building.add(glow);
  }
  const sign = textTexture(S.name, { size: 96, color: '#ffffff', glow: '#ff5a7a' });
  const signW = Math.min(S.width * 0.8, 3.2 * sign.aspect);
  const signMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(signW, signW / sign.aspect),
    new THREE.MeshStandardMaterial({ map: sign.texture, emissiveMap: sign.texture, emissive: '#ffffff', emissiveIntensity: 1.2, transparent: true }),
  );
  signMesh.position.set(0, Math.min(H - 0.5, S.floorH) + 1.4, -S.depth / 2 - 0.1);
  signMesh.rotation.y = Math.PI;
  signMesh.userData.entrance = true;
  building.add(signMesh);
  extPick.push(signMesh);

  if (data.model_url) {
    try {
      const manager = new THREE.LoadingManager();
      manager.onProgress = (_, done, total) => loading.set(0.4 + 0.5 * (done / total));
      const draco = new DRACOLoader(manager);
      draco.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
      const gltf = await new GLTFLoader(manager).setDRACOLoader(draco).loadAsync(data.model_url);
      gltf.scene.traverse((o) => { if (o.isMesh) { o.castShadow = high; o.receiveShadow = high; } });
      building.add(gltf.scene);
      draco.dispose();
    } catch (e) {
      console.warn('[tour] GLB failed, using procedural building', e);
      proceduralBuilding();
    }
  } else {
    proceduralBuilding();
  }
  loading.set(0.7);

  const interior = new THREE.Group();
  interior.visible = false;
  scene.add(interior);
  const floorsBuilt = S.floors.map((f, i) => buildFloor(f, i));
  floorsBuilt.forEach((fb) => interior.add(fb.group));

  function buildFloor(f, idx) {
    const W = S.width;
    const D = S.depth;
    const group = new THREE.Group();
    group.visible = false;
    const zones = layoutFloor(S, f, idx);
    const boxes = [];
    const pick = [];
    const hotspots = [];
    const wallH = 3.4;
    const addSolid = (mesh, w, d) => {
      group.add(mesh);
      boxes.push([mesh.position.x - w / 2, mesh.position.x + w / 2, mesh.position.z - d / 2, mesh.position.z + d / 2]);
    };

    const slab = box(W, 0.2, D, mat('#2c2a33'));
    slab.position.y = -0.1;
    group.add(slab);

    const wallMat = mat('#3d3a48');
    const t = 0.3;
    [[0, D / 2, W, t], [-W / 2, 0, t, D], [W / 2, 0, t, D]].forEach(([x, z, w, d]) => {
      const wall = box(w, wallH, d, wallMat);
      wall.position.set(x, wallH / 2, z);
      addSolid(wall, w, d);
    });
    const gap = idx === 0 ? 4.2 : 0;
    [-1, 1].forEach((sgn) => {
      const w = (W - gap) / 2;
      const wall = box(w, wallH, t, wallMat);
      wall.position.set(sgn * (gap / 2 + w / 2), wallH / 2, -D / 2);
      addSolid(wall, w, t);
    });

    zones.forEach((z) => {
      if (z.kind !== 'hall') {
        const tint = new THREE.Mesh(new THREE.PlaneGeometry(z.w, z.d), mat(ZONE_COLORS[z.kind] || '#3a3550'));
        tint.rotation.x = -Math.PI / 2;
        tint.position.set(z.x, 0.01, z.z);
        tint.receiveShadow = high;
        group.add(tint);
      }
      if (z.kind === 'hall') buildHallBlock(z);
      if (z.kind === 'tickets') {
        const counter = box(z.w - 1, 1.1, 0.8, mat('#1f4f66'));
        counter.position.set(z.x, 0.55, z.z + z.d / 2 - 1);
        addSolid(counter, z.w - 1, 0.8);
        for (let i = 0; i < 3; i++) {
          const screen = box(0.5, 0.35, 0.05, new THREE.MeshStandardMaterial({ color: '#111', emissive: '#4fc3f7', emissiveIntensity: 0.8 }));
          screen.position.set(z.x - 1.6 + i * 1.6, 1.35, z.z + z.d / 2 - 1);
          group.add(screen);
        }
      }
      if (z.kind === 'waiting') {
        const benchMat = mat('#6b4f3a');
        for (let r = 0; r < 2; r++) {
          for (let c = 0; c < 2; c++) {
            const bench = box(2.4, 0.45, 0.6, benchMat);
            bench.position.set(z.x - 1.8 + c * 3.6, 0.225, z.z - 1.5 + r * 3);
            addSolid(bench, 2.4, 0.6);
          }
        }
      }
      if (z.kind === 'stairs') {
        const steps = 12;
        const stepMat = mat('#8a8494');
        for (let i = 0; i < steps; i++) {
          const step = box(z.w, (i + 1) * (S.floorH / steps) * 0.35, z.d / steps, stepMat);
          step.position.set(z.x, step.geometry.parameters.height / 2, z.z - z.d / 2 + (i + 0.5) * (z.d / steps));
          group.add(step);
        }
      }
      if (z.kind === 'entrance') {
        const frame = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 3), entranceMat);
        frame.position.set(0, 1.5, -D / 2 - 0.02);
        group.add(frame);
      }
      if (z.kind !== 'hall' && z.kind !== 'corridor') {
        const label = makeLabel(KIND_LABEL[z.kind] || z.kind, 0.7);
        label.position.set(z.x, 2.6, z.z);
        group.add(label);
      }
    });

    function buildHallBlock(z) {
      const block = box(z.w, wallH, z.d, mat(z.hall.placeholder ? '#2a2833' : '#262433'));
      block.position.set(z.x, wallH / 2, z.z);
      addSolid(block, z.w, z.d);

      const toCenter = new THREE.Vector2(-z.x, -z.z);
      const alongZ = z.facesFront || Math.abs(toCenter.y) >= Math.abs(toCenter.x);
      const normal = alongZ ? new THREE.Vector3(0, 0, Math.sign(toCenter.y) || -1) : new THREE.Vector3(Math.sign(toCenter.x), 0, 0);
      const doorPos = new THREE.Vector3(z.x + normal.x * (z.w / 2 + 0.02), 1.2, z.z + normal.z * (z.d / 2 + 0.02));
      const door = new THREE.Mesh(
        new THREE.PlaneGeometry(1.8, 2.4),
        new THREE.MeshStandardMaterial({ color: '#2b1830', emissive: z.hall.placeholder ? '#5a5a6a' : '#e2365b', emissiveIntensity: 0.7 }),
      );
      door.position.copy(doorPos);
      door.lookAt(doorPos.clone().add(normal));
      door.userData.hall = z.hall;
      group.add(door);
      pick.push(door);
      const label = makeLabel(z.hall.name, 0.8, { color: z.hall.placeholder ? '#c8c8d4' : '#ffffff' });

      label.position.copy(doorPos).setY(wallH + 0.6).addScaledVector(normal, 0.3);
      group.add(label);
      z.door = { pos: doorPos, normal };
    }

    const zoneFor = (kind, hallId) => zones.find((z) => (kind === 'hall_entry'
      ? z.kind === 'hall' && (hallId == null || (z.hall && z.hall.id === hallId))
      : z.kind === kind));
    const viewFrom = (z) => {
      if (z.kind === 'hall' && z.door) {
        const pos = z.door.pos.clone().addScaledVector(z.door.normal, 6).setY(EYE);
        return { pos, look: z.door.pos.clone().setY(2.2) };
      }
      const pos = new THREE.Vector3(z.x, EYE, z.z);
      const dir = new THREE.Vector3(-z.x, 0, D / 4 - z.z);
      if (dir.lengthSq() < 1) dir.set(0, 0, 1);
      return { pos, look: pos.clone().add(dir.normalize().multiplyScalar(3)).setY(1.4) };
    };
    const floorPoints = data.points.filter((p) => (p.floor == null ? idx === 0 : p.floor === f.id));
    const used = new Set();
    floorPoints.forEach((p) => {
      const z = zoneFor(p.kind, p.hall);
      if (z) {
        used.add(z);
        hotspots.push({ name: p.name, kind: p.kind, ...viewFrom(z) });
      } else {
        const pos = new THREE.Vector3(
          THREE.MathUtils.clamp(p.x, -W / 2 + 1, W / 2 - 1), EYE, THREE.MathUtils.clamp(p.z, -D / 2 + 1, D / 2 - 1),
        );
        hotspots.push({ name: p.name, kind: p.kind, pos, look: pos.clone().add(new THREE.Vector3(0, -0.2, 3)) });
      }
    });
    zones.forEach((z) => {
      if (used.has(z) || z.kind === 'corridor') return;
      const kind = z.kind === 'hall' ? 'hall_entry' : z.kind;
      const name = z.kind === 'hall' ? z.hall.name : KIND_LABEL[kind];
      hotspots.push({ name, kind, ...viewFrom(z) });
    });

    const markerTex = textTexture('●', { size: 64, color: '#ffd166', glow: '#ffd166', pad: 10 }).texture;
    hotspots.forEach((h) => {
      const marker = new THREE.Sprite(new THREE.SpriteMaterial({ map: markerTex, depthTest: false }));
      marker.scale.set(0.7, 0.7, 1);
      marker.position.set(h.pos.x, 0.5, h.pos.z);
      marker.userData.hotspot = h;
      group.add(marker);
      pick.push(marker);
    });

    const lights = high ? 3 : 1;
    for (let i = 0; i < lights; i++) {
      const light = new THREE.PointLight('#ffe2c0', 60, 30);
      light.position.set(-W / 3 + (i * W) / 3 + (lights === 1 ? W / 3 : 0), 3.2, 0);
      group.add(light);
    }
    return { floor: f, group, zones, boxes, pick, hotspots };
  }

  loading.set(0.9);

  const ui = {
    modes: root.querySelectorAll('[data-mode]'),
    back: root.querySelector('[data-back]'),
    floors: root.querySelector('[data-floors]'),
    points: root.querySelector('[data-points]'),
    minimap: root.querySelector('[data-minimap]'),
    fp: root.querySelector('[data-fp]'),
    joy: root.querySelector('[data-joy]'),
    hint: root.querySelector('[data-hint]'),
    fadeEl: root.querySelector('[data-fade]'),
  };
  const state = { mode: 'exterior', floor: 0, history: [], busy: false };
  const far = camera.aspect < 1 ? 1.8 : 1;
  const extStart = {
    pos: new THREE.Vector3(S.width * 0.75 * far, H * 0.6 + 8, -S.depth * 1.5 * far).applyAxisAngle(new THREE.Vector3(0, 1, 0), S.turn),
    look: new THREE.Vector3(0, H * 0.35, 0),
  };
  const current = () => floorsBuilt[state.floor];
  const overview = () => ({ pos: new THREE.Vector3(0, Math.max(S.width, S.depth) * 0.75 * far, -S.depth * 0.95 * far), look: new THREE.Vector3(0, 0, 0) });

  function setControlsFor(mode) {
    controls.enabled = mode !== 'fp';
    look.enabled = mode === 'fp';
    const span = Math.max(S.width, S.depth, H);
    if (mode === 'exterior') {
      Object.assign(controls, { minDistance: span * 0.6, maxDistance: span * 3, maxPolarAngle: Math.PI / 2 - 0.05 });
    } else {
      Object.assign(controls, { minDistance: 0.05, maxDistance: span * 1.4, maxPolarAngle: Math.PI / 2 - 0.02 });
    }
  }

  async function go(pos, lookAt, ms) {
    controls.enabled = false;
    await flyTo(camera, controls.target, pos, lookAt, ms);
    controls.target.copy(lookAt);

    if (pos.y < 3) controls.target.copy(pos).add(lookAt.clone().sub(pos).normalize().multiplyScalar(0.1));
    setControlsFor(state.mode);
    loop.wake();
  }

  async function setMode(mode, opts = {}) {
    if (state.busy) return;
    state.busy = true;
    if (pointerLock && pointerLock.isLocked) pointerLock.unlock();
    const prev = state.mode;
    if ((prev === 'exterior') !== (mode === 'exterior')) {
      if (prev === 'exterior' && !opts.instant) await go(new THREE.Vector3(0, 1.8, -S.depth / 2 - 4).applyAxisAngle(new THREE.Vector3(0, 1, 0), S.turn), new THREE.Vector3(0, 1.5, -S.depth / 2), 900);
      await fade(ui.fadeEl, true);
      exterior.visible = mode === 'exterior';
      interior.visible = !exterior.visible;
      scene.background = exterior.visible ? skyTex : indoorBg;
    }
    state.mode = mode;
    root.dataset.mode = mode;
    ui.modes.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === mode)));
    ui.fp.hidden = mode !== 'fp';
    ui.minimap.hidden = mode === 'exterior';
    ui.floors.hidden = mode === 'exterior' || S.floors.length < 2;
    ui.points.hidden = mode === 'exterior';
    ui.back.hidden = mode === 'exterior';
    ui.hint.textContent = mode === 'fp' ? (isTouch ? T.hintFpTouch : T.hintFp) : mode === 'interior' ? T.hintInterior : T.hintExterior;
    setControlsFor(mode);
    if (mode === 'exterior') {
      camera.position.copy(extStart.pos);
      controls.target.copy(extStart.look);
      camera.lookAt(extStart.look);
    } else if (mode === 'interior') {
      showFloor(state.floor);
      if (prev === 'exterior') {
        const ov = overview();
        camera.position.copy(ov.pos);
        controls.target.copy(ov.look);
        camera.lookAt(ov.look);
      }
    } else if (mode === 'fp') {
      showFloor(state.floor);

      const p = camera.position;
      const inside = Math.abs(p.x) < S.width / 2 - 1 && Math.abs(p.z) < S.depth / 2 - 1 && p.y < 3;
      const start = inside ? p.clone().setY(EYE) : (current().hotspots[0] || { pos: new THREE.Vector3(0, EYE, -S.depth / 2 + 2) }).pos.clone();
      camera.position.copy(start);
      if (!inside) camera.lookAt(start.x, EYE, start.z + 5);
      look.euler.setFromQuaternion(camera.quaternion);
      look.euler.z = 0;
      camera.quaternion.setFromEuler(look.euler);
    }
    await fade(ui.fadeEl, false);
    state.busy = false;
    loop.wake();
  }

  function showFloor(i) {
    state.floor = i;
    floorsBuilt.forEach((fb, j) => { fb.group.visible = j === i; });
    ui.floors.querySelectorAll('button').forEach((b, j) => b.setAttribute('aria-pressed', String(j === i)));
    renderPoints();
    drawMinimap();
  }

  async function switchFloor(i, viaStairs = false) {
    if (i === state.floor || i < 0 || i >= floorsBuilt.length) return;
    await fade(ui.fadeEl, true);
    showFloor(i);
    const stairs = current().zones.find((z) => z.kind === 'stairs');
    if (state.mode === 'fp' || viaStairs) {
      const at = stairs ? new THREE.Vector3(stairs.x, EYE, stairs.z - stairs.d / 2 - 1.2) : new THREE.Vector3(0, EYE, 0);
      camera.position.copy(at);
      state.onStairs = true;
    } else if (state.mode === 'interior' && camera.position.y < 3) {
      const ov = overview();
      camera.position.copy(ov.pos);
      controls.target.copy(ov.look);
      camera.lookAt(ov.look);
    }
    await fade(ui.fadeEl, false);
    loop.wake();
  }

  S.floors.forEach((f, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'tour-chip';
    b.textContent = f.name || `${T.floor} ${f.number}`;
    b.addEventListener('click', () => switchFloor(i));
    ui.floors.appendChild(b);
  });

  function renderPoints() {
    const list = ui.points.querySelector('ul');
    list.innerHTML = '';
    current().hotspots.forEach((h) => {
      const li = document.createElement('li');
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'tour-point';
      b.textContent = h.name;
      b.addEventListener('click', () => goHotspot(h));
      li.appendChild(b);
      list.appendChild(li);
    });
  }

  async function goHotspot(h) {
    if (state.mode === 'fp') {
      camera.position.copy(h.pos);
      camera.lookAt(h.look);
      look.euler.setFromQuaternion(camera.quaternion);
      loop.wake();
      return;
    }
    if (state.mode !== 'interior') await setMode('interior', { instant: true });
    state.history.push({ pos: camera.position.clone(), look: controls.target.clone() });
    await go(h.pos, h.look);
  }

  function openHall(hall) {
    if (hall.placeholder || !hallLinks[hall.id]) {
      ui.hint.textContent = T.hallUnknown;
      return;
    }
    window.location.href = hallLinks[hall.id];
  }

  ui.modes.forEach((b) => b.addEventListener('click', () => setMode(b.dataset.mode)));
  ui.back.addEventListener('click', async () => {
    if (state.mode === 'fp') return setMode('interior');
    if (state.mode === 'interior') {
      const prev = state.history.pop();
      if (prev) return go(prev.pos, prev.look);
      return setMode('exterior');
    }
    return undefined;
  });
  bindQualityToggle(root.querySelector('[data-quality]'), { high: T.qualityHigh, low: T.qualityLow });
  bindFullscreen(root.querySelector('[data-fullscreen]'), root);
  bindHelp(root.querySelector('[data-help]'), document.getElementById('tour-help'));

  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  let downAt = null;
  const pickAt = (e) => {
    const r = renderer.domElement.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const targets = state.mode === 'exterior' ? extPick : current().pick;
    return ray.intersectObjects(targets, false)[0];
  };
  renderer.domElement.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
  renderer.domElement.addEventListener('pointerup', (e) => {
    if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 6 || state.busy) return;
    if (state.mode === 'fp') {
      if (pointerLock && !pointerLock.isLocked) pointerLock.lock();
      return;
    }
    const hit = pickAt(e);
    if (!hit) return;
    const u = hit.object.userData;
    if (u.entrance) setMode('interior');
    else if (u.hotspot) goHotspot(u.hotspot);
    else if (u.hall) openHall(u.hall);
  });
  renderer.domElement.addEventListener('pointermove', (e) => {
    if (state.mode === 'fp' || e.buttons) return;
    renderer.domElement.style.cursor = pickAt(e) ? 'pointer' : '';
  });

  function doorAhead() {
    ray.setFromCamera(new THREE.Vector2(0, 0), camera);
    const hit = ray.intersectObjects(current().pick, false)[0];
    return hit && hit.distance < 4 && hit.object.userData.hall;
  }

  const keys = new Set();
  const move = { x: 0, y: 0 };
  const turn = { v: 0 };
  const KEYMAP = {
    KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1],
    KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0],
  };
  document.addEventListener('keydown', (e) => {
    if (state.mode !== 'fp' || e.target.closest('input, textarea, select, dialog')) return;
    if (KEYMAP[e.code] || e.code === 'KeyQ' || e.code === 'KeyE' || e.code.startsWith('Shift')) {
      keys.add(e.code);
      if (e.code.startsWith('Arrow')) e.preventDefault();
      loop.wake();
    }
    if (e.code === 'Enter' || e.code === 'KeyF') {
      const hall = doorAhead();
      if (hall) openHall(hall);
    }
  });
  document.addEventListener('keyup', (e) => keys.delete(e.code));
  window.addEventListener('blur', () => keys.clear());

  ui.fp.querySelectorAll('[data-move]').forEach((b) => {
    const [mx, my, tv] = b.dataset.move.split(',').map(Number);
    const on = (e) => { e.preventDefault(); move.x = mx; move.y = my; turn.v = tv || 0; loop.wake(); };
    const off = () => { move.x = 0; move.y = 0; turn.v = 0; };
    b.addEventListener('pointerdown', on);
    ['pointerup', 'pointerleave', 'pointercancel'].forEach((ev) => b.addEventListener(ev, off));
    b.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') on(e); });
    b.addEventListener('keyup', off);
  });

  if (ui.joy) {
    const knob = ui.joy.querySelector('span');
    let id = null;
    const setFrom = (e) => {
      const r = ui.joy.getBoundingClientRect();
      const dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
      const dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
      const len = Math.max(1, Math.hypot(dx, dy));
      move.x = dx / len;
      move.y = -dy / len;
      knob.style.transform = `translate(${(dx / len) * 30}px, ${(dy / len) * 30}px)`;
      loop.wake();
    };
    ui.joy.addEventListener('pointerdown', (e) => { id = e.pointerId; ui.joy.setPointerCapture(id); setFrom(e); });
    ui.joy.addEventListener('pointermove', (e) => { if (e.pointerId === id) setFrom(e); });
    const end = () => { id = null; move.x = 0; move.y = 0; knob.style.transform = ''; };
    ui.joy.addEventListener('pointerup', end);
    ui.joy.addEventListener('pointercancel', end);
  }

  const fwd = new THREE.Vector3();
  const right = new THREE.Vector3();
  const blocked = (x, z) => current().boxes.some(([x0, x1, z0, z1]) => x + RADIUS > x0 && x - RADIUS < x1 && z + RADIUS > z0 && z - RADIUS < z1);

  function stepFp(dt) {
    let f = move.y;
    let s = move.x;
    let tv = turn.v;
    keys.forEach((k) => {
      if (KEYMAP[k]) { s += KEYMAP[k][0]; f += KEYMAP[k][1]; }
      if (k === 'KeyQ') tv -= 1;
      if (k === 'KeyE') tv += 1;
    });
    if (tv) look.rotate(-tv * 1.8 * dt, 0);
    if (!f && !s) return !!tv;
    camera.getWorldDirection(fwd);
    fwd.y = 0;
    fwd.normalize();
    right.crossVectors(fwd, camera.up).normalize();
    const speed = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 4 : 2.2) * dt;
    const step = fwd.multiplyScalar(f).addScaledVector(right, s);
    if (step.lengthSq() > 1) step.normalize();
    step.multiplyScalar(speed);
    const p = camera.position;

    if (!blocked(p.x + step.x, p.z)) p.x += step.x;
    if (!blocked(p.x, p.z + step.z)) p.z += step.z;
    p.x = THREE.MathUtils.clamp(p.x, -S.width / 2 + RADIUS + 0.3, S.width / 2 - RADIUS - 0.3);
    p.z = THREE.MathUtils.clamp(p.z, -S.depth / 2 + RADIUS + 0.3, S.depth / 2 - RADIUS - 0.3);
    p.y = EYE;

    const st = current().zones.find((z) => z.kind === 'stairs' && Math.abs(p.x - z.x) < z.w / 2 && Math.abs(p.z - z.z) < z.d / 2 - 1);
    if (st && !state.onStairs && floorsBuilt.length > 1) {
      const next = state.floor + 1 < floorsBuilt.length ? state.floor + 1 : state.floor - 1;
      switchFloor(next, true);
    } else if (!st) {
      state.onStairs = false;
    }
    return true;
  }

  const mm = ui.minimap.querySelector('canvas');
  const mmCtx = mm.getContext('2d');
  const mmScale = () => Math.min(mm.width / S.width, mm.height / S.depth) * 0.92;

  const toMap = (x, z) => {
    const k = mmScale();
    return [mm.width / 2 - x * k, mm.height / 2 - z * k];
  };
  function drawMinimap() {
    if (state.mode === 'exterior') return;
    const k = mmScale();
    mmCtx.clearRect(0, 0, mm.width, mm.height);
    mmCtx.fillStyle = '#17161d';
    const [bx, by] = toMap(S.width / 2, S.depth / 2);
    mmCtx.fillRect(bx, by, S.width * k, S.depth * k);
    current().zones.forEach((z) => {
      const [x, y] = toMap(z.x + z.w / 2, z.z + z.d / 2);
      mmCtx.fillStyle = ZONE_COLORS[z.kind] || '#444';
      mmCtx.fillRect(x, y, z.w * k, z.d * k);
      if (z.door) {
        const [dx, dy] = toMap(z.door.pos.x, z.door.pos.z);
        mmCtx.fillStyle = z.hall.placeholder ? '#9a9aa8' : '#e2365b';
        mmCtx.fillRect(dx - 3, dy - 3, 6, 6);
      }
    });
    mmCtx.fillStyle = '#ffd166';
    current().hotspots.forEach((h) => {
      const [x, y] = toMap(h.pos.x, h.pos.z);
      mmCtx.beginPath();
      mmCtx.arc(x, y, 2.5, 0, Math.PI * 2);
      mmCtx.fill();
    });
    const [px, py] = toMap(camera.position.x, camera.position.z);
    camera.getWorldDirection(fwd);
    const ang = Math.atan2(-fwd.z, -fwd.x);
    mmCtx.save();
    mmCtx.translate(px, py);
    mmCtx.rotate(ang);
    mmCtx.fillStyle = '#ffffff';
    mmCtx.beginPath();
    mmCtx.moveTo(8, 0);
    mmCtx.lineTo(-5, 5);
    mmCtx.lineTo(-5, -5);
    mmCtx.closePath();
    mmCtx.fill();
    mmCtx.restore();
  }
  mm.addEventListener('click', (e) => {
    const r = mm.getBoundingClientRect();
    const k = mmScale();
    const cx = ((e.clientX - r.left) / r.width) * mm.width;
    const cy = ((e.clientY - r.top) / r.height) * mm.height;
    const x = (mm.width / 2 - cx) / k;
    const z = (mm.height / 2 - cy) / k;
    if (Math.abs(x) > S.width / 2 - 0.6 || Math.abs(z) > S.depth / 2 - 0.6 || blocked(x, z)) return;
    camera.getWorldDirection(fwd);
    fwd.y = 0;
    if (fwd.lengthSq() < 0.01) fwd.set(0, 0, 1);
    const pos = new THREE.Vector3(x, EYE, z);
    if (state.mode === 'fp') {
      camera.position.copy(pos);
      loop.wake();
    } else {
      state.history.push({ pos: camera.position.clone(), look: controls.target.clone() });
      go(pos, pos.clone().add(fwd.normalize().multiplyScalar(3)).setY(1.4));
    }
  });

  controls.addEventListener('change', () => {
    controls.rotateSpeed = camera.position.distanceTo(controls.target) < 1 ? -0.35 : 0.7;
    loop.wake();
  });
  if (pointerLock) {
    pointerLock.addEventListener('change', () => loop.wake());
    pointerLock.addEventListener('lock', () => ui.hint.textContent = T.hintLocked);
    pointerLock.addEventListener('unlock', () => { if (state.mode === 'fp') ui.hint.textContent = T.hintFp; });
  }
  let frameCount = 0;
  function frame(dt) {
    let busy = false;
    if (state.mode === 'fp') busy = stepFp(dt);
    else if (controls.enabled) busy = controls.update(dt);
    renderer.render(scene, camera);
    if (state.mode !== 'exterior' && (frameCount++ % 2 === 0 || busy)) drawMinimap();
    return busy || keys.size > 0 || move.x !== 0 || move.y !== 0;
  }
  const loop = createLoop(renderer, frame);

  new ResizeObserver(() => {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    loop.wake();
  }).observe(stage);

  disposeOnUnload(scene, renderer);
  await setMode('exterior', { instant: true });
  loading.set(1);
  loading.hide();
  root.classList.add('is-ready');

  window.__kinoraTour = { state, setMode, switchFloor, goHotspot, floors: floorsBuilt, camera };
}

main().catch((e) => {
  console.error('[tour] init failed', e);
  showFallback(root, e);
});
