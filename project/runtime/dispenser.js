// Recovered dispenser model from the public product page, in scene units.
// The archived Three.js r149 renderer is isolated in three.r149.js.
(() => {
  'use strict';
  const canvas = document.querySelector('canvas');
  if (!canvas || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const T = window.Dispenser3D;
  if (!window.WebGLRenderingContext) return;
  let renderer;
  try {
    renderer = new T.WebGLRenderer({canvas, alpha: true, antialias: true});
  } catch {
    return; // Text steps and the product photo remain available without WebGL.
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(34, 1, .1, 100);
  camera.position.set(0, 0, 6.2);
  function resize() {
    const width = canvas.clientWidth || 600;
    const height = canvas.clientHeight || 600;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }
  resize();
  addEventListener('resize', resize);

  scene.add(new T.AmbientLight(0xffffff, .55));
  const sun = (color, power, x, y, z) => {
    const light = new T.DirectionalLight(color, power);
    light.position.set(x, y, z);
    scene.add(light);
  };
  sun(0xffffff, 1.15, 3, 5, 4);
  sun(0x8fd3df, .55, -4, -1, 3);
  sun(0xe8645a, .6, -2, 2, -4);

  const material = (color, metalness, roughness) => new T.MeshStandardMaterial({color, metalness, roughness});
  const steel = material(0xc6d2d4, .82, .28);
  const dark = material(0x0b1f24, .4, .6);
  const teal = material(0x2c6e7f, .3, .5);
  const stock = material(0xf2efe8, .05, .9);
  const casing = new T.Group();
  const parts = [];
  function add(geometry, finish, origin, displacement, tilt = 0) {
    const mesh = new T.Mesh(geometry, finish);
    mesh.position.set(...origin);
    mesh.rotation.x = tilt;
    casing.add(mesh);
    parts.push({mesh, origin, displacement});
  }
  const box = (x, y, z) => new T.BoxGeometry(x, y, z);
  add(box(1.5, 2.1, .52), steel, [0, 0, 0], [0, 0, 0]);
  add(box(1.42, 2, .08), steel, [0, 0, .29], [0, 0, 1.5]);
  add(box(.9, .1, .1), dark, [0, -.78, .33], [0, -.35, 1.1]);
  add(box(.72, .2, .03), teal, [0, .72, .35], [0, .4, 1.2]);
  add(new T.CylinderGeometry(.07, .07, .12, 20), dark, [.55, 0, .34], [1, 0, .9], Math.PI / 2);
  add(box(1.2, .5, .3), stock, [0, .42, 0], [-.9, .5, .4]);
  add(box(1.2, .5, .3), stock, [0, -.2, 0], [-.9, -.5, .4]);
  add(box(1.3, .12, .16), teal, [0, 1.12, -.2], [0, .9, -.6]);
  scene.add(casing);

  let ratio = 0;
  function animate(time) {
    ratio += ((Number(canvas.dataset.ratio) || 0) - ratio) * .07;
    casing.rotation.y = -.5 + 2.4 * ratio + .06 * Math.sin(.0004 * time);
    casing.rotation.x = .08 + .15 * ratio;
    const separation = Math.max(0, (ratio - .35) / .65);
    for (const {mesh, origin, displacement} of parts) {
      mesh.position.set(...origin.map((offset, i) => offset + separation * displacement[i]));
    }
    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  requestAnimationFrame(animate);
})();
