// The Peach of Immortality – sculpted for extreme close-up. 0.13 m, tip up (+Y), leaves and stem at the base, cleft faces +Z.
import * as THREE from 'three';
import { NOISE } from '../glsl.js';
import { proc } from '../materials.js';
import { rng, clamp, lerp, sstep, fbm3, n3, T, surf, merge } from './util.js';

const R = .0635, TAU = Math.PI * 2;
/** Skin point for polar angle th (0 = base, PI = tip) and azimuth az (0 = cleft, +Z). */
function skin(th, az) {
  const c = -Math.cos(th), s = Math.sin(th); const top = Math.PI - th;
  let a = az; if (a > Math.PI) a -= TAU; const A = Math.abs(a);
  let r = Math.pow(s, .80) * (1.030 - .055 * c + .030 * Math.exp(-Math.pow((c + .15) / .55, 2)));
  let y = c * .93; y += .235 * Math.exp(-Math.pow(top / .30, 1.5)); r *= 1 - .20 * Math.exp(-Math.pow(top / .60, 2)); // soft point
  y += .27 * Math.exp(-Math.pow(th / .40, 2)); // stem dimple
  const run = sstep(.02, .5, th) * (1 - .80 * sstep(1.9, 3.0, th)); // cleft runs from the dimple up toward the tip
  r *= 1 - (.085 * Math.exp(-Math.pow(A / .13, 1.8)) + .060 * Math.exp(-Math.pow(A / .36, 2))) * run + .045 * Math.exp(-Math.pow((A - .72) / .46, 2)) * run; // twin cheeks
  r *= 1 + .016 * Math.sin(a * 2 + 1.3) + .008 * Math.sin(a * 3 + th * 2);
  const x = Math.sin(az) * r, z = Math.cos(az) * r * .985; const lean = Math.pow(sstep(1.7, 3.14, th), 2);
  const d = (fbm3(x * 2.2 + 5, y * 2.2, z * 2.2, 3) - .5) * .022;
  return [(x * (1 + d) + lean * .035) * R, (y - .02) * R, (z * (1 + d) + lean * .07) * R];
}
export function peachGeo(nu = 260, nv = 200) {
  const g = surf(nu, nv, (u, v) => skin(lerp(.0001, Math.PI - .0001, v), (1 - u) * TAU), true); // u → azimuth, v → base→tip
  return g;
}
function leafGeo(L, Wd, curl, seed) {
  return surf(30, 110, (u, v) => { const s = u * 2 - 1, a = Math.abs(s); const w = Wd * Math.pow(Math.sin(Math.min(Math.pow(v, .86) * .975 + .025, 1) * Math.PI), .86) * (1.04 - .42 * v) * (1 + .030 * (((v * 24) % 1) - .5) * a * sstep(.05, .2, v)); const bend = curl * v * v; const x = s * w; const y = Math.sin(bend) * L * .62 * v + a * a * w * .42 - (1 - a) * w * .10 + Math.sin(v * 9 + seed) * w * .10 * s + (Math.abs(((v * 11 - a * 2.3 - a * a * 1.1 + (s > 0 ? .45 : 0)) % 1 + 1) % 1 - .5) - .25) * w * .050 * (1 - a); const z = L * v * (1 - .10 * bend * v); return [x, y, z]; });
}

export function createPeach(engine) {
  const U = engine.U, uGlow = { value: 1 }, group = new THREE.Group(); group.name = 'peach'; const shared = { uSunDir: U.uSunDir, uSunCol: U.uSunCol, uTime: U.uTime, uGlowK: uGlow, uCamPos: U.uCamPos };
  const PARS = 'uniform vec3 uSunDir,uSunCol,uCamPos; uniform float uTime,uGlowK;';
  // ---- skin
  // one soft sweep from cream-gold through apricot to crimson; the border dissolves into fine stipple, as on the real fruit
  const COLOR = /* glsl */`vec3 peachCol(vec3 p,out float blush){ vec3 q=p/${R.toFixed(4)}; vec3 n=normalize(q); float az=atan(q.x,q.z); vec2 rd=normalize(q.xz+1e-5);
      float broad=vnoise(q*1.15+3.)*.65+vnoise(q*2.3+11.)*.35, streak=vnoise(vec3(rd*7.,q.y*1.3))*.6+vnoise(vec3(rd*17.,q.y*2.2+4.))*.4; float side=.5+.5*dot(n,normalize(vec3(.66,.42,.50)));
      float b=side*.86+.20*smoothstep(-.5,1.1,q.y)+(broad-.5)*.30+(streak-.5)*.13; float st=vnoise(q*58.)*.5+vnoise(q*113.)*.5; b+=(st-.5)*.17*smoothstep(.28,.55,b)*smoothstep(1.05,.70,b); blush=smoothstep(.36,1.0,b);
      vec3 c=mix(vec3(.98,.60,.17),vec3(1.,.38,.095),smoothstep(0.,.34,blush)); c=mix(c,vec3(.88,.095,.070),smoothstep(.20,.62,blush)); c=mix(c,vec3(.42,.006,.030),smoothstep(.50,.98,blush)*.95);
      float cl=exp(-pow(abs(az)/.17,2.))*smoothstep(1.2,.1,q.y); c=mix(c,vec3(.86,.15,.085),cl*.50); c=mix(c,vec3(.74,.70,.17),smoothstep(-.50,-.86,q.y)*.60*(1.-blush)); return c; }`;
  const mat = proc({ color: 0xffffff, roughness: .78, metalness: 0, sheen: 1, sheenRoughness: .52, sheenColor: new THREE.Color().setRGB(1.0, .58, .40) }, {
    uniforms: shared, pars: `${PARS} float gB; ${COLOR}`,
    color: `vec3 c=peachCol(vOP,gB); vec3 q=vOP/${R.toFixed(4)}; float st=vnoise(q*74.)*.5+vnoise(q*151.)*.5; c*=.90+.20*st; diffuseColor.rgb=c;`,
    height: `vec3 q=p/${R.toFixed(4)}; return (vnoise(q*5.)*.5+vnoise(q*88.)*.022)*${R.toFixed(4)}*.012;`,
    emissive: /* glsl */`vec3 V=normalize(vViewPosition); float nv=clamp(dot(V,normal),0.,1.); vec3 q=vOP/${R.toFixed(4)};
      vec3 wn=inverseTransformDirection(normal,viewMatrix); vec3 rd=normalize(vWP-uCamPos); float bk=max(dot(wn,uSunDir)*.5+.5,0.), thru=pow(max(dot(rd,uSunDir),0.),2.);
      // a lantern of ripe flesh: calm, even light that is strongest where one looks deepest into the fruit
      float breathe=.94+.06*sin(uTime*1.9); float deep=pow(nv,1.7); vec3 inner=mix(vec3(1.,.52,.14),vec3(1.,.20,.055),smoothstep(.15,.85,gB)); totalEmissiveRadiance+=uGlowK*breathe*inner*(.026+.135*deep*(1.-.50*gB));
      // velvet: every hair scatters light toward the edge
      float fz=pow(1.-nv,2.3); vec3 down=mix(vec3(1.,.80,.56),vec3(1.,.50,.36),gB); totalEmissiveRadiance+=down*(uSunCol*fz*(.010+.075*bk*bk+.060*thru)+uGlowK*fz*.10);` });
  const g = peachGeo(); const body = new THREE.Mesh(g, mat); body.castShadow = body.receiveShadow = true; body.frustumCulled = false; group.add(body);

  const KD = { value: new THREE.Vector3(0, 1, 0) }, KC = { value: engine.keyH.color };
  // ---- velvet: thousands of 1 mm hairs that catch the rim light
  { const r = rng(12), N = 110000, P = g.attributes.position, Nn = g.attributes.normal, off = new Float32Array(N * 3), nr = new Float32Array(N * 3), rd = new Float32Array(N * 2); const nu = 260, nv = 200, w = nu + 1; for (let i = 0; i < N; i++) { const th = Math.acos(1 - 2 * r()); const j = Math.min(Math.floor((1 - Math.cos(th) > 0 ? th : 0) / Math.PI * nv), nv - 1), k = Math.floor(r() * nu), a = j * w + k, u = r(), v = r(); for (let c = 0; c < 3; c++) { off[i * 3 + c] = lerp(lerp(P.array[a * 3 + c], P.array[(a + 1) * 3 + c], u), lerp(P.array[(a + w) * 3 + c], P.array[(a + w + 1) * 3 + c], u), v); nr[i * 3 + c] = Nn.array[a * 3 + c]; } rd[i * 2] = r(); rd[i * 2 + 1] = r(); }
    const hg = new THREE.InstancedBufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 0, 1, 0], 3)); hg.setAttribute('iO', new THREE.InstancedBufferAttribute(off, 3)); hg.setAttribute('iN', new THREE.InstancedBufferAttribute(nr, 3)); hg.setAttribute('iR', new THREE.InstancedBufferAttribute(rd, 2)); hg.instanceCount = N;
    const hm = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...shared, uMid: U.uMid, uHorizon: U.uHorizon, uKey: { value: engine.keyH.color }, uKeyD: { value: new THREE.Vector3(0, 1, 0) } },
      vertexShader: `attribute vec3 iO,iN; attribute vec2 iR; varying vec3 vP,vN,vW; varying float vT; ${NOISE} void main(){ vec3 q=iO/${R.toFixed(4)}; vec3 comb=vec3(vnoise(q*3.),vnoise(q*3.+7.),vnoise(q*3.+13.))-.5+(hash31(iR.x*91.)-.5)*.55; vec3 d=normalize(iN+comb*.80+vec3(0.,.25,0.)); float L=${(.00072).toFixed(5)}*(.45+.9*iR.x*iR.x+.2*iR.y); vec3 p=iO+d*L*position.y; vec4 w=modelMatrix*vec4(p,1.); vec3 wd=normalize(mat3(modelMatrix)*d); vec3 V=normalize(cameraPosition-w.xyz); vec3 s=normalize(cross(wd,V)); w.xyz+=s*position.x*(1.-position.y)*.000040*length(modelMatrix[0].xyz); vP=iO; vN=normalize(mat3(modelMatrix)*iN); vW=w.xyz; vT=position.y; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `varying vec3 vP,vN,vW; varying float vT; ${PARS} uniform vec3 uMid,uHorizon,uKey,uKeyD; ${NOISE} ${COLOR} void main(){ float b; vec3 c=mix(peachCol(vP,b),vec3(1.,.86,.66),.34+.50*vT); vec3 rd=normalize(vW-uCamPos); float nv=abs(dot(vN,rd)); float k=max(dot(vN,uKeyD),0.); float bk=max(dot(vN,uSunDir)*.6+.4,0.); float f=pow(1.-nv,2.); vec3 l=uKey*k*.27+uSunCol*(.02+.16*f)*bk+(uMid+uHorizon*.6)*.36+uGlowK*vec3(1.,.52,.2)*.17; gl_FragColor=vec4(c*l,1.); }` });
    const hair = new THREE.Mesh(hg, hm); hair.frustumCulled = false; hair.onBeforeRender = () => { if (engine.heroKeyDir) { hm.uniforms.uKeyD.value.copy(engine.heroKeyDir); KD.value.copy(engine.heroKeyDir); } }; group.add(hair); }

  // ---- leaves + stem
  const VEIN = /* glsl */`float a=abs(uv.x*2.-1.), v=uv.y; float mid=smoothstep(.075-.045*v,.0,a); float ph=v*11.-a*2.3-a*a*1.1+(uv.x>.5?.45:0.); float sd=abs(fract(ph)-.5); float sec=smoothstep(.105,.0,sd)*smoothstep(1.,.72,a)*smoothstep(.0,.06,a);`;
  const leafMat = proc({ color: 0xffffff, roughness: .66, side: THREE.DoubleSide, clearcoat: .10, clearcoatRoughness: .5 }, { uniforms: { ...shared, uKD: KD, uKC: KC }, pars: PARS + ' uniform vec3 uKD,uKC; float gV;',
    color: `vec2 uv=vUU; ${VEIN} vec2 w=voro(vec3(uv.x*17.,uv.y*62.,1.)); float net=smoothstep(.10,.0,w.y-w.x); gV=max(mid,sec*.70); float n=vnoise(vOP*210.)*.6+vnoise(vOP*70.)*.4; vec3 c=mix(vec3(.022,.150,.026),vec3(.075,.300,.040),n*.7+.35*(1.-a)); c*=1.-.22*smoothstep(.30,.12,sd)*(1.-sec); c=mix(c,vec3(.115,.34,.055),net*.45); c=mix(c,vec3(.36,.54,.13),gV*.72); c=mix(c,vec3(.42,.20,.05),smoothstep(.93,1.,a)*.55+smoothstep(.93,1.,v)*.6); if(!gl_FrontFacing) c=mix(c,vec3(.16,.33,.12),.45); diffuseColor.rgb=c;`,
    height: `${VEIN} return -(mid*.00050+sec*.00016)+(vnoise(p*620.)*.5+vnoise(vec3(uv.x*40.,uv.y*90.,3.)))*.00005;`,
    emissive: `vec3 wn=inverseTransformDirection(normal,viewMatrix); vec3 rd=normalize(vWP-uCamPos); float th=max(dot(rd,uSunDir),0.), kb=max(-dot(wn,uKD),0.); vec3 tr=diffuseColor.rgb*vec3(1.9,1.75,.35)*(1.-.45*gV); totalEmissiveRadiance+=tr*(uSunCol*(.02+.13*th*th)+uKC*kb*.22)+uGlowK*vec3(1.,.75,.2)*(gV*.018+.010);` });
  const base = -.655 * R; const leaf = (L, Wd, curl, yaw, pitch, roll, sd) => { const m = new THREE.Mesh(leafGeo(L, Wd, curl, sd), leafMat); m.rotation.set(pitch, yaw, roll, 'YXZ'); m.position.set(Math.sin(yaw) * .002, -1.02 * R, Math.cos(yaw) * .002); m.castShadow = m.receiveShadow = true; group.add(m); };
  leaf(.118, .0250, 1.05, 1.25, .16, .30, 0); leaf(.104, .0225, 1.30, -1.15, .04, -.40, 2); leaf(.074, .0165, .9, 2.9, .30, .2, 4);
  const cv = new THREE.CatmullRomCurve3([[0, base + .006, 0], [.0008, base - .008, .0006], [.002, base - .022, -.001], [.006, base - .037, -.003], [.0135, base - .048, -.006]].map(p => new THREE.Vector3(...p))); const stem = new THREE.Mesh(new THREE.TubeGeometry(cv, 32, .0026, 10), proc({ color: 0xffffff, roughness: .8 }, { color: 'float n=fbm(vOP*vec3(900.,260.,900.),3); diffuseColor.rgb=mix(vec3(.20,.11,.045),vec3(.42,.30,.12),n);', height: 'return fbm(p*vec3(900.,300.,900.),3)*.0012;' })); stem.castShadow = true; group.add(stem);
  // ---- down: a soft halo of light just above the skin, brightest along the silhouette
  const down = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...shared, uKD: KD, uKC: KC, uHorizon: U.uHorizon },
    vertexShader: `varying vec3 vN,vW,vP; void main(){ vP=position; vec4 w=modelMatrix*vec4(position+normal*.00095,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `varying vec3 vN,vW,vP; ${PARS} uniform vec3 uKD,uKC,uHorizon; ${NOISE} ${COLOR} void main(){ float b; vec3 c=peachCol(vP,b); vec3 rd=normalize(vW-uCamPos); vec3 N=normalize(vN); float nv=clamp(-dot(N,rd),0.,1.); float f=pow(1.-nv,3.2)*smoothstep(0.,.10,nv); float gr=.72+.56*vnoise(vP*${(900).toFixed(1)}); vec3 l=uKC*max(dot(N,uKD)*.6+.4,0.)*.11+uSunCol*max(dot(N,uSunDir)*.6+.4,0.)*.055+uHorizon*.12+uGlowK*vec3(1.,.55,.22)*.22; gl_FragColor=vec4(mix(c,vec3(1.,.84,.64),.62)*l*(f*1.15+.006)*gr,1.); }` }));
  down.frustumCulled = false; down.visible = false; down.renderOrder = 2; down.matrixAutoUpdate = false; engine.fx.add(down);

  // ---- aura (fx scene, follows the fruit automatically, hidden whenever the fruit is not drawn)
  const aura = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...shared, uS: { value: 1 } },
    vertexShader: 'varying vec2 vU; uniform float uS; void main(){ vU=position.xy; vec4 v=viewMatrix*vec4(modelMatrix[3].xyz,1.); v.z-=uS*.47; v.xy+=position.xy*uS*1.12; gl_Position=projectionMatrix*v; }',
    fragmentShader: `varying vec2 vU; ${PARS} ${NOISE} void main(){ float r=length(vU), a=atan(vU.y,vU.x); float ray=.55+.45*vnoise(vec3(cos(a)*3.2,sin(a)*3.2,uTime*.35))+.35*pow(vnoise(vec3(cos(a)*9.,sin(a)*9.,uTime*.5+4.)),3.); float rim=max(r-.20,0.); float hz=exp(-rim*rim*60.)*.75+exp(-rim*7.)*.95*ray+exp(-r*3.2)*.30; hz*=smoothstep(1.,.55,r); gl_FragColor=vec4((vec3(1.,.50,.12)*hz+vec3(1.,.24,.16)*exp(-rim*rim*160.)*.45)*uGlowK*1.05,1.); }` }));
  aura.frustumCulled = false; aura.visible = false; aura.renderOrder = 3; engine.fx.add(aura);
  const NM = 34, mg = new THREE.InstancedBufferGeometry(); mg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); mg.setIndex([0, 1, 2, 0, 2, 3]); mg.setAttribute('iS', new THREE.InstancedBufferAttribute(new Float32Array(NM).map((_, i) => i + .5), 1)); mg.instanceCount = NM;
  const motes = new THREE.Mesh(mg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: aura.material.uniforms,
    vertexShader: `attribute float iS; varying vec2 vU; varying float vA; uniform float uTime,uS; ${NOISE} void main(){ vU=position.xy; vec3 h=hash31(iS*3.7); float t=uTime*(.5+h.x)+h.y*40.; float R=.105+.16*h.z; vec3 o=vec3(cos(t)*R,(h.x-.4)*.26+sin(t*1.7+h.z*9.)*.03,sin(t)*R)*(uS/.30); vA=pow(.5+.5*sin(t*4.+h.y*30.),3.)*(.4+h.x); vec4 v=viewMatrix*vec4(modelMatrix[3].xyz+o,1.); v.xy+=position.xy*.0052*(.5+h.z)*(uS/.30); gl_Position=projectionMatrix*v; }`,
    fragmentShader: 'varying vec2 vU; varying float vA; uniform float uGlowK; void main(){ float r=length(vU); float c=exp(-r*r*9.)*2.+exp(-abs(vU.x)*14.)*exp(-abs(vU.y)*3.)+exp(-abs(vU.y)*14.)*exp(-abs(vU.x)*3.); gl_FragColor=vec4(vec3(1.,.66,.28)*c*vA*uGlowK*2.6*smoothstep(1.,.6,r),1.); }' })); motes.frustumCulled = false; motes.visible = false; engine.fx.add(motes);
  const wp = new THREE.Vector3(), ws = new THREE.Vector3(); body.onBeforeRender = () => { wp.setFromMatrixPosition(group.matrixWorld); ws.setFromMatrixScale(group.matrixWorld); aura.position.copy(wp); motes.position.copy(wp); aura.material.uniforms.uS.value = .30 * ws.x; aura.visible = motes.visible = uGlow.value > .001; down.visible = true; down.matrix.copy(group.matrixWorld); down.matrixWorldNeedsUpdate = true; };
  aura.onAfterRender = () => { aura.visible = false; }; motes.onAfterRender = () => { motes.visible = false; }; down.onAfterRender = () => { down.visible = false; };
  return { group, aura, motes, set({ glow } = {}) { if (glow !== undefined) uGlow.value = glow; } };
}

export async function preview(eng) {
  const V = (x, y, z) => new THREE.Vector3(x, y, z); const p = createPeach(eng); eng.hero.add(p.group); const O = V(0, 260, 0);
  const setup = (rx, ry, rz) => (e) => { p.group.position.copy(O); p.group.rotation.set(rx, ry, rz); p.set({ glow: 1 }); e.shadow.heroCenter.copy(O); e.shadow.heroRadius = .16; };
  const cam = (x, y, z, fov = 24, ap = 0) => ({ pos: V(x, 260 + y, z), target: V(0, 260, 0), fov, focus: Math.hypot(x, y, z) - .05, aperture: ap });
  return { views: {
    front: { look: 'dawn', setup: setup(.1, -.5, .12), cam: cam(.0, .05, .62) }, side: { look: 'dawn', setup: setup(.15, -2.0, .2), cam: cam(.0, .02, .62) },
    under: { look: 'dawn', setup: setup(-1.0, .4, .5), cam: cam(.0, .0, .62) }, macro: { look: 'dawn', setup: setup(.1, -.6, .1), cam: cam(.02, .05, .40, 17, .002) },
    back: { look: 'dawn', setup: setup(.15, 2.2, -.2), cam: cam(.25, .05, -.58) }, small: { look: 'dawn', setup: setup(.2, -.4, .3), cam: cam(.3, .1, 1.7, 30) },
  } };
}
