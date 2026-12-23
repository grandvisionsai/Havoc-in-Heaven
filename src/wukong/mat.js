// Character materials. wmat() = MeshPhysicalMaterial with hooks for deformation, painted colours, relief and hand-made light terms.
import * as THREE from 'three';
import { NOISE } from '../glsl.js';

export const LIGHTS = /* glsl */`
vec3 wrapSSS(vec3 N,vec3 tint,float w){ vec3 s=vec3(0.);
#if NUM_DIR_LIGHTS > 0
 for(int i=0;i<NUM_DIR_LIGHTS;i++){ float d=dot(N,directionalLights[i].direction); s+=max((d+w)/(1.+w),0.)*tint*directionalLights[i].color-max(d,0.)*tint*directionalLights[i].color*.75; }
#endif
 return max(s,0.); }
vec3 hairSpec(vec3 T,vec3 V,vec3 N,float sh,float p){ vec3 s=vec3(0.); T=normalize(T+N*sh);
#if NUM_DIR_LIGHTS > 0
 for(int i=0;i<NUM_DIR_LIGHTS;i++){ vec3 L=directionalLights[i].direction; vec3 H=normalize(L+V); float th=dot(T,H); float a=pow(sqrt(max(1.-th*th,0.)),p); float bk=smoothstep(-.25,.5,dot(N,L)); s+=a*bk*directionalLights[i].color; }
#endif
 return s; }
vec3 hairTrans(vec3 T,vec3 V,vec3 N){ vec3 s=vec3(0.);
#if NUM_DIR_LIGHTS > 0
 for(int i=0;i<NUM_DIR_LIGHTS;i++){ vec3 L=directionalLights[i].direction; float tl=dot(T,L); float st=sqrt(max(1.-tl*tl,0.)); float f=pow(max(dot(-V,L),0.),3.); s+=st*(f*1.4+.10)*smoothstep(-.7,.4,dot(N,L)+f)*directionalLights[i].color; }
#endif
 return s; }
`;

/** hooks: vpars, vnormal (edit objectNormal), vert (edit transformed), pars, color, rough, metal, height (body of H(p,uv)), bump, emissive, uniforms, paint:true */
export function wmat(params, inj = {}) {
  const m = new THREE.MeshPhysicalMaterial(params); const U = inj.uniforms || {}; m.userData.uniforms = U; const paint = inj.paint;
  const vcommon = `#include <common>\nvarying vec3 vOP,vON; varying vec2 vUU; varying float vIR;\n${paint ? 'attribute vec4 paint; varying vec4 vPaint;' : ''}\n${NOISE}\n${inj.vpars || ''}`;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', vcommon)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${inj.vnormal || ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n vOP=position; vON=normal; vUU=uv; vIR=0.;\n${paint ? 'vPaint=paint;' : ''}\n${inj.vert || ''}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vOP,vON; varying vec2 vUU; varying float vIR; ${paint ? 'varying vec4 vPaint;' : ''}\n${NOISE}`)
      .replace('void main() {', `${LIGHTS}\n${inj.pars || ''}\n${inj.height ? `float gHH=0.; float H(vec3 p,vec2 uv){ ${inj.height} }` : ''}\nvoid main() {`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n${paint ? 'diffuseColor.rgb*=vPaint.rgb;' : ''}\n${inj.height && inj.crisp ? 'gHH=H(vOP,vUU);' : ''}\n{${inj.color || ''}\n}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n{${inj.rough || ''}} roughnessFactor=clamp(roughnessFactor,.04,1.);`)
      .replace('#include <metalnessmap_fragment>', `#include <metalnessmap_fragment>\n{${inj.metal || ''}}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${inj.height && inj.crisp ? `{ float bk=float(${(inj.bump ?? 1).toFixed(5)}); vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); float hx=(H(vOP+dFdx(vOP),vUU+dFdx(vUU))-gHH)*bk,hy=(H(vOP+dFdy(vOP),vUU+dFdy(vUU))-gHH)*bk; vec3 r1=cross(py,normal),r2=cross(normal,px); float dt=dot(px,r1); vec3 g=sign(dt)*(hx*r1+hy*r2); normal=normalize(abs(dt)*normal-g); }` : inj.height ? `{ float hh=H(vOP,vUU)*float(${(inj.bump ?? 1).toFixed(5)}); vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); vec3 r1=cross(py,normal),r2=cross(normal,px); float dt=dot(px,r1); vec3 g=sign(dt)*(dFdx(hh)*r1+dFdy(hh)*r2); normal=normalize(abs(dt)*normal-g); }` : ''}\n${inj.normal || ''}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n{${inj.emissive || ''}\n}`);
  };
  const key = JSON.stringify([paint, inj.crisp, inj.vpars, inj.vnormal, inj.vert, inj.pars, inj.color, inj.rough, inj.metal, inj.height, inj.bump, inj.normal, inj.emissive]);
  m.customProgramCacheKey = () => key;
  if (inj.vert) { // matching shadow material
    const d = new THREE.MeshDepthMaterial(); d.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vOP,vON; varying vec2 vUU; varying float vIR;\n${paint ? 'attribute vec4 paint; varying vec4 vPaint;' : ''}\n${NOISE}\n${inj.vpars || ''}`).replace('#include <begin_vertex>', `#include <begin_vertex>\n vec3 objectNormal=normal; ${inj.vnormal || ''}\n${inj.vert}`); }; d.customProgramCacheKey = () => 'd' + key; m.userData.depth = d;
  }
  return m;
}
export const col = (r, g, b) => new THREE.Color().setRGB(r, g, b);

// ---- ornament functions shared by the metal parts --------------------------------------------------------
export const ORN = /* glsl */`
float spiral(vec2 q,float turns,float s){ float r=length(q); float a=atan(q.y,q.x*s); float v=fract(r*turns-a/6.2831853); return smoothstep(.0,.22,v)*smoothstep(1.,.62,v)*smoothstep(1.02,.86,r)*smoothstep(.02,.10,r)+smoothstep(.16,.08,r); }
// tiling Chinese cloud scrolls, 0..1
float clouds2(vec2 p){ vec2 i=floor(p); float h=0.; for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ vec2 c=i+vec2(x,y); vec2 o=hash22(c+7.); vec2 q=p-c-.5-(o-.5)*.35; float s=hash12(c)>.5?1.:-1.; float R=.46+.20*o.x; h=max(h,spiral(q/R,2.1,s)); } return h; }
// scale mail, returns height; id-safe
float scales(vec2 p){ p.y*=1.15; float row=floor(p.y); p.x+=.5*mod(row,2.); vec2 f=vec2(fract(p.x)-.5,fract(p.y)); float d=length(vec2(f.x,(f.y-.55)*.95)); float a=smoothstep(.60,.50,d); float up=f.y; vec2 g=vec2(fract(p.x+.5)-.5,f.y+1.); float d2=length(vec2(g.x,(g.y-1.02)*.95)); float ridge=smoothstep(.06,0.,abs(f.x))*.35*a; return a*(.55+.45*(1.-up))+ridge-(1.-a)*.15; }
// "mountain" (shan-wen) armour – interlocking three-lobed plates
float shanwen(vec2 p){ const vec2 s=vec2(1.,1.7320508); vec2 a=mod(p,s)-s*.5,b=mod(p-s*.5,s)-s*.5; vec2 g=dot(a,a)<dot(b,b)?a:b; float r=length(g),t=atan(g.x,g.y); float k=cos(t*3.); float e=r*(1.+.33*k); float lobe=smoothstep(.47,.40,e); float rim=smoothstep(.06,.0,abs(e-.37)); float mid=smoothstep(.055,.0,abs(sin(t*1.5))*r)*step(.06,r)*step(r,.34); return lobe*.6+rim*.45+mid*.3; }
float meander(vec2 p){ vec2 f=fract(p)-.5; float d=max(abs(f.x),abs(f.y)); float v=abs(fract(d*6.)-.5); float cut=step(f.y,f.x*.0+.08)*step(-.02,f.y)*step(0.,f.x); return smoothstep(.12,.28,v)*(1.-cut); }
float ribs(float x,float w){ float f=abs(fract(x)-.5); return smoothstep(w+.08,w,f); }
`;

export const goldMat = (o = {}) => wmat({ color: col(1.0, .62, .20), metalness: 1, roughness: .27, ...o.params }, {
  crisp: true, paint: o.paint, pars: ORN + (o.pars || ''), uniforms: o.uniforms, height: o.height, bump: o.bump, vpars: o.vpars, vert: o.vert, vnormal: o.vnormal, metal: o.metal, normal: o.normal,
  color: `float n=fbm(vOP*${(o.f ?? 22).toFixed(2)},4); diffuseColor.rgb*=mix(vec3(.70,.52,.38),vec3(1.05,1.03,1.02),smoothstep(.22,.68,n)); ${o.height ? 'float hc=clamp(gHH,0.,1.); diffuseColor.rgb*=mix(vec3(.42,.27,.18),vec3(1.06),smoothstep(.0,.55,hc));' : ''} ${o.color || ''}`,
  rough: `float n2=fbm(vOP*${((o.f ?? 22) * 4).toFixed(2)}+3.,3); roughnessFactor*=.72+.75*n2; ${o.height ? 'roughnessFactor+=.22*(1.-smoothstep(0.,.5,clamp(gHH,0.,1.)));' : ''} ${o.rough || ''}`, emissive: o.emissive,
});
export const clothMat = (r, g, b, o = {}) => wmat({ color: col(r, g, b), roughness: .74, metalness: 0, sheen: 1, sheenRoughness: .38, sheenColor: col(Math.min(r * 1.6 + .10, 1), g * 2 + .06, b * 2 + .04), side: THREE.DoubleSide, ...o.params }, {
  paint: o.paint, pars: ORN + (o.pars || ''), uniforms: o.uniforms, height: o.height, bump: o.bump, vpars: o.vpars, vert: o.vert, vnormal: o.vnormal, metal: o.metal, rough: o.rough,
  color: `float w=.5+.5*sin(vUU.x*${(o.weave ?? 900).toFixed(1)})*sin(vUU.y*${(o.weave ?? 900).toFixed(1)}*1.3); diffuseColor.rgb*=.90+.12*w; diffuseColor.rgb*=.82+.36*fbm(vOP*9.,3); ${o.color || ''}`, emissive: o.emissive,
});
export const leatherMat = (r, g, b, o = {}) => wmat({ color: col(r, g, b), roughness: .55, metalness: 0, ...o.params }, { paint: o.paint, height: `return fbm(p*70.,4)*.6+fbm(p*230.,2)*.25;`, bump: .0011, color: `diffuseColor.rgb*=.75+.5*fbm(vOP*30.,3); ${o.color || ''}`, emissive: o.emissive });
