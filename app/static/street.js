// Torrent 3D street: one small figure per person counted, walking up and down a generic street.
// Positions are illustrative: the count is real, where each figure walks is random.
// Loaded only when someone opens the 3D view.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const MAX_FIGURES = 80;            // more than this gets slow on phones
const HALF = 34;                   // street runs from z = -HALF to +HALF (metres)
const ROAD = 4;                    // road from x = -4 to 4; pavements 4 to 8 on both sides
const SIDE = 8;
const KERB = 0.15;                 // pavement height
const SIZE = 1.8;                  // figures are drawn a bit big, so you can see them from above
const BODY_COLOURS = ["#e7e5df", "#c4b5fd", "#5eead4", "#f4a261", "#93c5fd", "#fda4af", "#d9f99d", "#a8a29e"];

let renderer, scene, camera, controls, clock;
let figures = [];
let target = 0;
const glow = new THREE.MeshBasicMaterial({ color: "#34d399" });                       // visors + kerb lines
const pool = new THREE.MeshBasicMaterial({ color: "#34d399", transparent: true, opacity: 0.05, depthWrite: false });

// ---------- Build the scene once ----------
function build(box) {
  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  box.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  scene.background = new THREE.Color("#050807");
  scene.fog = new THREE.Fog("#050807", 45, 110);
  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
  camera.position.set(14, 20, 30);    // high above the street: the slow turn never hits a building
  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.5, 0);
  controls.enableDamping = true;
  controls.enablePan = false;
  controls.autoRotate = true;
  controls.autoRotateSpeed = 0.35;
  controls.minDistance = 20;
  controls.maxDistance = 70;
  controls.maxPolarAngle = 1.0;    // always look down from above the roofs
  clock = new THREE.Clock();

  scene.add(new THREE.HemisphereLight("#cfe8df", "#0a0f0d", 1.1));
  const sun = new THREE.DirectionalLight("#ffffff", 1.4);
  sun.position.set(8, 20, 10);
  scene.add(sun);

  // Ground, road, pavements
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.MeshStandardMaterial({ color: "#070b0a" }));
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);
  const grid = new THREE.GridHelper(300, 150, "#16211d", "#0d1513");
  grid.position.y = 0.002;
  scene.add(grid);
  addBox(ROAD * 2, 0.02, HALF * 2 + 6, 0, 0.01, 0, "#0b1110");
  for (const s of [-1, 1]) {
    addBox(SIDE - ROAD, KERB, HALF * 2 + 6, s * (ROAD + SIDE) / 2, KERB / 2, 0, "#141c19");
    const kerb = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.03, HALF * 2 + 6), glow);   // glowing kerb line
    kerb.position.set(s * ROAD, KERB + 0.01, 0);
    scene.add(kerb);
  }
  const dash = new THREE.MeshBasicMaterial({ color: "#3b4a44" });
  for (let z = -HALF; z <= HALF; z += 4) {
    const d = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.01, 1.6), dash);
    d.position.set(0, 0.025, z);
    scene.add(d);
  }

  // Street lamps with a soft pool of light that takes the crowd colour
  const pole = new THREE.MeshStandardMaterial({ color: "#1d2925" });
  const bulb = new THREE.MeshBasicMaterial({ color: "#fde7c1" });
  for (let z = -HALF + 4; z <= HALF; z += 12) {
    for (const s of [-1, 1]) {
      const x = s * (ROAD + 0.5);
      const p = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 4.2), pole);
      p.position.set(x, KERB + 2.1, z);
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 8), bulb);
      b.position.set(x, KERB + 4.25, z);
      const c = new THREE.Mesh(new THREE.CircleGeometry(2.6, 32), pool);
      c.rotation.x = -Math.PI / 2;
      c.position.set(x, KERB + 0.01, z);
      scene.add(p, b, c);
    }
  }

  // Buildings: dark blocks with thin outlines and a few lit windows
  const windows = windowTexture();
  const edgeMat = new THREE.LineBasicMaterial({ color: "#22302b" });
  for (const s of [-1, 1]) {
    for (let z = -HALF - 4; z < HALF + 4;) {
      const depth = 5 + Math.random() * 5, width = 6 + Math.random() * 6, height = 3 + Math.random() * 7;
      const tex = windows.clone();
      tex.repeat.set(width / 4, height / 4);
      tex.needsUpdate = true;
      const mat = new THREE.MeshStandardMaterial({ color: "#0c1412", emissive: "#ffffff", emissiveMap: tex, emissiveIntensity: 0.55 });
      const geo = new THREE.BoxGeometry(width, height, depth - 0.8);
      const m = new THREE.Mesh(geo, mat);
      m.position.set(s * (SIDE + 1 + width / 2), height / 2, z + depth / 2);
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo), edgeMat);
      edges.position.copy(m.position);
      scene.add(m, edges);
      z += depth;
    }
  }
  addEventListener("resize", resize);
}

function addBox(w, h, d, x, y, z, colour) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshStandardMaterial({ color: colour }));
  m.position.set(x, y, z);
  scene.add(m);
}

function windowTexture() {
  const c = document.createElement("canvas");
  c.width = 64; c.height = 64;
  const g = c.getContext("2d");
  g.fillStyle = "#000"; g.fillRect(0, 0, 64, 64);
  for (let y = 6; y < 64; y += 16) {
    for (let x = 6; x < 64; x += 16) {
      if (Math.random() < 0.3) {
        g.fillStyle = Math.random() < 0.5 ? "#3a3222" : "#1d3a33";
        g.fillRect(x, y, 8, 6);
      }
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// ---------- Figures: round body, round head, glowing visor, two small feet ----------
const bodyGeo = new THREE.CapsuleGeometry(0.3, 0.32, 6, 14);
const headGeo = new THREE.SphereGeometry(0.3, 18, 14);
const visorGeo = new THREE.CapsuleGeometry(0.07, 0.26, 4, 10);
const footGeo = new THREE.SphereGeometry(0.11, 10, 8);
const shadowGeo = new THREE.CircleGeometry(0.42, 20);
const shadowMat = new THREE.MeshBasicMaterial({ color: "#000", transparent: true, opacity: 0.45, depthWrite: false });
const bodyMats = BODY_COLOURS.map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55 }));
const darkMat = new THREE.MeshStandardMaterial({ color: "#1a2320", roughness: 0.4 });

function makeFigure() {
  const mat = bodyMats[Math.floor(Math.random() * bodyMats.length)];
  const root = new THREE.Group();       // position on the street + facing
  const bob = new THREE.Group();        // bounces while walking
  root.add(bob);
  const body = new THREE.Mesh(bodyGeo, mat);
  body.position.y = 0.55;
  const head = new THREE.Mesh(headGeo, mat);
  head.scale.set(1, 0.85, 1);
  head.position.y = 1.18;
  const visor = new THREE.Mesh(visorGeo, glow);
  visor.rotation.z = Math.PI / 2;
  visor.position.set(0, 1.2, 0.27);
  bob.add(body, head, visor);
  const feet = [-0.13, 0.13].map((x) => {
    const f = new THREE.Mesh(footGeo, darkMat);
    f.scale.set(1, 0.6, 1.3);
    f.position.set(x, 0.07, 0);
    root.add(f);
    return f;
  });
  const shadow = new THREE.Mesh(shadowGeo, shadowMat);
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = 0.01;
  root.add(shadow);

  // Most people walk on the pavements; some on the road (more when it is busy).
  const onRoad = Math.random() < 0.2;
  const side = Math.random() < 0.5 ? -1 : 1;
  const band = onRoad ? [-ROAD + 0.9, ROAD - 0.9] : side < 0 ? [-SIDE + 0.7, -ROAD - 0.7] : [ROAD + 0.7, SIDE - 0.7];
  const fig = {
    root, bob, feet, band,
    x: band[0] + Math.random() * (band[1] - band[0]),
    z: (Math.random() * 2 - 1) * HALF,
    dir: Math.random() < 0.5 ? -1 : 1,
    speed: 0.9 + Math.random() * 0.8,
    phase: Math.random() * 6.28,
    driftT: Math.random() * 4,
    targetX: 0,
    scale: 0,                         // grows in when it appears, shrinks when it leaves
    leaving: false,
    y: onRoad ? 0.02 : KERB,
  };
  fig.targetX = fig.x;
  root.position.set(fig.x, fig.y, fig.z);
  root.rotation.y = fig.dir > 0 ? 0 : Math.PI;
  root.scale.setScalar(0.001);
  scene.add(root);
  return fig;
}

function step(f, dt) {
  // Walk forward; turn round near the ends of the street.
  f.z += f.dir * f.speed * dt;
  if (Math.abs(f.z) > HALF && Math.sign(f.z) === f.dir) f.dir *= -1;
  // Now and then drift sideways a little, inside its own band.
  f.driftT -= dt;
  if (f.driftT < 0) {
    f.driftT = 2 + Math.random() * 4;
    f.targetX = Math.min(f.band[1], Math.max(f.band[0], f.x + (Math.random() * 2 - 1) * 1.2));
  }
  f.x += (f.targetX - f.x) * Math.min(1, dt * 0.8);
  // Turn smoothly to face where it walks.
  const lean = Math.max(-0.4, Math.min(0.4, (f.targetX - f.x) * 0.5));
  const want = (f.dir > 0 ? 0 : Math.PI) + f.dir * lean;
  f.root.rotation.y += (want - f.root.rotation.y) * Math.min(1, dt * 6);
  f.root.position.set(f.x, f.y, f.z);
  // Walk cycle: bounce, sway, feet step.
  f.phase += dt * f.speed * 7;
  f.bob.position.y = Math.abs(Math.sin(f.phase)) * 0.1;
  f.bob.rotation.z = Math.sin(f.phase) * 0.07;
  f.feet[0].position.z = Math.sin(f.phase) * 0.14;
  f.feet[1].position.z = -Math.sin(f.phase) * 0.14;
  // Grow in / shrink out.
  f.scale += ((f.leaving ? 0 : 1) - f.scale) * Math.min(1, dt * 5);
  f.root.scale.setScalar(Math.max(0.001, f.scale * SIZE));
}

// ---------- Loop ----------
function frame() {
  const dt = Math.min(clock.getDelta(), 0.05);
  // Add or remove figures to match the count.
  const alive = figures.filter((f) => !f.leaving);
  for (let i = alive.length; i < target; i++) figures.push(makeFigure());            // new people grow in
  for (let i = target; i < alive.length; i++) alive[i].leaving = true;              // gone people shrink out
  for (const f of figures) step(f, dt);
  figures = figures.filter((f) => {
    if (f.leaving && f.scale < 0.02) { scene.remove(f.root); return false; }
    return true;
  });
  controls.update();
  renderer.render(scene, camera);
}

function resize() {
  if (!renderer) return;
  const box = renderer.domElement.parentElement;
  renderer.setSize(box.clientWidth, box.clientHeight);
  camera.aspect = box.clientWidth / box.clientHeight;
  camera.updateProjectionMatrix();
}

// ---------- Used by index.html ----------
export function open(box) {
  if (!renderer) build(box);
  resize();
  clock.getDelta();
  renderer.setAnimationLoop(frame);
}

export function close() {
  if (renderer) renderer.setAnimationLoop(null);   // stop drawing while hidden: saves battery
}

// crowd = {people, level, stale} from /api/route
export function setCrowd(crowd, colour) {
  target = Math.min(MAX_FIGURES, Math.max(0, Math.round(crowd.people || 0)));
  glow.color.set(crowd.stale ? "#6b7873" : colour);
  pool.color.set(crowd.stale ? "#6b7873" : colour);
}
