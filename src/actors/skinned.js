// Original, metre-scale costume pieces for the two foreground villagers. Each
// piece is drawn in its Crowd joint's frame, then batched into one skinned mesh.
// The joints have identity bind matrices, so the same pose that draws a sleeve
// also places the cup, bamboo pole or broom in its hand.
import * as THREE from 'three';
import { BODY as B } from './crowd.js';
import { hook } from '../core/shared.js';

const geometry = new WeakMap();
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);
const shade = (c, k) => c.map((v) => v * k);
const joints = ['torso', 'head'];
for (const part of ['thigh', 'shin', 'foot', 'ua', 'fa', 'hand']) {
  for (const s of [-1, 1]) joints.push(part + s);
}

function costume(look) {
  if (geometry.has(look)) return geometry.get(look);
  const P = [], N = [], C = [], I = [], bones = [], weights = [];
  let joint;
  function piece(g, tint) {
    const pos = g.attributes.position, nor = g.attributes.normal, offset = P.length / 3;
    const j = joints.indexOf(joint);
    for (let i = 0; i < pos.count; ++i) {
      P.push(pos.getX(i), pos.getY(i), pos.getZ(i));
      N.push(nor.getX(i), nor.getY(i), nor.getZ(i));
      C.push(...tint);
      bones.push(j, 0, 0, 0);
      weights.push(1, 0, 0, 0);
    }
    for (const index of g.index.array) I.push(offset + index);
  }
  function oval(c, x, y, z, w, h, d) {
    piece(new THREE.SphereGeometry(1, 10, 7).scale(w, h, d).translate(x, y, z), c);
  }
  function reed(c, a, b, r, tip = r, n = 5) {
    const axis = b.clone().sub(a), mid = a.clone().lerp(b, 0.5);
    const g = new THREE.CylinderGeometry(tip, r, axis.length(), n);
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(UP, axis.normalize()));
    piece(g.translate(mid.x, mid.y, mid.z), c);
  }
  // Stacked elliptical rings, bottom to top. Wrap around the same vertex
  // to join the normals cleanly, including the back of the hat and neck.
  function profile(c, rings, n = 12) {
    const p = [], indices = [];
    for (const [y, w, d, z = 0] of rings) {
      const i = p.length / 3;
      for (let k = 0; k < n; k++) {
        const a = 2 * Math.PI * k / n;
        p.push(w * Math.sin(a), y, d * Math.cos(a) + z);
        if (i) {
          const j = i + k, l = i + (k + 1) % n;
          indices.push(j - n, l - n, l, j - n, l, j);
        }
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setIndex(indices);
    g.computeVertexNormals();
    piece(g, c);
  }

  const { top, bottom, skin, belt, hair, shoes, shin, hat, cape } = look;
  joint = 'torso';
  profile(top, [
    [-0.10, 0.01, 0.01], [-0.09, 0.19, 0.145], [0.06, 0.16, 0.11],
    [0.28, 0.165, 0.12], [0.46, 0.202, 0.125], [0.51, 0.195, 0.112], [0.56, 0.07, 0.07],
  ]);
  profile(belt, [[0.052, 0.172, 0.122], [0.115, 0.173, 0.123]]);
  reed(belt, V(-0.08, 0.09, 0.111), V(-0.105, -0.095, 0.135), 0.019, 0.012);
  reed(look.collar, V(-0.09, 0.54, 0.061), V(0.10, 0.34, 0.098), 0.021, 0.016);
  reed(look.collar, V(0.08, 0.54, 0.065), V(0, 0.44, 0.123), 0.02);
  oval(skin, 0, 0.558, 0.005, 0.063, 0.10, 0.061);

  if (cape) {
    // Layered rushes down the back. Shorter outer ends leave the arms free.
    for (let tier = 0; tier < 3; tier++) {
      const startY = 0.575 - tier * 0.141;
      for (let i = -21; i <= 21; ++i) {
        const a = i * 0.077, k = 0.5 + 0.5 * Math.sin(37 * i + 13 * tier);
        const outer = Math.abs(i / 21);
        const x = Math.sin(a), z = -Math.cos(a);
        const from = V(x * (tier ? 0.218 : 0.102), startY, z * (tier ? 0.15 + 0.028 * tier : 0.086));
        const to = V(x * (tier ? 0.24 : 0.265), startY - 0.255 + 0.062 * outer + 0.036 * k, z * (0.223 + 0.032 * tier));
        reed(shade(cape, 0.76 + 0.25 * k), from, to, tier ? 0.014 : 0.012, 0.013, 4);
        reed(shade(cape, 0.87 + 0.25 * k), from, to.add(V(0.004, -0.022 * k, -0.012)), 0.006, 0.002, 4);
      }
    }
  }
  joint = 'head';
  profile(skin, [
    [-0.01, 0.006, 0.009, 0.046], [0.011, 0.06, 0.073, 0.026],
    [0.076, 0.094, 0.097, 0.008], [0.142, 0.094, 0.103],
    [0.206, 0.088, 0.095], [0.233, 0.052, 0.061], [0.24, 0.002, 0.003],
  ], 16);
  const ink = [0.047, 0.035, 0.03];
  for (const s of [-1, 1]) {
    oval(skin, s * 0.093, 0.089, -0.008, 0.018, 0.031, 0.019);
    oval(ink, s * 0.038, 0.115, 0.094, 0.012, 0.007, 0.005);
    reed(shade(hair, 0.67), V(s * 0.018, 0.135, 0.101), V(s * 0.061, 0.137, 0.079), 0.005, 0.003);
  }
  oval(skin, 0, 0.086, 0.105, 0.013, 0.019, 0.015);
  oval([0.27, 0.117, 0.075], 0, 0.048, 0.105, 0.022, 0.0038, 0.004);
  oval(hair, 0, 0.144, -0.043, 0.101, 0.114, 0.083);
  oval(hair, 0, 0.198, -0.01, 0.099, 0.063, 0.112);
  if (look.beard) {
    oval(hair, 0, 0.246, -0.074, 0.052, 0.049, 0.046);
    for (let i = -5; i <= 5; i++) {
      const k = Math.abs(i / 5);
      reed(shade(hair, 0.85 + 0.15 * Math.sin(11 * i)), V(i * 0.011, 0.035, 0.094 - k * 0.028),
        V(i * 0.006, -0.072 + k * 0.026, 0.117), 0.01, 0.003);
    }
  }
  if (hat) {
    // Bamboo rim, crown binding, and radial ribs on a low woven conical hat.
    profile(hat, [
      [0.238, 0.008, 0.008], [0.174, 0.317, 0.317], [0.188, 0.34, 0.34],
      [0.197, 0.33, 0.33], [0.316, 0.041, 0.041], [0.32, 0.001, 0.001],
    ], 32);
    for (let k = 0; k < 24; k++) {
      const a = k * Math.PI / 12, x = Math.sin(a), z = Math.cos(a);
      reed(shade(hat, 0.78), V(0.036 * x, 0.317, 0.036 * z), V(0.333 * x, 0.196, 0.333 * z), 0.002, 0.0035);
    }
    for (const r of [0.11, 0.214, 0.316]) {
      const y = 0.333 - 0.411 * r;
      piece(new THREE.TorusGeometry(r, 0.0023, 4, 32).rotateX(Math.PI / 2).translate(0, y, 0), shade(hat, 0.84));
    }
    oval(belt, 0, 0.32, 0, 0.039, 0.013, 0.039);
    for (const s of [-1, 1]) {
      const cheek = V(s * 0.089, 0.048, 0.059);
      reed(belt, V(s * 0.132, 0.221, 0.006), cheek, 0.0035);
      reed(belt, cheek, V(0, -0.008, 0.095), 0.0035);
    }
  }

  for (const s of [-1, 1]) {
    joint = 'thigh' + s;
    profile(bottom, [[-B.thigh - 0.035, 0.05, 0.055], [-0.36, 0.083, 0.092], [-0.11, 0.09, 0.109], [0.044, 0.08, 0.092]]);
    joint = 'shin' + s;
    oval(bottom, 0, -0.036, 0, 0.081, 0.106, 0.09);
    profile(shin, [[-B.shin, 0.04, 0.047], [-0.19, 0.063, 0.07], [-0.095, 0.067, 0.076]]);
    for (const y of [-0.305, -0.196, -0.144]) {
      const r = y < -0.24 ? 0.057 : 0.067;
      profile(shade(shin, 0.67), [[y, r, r + 0.007], [y + 0.017, r, r + 0.007]]);
    }
    joint = 'foot' + s;
    oval(shoes, 0, 0.019, 0.021, 0.056, 0.032, 0.119);
    oval(shin, 0, 0.043, -0.003, 0.053, 0.038, 0.088);
    joint = 'ua' + s;
    oval(top, 0, -0.031, 0, 0.078, 0.101, 0.087);
    profile(top, [[-B.ua, 0.071, 0.077], [-0.16, 0.075, 0.085], [-0.026, 0.076, 0.086]]);
    joint = 'fa' + s;
    oval(top, 0, 0, 0, 0.071, 0.074, 0.078);
    profile(top, [[-B.fa, 0.038, 0.041], [-0.236, 0.059, 0.053], [-0.107, 0.073, 0.075], [0, 0.068, 0.074]]);
    profile(look.collar, [[-0.247, 0.057, 0.054], [-0.221, 0.064, 0.059]]);
    joint = 'hand' + s;
    oval(skin, 0, -0.037, 0, 0.037, 0.061, 0.04);
    oval(skin, -s * 0.028, -0.041, 0.018, 0.015, 0.03, 0.017);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(bones, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(weights, 4));
  g.setIndex(I);
  geometry.set(look, g);
  return g;
}

export class SkinnedFigure {
  constructor(look) {
    const mat = hook(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.93 }), 'country-cloth');
    const mesh = new THREE.SkinnedMesh(costume(look), mat);
    mesh.name = look.hat ? 'fisherman' : 'lane-sweeper';
    mesh.frustumCulled = false;
    mesh.castShadow = mesh.receiveShadow = true;
    const frames = {};
    for (const key of joints) {
      const bone = new THREE.Bone();
      bone.name = key;
      bone.matrixAutoUpdate = false;
      mesh.add(bone);
      frames[key] = bone;
    }
    mesh.bind(new THREE.Skeleton(Object.values(frames)));
    this.root = mesh;
    this.place = (key, frame, color, side) => {
      const bone = frames[side ? key + side : key];
      bone.matrix.copy(frame);
      bone.matrixWorldNeedsUpdate = true;
    };
  }
}
