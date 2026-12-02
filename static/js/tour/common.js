
import * as THREE from 'three';

export const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
export const isTouch = window.matchMedia('(pointer: coarse)').matches;

export function hasWebGL() {
  try {
    const canvas = document.createElement('canvas');
    if (window.WebGL2RenderingContext && canvas.getContext('webgl2')) return true;
    return !!(window.WebGLRenderingContext && canvas.getContext('webgl'));
  } catch (e) {
    return false;
  }
}

const QUALITY_KEY = 'kinora.tour.quality';

export function getQuality() {
  try {
    const saved = localStorage.getItem(QUALITY_KEY);
    if (saved === 'low' || saved === 'high') return saved;
  } catch (e) {  }
  return isTouch || (navigator.hardwareConcurrency || 8) <= 4 ? 'low' : 'high';
}

export function bindQualityToggle(button, labels) {
  const q = getQuality();
  button.textContent = q === 'high' ? labels.high : labels.low;
  button.setAttribute('aria-pressed', String(q === 'high'));
  button.addEventListener('click', () => {
    try { localStorage.setItem(QUALITY_KEY, q === 'high' ? 'low' : 'high'); } catch (e) {  }
    window.location.reload();
  });
}

export function createRenderer(stage, quality) {
  const renderer = new THREE.WebGLRenderer({ antialias: quality === 'high', powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, quality === 'high' ? 2 : 1));
  renderer.setSize(stage.clientWidth, stage.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = quality === 'high';
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.domElement.setAttribute('aria-hidden', 'true');
  stage.appendChild(renderer.domElement);
  return renderer;
}

let wakeHook = () => {};
export function createLoop(renderer, frame) {
  const clock = new THREE.Clock();
  let running = false;
  let idleFrames = 0;

  function tick() {
    const dt = Math.min(clock.getDelta(), 0.1);
    const busy = stepTweens(dt) | frame(dt);
    idleFrames = busy ? 0 : idleFrames + 1;
    if (idleFrames > 20) stop();
  }
  function wake() {
    idleFrames = 0;
    if (running || document.hidden) return;
    running = true;
    clock.getDelta();
    renderer.setAnimationLoop(tick);
  }
  function stop() {
    running = false;
    renderer.setAnimationLoop(null);
  }
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : wake()));
  wakeHook = wake;
  return { wake, stop };
}

const tweens = new Set();
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export function animate(ms, onUpdate) {
  return new Promise((resolve) => {
    if (reducedMotion || ms <= 0) { onUpdate(1); resolve(); return; }
    tweens.add({ t: 0, ms, onUpdate, resolve });
    wakeHook();
  });
}

function stepTweens(dt) {
  tweens.forEach((tw) => {
    tw.t = Math.min(1, tw.t + (dt * 1000) / tw.ms);
    tw.onUpdate(ease(tw.t));
    if (tw.t >= 1) { tweens.delete(tw); tw.resolve(); }
  });
  return tweens.size > 0;
}

export function flyTo(camera, fromLook, toPos, toLook, ms = 1100) {
  const p0 = camera.position.clone();
  const l0 = fromLook.clone();
  const look = new THREE.Vector3();
  return animate(ms, (k) => {
    camera.position.lerpVectors(p0, toPos, k);
    look.lerpVectors(l0, toLook, k);
    camera.lookAt(look);
  });
}

export function fade(el, on) {
  el.classList.toggle('is-on', on);
  return new Promise((r) => setTimeout(r, reducedMotion ? 0 : 280));
}

export function textTexture(text, { size = 64, weight = 700, color = '#ffffff', bg = null, pad = 28, glow = null } = {}) {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const font = `${weight} ${size}px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
  ctx.font = font;
  canvas.width = Math.ceil(ctx.measureText(text).width) + pad * 2;
  canvas.height = Math.ceil(size * 1.4) + pad;
  ctx.font = font;
  if (bg) {
    ctx.fillStyle = bg;
    ctx.beginPath();
    ctx.roundRect(0, 0, canvas.width, canvas.height, size * 0.3);
    ctx.fill();
  }
  if (glow) { ctx.shadowColor = glow; ctx.shadowBlur = size * 0.35; }
  ctx.fillStyle = color;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(text, canvas.width / 2, canvas.height / 2);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return { texture, aspect: canvas.width / canvas.height };
}

export function makeLabel(text, height = 0.5, opts = {}) {
  const { texture, aspect } = textTexture(text, { bg: 'rgba(10,10,16,0.78)', size: 48, ...opts });
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthWrite: false }));
  sprite.scale.set(height * aspect, height, 1);
  sprite.renderOrder = 2;
  return sprite;
}

export function gradientTexture(stops) {
  const canvas = document.createElement('canvas');
  canvas.width = 2;
  canvas.height = 256;
  const ctx = canvas.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  stops.forEach(([at, color]) => g.addColorStop(at, color));
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 2, 256);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export class DragLook {
  constructor(camera, dom, onChange) {
    this.camera = camera;
    this.enabled = false;
    this.euler = new THREE.Euler(0, 0, 0, 'YXZ');
    let last = null;
    dom.addEventListener('pointerdown', (e) => {
      if (!this.enabled || document.pointerLockElement) return;
      last = { x: e.clientX, y: e.clientY, id: e.pointerId };
      dom.setPointerCapture(e.pointerId);
    });
    dom.addEventListener('pointermove', (e) => {
      if (!last || e.pointerId !== last.id) return;
      this.rotate((e.clientX - last.x) * 0.005, (e.clientY - last.y) * 0.005);
      last.x = e.clientX;
      last.y = e.clientY;
      onChange();
    });
    const end = () => { last = null; };
    dom.addEventListener('pointerup', end);
    dom.addEventListener('pointercancel', end);
  }
  rotate(dx, dy) {
    this.euler.setFromQuaternion(this.camera.quaternion);
    this.euler.y += dx;
    this.euler.x = THREE.MathUtils.clamp(this.euler.x + dy, -1.45, 1.45);
    this.camera.quaternion.setFromEuler(this.euler);
  }
}

export function bindFullscreen(button, el) {
  if (!el.requestFullscreen) { button.hidden = true; return; }
  button.addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else el.requestFullscreen().catch(() => {});
  });
  document.addEventListener('fullscreenchange', () => {
    button.setAttribute('aria-pressed', String(!!document.fullscreenElement));
  });
}

export function loadingOverlay(root) {
  const el = root.querySelector('[data-loading]');
  const bar = root.querySelector('[data-progress]');
  return {
    set(p) {
      bar.style.width = `${Math.round(p * 100)}%`;
      el.setAttribute('aria-valuenow', String(Math.round(p * 100)));
    },
    hide() { el.classList.add('is-done'); setTimeout(() => (el.hidden = true), 400); },
  };
}

export function showFallback(root, reason) {
  root.classList.add('is-fallback');
  root.querySelector('[data-stage]').hidden = true;
  root.querySelector('[data-loading]').hidden = true;
  const fb = root.querySelector('[data-fallback]');
  fb.hidden = false;
  if (reason) console.warn('[tour] fallback:', reason);
}

export function disposeOnUnload(scene, renderer) {
  window.addEventListener('pagehide', () => {
    renderer.setAnimationLoop(null);
    scene.traverse((obj) => {
      if (obj.geometry) obj.geometry.dispose();
      [].concat(obj.material || []).forEach((m) => {
        Object.values(m).forEach((v) => { if (v && v.isTexture) v.dispose(); });
        m.dispose();
      });
    });
    if (scene.background && scene.background.isTexture) scene.background.dispose();
    renderer.dispose();
  });
}

export function bindHelp(button, dialog) {
  button.addEventListener('click', () => dialog.showModal());
  document.addEventListener('keydown', (e) => {
    if (e.key === '?' && !dialog.open && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) dialog.showModal();
  });
}
