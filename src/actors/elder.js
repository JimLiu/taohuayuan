// 黄发: a neighbour tidying the lane by the old tree.
import * as THREE from 'three';
import { SKIN, HAIR, CLOTH } from './crowd.js';

export const lookSweeper = {
  skinned: true, beard: true, skin: SKIN[3], hair: HAIR.pale,
  top: [0.49, 0.46, 0.4], collar: CLOTH.hemp, belt: CLOTH.brownDark,
  bottom: CLOTH.greyDark, shin: CLOTH.hemp, shoes: CLOTH.ochre,
};

const turn = new THREE.Euler();
export function sweep(t, p, f) {
  const phase = t * 2.6, arc = Math.sin(phase), lift = Math.max(0, Math.cos(phase));
  p.bend = 0.34 + 0.033 * Math.sin(phase - 0.42);
  p.twist = arc * 0.14;
  p.roll = -0.018 * arc;
  p.headYaw = 0.16 + 0.27 * Math.sin(phase + 0.21);
  p.headPitch = -0.24 + 0.04 * Math.sin(t * 1.25);
  p.spread = 0.095;
  p.prop = 'besom';
  p.grip = f.grip ??= { matrix: new THREE.Matrix4(), left: 1.17, right: 0.905 };
  // The lower hand guides the end of the broom back across the dust.
  const x = 0.29 + 0.34 * arc;
  p.grip.matrix.makeRotationFromEuler(turn.set(-0.24, 0, 0.326 + 0.23 * arc))
    .setPosition(x, 0.029 + 0.018 * arc + 0.005 * arc * arc + 0.042 * lift * lift, 0.66 - 0.05 * arc * arc);
}
