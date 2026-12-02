
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  hasWebGL, getQuality, bindQualityToggle, createRenderer, createLoop, flyTo, makeLabel, textTexture,
  DragLook, bindFullscreen, loadingOverlay, showFallback, disposeOnUnload, bindHelp,
} from './common.js';

const root = document.querySelector('[data-hall]');
const T = document.getElementById('tour-i18n').dataset;
const SEATED_EYE = 1.15;
const SEAT_W = { standard: 0.56, accessible: 0.9, vip: 0.8, love: 1.3 };
const SEAT_COLOR = { standard: '#9b2335', vip: '#c9a227', love: '#7b3fa0', accessible: '#2f7fc1' };
const CAT_LABEL = { standard: T.catStandard, vip: T.catVip, love: T.catLove, accessible: T.catAccessible };
const HOVER = new THREE.Color('#ffd166');
const PICK_A = new THREE.Color('#4ade80');
const PICK_B = new THREE.Color('#60a5fa');
const deg = (r) => (r * 180) / Math.PI;

function seatsFrom(hall) {
  if (hall.seats.length) {
    return { seats: hall.seats.map((s) => ({ ...s })), illustrative: false, aisles: (hall.layout && hall.layout.aisles) || [] };
  }
  const known = hall.rows && hall.seats_per_row;
  const rows = hall.rows || 10;
  const per = hall.seats_per_row || 14;
  const seats = [];
  for (let r = 1; r <= rows; r++) {
    for (let n = 1; n <= per; n++) seats.push({ row: r, number: n, category: hall.is_vip ? 'vip' : 'standard', price: null });
  }
  const aisles = (hall.layout && hall.layout.aisles) || (known ? [] : [Math.floor(per / 2)]);
  return { seats, illustrative: !known, generated: true, aisles };
}

function placeSeats(seats, aisles) {
  const byRow = new Map();
  seats.forEach((s) => {
    if (!SEAT_W[s.category]) s.category = 'standard';
    if (!byRow.has(s.row)) byRow.set(s.row, []);
    byRow.get(s.row).push(s);
  });
  const rows = [...byRow.keys()].sort((a, b) => a - b).map((r) => byRow.get(r).sort((a, b) => a.number - b.number));
  let z = 5;
  let maxW = 0;
  const rowInfo = rows.map((rowSeats, i) => {
    const wide = rowSeats.some((s) => s.category === 'vip' || s.category === 'love');
    const pitch = wide ? 1.55 : 1.0;
    if (i > 0) z += pitch;
    const y = i * 0.22;
    let x = 0;
    rowSeats.forEach((s) => {
      const w = SEAT_W[s.category];
      s.x = x + w / 2;
      x += w + 0.04;
      if (aisles.includes(s.number)) x += 1.0;
    });
    const width = x - 0.04;
    rowSeats.forEach((s) => { s.x -= width / 2; s.pos = new THREE.Vector3(s.x, y, z); });
    maxW = Math.max(maxW, width);
    return { z, y, pitch, width };
  });
  return { rows, rowInfo, maxW, ordered: rows.flat() };
}

function seatGeometry(detailed) {
  if (!detailed) return new THREE.BoxGeometry(0.5, 0.9, 0.5).translate(0, 0.45, 0);
  const parts = [
    new THREE.BoxGeometry(0.5, 0.14, 0.5).translate(0, 0.44, 0),
    new THREE.BoxGeometry(0.5, 0.62, 0.1).translate(0, 0.78, 0.22),
    new THREE.BoxGeometry(0.06, 0.24, 0.5).translate(-0.28, 0.6, 0),
    new THREE.BoxGeometry(0.06, 0.24, 0.5).translate(0.28, 0.6, 0),
    new THREE.BoxGeometry(0.12, 0.38, 0.12).translate(0, 0.19, 0),
  ];
  return mergeGeometries(parts);
}

async function main() {
  if (!hasWebGL()) { showFallback(root, 'no webgl'); return; }
  const stage = root.querySelector('[data-stage]');
  const loading = loadingOverlay(root);
  const quality = getQuality();
  const high = quality === 'high';
  let renderer;
  try { renderer = createRenderer(stage, quality); } catch (e) { showFallback(root, e); return; }
  renderer.toneMappingExposure = 1.1;

  loading.set(0.15);
  let hall;
  try {
    const resp = await fetch(root.dataset.hallUrl, { credentials: 'same-origin' });
    if (!resp.ok) throw new Error(resp.status);
    hall = await resp.json();
  } catch (e) {
    root.querySelector('[data-loading-text]').textContent = T.loadError;
    console.error('[hall] load failed', e);
    return;
  }
  loading.set(0.5);

  const { seats, illustrative, generated, aisles } = seatsFrom(hall);
  if (generated) root.querySelector('[data-generated-note]').hidden = false;
  const { rowInfo, maxW, ordered } = placeSeats(seats, aisles);
  const vipHall = hall.is_vip || seats.some((s) => s.category === 'vip' || s.category === 'love');

  const screenW = THREE.MathUtils.clamp(maxW * 0.85, 6, 20);
  const screenH = screenW / 1.9;
  const screenBottom = 1.2;
  const screenCenter = new THREE.Vector3(0, screenBottom + screenH / 2, 0);
  const last = rowInfo[rowInfo.length - 1];
  const halfW = Math.max(maxW / 2, screenW / 2) + 1.6;
  const backZ = last.z + 1.8;
  const frontZ = -1.5;
  const roomH = Math.max(screenBottom + screenH + 1.4, last.y + 3.4);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#07070b');
  const camera = new THREE.PerspectiveCamera(60, stage.clientWidth / stage.clientHeight, 0.05, 200);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = !matchMedia('(prefers-reduced-motion: reduce)').matches;
  const look = new DragLook(camera, renderer.domElement, () => loop.wake());

  const mat = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.9, ...extra });

  const shell = new THREE.Mesh(
    new THREE.BoxGeometry(halfW * 2, roomH, backZ - frontZ),
    mat(vipHall ? '#5a3a44' : '#3c3c58', { side: THREE.BackSide }),
  );
  shell.position.set(0, roomH / 2, (backZ + frontZ) / 2);
  shell.receiveShadow = high;
  scene.add(shell);

  const carpet = mat(vipHall ? '#4a1626' : '#262a3a');
  const ledMat = new THREE.MeshBasicMaterial({ color: '#ffb347' });
  rowInfo.forEach((r, i) => {
    if (i === 0) return;
    const depth = i === rowInfo.length - 1 ? backZ - (r.z - r.pitch / 2) : r.pitch;
    const step = new THREE.Mesh(new THREE.BoxGeometry(halfW * 2, r.y, depth), carpet);
    step.position.set(0, r.y / 2, r.z - r.pitch / 2 + depth / 2);
    step.receiveShadow = high;
    scene.add(step);
    if (high) {
      [-1, 1].forEach((sgn) => {
        const led = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.02, 0.02), ledMat);
        led.position.set(sgn * (halfW - 0.6), r.y - 0.03, r.z - r.pitch / 2 - 0.01);
        scene.add(led);
      });
    }
  });
  if (vipHall) {
    const trim = new THREE.Mesh(new THREE.BoxGeometry(halfW * 2, 0.06, 0.06), new THREE.MeshBasicMaterial({ color: '#c9a227' }));
    trim.position.set(0, roomH - 0.4, backZ - 0.05);
    scene.add(trim);
  }

  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = Math.round(1024 / 1.9);
  const ctx = canvas.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 1024, canvas.height);
  g.addColorStop(0, '#1b2a4a');
  g.addColorStop(1, '#3a1d4a');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 1024, canvas.height);
  ctx.fillStyle = 'rgba(255,255,255,0.85)';
  ctx.textAlign = 'center';
  ctx.font = '700 64px system-ui, sans-serif';
  ctx.fillText(hall.name, 512, canvas.height / 2);
  ctx.font = '400 32px system-ui, sans-serif';
  ctx.fillStyle = 'rgba(255,255,255,0.55)';
  ctx.fillText(root.dataset.cinemaName, 512, canvas.height / 2 + 56);
  const screenTex = new THREE.CanvasTexture(canvas);
  screenTex.colorSpace = THREE.SRGBColorSpace;
  const screen = new THREE.Mesh(
    new THREE.PlaneGeometry(screenW, screenH),
    new THREE.MeshStandardMaterial({ map: screenTex, emissiveMap: screenTex, emissive: '#ffffff', emissiveIntensity: 1.1 }),
  );
  screen.position.copy(screenCenter);
  scene.add(screen);
  const masking = new THREE.Mesh(new THREE.BoxGeometry(screenW + 0.6, screenH + 0.6, 0.1), mat('#050506'));
  masking.position.set(0, screenCenter.y, -0.08);
  scene.add(masking);

  const exitLabel = (pos, rotY) => {
    const door = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 2.2), mat('#3a2d2a'));
    door.position.copy(pos);
    door.rotation.y = rotY;
    scene.add(door);
    const label = makeLabel(T.exit, 0.32, { color: '#4ade80' });
    label.position.copy(pos).add(new THREE.Vector3(0, 1.45, 0));
    scene.add(label);
  };
  exitLabel(new THREE.Vector3(-halfW + 0.02, last.y + 1.1, backZ - 1.1), Math.PI / 2);
  exitLabel(new THREE.Vector3(halfW - 0.02, 1.1, 2.5), -Math.PI / 2);

  scene.add(new THREE.HemisphereLight('#c8d0ff', '#1a1020', vipHall ? 1.0 : 0.9));
  const screenLight = new THREE.PointLight('#bcd0ff', 30, screenW * 3);
  screenLight.position.set(0, screenCenter.y, 2.5);
  scene.add(screenLight);
  if (high) {
    const spot = new THREE.SpotLight(vipHall ? '#ffd9a0' : '#ffe8cc', 120, 60, Math.PI / 4, 0.6);
    spot.position.set(0, roomH - 0.3, backZ - 1);
    spot.target.position.set(0, 0, last.z / 2);
    spot.castShadow = true;
    spot.shadow.mapSize.set(1024, 1024);
    scene.add(spot, spot.target);
    for (let i = 0; i < 4; i++) {
      [-1, 1].forEach((sgn) => {
        const sconce = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.3, 0.2), new THREE.MeshBasicMaterial({ color: '#ffcf8a' }));
        sconce.position.set(sgn * (halfW - 0.05), 2.4 + (last.y * i) / 4, 3 + ((backZ - 4) * i) / 3);
        scene.add(sconce);
      });
    }
  }

  const geo = seatGeometry(high);
  const meshes = [];
  const tmp = new THREE.Object3D();
  Object.keys(SEAT_W).forEach((cat) => {
    const list = ordered.filter((s) => s.category === cat);
    if (!list.length) return;
    const mesh = new THREE.InstancedMesh(geo, mat('#ffffff', { roughness: 0.7 }), list.length);
    mesh.castShadow = high;
    mesh.receiveShadow = high;
    const base = new THREE.Color(SEAT_COLOR[cat]);
    list.forEach((s, i) => {
      tmp.position.copy(s.pos);
      tmp.scale.set((SEAT_W[cat] - 0.06) / 0.5, cat === 'vip' ? 1.15 : 1, cat === 'vip' ? 1.3 : 1);
      tmp.updateMatrix();
      mesh.setMatrixAt(i, tmp.matrix);
      mesh.setColorAt(i, base);
      s.mesh = mesh;
      s.index = i;
      s.base = base;
    });
    mesh.userData.seats = list;
    scene.add(mesh);
    meshes.push(mesh);
  });
  loading.set(0.85);

  const ui = {
    tip: root.querySelector('[data-tip]'),
    panel: root.querySelector('[data-seat-panel]'),
    title: root.querySelector('[data-seat-title]'),
    stats: root.querySelector('[data-seat-stats]'),
    buy: root.querySelector('[data-buy]'),
    select: root.querySelector('[data-seat-select]'),
    compareBar: root.querySelector('[data-compare]'),
    hint: root.querySelector('[data-hint]'),
  };
  const state = { mode: 'overview', seat: null, compareA: null, compareB: null, picking: false };
  const midZ = last.z / 2 + 2;
  const overview = {
    pos: new THREE.Vector3(halfW * 0.7, roomH - 0.6, backZ - 0.6),
    look: new THREE.Vector3(0, screenBottom, midZ - 2),
  };

  const seatLabel = (s) => `${T.row} ${s.row}, ${T.seat} ${s.number}`;
  const priceText = (s) => (s.price != null ? `${s.price} TJS` : T.priceUnknown);
  const eyeOf = (s) => s.pos.clone().add(new THREE.Vector3(0, SEATED_EYE, 0));

  function seatStats(s) {
    const e = eyeOf(s);
    const dx = e.x - screenCenter.x;
    const dz = e.z - screenCenter.z;
    const flat = Math.hypot(dx, dz);
    const st = {
      dist: Math.hypot(dx, dz, screenCenter.y - e.y),
      horiz: deg(Math.atan2(Math.abs(dx), dz)),
      vert: deg(Math.atan2(screenCenter.y - e.y, flat)),
      fov: deg(2 * Math.atan(screenW / 2 / flat)),
    };
    const hints = [];
    if (st.fov > 60) hints.push(T.hintClose);
    if (st.fov < 26) hints.push(T.hintFar);
    if (st.horiz > 30) hints.push(T.hintSide);
    if (st.vert > 18) hints.push(T.hintUp);
    st.comfort = hints.length ? hints.join('; ') : T.hintGood;
    return st;
  }

  function statsHtml(s) {
    const st = seatStats(s);
    const row = (k, v) => `<div><dt>${k}</dt><dd>${v}</dd></div>`;
    return [
      row(T.statCategory, CAT_LABEL[s.category]),
      row(T.statPrice, priceText(s)),
      row(T.statDistance, `${st.dist.toFixed(1)} ${T.meters}`),
      row(T.statHoriz, `${st.horiz.toFixed(0)}°`),
      row(T.statVert, `${st.vert.toFixed(0)}°`),
      row(T.statFov, `${st.fov.toFixed(0)}°`),
      row(T.statComfort, st.comfort),
    ].join('');
  }

  const showtime = new URLSearchParams(window.location.search).get('showtime');
  function buyHref(s) {
    if (!/^\d+$/.test(showtime || '')) return root.dataset.goCinemaUrl;
    const base = root.dataset.goUrl.replace(/\/0\/$/, `/${showtime}/`);
    return illustrative ? base : `${base}?seat=${encodeURIComponent(`R${s.row}-${s.number}`)}`;
  }

  function paint(s, color) {
    s.mesh.setColorAt(s.index, color || s.base);
    s.mesh.instanceColor.needsUpdate = true;
  }

  ordered.forEach((s, i) => {
    const opt = document.createElement('option');
    opt.value = String(i);
    opt.textContent = `${seatLabel(s)} · ${CAT_LABEL[s.category]}`;
    ui.select.appendChild(opt);
  });
  ui.select.addEventListener('change', () => { if (ui.select.value !== '') sitAt(ordered[Number(ui.select.value)]); });

  async function sitAt(s) {
    if (state.picking) { startCompare(s); return; }
    if (state.mode === 'compare') exitCompare();
    if (state.seat) paint(state.seat);
    state.seat = s;
    state.mode = 'seat';
    paint(s, PICK_A);
    root.dataset.mode = 'seat';
    ui.panel.hidden = false;
    ui.title.textContent = (illustrative ? `${T.illustrativeSeat} · ` : '') + seatLabel(s);
    ui.stats.innerHTML = statsHtml(s);
    ui.buy.href = buyHref(s);
    ui.select.value = String(ordered.indexOf(s));
    ui.hint.textContent = T.hintSeat;
    controls.enabled = false;
    look.enabled = false;
    await flyTo(camera, controls.target, eyeOf(s), screenCenter, 1200);
    look.euler.setFromQuaternion(camera.quaternion);
    look.enabled = true;
    loop.wake();
  }

  async function toOverview() {
    if (state.mode === 'compare') exitCompare();
    if (state.seat) paint(state.seat);
    state.seat = null;
    state.mode = 'overview';
    root.dataset.mode = 'overview';
    ui.panel.hidden = true;
    ui.select.value = '';
    ui.hint.textContent = state.picking ? T.hintPickSecond : T.hintOverview;
    look.enabled = false;
    camera.getWorldDirection(tmpV);
    await flyTo(camera, camera.position.clone().add(tmpV), overview.pos, overview.look, 1000);
    controls.target.copy(overview.look);
    controls.enabled = true;
    loop.wake();
  }
  const tmpV = new THREE.Vector3();

  function step(delta) {
    const i = state.seat ? ordered.indexOf(state.seat) : -1;
    sitAt(ordered[(i + delta + ordered.length) % ordered.length]);
  }

  const camA = new THREE.PerspectiveCamera(60, 1, 0.05, 200);
  const camB = new THREE.PerspectiveCamera(60, 1, 0.05, 200);
  function beginPick() {
    state.compareA = state.seat;
    state.picking = true;
    toOverview();
  }
  function startCompare(b) {
    state.picking = false;
    const a = state.compareA;
    if (!a || a === b) { sitAt(b); return; }
    state.compareB = b;
    state.mode = 'compare';
    root.dataset.mode = 'compare';
    ui.panel.hidden = true;
    paint(a, PICK_A);
    paint(b, PICK_B);
    [[camA, a], [camB, b]].forEach(([cam, s]) => { cam.position.copy(eyeOf(s)); cam.lookAt(screenCenter); });
    ui.compareBar.hidden = false;
    ['a', 'b'].forEach((k) => {
      const s = k === 'a' ? a : b;
      root.querySelector(`[data-compare-title="${k}"]`).textContent = (illustrative ? `${T.illustrativeSeat} · ` : '') + seatLabel(s);
      root.querySelector(`[data-compare-stats="${k}"]`).innerHTML = statsHtml(s);
    });
    ui.hint.textContent = T.hintCompare;
    loop.wake();
  }
  function exitCompare() {
    if (state.compareA) paint(state.compareA);
    if (state.compareB) paint(state.compareB);
    state.compareA = null;
    state.compareB = null;
    ui.compareBar.hidden = true;
    state.mode = 'overview';
  }

  root.querySelector('[data-prev]').addEventListener('click', () => step(-1));
  root.querySelector('[data-next]').addEventListener('click', () => step(1));
  root.querySelectorAll('[data-overview]').forEach((b) => b.addEventListener('click', () => { state.picking = false; toOverview(); }));
  root.querySelector('[data-compare-start]').addEventListener('click', beginPick);
  document.addEventListener('keydown', (e) => {
    if (e.target.closest('input, select, textarea, dialog')) return;
    if (e.key === 'Escape' && state.mode !== 'overview') { state.picking = false; toOverview(); }
    if (state.mode === 'seat' && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) {
      e.preventDefault();
      step(e.key === 'ArrowRight' ? 1 : -1);
    }
  });
  bindQualityToggle(root.querySelector('[data-quality]'), { high: T.qualityHigh, low: T.qualityLow });
  bindFullscreen(root.querySelector('[data-fullscreen]'), root);
  bindHelp(root.querySelector('[data-help]'), document.getElementById('tour-help'));

  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  let hovered = null;
  let downAt = null;
  const seatAt = (e) => {
    const r = renderer.domElement.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(meshes, false)[0];
    return hit ? hit.object.userData.seats[hit.instanceId] : null;
  };
  const isMarked = (s) => s === state.seat || s === state.compareA || s === state.compareB;
  function showTip(s, e) {
    const r = root.getBoundingClientRect();
    ui.tip.innerHTML = '';
    const title = document.createElement('strong');
    title.textContent = seatLabel(s);
    const meta = document.createElement('span');
    meta.textContent = `${CAT_LABEL[s.category]} · ${priceText(s)}${illustrative ? ` · ${T.illustrativeSeat}` : ''}`;
    ui.tip.append(title, meta);
    ui.tip.style.transform = `translate(${e.clientX - r.left + 14}px, ${e.clientY - r.top + 14}px)`;
    ui.tip.hidden = false;
  }
  renderer.domElement.addEventListener('pointermove', (e) => {
    if (state.mode === 'compare' || e.buttons) return;
    const s = state.mode === 'overview' ? seatAt(e) : null;
    if (hovered && hovered !== s && !isMarked(hovered)) paint(hovered);
    hovered = s;
    if (s) {
      if (!isMarked(s)) paint(s, HOVER);
      showTip(s, e);
    } else {
      ui.tip.hidden = true;
    }
    renderer.domElement.style.cursor = s ? 'pointer' : '';
    loop.wake();
  });
  renderer.domElement.addEventListener('pointerleave', () => { ui.tip.hidden = true; });
  renderer.domElement.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
  renderer.domElement.addEventListener('pointerup', (e) => {
    if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 6 || state.mode !== 'overview') return;
    const s = seatAt(e);
    if (s) { ui.tip.hidden = true; sitAt(s); }
  });

  const box = new THREE.Box3(new THREE.Vector3(-halfW + 0.3, 0.5, frontZ + 0.5), new THREE.Vector3(halfW - 0.3, roomH - 0.2, backZ - 0.2));
  Object.assign(controls, { minDistance: 1.5, maxDistance: Math.hypot(halfW * 2, backZ, roomH), maxPolarAngle: Math.PI * 0.62 });
  controls.addEventListener('change', () => loop.wake());

  function frame(dt) {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (state.mode === 'compare') {

      const vertical = w < h;
      const vw = vertical ? w : w / 2;
      const vh = vertical ? h / 2 : h;
      renderer.setScissorTest(true);
      [[camA, 0], [camB, 1]].forEach(([cam, i]) => {
        cam.aspect = vw / vh;
        cam.updateProjectionMatrix();
        const x = vertical ? 0 : i * vw;
        const y = vertical ? (1 - i) * vh : 0;
        renderer.setViewport(x, y, vw, vh);
        renderer.setScissor(x, y, vw, vh);
        renderer.render(scene, cam);
      });
      renderer.setScissorTest(false);
      renderer.setViewport(0, 0, w, h);
      return false;
    }
    let busy = false;
    if (controls.enabled) {
      busy = controls.update(dt);
      camera.position.clamp(box.min, box.max);
    }
    renderer.render(scene, camera);
    return busy;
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
  camera.position.copy(overview.pos);
  controls.target.copy(overview.look);
  camera.lookAt(overview.look);
  ui.hint.textContent = T.hintOverview;
  loading.set(1);
  loading.hide();
  root.classList.add('is-ready');
  loop.wake();

  window.__kinoraHall = { state, sitAt, startCompare, beginPick, toOverview, seats: ordered, seatStats };
}

main().catch((e) => {
  console.error('[hall] init failed', e);
  showFallback(root, e);
});
