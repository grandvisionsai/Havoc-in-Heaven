// The realm's own light: painterly golden-hour shading (cool blue-green shade, gold rims, glowing leaves), fed by the engine's
// look uniforms and by a height / sun-shadow / openness map of the whole landscape that is baked once on the GPU at start-up.
import * as THREE from 'three';
import { NOISE, SKY } from '../glsl.js';
import { tri, fsCamera } from '../clouds.js';
import { WATER } from './layout.js';

/** Direction of the painted key light: higher and further round than the visible sun, so valleys are not drowned in shade. */
export const KEY_DIR = new THREE.Vector3(1.25, .54, .62); // sideways pull, height, depth – see keyDir() in the shader
export const MAP = { cx: 0, cz: -3600, size: 17600 };

export function sharedUniforms(engine) {
  return { ...engine.U, uKeyD: { value: KEY_DIR }, uKeyCol: { value: engine.sunW.color }, tMap: { value: null }, uMapB: { value: new THREE.Vector3(MAP.cx, MAP.cz, MAP.size) }, uImpact: { value: -1 }, uMist: { value: 1 } };
}
/** GLSL shared by every realm shader. tMap: R height above water (km), G height below which the land lies in shade (km), B sky openness, A valley floor (km) */
export const RL = /* glsl */`
  uniform vec3 uCamPos,uKeyD,uKeyCol,uMapB; uniform float uImpact; uniform sampler2D tMap; uniform highp sampler3D tNoise;
  ${NOISE}${SKY}
  vec4 rmap(vec2 p){ return textureLod(tMap,(p-uMapB.xy)/uMapB.z+.5,0.); }
  float inMap(vec2 p){ vec2 e=abs((p-uMapB.xy)/uMapB.z); return 1.-smoothstep(.455,.495,max(e.x,e.y)); }
  float sunVis(vec3 w){ vec4 m=rmap(w.xz); return mix(1.,smoothstep(-.015,.055,(w.y-(${WATER}.))*.001-m.g),inMap(w.xz)); }
  float impactGlow(vec3 w){ if(uImpact<0.) return 0.; float r=length(w.xz); float R=uImpact*3600./(1.+uImpact*.10); float d=(r-R)/(160.+R*.05); float lead=exp(-d*d*(d>0.?14.:2.6))+.22*exp(-d*d*(d>0.?14.:.10)); return lead*exp(-R/15000.); }
  // the sun of the painting hangs over the valley's axis, so both walls of the valley catch it on their inner faces
  vec3 keyDir(vec3 w){ float x=(w.x-200.)/2300.; x=-x/(1.+.55*abs(x)); return normalize(vec3(x*.95*uKeyD.x,uKeyD.y,-uKeyD.z)); }
  vec4 tn(vec3 p){ return textureLod(tNoise,p,0.); }
  vec3 bumpN(vec3 N,vec3 P,float h){ vec3 px=dFdx(P),py=dFdy(P); vec3 a=cross(py,N),b=cross(N,px); float dt=dot(px,a); vec3 g=sign(dt)*(dFdx(h)*a+dFdy(h)*b); return normalize(abs(dt)*N-g); }
  // light that fills the shade: deep blue from above, teal from the side away from the sun, warm haze from the sun side and from below
  vec3 ambient(vec3 N){ vec3 sh=normalize(vec3(uSunDir.x,.05,uSunDir.z)); float s=dot(N,sh)*.5+.5; vec3 side=mix(uMid*vec3(.62,1.25,1.30),uHorizon*vec3(.50,.52,.60)*.55+uMid*.4,s*s*s); return (side*(1.-abs(N.y)*.35)+(uZenith*vec3(.85,1.40,1.25)+uMid*vec3(.9,1.05,.85))*max(N.y,0.)+(uHorizon*.10+uMid*.30)*max(-N.y,0.))*uSkyGain; }
`;
const VERT = /* glsl */`
  varying vec3 vWP,vN,vOP; varying vec2 vUU; varying float vIR,vPart; varying vec3 vIC; attribute float part;`;

/**
 * Opaque realm material. o.surf = GLSL that fills the surface struct S (alb, N, ao, trans, wrap, rough, metal, spec, rim, emi, mir) using
 * P (world position), N, V, dist, vOP, vUU, vPart, vIR (instance random), vIC (instance colour).
 */
export function rmat(U, o) {
  const attr = o.noPart ? VERT.replace('attribute float part;', '') : VERT;
  const m = new THREE.ShaderMaterial({
    lights: true, side: o.side ?? THREE.FrontSide, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.lights), ...U, ...(o.uniforms || {}) },
    vertexShader: `#include <common>
      #include <shadowmap_pars_vertex>
      ${attr} ${o.vpars || ''} ${NOISE}
      void main(){ vec3 transformed=position, objectNormal=normal; vOP=position; vIR=0.; vIC=vec3(1.); vUU=${o.noUv ? 'vec2(0.)' : 'uv'}; vPart=${o.noPart ? '0.' : 'part'}; vec4 wp; vec3 wn;
      #ifdef USE_INSTANCING
        vec3 ic=instanceMatrix[3].xyz; vIR=hash13(floor(ic*7.31+.5)*.137);
        #ifdef USE_INSTANCING_COLOR
          vIC=instanceColor.rgb;
        #endif
      #else
        vec3 ic=vec3(0.);
      #endif
      ${o.vert || ''}
      #ifdef USE_INSTANCING
        wp=modelMatrix*instanceMatrix*vec4(transformed,1.); mat3 im=mat3(modelMatrix)*mat3(instanceMatrix); vec3 s2=vec3(dot(im[0],im[0]),dot(im[1],im[1]),dot(im[2],im[2])); wn=normalize(im*(objectNormal/s2));
      #else
        wp=modelMatrix*vec4(transformed,1.); mat3 im=mat3(modelMatrix); vec3 s2=vec3(dot(im[0],im[0]),dot(im[1],im[1]),dot(im[2],im[2])); wn=normalize(im*(objectNormal/s2));
      #endif
      vWP=wp.xyz; vN=wn; vec3 transformedNormal=normalize(mat3(viewMatrix)*wn); vec4 worldPosition=wp;
      #include <shadowmap_vertex>
      gl_Position=projectionMatrix*viewMatrix*wp; }`,
    fragmentShader: `#include <common>
      #include <packing>
      #include <lights_pars_begin>
      #include <shadowmap_pars_fragment>
      #include <shadowmask_pars_fragment>
      varying vec3 vWP,vN,vOP; varying vec2 vUU; varying float vIR,vPart; varying vec3 vIC; ${RL}
      struct Surf { vec3 alb,N,emi; float ao,trans,wrap,rough,metal,spec,rim,mir; }; ${o.pars || ''}
      void main(){ vec3 P=vWP, N=normalize(vN); ${o.side === THREE.DoubleSide ? 'if(!gl_FrontFacing) N=-N;' : ''} vec3 V=uCamPos-P; float dist=length(V); V/=dist;
        Surf S; S.alb=vec3(.5); S.N=N; S.emi=vec3(0.); S.ao=1.; S.trans=0.; S.wrap=0.; S.rough=.9; S.metal=0.; S.spec=.04; S.rim=.35; S.mir=0.;
        { ${o.surf} }
        vec4 mp=rmap(P.xz); float k=inMap(P.xz); float sv=mix(1.,smoothstep(-.015,.055,(P.y-(${WATER}.))*.001-mp.g),k); ${o.noShadow ? '' : 'sv*=getShadowMask();'} float open=mix(1.,mix(mp.b,1.,smoothstep(.0,.5,(P.y-(${WATER}.))*.001-mp.r)),k);
        vec3 KD=keyDir(P); vec3 K=uKeyCol*.3183; float nl=dot(S.N,KD); float dif=clamp((nl+S.wrap)/(1.+S.wrap),0.,1.); float nv=max(dot(S.N,V),0.); float toSun=max(dot(-V,uSunDir),0.);
        vec3 amb=ambient(S.N)*S.ao*mix(.52,1.,open);
        vec3 c=S.alb*(1.-S.metal)*(K*dif*sv*mix(.55,1.,S.ao)+amb*2.9);
        c+=S.alb*S.alb*K*sv*S.trans*(.30+1.5*toSun*toSun*toSun)*mix(.4,1.,S.ao);                     // sunlight through leaves
        float fr=pow(1.-nv,4.); c+=mix(S.alb,vec3(1.,.70,.38),.35)*K*sv*fr*S.rim*(.22+1.7*toSun*toSun)*S.ao;  // golden contour
        vec3 F0=mix(vec3(S.spec),S.alb,S.metal); vec3 H=normalize(V+KD); float nh=max(dot(S.N,H),0.), a2=S.rough*S.rough; a2*=a2; float q=nh*nh*(a2-1.)+1.; float D=min(a2/(3.1416*q*q),40.); c+=F0*uKeyCol*sv*D*max(nl,0.)*.25;
        if(S.metal>0.||S.mir>0.){ vec3 rf=reflect(-V,S.N); vec3 e=skyBase(normalize(vec3(rf.x,abs(rf.y)*.9+.06,rf.z))); vec3 F=F0+(1.-F0)*pow(1.-nv,5.); c+=e*F*S.metal*S.ao*mix(.5,1.,open)*(rf.y<0.?.45:1.); c=mix(c,e,S.mir*(.10+.90*pow(1.-nv,3.))); }
        float ig=impactGlow(P); c+=(vec3(1.,.36,.05)*ig+vec3(1.,.70,.30)*ig*ig*ig*1.6)*1.3*(.35+.65*S.ao);
        gl_FragColor=vec4(max(c+S.emi,0.),1.); }`,
  });
  return m;
}

/** Renders the solid landscape from above and derives sun shade, openness and valley floor. meshes must already have their world matrices. */
export function bakeMap(engine, meshes, N = 2048) {
  const r = engine.renderer, HF = THREE.HalfFloatType; const mk = () => new THREE.WebGLRenderTarget(N, N, { type: HF, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false });
  const hR = mk(), out = mk(), h = MAP.size / 2; const cam = new THREE.OrthographicCamera(-h, h, h, -h, 0, 1);
  const hm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, uniforms: { B: { value: new THREE.Vector3(MAP.cx, MAP.cz, MAP.size) } },
    vertexShader: `varying float h; uniform vec3 B; void main(){ vec4 w=vec4(position,1.);\n#ifdef USE_INSTANCING\n w=instanceMatrix*w;\n#endif\n w=modelMatrix*w; h=(w.y-(${WATER}.))*.001; gl_Position=vec4((w.xz-B.xy)/B.z*2.,.5,1.); }`, fragmentShader: 'varying float h; void main(){ gl_FragColor=vec4(h,h,h,1.); }' });
  const sc = new THREE.Scene(); const keep = meshes.map(m => [m, m.material, m.parent, m.frustumCulled]); for (const [m] of keep) { m.material = hm; m.frustumCulled = false; sc.add(m); }
  const cc = new THREE.Color(), ca = r.getClearAlpha(); r.getClearColor(cc); r.setRenderTarget(hR); r.setClearColor(0, 0); r.clear(); r.render(sc, cam); for (const [m, mat, p, f] of keep) { m.material = mat; m.frustumCulled = f; if (p) p.add(m); else sc.remove(m); }
  const fs = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: { t: { value: hR.texture }, D: { value: KEY_DIR }, S: { value: MAP.size }, C: { value: new THREE.Vector2(MAP.cx, MAP.cz) } }, vertexShader: 'out vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: `precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D t; uniform vec3 D; uniform float S; float H(vec2 p){ return max(textureLod(t,vUv+p/S,0.).r,0.); }
      uniform vec2 C; void main(){ float h=H(vec2(0.)); float kx=(C.x+(vUv.x-.5)*S-200.)/2300.; kx=-kx/(1.+.55*abs(kx)); vec3 KD=normalize(vec3(kx*.95*D.x,D.y,-D.z)); vec2 d=normalize(KD.xz); float tn=KD.y/length(KD.xz)*.001; float s=0.; for(int i=1;i<110;i++){ float f=float(i); float q=10.*f+.55*f*f; s=max(s,H(d*q)-q*tn); }
        float op=0.,fl=0.,wl=0.; for(int a=0;a<12;a++){ float an=(float(a)+.5)*.5236; vec2 e=vec2(cos(an),sin(an)); float m=0.; for(int i=1;i<11;i++){ float q=9.*float(i)+7.*float(i*i); float hh=H(e*q); m=max(m,(hh-h)*1000./q); float w=exp(-hh*5.); fl+=hh*w; wl+=w; } op+=1.-m/sqrt(1.+m*m); } op/=12.; o=vec4(h,s,op,fl/wl); }` });
  const s2 = new THREE.Scene(), q = new THREE.Mesh(tri(), fs); q.frustumCulled = false; s2.add(q); r.setRenderTarget(out); r.render(s2, fsCamera()); r.setRenderTarget(null); r.setClearColor(cc, ca); hR.dispose(); fs.dispose(); hm.dispose(); return out.texture;
}
