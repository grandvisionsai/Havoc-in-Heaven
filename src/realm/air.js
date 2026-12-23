// Everything in the realm that is made of water and air: volumetric valley mist with sun shafts, waterfalls, spray, rainbows.
import * as THREE from 'three';
import { FOG } from '../glsl.js';
import { tri } from '../clouds.js';
import { RL } from './shade.js';
import { rng, clamp, lerp } from './util.js';
import { WATER } from './layout.js';
import { faceAt } from './geo.js';

/** GLSL prelude for transparent realm effects (they are drawn after fog and the cloud sea, so they apply both themselves). */
const FXP = /* glsl */`${RL}${FOG} uniform float uMist,cTop,cBase; uniform vec4 uHole; uniform vec2 uRes; uniform sampler2D tLin;
  float seen(vec3 w){ float m=1.; if(uCamPos.y>cBase){ vec3 d=w-uCamPos; for(int i=0;i<2;i++){ float y=i==0?cBase:mix(cBase,cTop,.8); if(y<uCamPos.y&&d.y<0.){ vec3 q=uCamPos+d*((y-uCamPos.y)/d.y); m*=1.-smoothstep(uHole.z-uHole.w*1.2,uHole.z-uHole.w*.1,length(q.xz-uHole.xy)); } } } return m; }`;

export function createAir(engine, U, fxGroup) {
  const hole = engine.mSea.uniforms; const FU = { ...U, uHole: hole.uHole, cTop: hole.cTop, cBase: hole.cBase, uSeed: hole.uSeed, uInvVP: { value: new THREE.Matrix4() }, uCamF: { value: new THREE.Vector3() } };
  const over = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: FU };

  // ---- valley mist: one full-screen march through the lowest 900 m, golden where the sun reaches it, blue where a mountain shades it
  const mist = new THREE.Mesh(tri(), new THREE.ShaderMaterial({ ...over, depthTest: false, vertexShader: 'varying vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: /* glsl */`varying vec2 vUv; uniform mat4 uInvVP; uniform vec3 uCamF; uniform float uSeed; ${FXP}
      float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
      void main(){ vec4 q=uInvVP*vec4(vUv*2.-1.,.5,1.); vec3 rd=normalize(q.xyz/q.w-uCamPos); float lin=textureLod(tLin,vUv,0.).r; float tMax=min(lin/max(dot(rd,uCamF),1e-3),30000.);
        const float Y0=${WATER}.-4., Y1=${WATER}.+1050.; float a=(Y1-uCamPos.y)/rd.y,b=(Y0-uCamPos.y)/rd.y; if(abs(rd.y)<1e-4){ a=uCamPos.y<Y1?0.:1e9; b=1e9; } float t0=max(min(a,b),0.),t1=min(max(a,b),tMax); if(t1<=t0+1.) discard;
        float vis=seen(uCamPos+rd*mix(t0,t1,.5)); if(vis<.004) discard;
        const int NS=20; float jit=fract(ign(gl_FragCoord.xy)+uSeed*.61803399); float len=t1-t0; float T=1.; vec3 L=vec3(0.); float mt=0.,mw=1e-4; float pw=len>3000.?2.1:1.25;
        float c=max(dot(rd,uSunDir),0.); vec3 K=uKeyCol*.3183; vec3 gold=K*(vec3(.36,.31,.24)+vec3(1.05,.74,.42)*(.12+.55*c*c*c*c+.85*pow(c,22.))); vec3 cool=(uMid*vec3(1.5,1.75,1.55)+uZenith*.7+uHorizon*.06)*uSkyGain;
        for(int i=0;i<NS;i++){ float f0=pow((float(i))/float(NS),pw),f1=pow((float(i)+1.)/float(NS),pw); float ds=(f1-f0)*len, t=t0+len*mix(f0,f1,jit); vec3 p=uCamPos+rd*t; float h=(p.y-(${WATER}.))*.001; vec4 m=rmap(p.xz); float im=inMap(p.xz);
          float fl=mix(.05,m.a,im); float r=length(p.xz); vec3 np=vec3(p.x+uTime*5.,p.y*2.1,p.z)*.001; vec4 n=tn(np*.42+vec3(0.,uTime*.0012,0.)); float n2=tn(np*1.7+vec3(uTime*.002,0.,.4)).g; float cov=smoothstep(.44,.80,n.r*.62+n2*.42);
          float outer=smoothstep(5600.,9500.,length(p.xz-vec2(0.,-3300.))); cov=mix(cov,.55+.45*cov,outer); float top=fl*.80+.085+.30*cov*cov+outer*(.16+.26*n.g); float d=cov*smoothstep(top,top*.25-.02,h)*(.55+.9*n2); d+=(.10+.25*outer)*exp(-max(h-fl*.5,0.)*5.5); d*=mix(.12,1.,smoothstep(1000.,2700.,r))*mix(1.,.22,smoothstep(1900.,900.,length((p.xz-vec2(300.,-7100.))*vec2(.85,1.))))*(.10*smoothstep(40.,300.,t)+.90*smoothstep(260.,1900.,t))*uMist;
          float e=exp(-d*ds*.00150); float s=mix(1.,smoothstep(-.03,.07,h-m.g),im); vec3 S=gold*s*(.62+.55*n2)+cool; float w=T*(1.-e); L+=w*S; T*=e; mt+=w*t; mw+=w; }
        float al=1.-T; if(al<.002) discard; vec4 ae=aerial(uCamPos,rd,mt/mw); vec3 col=L*ae.a+ae.rgb*al; float ig=0.; if(uImpact>=0.){ vec3 g=uCamPos+rd*mt/mw; ig=impactGlow(g); col+=vec3(1.,.55,.18)*ig*al*1.6; } gl_FragColor=vec4(col*vis,al*vis); }` }));
  mist.frustumCulled = false; mist.renderOrder = -6; mist.onBeforeRender = () => { FU.uInvVP.value.copy(engine.invVP); FU.uCamF.value.copy(engine.camF); }; fxGroup.add(mist);

  // ---- waterfalls --------------------------------------------------------------------------------------------------------------
  const FP = [], FU2 = [], FA = [], FN = [], FI = [], sprays = []; let seed = 0;
  /** rows: [{c:[x,y,z] per column}] already in world space */
  const ribbon = (cols, rows, at, nrm, w) => { const b = FP.length / 3; let len = 0; let py = null; const sd = (seed++ * .618034) % 1; for (let j = 0; j <= rows; j++) { for (let i = 0; i <= cols; i++) { const q = at(i / cols, j / rows); FP.push(q[0], q[1], q[2]); if (i === 0) { if (py !== null) len += Math.abs(q[1] - py); py = q[1]; } FU2.push(i / cols * 2 - 1, len); FA.push(sd, q[3] || 0, w); FN.push(...nrm); } } const n = (rows + 1) * (cols + 1); for (let k = 0; k < n; k++) FA[(b + k) * 3 + 2] = w; for (let k = b; k < b + n; k++) FL[k] = len; for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { const a = b + j * (cols + 1) + i; FI.push(a, a + 1, a + cols + 1, a + 1, a + cols + 2, a + cols + 1); } return len; };
  const FL = [];
  /** water that follows a crag: it leaps free of overhangs and breaks white on every ledge. pk = {x,y,z,r,h,ry}, (dx,dz) = world direction */
  function cliff(pk, g, dx, dz, y0, y1, width) {
    const l = Math.hypot(dx, dz); dx /= l; dz /= l; const cr = Math.cos(pk.ry), sr = Math.sin(pk.ry), lx = dx * cr - dz * sr, lz = dx * sr + dz * cr; const C = 10, R = 64, rho = [], hit = []; for (let i = 0; i <= C; i++) { const off = (i / C - .5) * width; let r = -1; rho.push([]); hit.push([]); for (let j = 0; j <= R; j++) { const y = lerp(y0, y1, j / R), rb = Math.max(r, pk.r * .3), an = Math.atan2(off, rb), ca = Math.cos(an), sa = Math.sin(an); const f = faceAt(g, lx * ca - lz * sa, lx * sa + lz * ca, y) * pk.r; let k = 0; if (r < 0) r = f - 5; else { r += .9; if (f + 3 > r) { k = f + 3 - r > 24 ? -1 : clamp((f + 3 - r) / 14); r = f + 3; } } rho[i].push(r); hit[i].push(k); } }
    for (let j = 0; j <= R; j++) { const row = rho.map(a => a[j]); for (let i = 0; i <= C; i++) { let a = 0, n = 0; for (let k = -2; k <= 2; k++) if (row[i + k] !== undefined) { a = Math.max(a, row[i + k]); n++; } rho[i][j] = lerp(row[i], a, .7); } }
    const px = -dz, pz = dx; ribbon(C, R, (u, v) => { const i = Math.round(u * C), j = Math.round(v * R), r = rho[i][j], o = (u - .5) * width * (.60 + .55 * Math.min(1, v * 4) + .35 * v); return [pk.x + dx * r + px * o, pk.y + pk.h * lerp(y0, y1, v), pk.z + dz * r + pz * o, hit[i][j]]; }, [dx, .15, dz], width);
    const e = rho[5][R]; sprays.push([pk.x + dx * (e + width * .3), pk.y + pk.h * y1 + width * .25, pk.z + dz * (e + width * .3), width * 1.7, 1]); for (let j = 8; j < R - 4; j++) if (hit[5][j] > .8) { sprays.push([pk.x + dx * (rho[5][j] + 6), pk.y + pk.h * lerp(y0, y1, j / R), pk.z + dz * (rho[5][j] + 6), width * .75, .6]); j += 7; }
  }
  /** a free fall from the rim of a floating island into the depths */
  function free(x, y, z, dx, dz, width, drop, foot = true, lip = 60) { const px = -dz, pz = dx, sw = (seed * .37) % 1 * 6.28; ribbon(8, 46, (u, v) => { const o = (u - .5) * width; if (v < .1) { const q = v / .1, w = .62 + .1 * q; return [x + dx * lip * .10 * (q - 1) + px * o * w, y + lip * (.034 - .036 * q * q), z + dz * lip * .10 * (q - 1) + pz * o * w, 0]; } const t = (v - .1) / .9, w = .72 + .75 * Math.pow(t, .7), r = width * .55 * Math.sqrt(t) + width * .10 * Math.sin(u * 9 + sw) * t, sway = width * .16 * Math.sin(t * 3.1 + sw) * t; return [x + dx * r + px * (o * w + sway), y - lip * .002 - drop * t, z + dz * r + pz * (o * w + sway), 0]; }, [dx, .15, dz], width); if (foot) sprays.push([x + dx * width * .6, y - drop + width * .5, z + dz * width * .6, width * 2.6, 1]); }

  function build() {
    const g = new THREE.BufferGeometry(); const A = (n, a, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, k)); A('position', FP, 3); A('normal', FN, 3); A('uv', FU2, 2); A('fa', FA, 3); A('fl', FL, 1); g.setIndex(FI);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...over, side: THREE.DoubleSide, vertexShader: 'attribute vec3 fa; attribute float fl; varying vec3 vW,vN,vF; varying vec2 vU; varying float vL; void main(){ vU=uv; vF=fa; vL=fl; vN=normal; vW=position; gl_Position=projectionMatrix*viewMatrix*vec4(position,1.); }',
      fragmentShader: /* glsl */`varying vec3 vW,vN,vF; varying vec2 vU; varying float vL; ${FXP} void main(){ float x=vU.x, y=vU.y, v=y/vL, wd=vF.z; float fall=y-uTime*62.*(1.+vF.x*.2); float xm=x*wd*.5;
          float s1=tn(vec3(xm*.0105+vF.x*7.,fall*.00115,vF.x)).r, s2=tn(vec3(xm*.034+vF.x*3.,(y-uTime*80.)*.0032,vF.x+.3)).r, s3=tn(vec3(xm*.10,(y-uTime*96.)*.0085,vF.x+.7)).g; float str=s1*.46+s2*.34+s3*.30;
          float edge=1.-smoothstep(.45,1.,abs(x)+(s1-.5)*1.1+(s3-.5)*.35); float comb=smoothstep(.50,.62,s2*.6+s3*.45); float body=mix(1.,.40+.9*comb,smoothstep(.05,.75,v)); float strand=smoothstep(.36,.62,s2*.55+s3*.45+.22*(1.-v)*(1.-v)); float al=edge*body*(.30+.55*str+.35*strand)*mix(1.,.62,smoothstep(.25,1.,v)); al=mix(al,edge*1.05,max(vF.y,0.)*.7)*smoothstep(-.6,-.05,vF.y); al*=smoothstep(0.,.05,v-.03*s2*(1.-vF.z*.001))*(1.-smoothstep(.62,.985,v)); al=clamp(al,0.,.97)*seen(vW); if(al<.004) discard;
          vec3 V=vW-uCamPos; float dist=length(V); vec3 rd=V/dist; float c=max(dot(rd,uSunDir),0.); float sv=sunVis(vW+vec3(0.,40.,0.)); vec3 K=uKeyCol*.3183; vec3 col=vec3(.72,.98,1.05)*(uMid*1.9+uZenith*.9+uHorizon*.10)*(.35+.95*str)+K*vec3(1.,.86,.66)*sv*(.05+.30*str+.34*comb*(.3+.7*c*c))*(.35+.65*c); col+=K*vec3(1.,.68,.36)*(.02+.30*pow(c,6.))*str; col+=vec3(1.,.55,.18)*impactGlow(vW)*1.4;
          vec4 ae=aerial(uCamPos,rd,dist); col=col*ae.a+ae.rgb; gl_FragColor=vec4(col*al,al); }` })); m.frustumCulled = false; m.renderOrder = -3; fxGroup.add(m);

    const sg = new THREE.InstancedBufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); sg.setIndex([0, 1, 2, 0, 2, 3]); const S = new Float32Array(sprays.length * 5); sprays.forEach((s, i) => S.set(s, i * 5)); const ib = new THREE.InstancedInterleavedBuffer(S, 5); sg.setAttribute('iS', new THREE.InterleavedBufferAttribute(ib, 4, 0)); sg.setAttribute('iK', new THREE.InterleavedBufferAttribute(ib, 1, 4)); sg.instanceCount = sprays.length;
    const sp = new THREE.Mesh(sg, new THREE.ShaderMaterial({ ...over, vertexShader: 'attribute vec4 iS; attribute float iK; varying vec2 vU; varying vec3 vC; varying float vZ,vR,vK; void main(){ vU=position.xy; vC=iS.xyz; vR=iS.w; vK=iK; vec4 v=viewMatrix*vec4(iS.xyz,1.); v.xy+=position.xy*iS.w*vec2(1.35,1.05); v.z+=iS.w*.4; vZ=-v.z; gl_Position=projectionMatrix*v; }',
      fragmentShader: /* glsl */`varying vec2 vU; varying vec3 vC; varying float vZ,vR,vK; ${FXP} void main(){ float r=length(vU*vec2(1.,vU.y<0.?1.25:.95)); vec2 q=vU*.17+vC.xz*.013; vec4 n=tn(vec3(q.x,q.y-uTime*.022,uTime*.012+vR)); float n2=tn(vec3(q*3.1+vec2(0.,-uTime*.05),uTime*.03)).g; float al=smoothstep(.95,.0,r+(n.r-.52)*1.25+(n2-.5)*.4)*.70*vK; float lin=textureLod(tLin,gl_FragCoord.xy/uRes,0.).r; al*=clamp((lin-vZ+vR*.35)/(vR*.9),0.,1.)*smoothstep(30.,260.,vZ)*seen(vC); if(al<.004) discard;
          vec3 V=vC-uCamPos; float dist=length(V); vec3 rd=V/dist; float c=max(dot(rd,uSunDir),0.); vec3 w=vC+vec3(0.,vU.y*vR,0.); float sv=sunVis(w); vec3 K=uKeyCol*.3183; vec3 col=vec3(.85,.96,1.)*(uMid*1.6+uZenith*.6+uHorizon*.10)*(.65+.5*n2)+K*vec3(1.,.86,.66)*sv*(.20+.75*c*c*c)*(.55+.7*n.r); col+=vec3(1.,.55,.18)*impactGlow(vC)*1.2; vec4 ae=aerial(uCamPos,rd,dist); col=col*ae.a+ae.rgb; gl_FragColor=vec4(col*al,al); }` })); sp.frustumCulled = false; sp.renderOrder = -2; fxGroup.add(sp);
  }

  // ---- rainbows: soft spectral arcs hanging in the spray
  function rainbows(L) { const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('iS', new THREE.InstancedBufferAttribute(new Float32Array(L.flat()), 4)); g.setAttribute('iA', new THREE.InstancedBufferAttribute(new Float32Array(L.map((_, i) => i)), 1)); g.instanceCount = L.length;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: FU, vertexShader: 'attribute vec4 iS; attribute float iA; varying vec2 vU; varying vec3 vC; varying float vZ,vR,vI; void main(){ vU=position.xy; vC=iS.xyz; vR=iS.w; vI=iA; vec3 rt=normalize(vec3(viewMatrix[0][0],0.,viewMatrix[2][0])); vec3 w=iS.xyz+rt*position.x*iS.w+vec3(0.,position.y*iS.w,0.); vec4 v=viewMatrix*vec4(w,1.); vZ=-v.z; gl_Position=projectionMatrix*v; }',
      fragmentShader: /* glsl */`varying vec2 vU; varying vec3 vC; varying float vZ,vR,vI; ${FXP} void main(){ float r=length(vU); float t=(r-.74)/.15; float b=smoothstep(0.,.25,t)*smoothstep(1.,.75,t); vec3 sp=clamp(vec3(1.5-abs(t-.86)*4.2,1.5-abs(t-.54)*4.4,1.5-abs(t-.20)*4.2),0.,1.); float n=tn(vec3(vU*.35+vI*.37,uTime*.006)).r; float a=b*smoothstep(-.12,.35,vU.y)*smoothstep(.30,.75,n)*smoothstep(1.,.80,abs(vU.x)); float lin=textureLod(tLin,gl_FragCoord.xy/uRes,0.).r; a*=clamp((lin-vZ)/(vR*.25),0.,1.)*smoothstep(150.,700.,vZ)*seen(vC); vec3 V=vC-uCamPos; float d=length(V); gl_FragColor=vec4(sp*a*.085*uKeyCol*.16*aerial(uCamPos,V/d,d).a,1.); }` })); m.frustumCulled = false; m.renderOrder = -1; fxGroup.add(m); }
  return { cliff, free, build, rainbows, mist, FU };
}
