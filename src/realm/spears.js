// Celestial spears: leaf-bladed lances of heaven – polished steel, gold collar, red silk tassel – light trails, and golden cloud eruptions.
import * as THREE from 'three';
import { NOISE, SKY, FOG } from '../glsl.js';
import { proc } from '../materials.js';
import { rng, clamp, lerp, sstep, T, surf, merge } from './util.js';

const TAU = Math.PI * 2, BLADE = 0, GOLD = 1, SHAFT = 2, SILK = 3;
/** 5 m spear along +Z, centred on the origin; the point is at z = +2.5. */
function spearGeo() {
  const L = []; const tube = (pts, n = 14) => { const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[1], p[0])), n); return g.rotateX(Math.PI / 2); };
  // blade: a willow leaf of steel with a raised rib and hollow-ground flanks, u = across (−1…1 → 0…1), v = base→tip
  const z0 = 1.42, z1 = 2.5; const out = (v) => .128 * Math.pow(Math.max(Math.sin(Math.pow(v, .60) * Math.PI), 0), .92) * (1 - .10 * v) + .024 * Math.pow(1 - v, 3);
  for (const sg of [1, -1]) L.push([surf(28, 84, (u, v) => { const t = (u * 2 - 1) * sg, a0 = Math.abs(t), a = Math.pow(a0, 1.35), s = Math.sign(t) * a; const w = out(v), T0 = .030 * (1 - v * .72); const th = T0 * (.30 * (1 - a) + .50 * Math.pow(1 - a, 2.6)) + T0 * .34 * (1 - sstep(.05, .11, a)) * (1 - v * .4) + .0004; return [s * w, sg * th, lerp(z0, z1, v)]; }), null, BLADE]);
  // collar: lotus calyx + stacked rings + pommel of flame
  L.push([tube([[1.18, .024], [1.19, .044], [1.215, .050], [1.24, .040], [1.255, .033], [1.27, .046], [1.285, .058], [1.30, .046], [1.33, .036], [1.36, .040], [1.39, .056], [1.43, .070], [1.45, .060], [1.47, .036], [1.52, .022], [1.55, .001]].map(p => p), 18), null, GOLD]);
  for (let i = 0; i < 8; i++) L.push([surf(4, 8, (u, v) => { const s = u * 2 - 1; const w = .024 * Math.sin((.1 + .88 * v) * Math.PI); const r = .046 + .050 * v * v; return [s * w, r - s * s * .006, 1.36 + .13 * v]; }), new THREE.Matrix4().makeRotationZ(i / 8 * TAU), GOLD]);
  // shaft with rings and butt spike
  L.push([tube([[-2.30, .031], [1.2, .031]], 14), null, SHAFT]); for (const z of [-2.18, -2.08, 1.02, 1.08]) L.push([tube([[z - .024, .030], [z - .013, .045], [z + .013, .045], [z + .024, .030]], 14), null, GOLD]);
  L.push([tube([[-2.5, .001], [-2.44, .016], [-2.38, .026], [-2.36, .044], [-2.33, .050], [-2.30, .040], [-2.27, .024]], 14), null, GOLD]);
  // red silk tassel: a ring of strands swept back along the shaft (waves in the vertex shader)
  const r = rng(3); for (let i = 0; i < 88; i++) { const a = i / 88 * TAU * 2 + r() * .05, l = .50 + r() * .46, sp = (i % 2 ? .055 : .10) + r() * .10, ph = r(); L.push([surf(1, 14, (u, v) => { const rad = .040 + sp * Math.pow(v, 1.3); const w = .0088 * (1 - v * .75); const an = a + (u - .5) * w / rad * 2 + ph * .3 * v; return [Math.cos(an) * rad, Math.sin(an) * rad, 1.24 - l * v]; }), null, SILK]); }
  L.push([tube([[1.14, .030], [1.17, .056], [1.21, .060], [1.24, .044]], 14), null, SILK]);
  return merge(L);
}
export const MAX_ERUPT = 16;

export function createSpears(engine, count = 90) {
  const U = engine.U, group = new THREE.Group(), fxGroup = new THREE.Group(); group.name = 'spears'; engine.hero.add(group); engine.fx.add(fxGroup);
  // movement and turn of each spear between two sub-frames, relative to the camera: the metal is stretched by it and its highlights widened, so that motion blur has no beads
  const uVel = { value: new Float32Array(count * 3) }, uOm = { value: new Float32Array(count * 3) }, was = new Float32Array(count * 3), wasD = new Float32Array(count * 3); let wasT = -1, subDt = 4e-4;
  const geo = spearGeo(); const aGlow = new THREE.InstancedBufferAttribute(new Float32Array(count), 1); geo.setAttribute('iGlow', aGlow);
  const mat = proc({ color: 0xffffff, roughness: .3, metalness: 0, side: THREE.DoubleSide }, {
    uniforms: { uTime: U.uTime, uSunCol: U.uSunCol, uVel, uOm }, vpars: `attribute float part,iGlow; varying float vPart,vGl,vSm; uniform float uTime; uniform vec3 uVel[${count}],uOm[${count}];`,
    vert: `vPart=part; vGl=iGlow; { mat3 I3=mat3(instanceMatrix); vec3 Dl=transpose(I3)*(uVel[gl_InstanceID]+cross(uOm[gl_InstanceID],I3*position))/max(dot(I3[2],I3[2]),1e-6); float st=abs(Dl.z); vSm=length(Dl.xy); float k=smoothstep(.004,.02,st); if(part>.5&&part<1.5){ float rl=max(length(position.xy),1e-4); if(position.z>1.15) transformed.xy*=mix(1.,.050/rl,k*.92*smoothstep(1.53,1.47,position.z)); vec3 fl=vec3(position.xy/rl,0.); vNormal=normalize(mix(vNormal,normalize(normalMatrix*(mat3(instanceMatrix)*fl)),k*.96)); } transformed+=Dl*.62*clamp(dot(normal,Dl)/max(length(Dl),1e-6)*3.,-1.,1.); } if(part>2.5&&part<3.5){ float s=clamp((1.24-position.z)/1.04,0.,1.); float ph=float(gl_InstanceID)*1.7; float a=atan(position.y,position.x); float t=uTime*11.+ph; transformed.xy+=s*s*vec2(sin(t-s*8.+a*2.),cos(t*.83-s*7.+a*3.))*.075+s*vec2(sin(t*.31+ph),cos(t*.27))*.05; transformed.xy*=1.-.25*s*(.5+.5*sin(t*.7-s*5.)); }`,
    pars: 'varying float vPart,vGl,vSm; uniform float uTime; uniform vec3 uSunCol; float gE,gA=0.;',
    color: `gE=0.; vec3 c; if(vPart<.5){ float s=vUU.x*2.-1., a=pow(abs(s),1.35), v=vUU.y; // polished steel: folded grain, a bright ground edge, gilded rib and collar clouds
        float grain=vnoise(vec3(vOP.x*26.+vnoise(vOP*9.)*3.,vOP.z*5.,1.)); float sheen=vnoise(vec3(s*2.6+7.,vOP.z*1.7+vIR*9.,4.)); c=mix(vec3(.50,.51,.53),vec3(.92,.91,.89),grain*.45+.65*smoothstep(.25,.75,sheen)); c*=mix(1.,.62,smoothstep(.09,.30,a)*smoothstep(.76,.45,a)); c*=vec3(.92,.84,.72); float ed=smoothstep(.76,.80,a); c=mix(c,vec3(.96,.98,1.),ed*.8); c*=1.-.45*smoothstep(.025,.0,abs(a-.775));
        float au=smoothstep(.085,.06,a)*smoothstep(.66,.60,v); vec2 e=vec2(a*1.35-.42,(v-.135)*7.2); float rr=length(e), sp=fract(rr*3.4-atan(e.y,e.x)/6.28318); au=max(au,smoothstep(.17,.09,abs(sp-.5))*smoothstep(.62,.52,rr)*smoothstep(.09,.13,a)); au=max(au,smoothstep(.018,.008,abs(a-.70))*smoothstep(.52,.44,v)*smoothstep(.02,.05,v)); gA=au; c=mix(c,vec3(1.,.66,.24),au); gE=.10*pow(ed*a,3.)+au*.10; }
      else if(vPart<1.5){ c=vec3(1.,.64,.22)*(.72+.5*vnoise(vOP*60.)); }
      else if(vPart<2.5){ float a=atan(vOP.y,vOP.x); float cl=smoothstep(.60,.70,vnoise(vec3(cos(a)*1.4,sin(a)*1.4,vOP.z*3.1))); float wd=smoothstep(.62,.66,vOP.z)+smoothstep(-1.62,-1.66,vOP.z); c=mix(vec3(.30,.010,.010),vec3(1.,.60,.20),cl*wd*.75); }
      else { float s=clamp((1.24-vOP.z)/1.0,0.,1.); c=mix(vec3(.42,.006,.012),vec3(.80,.035,.025),s); c*=.55+.85*vnoise(vec3(vOP.xy*120.,vOP.z*4.)); gE=.012+.02*s; } diffuseColor.rgb=c;`,
    height: 'float s=uv.x*2.-1.; return vPart<.5?vnoise(vec3(s*3.,p.z*3.2,2.))*.0036:0.;',
    metal: 'metalnessFactor=(vPart<1.5||vPart>3.5)?1.:vPart<2.5?.25:0.;', rough: 'roughnessFactor=(vPart<.5)?mix(.13+.10*vnoise(vOP*vec3(60.,60.,7.)),.24,gA):vPart<1.5?.24:vPart<2.5?.26:.55; roughnessFactor=mix(roughnessFactor,max(roughnessFactor,.72),smoothstep(.002,.016,vSm));',
    emissive: 'vec3 hot=mix(vec3(1.,.50,.12),vec3(1.,.90,.68),smoothstep(.45,1.,gE)); if(vPart>2.5&&vPart<3.5) hot=vec3(1.,.10,.04); totalEmissiveRadiance+=hot*gE*vGl*(2.2+3.2*gE);' });
  const im = new THREE.InstancedMesh(geo, mat, count); im.frustumCulled = false; im.castShadow = true; im.receiveShadow = true; group.add(im);
  im.onBeforeRender = () => { // engine.cam.pos = the camera without its lens jitter, which would drown the small steps
    const C = engine.cam.pos; const t = U.uTime.value, dt = t - wasT; if (dt === 0) return; const ok = dt > 0 && dt < .03; if (ok && dt < .0024) subDt = dt; const a = im.instanceMatrix.array; for (let i = 0; i < count; i++) { const o = i * 16, j = i * 3, x = a[o + 12] - C.x, y = a[o + 13] - C.y, z = a[o + 14] - C.z; const sc = Math.hypot(a[o + 8], a[o + 9], a[o + 10]) || 1, dx = a[o + 8] / sc, dy = a[o + 9] / sc, dz = a[o + 10] / sc, f = subDt / dt; let vx = 0, vy = 0, vz = 0, wx = 0, wy = 0, wz = 0; if (ok) { vx = (x - was[j]) * f; vy = (y - was[j + 1]) * f; vz = (z - was[j + 2]) * f; if (!(Math.hypot(vx, vy, vz) < .4 * sc)) vx = vy = vz = 0; else { const px = wasD[j], py = wasD[j + 1], pz = wasD[j + 2]; wx = (py * dz - pz * dy) * f; wy = (pz * dx - px * dz) * f; wz = (px * dy - py * dx) * f; if (!(Math.hypot(wx, wy, wz) < .12)) wx = wy = wz = 0; } } uVel.value[j] = vx; uVel.value[j + 1] = vy; uVel.value[j + 2] = vz; uOm.value[j] = wx; uOm.value[j + 1] = wy; uOm.value[j + 2] = wz; wasD[j] = dx; wasD[j + 1] = dy; wasD[j + 2] = dz; was[j] = x; was[j + 1] = y; was[j + 2] = z; } wasT = t; };
  const zero = new THREE.Matrix4().makeScale(0, 0, 0); for (let i = 0; i < count; i++) im.setMatrixAt(i, zero);

  // ---- trails: camera-facing ribbons, one per spear
  const FXP = `uniform vec3 uCamPos; uniform vec2 uRes; uniform sampler2D tLin; uniform highp sampler3D tNoise; ${NOISE}${SKY}${FOG}`; const FXU = { ...U };
  const tg = new THREE.InstancedBufferGeometry(); { const p = [], ix = []; const S = 20; for (let i = 0; i <= S; i++) p.push(-1, i / S, 0, 1, i / S, 0); for (let i = 0; i < S; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } tg.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); tg.setIndex(ix); }
  const A = { iPos: new Float32Array(count * 3), iDir: new Float32Array(count * 3), iPar: new Float32Array(count * 2) }; for (const k in A) { const n = k === 'iPar' ? 2 : 3; const at = new THREE.InstancedBufferAttribute(A[k], n); at.setUsage(THREE.DynamicDrawUsage); tg.setAttribute(k, at); } tg.instanceCount = count;
  const trail = new THREE.Mesh(tg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: FXU,
    vertexShader: 'attribute vec3 iPos,iDir; attribute vec2 iPar; varying vec2 vU; varying float vG,vS,vL; varying vec3 vW; void main(){ vG=iPar.x; vL=iPar.y; vS=float(gl_InstanceID); vU=vec2(position.x,position.y); float al=2.45-position.y*(iPar.y+4.95); vec3 c=iPos+iDir*al; vec3 V=cameraPosition-c; vec3 s=cross(iDir,V); s/=max(length(s),1e-4); float y=position.y; float w=max(.36,length(V)*.0062)*(.25+.75*smoothstep(0.,.22,y))*(1.-.72*y*y)*step(.0001,vG); c+=s*position.x*w; vW=c; gl_Position=projectionMatrix*viewMatrix*vec4(c,1.); if(vG<=0.) gl_Position=vec4(2.,2.,2.,1.); }',
    fragmentShader: `varying vec2 vU; varying float vG,vS,vL; varying vec3 vW; ${FXP} void main(){ // one silken sheet of light: white-gold thread, ember veil, a breath of heavenly blue at its hem – nothing in it repeats along its length
        float y=vU.y, m=y*(vL+4.95), x=abs(vU.x); float along=smoothstep(.6,5.2,m); float tail=(1.-y)*(1.-y)*(1.-.35*y); float fil=vnoise(vec3(vU.x*4.6+vS*3.1,m*.045-uTime*1.1,vS*1.7))*.6+vnoise(vec3(vU.x*11.+vS*5.3,m*.03-uTime*.7,vS*2.9))*.4;
        float core=exp(-x*x*110.)*(.16+.84*along), veil=exp(-x*x*6.5)*(1.-smoothstep(.72,1.,x)), hem=x*x*(1.-smoothstep(.60,1.,x)); vec3 c=vec3(1.,.84,.56)*core*2.7+mix(vec3(1.,.55,.18),vec3(1.,.30,.07),smoothstep(0.,.7,y))*veil*(.35+.75*along)*(.55+.75*smoothstep(.30,.75,fil))+vec3(.30,.46,1.)*hem*.34*along; c*=tail*vG*(.30+.70*smoothstep(0.,2.2,m)); vec3 V=vW-uCamPos; float d=length(V); c*=aerial(uCamPos,V/d,d).a*smoothstep(.2,1.6,d); gl_FragColor=vec4(c,1.); }` }));
  trail.frustumCulled = false; trail.renderOrder = 4; fxGroup.add(trail);

  // ---- star glint riding on every spear point
  const fgq = new THREE.InstancedBufferGeometry(); fgq.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); fgq.setIndex([0, 1, 2, 0, 2, 3]); for (const k in A) fgq.setAttribute(k, tg.attributes[k]); fgq.instanceCount = count;
  const flare = new THREE.Mesh(fgq, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: FXU,
    vertexShader: 'attribute vec3 iPos,iDir; attribute vec2 iPar; varying vec2 vU; varying float vG,vS; varying vec3 vW; void main(){ vU=position.xy; vG=iPar.x; vS=float(gl_InstanceID); vec3 c=iPos+iDir*2.1; vW=c; vec4 v=viewMatrix*vec4(c,1.); float d=-v.z; v.xy+=position.xy*max(.85,d*.0135); v.z+=.3; gl_Position=projectionMatrix*v; if(vG<=0.) gl_Position=vec4(2.,2.,2.,1.); }',
    fragmentShader: `varying vec2 vU; varying float vG,vS; varying vec3 vW; ${FXP} void main(){ float r=length(vU); float tw=.65+.35*sin(uTime*31.+vS*4.); float s=exp(-r*r*40.)*1.3+exp(-r*5.5)*.18+(exp(-abs(vU.x)*42.)*exp(-abs(vU.y)*4.5)+exp(-abs(vU.y)*42.)*exp(-abs(vU.x)*3.))*.55*tw; s*=1.-smoothstep(.7,1.,r); vec3 V=vW-uCamPos; float d=length(V); gl_FragColor=vec4(mix(vec3(1.,.44,.09),vec3(1.,.82,.52),exp(-r*r*20.))*s*vG*1.25*aerial(uCamPos,V/d,d).a*smoothstep(3.,14.,d),1.); }` })); flare.frustumCulled = false; flare.renderOrder = 5; fxGroup.add(flare);

  // ---- eruptions: k drives everything, k<=0 or >=1 = nothing
  const uE = { value: Array.from({ length: MAX_ERUPT }, () => new THREE.Vector4(0, 0, 0, 0)) }, uES = { value: new Float32Array(MAX_ERUPT).fill(1) }; const EU = { ...U, uE, uES };
  const quad = (n, per) => { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const s = new Float32Array(n * 2); for (let i = 0; i < n; i++) { s[i * 2] = Math.floor(i / per); s[i * 2 + 1] = i % per; } g.setAttribute('iS', new THREE.InstancedBufferAttribute(s, 2)); g.instanceCount = n; return g; };
  const EV = `attribute vec2 iS; uniform vec4 uE[${MAX_ERUPT}]; uniform float uES[${MAX_ERUPT}]; uniform vec3 uSunDir,uCamPos; ${NOISE}`;
  const NP = 84, puffs = new THREE.Mesh(quad(MAX_ERUPT * NP, NP), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: EU,
    vertexShader: `${EV} varying vec2 vU; varying float vA,vZ,vR,vK,vJ,vH; varying vec3 vC; varying vec2 vRnd; void main(){ int e=int(iS.x); vec4 E=uE[e]; float s=uES[e], k=E.w; vec3 h=hash31(iS.y*1.37+iS.x*17.); float hh=hash11(iS.y*.731+iS.x*3.); vRnd=h.xy; vK=k; vU=position.xy;
        float jet=step(hh,.62); vJ=jet; float a=h.x*6.28318; float up=1.-pow(1.-k,3.0); float lv=pow(h.y,.8); vH=lv;
        vec3 c; vec2 sz; vec3 ax=vec3(0.,1.,0.);
        if(jet>.5){ float tilt=.10+.34*h.z*(1.-.45*lv); vec3 d=normalize(vec3(cos(a)*tilt,1.,sin(a)*tilt)); float L=(7.+27.*lv)*up; c=d*L-vec3(0.,15.*k*k*(.4+lv),0.)+vec3(cos(a),0.,sin(a))*(1.2+4.*k); ax=normalize(d+vec3(cos(a),0.,sin(a))*k*.6); sz=vec2(mix(1.6,5.4,up)*(1.15-.5*lv),mix(2.6,9.0,up)*(1.-.35*k)); }
        else { float r=(2.5+17.*(.35+.65*h.y)*up); c=vec3(cos(a)*r,(1.+5.5*h.z)*up*(1.-.7*k)-1.,sin(a)*r); sz=vec2(mix(2.,6.8,up),mix(1.4,4.0,up)); ax=normalize(vec3(cos(a)*.35,1.,sin(a)*.35)); }
        sz*=(.7+.6*h.z)*s; vR=min(sz.x,sz.y); c=E.xyz+c*s; vec3 V=normalize(uCamPos-c); vec3 sd=normalize(cross(ax,V)), u2=cross(V,sd); vec3 w=c+sd*position.x*sz.x+u2*position.y*sz.y; vC=w; vA=k<=0.||k>=1.?0.:smoothstep(0.,.04,k)*pow(1.-k,.95);
        vec4 v=viewMatrix*vec4(w,1.); vZ=-v.z; gl_Position=projectionMatrix*v; if(vA<=0.) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: `varying vec2 vU,vRnd; varying float vA,vZ,vR,vK,vJ,vH; varying vec3 vC; ${FXP} void main(){ float r=length(vU); vec2 st=vJ>.5?vec2(.19,.105):vec2(.17,.12); vec3 q=vec3(vU*st+vRnd*5.+vec2(0.,-vK*.22),vRnd.x*2.+vK*.12); float n=textureLod(tNoise,q,0.).r, n1=textureLod(tNoise,q*2.3+.37,0.).r, n2_=textureLod(tNoise,q*4.9+.71,0.).r; float nn=n*.60+n1*.29+n2_*.11;
        float body=1.-r*r; float d=body*1.12+(nn-.53)*(2.3+1.2*vK)-vK*.12; float al=smoothstep(.0,1.15,d)*(1.-smoothstep(.70,1.,r)); al*=min(vA*1.25,.96); float lin=textureLod(tLin,gl_FragCoord.xy/uRes,0.).r; al*=clamp((lin-vZ)/(vR*.9),0.,1.)*smoothstep(1.,6.,vZ);
        vec3 rd=normalize(vC-uCamPos); vec3 rt=normalize(cross(rd,vec3(0.,1.,0.))), up=cross(rt,rd); vec2 g=vec2(n1-.5,n-.5)*2.6; vec3 N=normalize(rt*(vU.x+g.x)+up*(vU.y+g.y)-rd*sqrt(max(1.-r*r,.06))); float l=clamp(dot(N,uSunDir)*.62+.38,0.,1.); float f=pow(max(dot(rd,uSunDir),0.),4.); float thin=1.-smoothstep(.05,.8,d);
        vec3 lit=(uMid*1.3+uHorizon*.35)*uSkyGain+uSunCol*vec3(.082,.080,.075), shd=(uMid*.85+uGround*.45+uHorizon*.07)*uSkyGain; float ly=dot(lit,vec3(.3,.55,.15)), sy=dot(shd,vec3(.3,.55,.15)); lit=mix(lit,ly*vec3(1.30,1.0,.66),.62); shd=mix(shd,sy*vec3(1.30,.88,.84),.60); vec3 c=mix(shd*.85,lit*1.45,smoothstep(.10,.74,l*.8+nn*.35))+uSunCol*vec3(1.,.74,.38)*(thin*(.030+.12*f)+.020); float heat=pow(1.-vK,2.4)*(vJ>.5?1.:.55); c+=vec3(1.,.36,.055)*heat*(.35+1.7*smoothstep(.35,1.,d)*(1.-vH*.5)); vec4 ae=aerial(uCamPos,rd,length(vC-uCamPos)); c=c*ae.a+ae.rgb; gl_FragColor=vec4(c*al,al); }` })); puffs.frustumCulled = false; puffs.renderOrder = 1; fxGroup.add(puffs);  const NS = 96, sparks = new THREE.Mesh(quad(MAX_ERUPT * NS, NS), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: EU,
    vertexShader: `${EV} varying vec2 vU; varying float vA,vH; void main(){ int e=int(iS.x); vec4 E=uE[e]; float s=uES[e], k=E.w; vec3 h=hash31(iS.y*2.17+iS.x*29.+5.); float h2=hash11(iS.y*.37+iS.x); vU=position.xy; float ring=step(h2,.45); float a=h.x*6.28318; float u=1.-pow(1.-k,2.2); vec3 d=ring>.5?normalize(vec3(cos(a),.10+.25*h.y,sin(a))):normalize(vec3(cos(a)*(.12+.45*h.y),1.,sin(a)*(.12+.45*h.y))); float sp=ring>.5?(16.+14.*h.z):(14.+34.*h.z); vec3 vel=d*sp*pow(1.-k,1.2)*2.2+vec3(0.,-22.*k,0.); vec3 c=E.xyz+(d*sp*u+vec3(0.,-11.*k*k,0.))*s; vA=k<=0.||k>=1.?0.:pow(1.-k,1.6)*(.4+.9*h.y); vH=h.z;
        vec3 V=normalize(uCamPos-c), ax=normalize(vel); vec3 sd=normalize(cross(ax,V)); float L=(.18+length(vel)*.030)*s; c+=ax*position.y*L+sd*position.x*.075*s*(.5+h.y); gl_Position=projectionMatrix*viewMatrix*vec4(c,1.); if(vA<=0.) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: 'varying vec2 vU; varying float vA,vH; void main(){ float g=exp(-vU.x*vU.x*5.)*(1.-smoothstep(.2,1.,abs(vU.y))); gl_FragColor=vec4(mix(vec3(1.,.42,.08),vec3(1.,.80,.48),vH)*g*vA*5.,1.); }' })); sparks.frustumCulled = false; sparks.renderOrder = 5; fxGroup.add(sparks);
  const rings = new THREE.Mesh(quad(MAX_ERUPT, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: EU,
    vertexShader: `${EV} varying vec2 vU; varying float vK,vZ; void main(){ int e=int(iS.x); vec4 E=uE[e]; vK=E.w; vU=position.xy; vec4 v=viewMatrix*vec4(E.xyz+vec3(position.x,0.,position.y)*34.*uES[e]+vec3(0.,1.2*uES[e],0.),1.); vZ=-v.z; gl_Position=projectionMatrix*v; if(vK<=0.||vK>=1.) gl_Position=vec4(2.,2.,2.,1.); }`,
    fragmentShader: `varying vec2 vU; varying float vK,vZ; ${FXP} void main(){ float r=length(vU), a=atan(vU.y,vU.x); float R=.08+.84*(1.-pow(1.-vK,2.4)); float n=vnoise(vec3(cos(a)*7.,sin(a)*7.,vK*3.)), n2_=vnoise(vec3(cos(a)*26.,sin(a)*26.,vK*8.)); float w=.030+.09*vK; float d=(r-R+(n-.5)*.14)/w; float g=exp(-d*d)*smoothstep(.35,.85,n*.55+n2_*.55)*1.2+exp(-r*r*46.)*2.6*pow(1.-vK,6.); g+=.30*exp(-max(R-r,0.)*6.)*step(r,R)*n*n2_; g*=pow(1.-vK,2.4)*(1.-smoothstep(.85,1.,r)); float lin=textureLod(tLin,gl_FragCoord.xy/uRes,0.).r; gl_FragColor=vec4(vec3(1.,.42,.08)*g*1.8,1.); }` })); rings.frustumCulled = false; rings.renderOrder = 4; fxGroup.add(rings);

  const Z = new THREE.Vector3(0, 0, 1), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), d = new THREE.Vector3(), M = new THREE.Matrix4(), S = new THREE.Vector3(); let dirty = false;
  const api = {
    group, fxGroup, mesh: im, count,
    /** pos = centre of the 5 m spear, dir = flight direction (any length), glow 0…2, trailLen metres behind the butt. opt: {scale, spin} */
    set(i, pos, dir, glow = 1, trailLen = 30, { scale = 1, spin = i * 2.4 } = {}) { d.copy(dir).normalize(); q.setFromUnitVectors(Z, d); q2.setFromAxisAngle(d, spin); q2.multiply(q); S.setScalar(scale); im.setMatrixAt(i, M.compose(pos, q2, S)); aGlow.array[i] = glow; A.iPos.set([pos.x, pos.y, pos.z], i * 3); A.iDir.set([d.x, d.y, d.z], i * 3); A.iPar[i * 2] = trailLen > 0 ? glow : 0; A.iPar[i * 2 + 1] = trailLen; dirty = true; },
    hide(i) { im.setMatrixAt(i, zero); aGlow.array[i] = 0; A.iPar[i * 2] = 0; dirty = true; },
    hideAll() { for (let i = 0; i < count; i++) api.hide(i); for (let i = 0; i < MAX_ERUPT; i++) uE.value[i].w = 0; api.flush(); },
    flush() { if (!dirty) return; dirty = false; im.instanceMatrix.needsUpdate = true; aGlow.needsUpdate = true; for (const k in A) tg.attributes[k].needsUpdate = true; },
    /** slot 0…15, k = life 0…1 (≈1.2 s), scale 1 = plume 26 m tall */
    eruption(i, pos, k, scale = 1) { uE.value[i].set(pos.x, pos.y, pos.z, k); uES.value[i] = scale; },
    show(v) { group.visible = fxGroup.visible = !!v; },
  };
  api.hideAll(); return api;
}

export async function preview(eng) {
  const V = (x, y, z) => new THREE.Vector3(x, y, z); const sp = createSpears(eng, 90); const Y = 260; const r = rng(8); const cam = (p, t, fov = 40) => ({ pos: V(p[0], Y + p[1], p[2]), target: V(t[0], Y + t[1], t[2]), fov });
  const hero = (e, x = 0, y = 0, z = 0, R = 3) => { e.shadow.heroCenter.set(x, Y + y, z); e.shadow.heroRadius = R; };
  const volley = (e) => { hero(e); sp.hideAll(); const rr = rng(31); for (let i = 0; i < 80; i++) { const a = (rr() * 2 - 1) * .9, d = 40 + rr() * 260; const p = V(Math.sin(a) * d * .6 + (rr() - .5) * 30, Y - 14 + rr() * 60, -d); const dir = V((rr() - .5) * .25 - p.x / 500, .22 + rr() * .35 - (p.y - Y) / 160, 1); sp.set(i, p, dir, 1 + rr() * .5, 30 + rr() * 40); } sp.flush(); };
  return { views: {
    one: { look: 'dawn', setup: (e) => { hero(e, 0, 0, 0); sp.hideAll(); sp.set(0, V(0, Y, 0), V(1, .12, .15), 1, 0); sp.flush(); }, cam: cam([.4, .5, 5.2], [.2, 0, 0], 40) },
    blade: { look: 'dawn', setup: (e) => { hero(e, 2, .2, .2, 1); sp.hideAll(); sp.set(0, V(0, Y, 0), V(1, .12, .15), 1, 0, { spin: .9 }); sp.flush(); }, cam: cam([1.7, .45, 1.75], [1.62, .2, .2], 42) },
    volley: { look: 'dawn', t: 1, setup: volley, cam: cam([0, 3, 10], [0, 8, -60], 50) },
    pass: { look: 'dawn', t: 1, setup: (e) => { hero(e); sp.hideAll(); for (let i = 0; i < 9; i++) sp.set(i, V(-3.5 + i * .9 + Math.sin(i * 5) * 1.2, Y + Math.sin(i * 2.3) * 1.8, -4 - (i * 7 % 9) * 2.2), V(.05 * Math.sin(i), .04 * Math.cos(i * 2), 1), 1.2, 35); sp.flush(); }, cam: cam([1.2, .6, 5], [-.4, 0, -8], 55) },
    // a spear at 95 m/s right past the lens, exactly as in shot 1D
    lens: { look: 'dawn', t: 1, shutter: .0125, setup: (e) => { hero(e, 0, 0, 2, 3); }, cam: cam([1.1, .25, 4.2], [-.5, .1, 0], 46), update: (ts) => { sp.hideAll(); const k = (ts - 1) * 95; [[-.05, .35, 1.2], [.75, -.35, 2.6], [-1.5, .9, -3.], [-2.4, -.6, -9.], [1.9, 1.5, -12.]].forEach(([x, y, z], i) => sp.set(i, V(x, Y + y, z + k), V(.02, -.04 + .02 * i, 1), 1.4, 14)); sp.flush(); } },
    still: { look: 'dawn', t: 1, setup: (e) => { hero(e, 0, 0, 1, 3); sp.hideAll(); [[-.15, .28, .6], [.9, -.45, 1.4], [-1.7, .8, -3.], [-2.6, -.7, -8.], [2.2, 1.6, -12.]].forEach(([x, y, z], i) => sp.set(i, V(x, Y + y, z), V(.05, -.05 + .02 * i, 1), 1.4, 14)); sp.flush(); }, cam: cam([1.4, .35, 3.7], [-.5, .1, 0], 46) },
    erupt: { look: 'dawn', t: 1, setup: (e) => { volley(e);[.12, .3, .5, .2, .72].forEach((k, i) => sp.eruption(i, V((i - 2) * 34, Y - 30, -70 - (i % 2) * 30), k)); }, cam: cam([0, 8, 30], [0, 2, -70], 50) },
    seq: { look: 'dawn', t: 1, setup: (e) => { hero(e); sp.hideAll(); for (let i = 0; i < 9; i++) { sp.eruption(i, V(-52 + (i % 9) * 13 * 1.0, Y - 24, -50), .03 + i * .11, .55); sp.set(i, V(-52 + i * 13, Y - 16 + i * 6.5, -50), V(.1, 1, .35), 1.3, 40); } sp.flush(); }, cam: cam([0, 4, 22], [0, -6, -50], 60) },
    storm: { look: 'storm', t: 2, setup: (e) => { volley(e);[.15, .35, .55].forEach((k, i) => sp.eruption(i, V((i - 1) * 40, Y - 20, -70), k)); }, cam: cam([0, 8, 30], [0, 6, -70], 50) },
  } };
}
