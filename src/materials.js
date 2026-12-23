// Procedural PBR materials: every pattern is maths in the shader, no image maps.
import * as THREE from 'three';
import { NOISE } from './glsl.js';

/**
 * proc(params, inj) → MeshPhysicalMaterial with injected GLSL.
 * Available in fragment snippets:
 *   vOP  object-space position (before instancing), vON object-space normal, vWP world position, vUU uv, vIR per-instance random 0..1
 * inj.pars     GLSL declarations / helper functions
 * inj.color    statements that edit  diffuseColor.rgb
 * inj.rough    statements that edit  roughnessFactor
 * inj.metal    statements that edit  metalnessFactor
 * inj.height   expression body:  float H(vec3 p, vec2 uv) { ... return metres; }  → bump, needs inj.bump (strength, default 1)
 * inj.emissive statements that edit  totalEmissiveRadiance
 * inj.vpars / inj.vert   vertex-stage declarations / statements editing `transformed` (and `objectNormal` is already consumed)
 * inj.uniforms  { name: {value} }  shared by reference
 */
export function proc(params, inj = {}) {
  const m = new THREE.MeshPhysicalMaterial(params);
  m.userData.uniforms = inj.uniforms || {};
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, m.userData.uniforms);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vOP,vON,vWP; varying vec2 vUU; varying float vIR;\n${NOISE}\n${inj.vpars || ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n vOP=position; vON=normal; vUU=uv; vIR=0.;\n#ifdef USE_INSTANCING\n vIR=hash13(floor(instanceMatrix[3].xyz*7.31+.5)*.137);\n#endif\n${inj.vert || ''}`)
      .replace('#include <project_vertex>', `#include <project_vertex>\n { vec4 wq=vec4(transformed,1.);\n#ifdef USE_INSTANCING\n wq=instanceMatrix*wq;\n#endif\n vWP=(modelMatrix*wq).xyz; }`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vOP,vON,vWP; varying vec2 vUU; varying float vIR;\n${NOISE}\n${inj.pars || ''}\n${inj.height ? `float H(vec3 p,vec2 uv){ ${inj.height} }` : ''}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n{${inj.color || ''}}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n{${inj.rough || ''}} roughnessFactor=clamp(roughnessFactor,.04,1.);`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>\n{${inj.metal || ''}}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${inj.height ? `{ float hh=H(vOP,vUU)*float(${(inj.bump ?? 1).toFixed(4)}); vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); vec3 r1=cross(py,normal),r2=cross(normal,px); float dt=dot(px,r1); vec3 g=sign(dt)*(dFdx(hh)*r1+dFdy(hh)*r2); normal=normalize(abs(dt)*normal-g); }` : ''}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n{${inj.emissive || ''}}`);
  };
  m.customProgramCacheKey = () => JSON.stringify([inj.pars, inj.color, inj.rough, inj.metal, inj.height, inj.bump, inj.emissive, inj.vert, inj.vpars]);
  return m;
}

/** Unlit HDR glow (values > 1 bloom). */
export const glow = (r, g, b, k = 1, extra = {}) => new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(r * k, g * k, b * k), toneMapped: false, ...extra });

// Shared architectural / costume base materials. scale = metres per pattern unit.
export const gold = (o = {}) => proc({ color: new THREE.Color().setRGB(1.0, .66, .24), metalness: 1, roughness: .28, ...o.params }, {
  color: `float n=fbm(vOP*${(o.f ?? 2).toFixed(3)},4); diffuseColor.rgb*=mix(vec3(.80,.66,.52),vec3(1.06,1.02,1.),smoothstep(.25,.7,n)); ${o.color || ''}`,
  rough: `roughnessFactor*=.75+.7*fbm(vOP*${((o.f ?? 2) * 3.1).toFixed(3)}+3.,3);`, height: o.height, bump: o.bump, pars: o.pars, emissive: o.emissive, uniforms: o.uniforms,
});
export const whiteJade = (o = {}) => proc({ color: new THREE.Color().setRGB(.86, .90, .86), metalness: 0, roughness: .34, clearcoat: .35, clearcoatRoughness: .2, ...o.params }, {
  color: `float n=fbm(vWP*${(o.f ?? .05).toFixed(4)}+vec3(0.,0.,fbm(vWP*${((o.f ?? .05) * .6).toFixed(4)},3)*3.),5); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.80,.93,.86),smoothstep(.35,.75,n)); float v=abs(n-.5); diffuseColor.rgb*=mix(.86,1.,smoothstep(0.,.03,v)); ${o.color || ''}`,
  emissive: `float fr=pow(1.-abs(dot(normalize(vViewPosition),normal)),2.5); totalEmissiveRadiance+=diffuseColor.rgb*vec3(.10,.115,.10)*(.5+fr); ${o.emissive || ''}`, height: o.height, bump: o.bump, pars: o.pars, uniforms: o.uniforms,
});
export const lacquer = (o = {}) => proc({ color: new THREE.Color().setRGB(.52, .030, .020), metalness: 0, roughness: .32, clearcoat: .8, clearcoatRoughness: .12, ...o.params }, { color: `diffuseColor.rgb*=.8+.4*fbm(vWP*vec3(.6,.12,.6),3); ${o.color || ''}`, height: o.height, bump: o.bump, pars: o.pars, emissive: o.emissive, uniforms: o.uniforms });
