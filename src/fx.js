// Effects: closed-form GPU particles, CPU-placed sprite batch, shock rings, lightning. All deterministic in time.
import * as THREE from 'three';
import { NOISE } from './glsl.js';

export function rng(seed = 1) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const V3 = THREE.Vector3;
const u = (v) => ({ value: v });
const PREMUL = { transparent: true, depthWrite: false, depthTest: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide, toneMapped: false };

const SHAPES = /* glsl */`
float softPuff(vec2 q,float seed,float t){ float r=length(q); float n=fbm(vec3(q*1.7+seed*17.,seed*9.+t*.25),4); float a=smoothstep(1.,.12,r+ (n-.5)*1.15); return a*a; }
float star(vec2 q){ float a=exp(-abs(q.x)*26.)*exp(-abs(q.y)*3.4)+exp(-abs(q.y)*26.)*exp(-abs(q.x)*3.4); vec2 d=vec2(q.x+q.y,q.x-q.y)*.7071; a+=.35*(exp(-abs(d.x)*34.)*exp(-abs(d.y)*6.5)+exp(-abs(d.y)*34.)*exp(-abs(d.x)*6.5)); float r=length(q); return (a+exp(-r*r*60.)*2.)*smoothstep(1.,.6,r); }
float petal(vec2 q){ q.y+=.12; float w=.52*sqrt(max(0.,1.-q.y*q.y))*(.62+.38*q.y); float notch=.16*smoothstep(.16,0.,abs(q.x)); return step(abs(q.x),w)*step(-.98,q.y)*step(q.y,.96-notch); }
`;

/** mode: 'ambient' | 'burst' | 'slip'  shape: 'ember' | 'petal' | 'mist' | 'streak' */
export class Particles {
  constructor(engine, { count, mode, shape, seed = 1, ...p }) {
    this.engine = engine; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const R = rng(seed), a = new Float32Array(count * 4), b = new Float32Array(count * 4); for (let i = 0; i < count * 4; i++) { a[i] = R(); b[i] = R(); }
    g.setAttribute('sa', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('sb', new THREE.InstancedBufferAttribute(b, 4)); g.instanceCount = count; this.count = count;
    this.U = {
      T: u(0), Tp: u(0), headP: u(new V3()), originP: u(new V3()), uViewC: engine.UV.uViewC, uViewP: engine.UV.uViewP, uLens: engine.UV.uLens, T0: u(0), life: u(3), origin: u(new V3()), dir: u(new V3(0, 1, 0)), spread: u(1), speed: u(20), drag: u(1.2), jets: u(0), arms: u(0), grav: u(-2), swirl: u(1), swirlF: u(.25), box: u(new V3(60, 40, 60)), vel: u(new V3()),
      head: u(new V3()), hv: u(new V3(0, 0, -100)), r0: u(.5), r1: u(14), rk: u(.8), omega: u(3), follow: u(.2), rate: u(1),
      size: u(.06), sizeVar: u(.7), colA: u(new V3(8, 3.2, .7)), colB: u(new V3(3, .6, .06)), alpha: u(1), fadeIn: u(.03), near: u(.25), grow: u(0), axisUp: u(new V3(0, 1, 0)), lit: u(new V3(1, 1, 1)),
      uTime: engine.U.uTime, tLin: engine.U.tLin, uRes: engine.U.uRes, uSunDir: engine.U.uSunDir, uSunCol: engine.U.uSunCol,
    };
    this.set(p);
    const def = { ['M_' + mode.toUpperCase()]: 1, ['S_' + shape.toUpperCase()]: 1 };
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...PREMUL, defines: def, uniforms: this.U,
      vertexShader: /* glsl */`attribute vec4 sa,sb; varying vec2 q; varying vec4 vC; varying float vS,vZ,vN,vL; ${NOISE}
        uniform mat4 uViewC,uViewP; uniform vec4 uLens; uniform vec3 headP,originP; uniform float Tp; uniform float T,T0,life,spread,speed,drag,jets,arms,grav,swirl,swirlF,r0,r1,rk,omega,follow,rate,size,sizeVar,alpha,fadeIn,near,grow; uniform vec3 origin,dir,box,vel,head,hv,colA,colB,axisUp,lit,uSunDir,uSunCol;
        vec3 curl(vec3 p){ return vec3(vnoise(p)-.5,vnoise(p.yzx+31.4)-.5,vnoise(p.zxy+77.7)-.5)*2.; }
        mat3 rot(vec3 a,float g){ a=normalize(a); float s=sin(g),c=cos(g),o=1.-c; return mat3(o*a.x*a.x+c,o*a.x*a.y+a.z*s,o*a.z*a.x-a.y*s,o*a.x*a.y-a.z*s,o*a.y*a.y+c,o*a.y*a.z+a.x*s,o*a.z*a.x+a.y*s,o*a.y*a.z-a.x*s,o*a.z*a.z+c); }
        vec3 place(float T,vec3 head,vec3 origin,inout float a,inout float sz,inout float hot){ vec3 p=vec3(0.);
        #ifdef M_AMBIENT
          vec3 b=sa.xyz*box+vel*T*(.75+.5*sb.z); vec3 c=origin; p=c+mod(b-c,box)-box*.5; p+=curl(p*swirlF+T*.4)*swirl; vec3 e=abs(p-c)/(box*.5); a*=smoothstep(1.,.72,max(e.x,max(e.y,e.z)));
        #endif
        #ifdef M_BURST
          float ag=(T-T0)-sa.w*fadeIn*4.; float L=life*(.45+.55*sb.w); float k=clamp(ag/L,0.,1.); a*=step(0.,ag)*step(ag,L);
          float z=sa.x*2.-1.,f=sa.y*6.2831853; vec3 d=vec3(sqrt(1.-z*z)*cos(f),z,sqrt(1.-z*z)*sin(f)); d=normalize(mix(normalize(dir),d,spread)); float js=1.; if(jets>0.){ float ji=floor(sb.z*jets*.999); vec3 jh=fract(sin(vec3(ji*12.9+1.,ji*78.2+2.,ji*37.7+3.))*43758.5453); float jz=jh.x*2.-1.,jf=jh.y*6.2831853; vec3 jd=normalize(mix(normalize(dir),vec3(sqrt(1.-jz*jz)*cos(jf),jz,sqrt(1.-jz*jz)*sin(jf)),spread)); d=normalize(mix(d,jd,.45+.5*sb.x)); js=.35+1.1*jh.z*jh.z; }
          float lob=vnoise(d*2.4+T0*1.3)*.62+vnoise(d*6.3+T0*2.1)*.38; float sp=speed*js*(.18+2.5*lob*lob)*(.05-.44*log(1.-.985*sa.z)); float tt=max(ag,0.);
          p=origin+d*sp*(1.-exp(-drag*tt))/drag+vec3(0.,grav*tt*tt*.5,0.)+vel*tt; p+=curl(p*swirlF+sa.xyz*3.+T*.3)*swirl*min(tt,3.); a*=smoothstep(1.,.45,k)*smoothstep(0.,fadeIn,ag); hot=1.-k; sz*=1.+grow*k;
        #endif
        #ifdef M_SLIP
          float L=life*(.35+.65*sb.w); float cyc=T*rate/L+sa.x; float ag=fract(cyc)*L/rate; float born=T-ag; float k=ag*rate/L; a*=step(T0,born);
          vec3 ax=normalize(hv); vec3 e1=normalize(cross(ax,abs(ax.y)>.9?vec3(1.,0.,0.):vec3(0.,1.,0.))),e2=cross(e1,ax); float rr=(r0+r1*(1.-exp(-ag*rk)))*(.16-.40*log(1.-.97*sa.z)); float an=sa.y; if(arms>0.){ float ar=floor(sa.y*arms); float w=fract(sa.y*arms)-.5; an=(ar+.5+sign(w)*pow(abs(w)*2.,2.2)*.62)/arms; float bn=vnoise(vec3(born*2.6,ar*7.3,3.)); rr*=.35+1.15*bn; }
          float th=an*6.2831853+omega*ag*(1.4-.6*sa.z)*(1.+.8*exp(-ag*2.))+(arms>0.?born*1.7:0.);
          p=head-hv*ag*(1.-follow*(1.-exp(-ag*1.5))/max(ag*1.5,.001)*min(ag,1.))+(e1*cos(th)+e2*sin(th))*rr; p.y+=grav*ag*ag*.5; p+=curl(p*swirlF+T*.25)*swirl*smoothstep(0.,1.2,ag); a*=smoothstep(0.,fadeIn,ag)*smoothstep(1.,.6,k); hot=1.-k*.8; sz*=1.+grow*k;
        #endif
          return p; }
        void main(){ q=position.xy; vS=sb.x; vL=0.; float sz=size*mix(1.-sizeVar,1.+sizeVar,sb.y*sb.y); float a=1.; float hot=1.; float sz0=sz; vec3 p=place(T,head,origin,a,sz,hot);
          vec4 mv=viewMatrix*vec4(p,1.); vZ=-mv.z; a*=smoothstep(near*.5,near*1.6,vZ);
          vec3 col=mix(colB,colA,pow(clamp(hot,0.,1.),1.4));
        #ifdef S_EMBER
          float fl=.55+.45*sin(T*(17.+sb.x*31.)+sb.y*40.); col*=fl*(.35+1.3*sb.z*sb.z); float a2=1.,h2=1.,s2=sz0; vec3 pp=place(Tp,headP,originP,a2,s2,h2); vec3 vc=(uViewC*vec4(p,1.)).xyz,vp=(uViewP*vec4(pp,1.)).xyz; vec2 dd=vec2(0.); if(vc.z<-.05&&vp.z<-.05) dd=(vc.xy/-vc.z-vp.xy/-vp.z)*vZ; float dl=length(dd); if(uLens.z>1.5){ if(uLens.w>.5||dl>vZ*.35||a2<=0.) a=0.; a*=uLens.z/(uLens.z-1.); } else dl=0.;
          float coc=uLens.x*abs(vZ-uLens.y)/uLens.y*1.9/sqrt(uLens.z); float sw=sqrt(sz*sz+coc*coc); a*=sz*sz/(sw*sw); sz=sw;
          vec2 di=dl>1e-6?dd/dl:vec2(1.,0.); vL=max(dl/sz,.02); float al=mix(-dl-sz,sz,q.x*.5+.5); mv.xy+=di*al+vec2(-di.y,di.x)*q.y*sz; q=vec2(al/sz,q.y); a*=1.45/vL;
        #endif
        #ifdef S_STREAK
          vec3 wv=(viewMatrix*vec4(normalize(vel+hv*.0001),0.)).xyz; vec2 sd=normalize(wv.xy+1e-5); mv.xy+=sd*q.y*sz*18.+vec2(-sd.y,sd.x)*q.x*sz*.35;
        #endif
        #ifdef S_MIST
          float ra=sb.x*6.28+T*(sb.y-.5)*.8; mv.xy+=mat2(cos(ra),sin(ra),-sin(ra),cos(ra))*q*sz; a*=smoothstep(sz*.15,sz*1.1,vZ);
        #endif
        #ifdef S_PETAL
          float a2=1.,h2=1.,s2=sz0; vec3 pp=place(Tp,headP,originP,a2,s2,h2); vec3 vc=(uViewC*vec4(p,1.)).xyz,vp=(uViewP*vec4(pp,1.)).xyz; vec2 dd=vec2(0.); if(vc.z<-.05&&vp.z<-.05) dd=(vc.xy/-vc.z-vp.xy/-vp.z)*vZ; float dl=length(dd); if(dl>vZ*.35||a2<=0.) dl=0.;
          mat3 R=rot(sb.xyz-.5,T*(3.+7.*sb.w)+sb.x*30.); vec3 l=vec3(q.x,q.y,(q.x*q.x*.45-q.y*q.y*.22)); vec3 n=R*normalize(vec3(-q.x*.9,q.y*.44,1.));
          if(dl>sz*.45){ vec2 di=dd/dl; vL=dl/sz; float pw=.62; float al=mix(-dl-sz*pw,sz*pw,q.x*.5+.5); mv.xy+=di*al+vec2(-di.y,di.x)*q.y*sz*pw; q=vec2(al/(sz*pw),q.y); vL/=pw; a*=1.25/(1.+.62*vL); } else mv=viewMatrix*vec4(p+R*l*sz,1.); float nd=dot(n,uSunDir); col=mix(colA,colB,sb.z)*(lit+uSunCol*(.30*abs(nd)+.16*max(-nd,0.)+.05)); col*=.75+.25*q.y;
        #endif
          vC=vec4(col,a*alpha); vN=sa.w; gl_Position=projectionMatrix*mv; if(a*alpha<=.0005) gl_Position=vec4(2.,2.,2.,1.); }`,
      fragmentShader: /* glsl */`varying vec2 q; varying vec4 vC; varying float vS,vZ,vN,vL; uniform sampler2D tLin; uniform vec2 uRes; uniform float T; ${NOISE}${SHAPES}
        void main(){ float a=vC.a; vec3 c=vC.rgb; float l=texture2D(tLin,gl_FragCoord.xy/uRes).r;
        #ifdef S_EMBER
          float g=(smoothstep(-1.,1.,q.x+vL)-smoothstep(-1.,1.,q.x))*(exp(-q.y*q.y*6.)-exp(-6.)); if(g<=0.) discard; gl_FragColor=vec4(c*g*a*1.6,0.);
        #endif
        #ifdef S_STREAK
          float g=(1.-q.y*q.y)*max(0.,1.-abs(q.x)); gl_FragColor=vec4(c*g*g*a,0.);
        #endif
        #ifdef S_MIST
          float m=softPuff(q,vS,T)*a*smoothstep(0.,3.,l-vZ); if(m<.002) discard; gl_FragColor=vec4(c*m,m);
        #endif
        #ifdef S_PETAL
          if(vL>0.){ float ex=q.x>0.?q.x:min(q.x+vL,0.); float g=smoothstep(1.,.25,ex*ex+q.y*q.y)*min(a,1.); if(g<.003) discard; gl_FragColor=vec4(c*g,g); return; }
          if(petal(q)<.5||a<.02) discard; float vein=.88+.12*smoothstep(.0,.06,abs(q.x)); gl_FragColor=vec4(c*vein*a,a);
        #endif
        }` }));
    this.mesh.frustumCulled = false; this.mesh.visible = false; engine.fx.add(this.mesh); if (shape === 'mist') this.mesh.renderOrder = 1; if (shape === 'ember') this.mesh.renderOrder = 3; if (shape === 'petal') this.mesh.renderOrder = 2;
  }
  set(p) { const sub = this.engine.subI > 0; if (p.T !== undefined) this.U.Tp.value = sub ? this.U.T.value : p.T; if (p.head) this.U.headP.value.copy(sub ? this.U.head.value : p.head); if (p.origin) this.U.originP.value.copy(sub ? this.U.origin.value : p.origin);
    for (const k in p) { const t = this.U[k]; if (!t) throw new Error('particle param ' + k); if (t.value && t.value.copy) t.value.copy(p[k]); else t.value = p[k]; } return this; }
  show(v) { this.mesh.visible = v; return this; }
}

/** CPU-placed sprites. type: 0 puff (alpha lit), 1 glow (additive), 2 star flare, 3 ring, 4 golden smoke with glow core */
export class Sprites {
  constructor(engine, max = 1500) {
    this.max = max; this.n = 0; const g = this.g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.a = new Float32Array(max * 4); this.b = new Float32Array(max * 4); this.c = new Float32Array(max * 4);
    for (const [k, arr] of [['ia', this.a], ['ib', this.b], ['ic', this.c]]) { const at = new THREE.InstancedBufferAttribute(arr, 4); at.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, at); }
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...PREMUL, uniforms: { uTime: engine.U.uTime, tLin: engine.U.tLin, uRes: engine.U.uRes },
      vertexShader: `attribute vec4 ia,ib,ic; varying vec2 q; varying vec4 vC; varying vec3 vM; varying float vZ; void main(){ q=position.xy; vC=ib; vM=ic.xyz; vec4 mv=viewMatrix*vec4(ia.xyz,1.); float r=ic.x; mv.xy+=mat2(cos(r),sin(r),-sin(r),cos(r))*q*ia.w*vec2(ic.w,1.); vZ=-mv.z; gl_Position=projectionMatrix*mv; }`,
      fragmentShader: `varying vec2 q; varying vec4 vC; varying vec3 vM; varying float vZ; uniform sampler2D tLin; uniform vec2 uRes; uniform float uTime; ${NOISE}${SHAPES}
        void main(){ float l=texture2D(tLin,gl_FragCoord.xy/uRes).r; float sf=smoothstep(0.,max(vZ*.004,.4),l-vZ); int ty=int(vM.z+.5); vec3 c=vC.rgb; float a=vC.a; float r=length(q); vec4 o=vec4(0.);
          if(ty==0){ float m=softPuff(q,vM.y,uTime)*a*sf; o=vec4(c*m*(.75+.5*q.y),m); }
          else if(ty==1){ float m=max(0.,exp(-r*r*5.)-.0067)*a; o=vec4(c*m*mix(.35,1.,sf),0.); }
          else if(ty==2){ o=vec4(c*star(q)*a,0.); }
          else if(ty==3){ float w=.035+.05*(1.-a); float m=exp(-pow((r-.86)/w,2.))*a; o=vec4(c*m,0.); }
          else { float m=softPuff(q,vM.y,uTime)*a*sf; float n=fbm(vec3(q*2.4+vM.y*31.,uTime*.4),3); o=vec4(c*m*(.45+1.5*n*n+1.1*exp(-r*r*6.)),m*.55); }
          if(o.r+o.g+o.b+o.a<.0008) discard; gl_FragColor=o; }` }));
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 4; engine.fx.add(this.mesh);
  }
  begin() { this.n = 0; }
  add(type, x, y, z, size, r, g, b, alpha, { rot = 0, seed = 0, stretch = 1 } = {}) { if (this.n >= this.max || alpha <= .001) return; const i = this.n++ * 4; const { a, b: B, c } = this; a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = size; B[i] = r; B[i + 1] = g; B[i + 2] = b; B[i + 3] = alpha; c[i] = rot; c[i + 1] = seed; c[i + 2] = type; c[i + 3] = stretch; }
  end() { this.g.instanceCount = this.n; this.mesh.visible = this.n > 0; for (const k of ['ia', 'ib', 'ic']) { const at = this.g.attributes[k]; at.clearUpdateRanges(); at.addUpdateRange(0, this.n * 4); at.needsUpdate = true; } }
}

/** Expanding energy curtain ring (open cylinder) – used for the cloud-parting wave, kicks and staff surges. */
export class ShockRing {
  constructor(engine) {
    this.U = { R: u(1), H: u(1), al: u(0), col: u(new V3(6, 3, .8)), uTime: engine.U.uTime, tLin: engine.U.tLin, uRes: engine.U.uRes, nf: u(60) };
    const g = new THREE.CylinderGeometry(1, 1, 1, 256, 12, true);
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...PREMUL, uniforms: this.U, vertexShader: `uniform float R,H; varying vec2 vU; varying float vZ; void main(){ vU=vec2(uv.x,position.y+.5); vec3 p=vec3(position.x*R*(1.+.10*vU.y*vU.y),(position.y+.5)*H,position.z*R*(1.+.10*vU.y*vU.y)); vec4 mv=modelViewMatrix*vec4(p,1.); vZ=-mv.z; gl_Position=projectionMatrix*mv; }`,
      fragmentShader: `varying vec2 vU; varying float vZ; uniform float al,uTime,nf; uniform vec3 col; uniform sampler2D tLin; uniform vec2 uRes; ${NOISE} void main(){ float an=vU.x*6.2831853; vec2 c=vec2(cos(an),sin(an)); float n=fbm(vec3(c*nf*.12,vU.y*1.5-uTime*1.5),4); float st=pow(fbm(vec3(c*nf,vU.y*.6-uTime*.9),3),2.)*2.2; float v=pow(1.-vU.y,2.2)*smoothstep(0.,.03,vU.y); float base=exp(-vU.y*18.)*1.6; float l=texture2D(tLin,gl_FragCoord.xy/uRes).r; float sf=smoothstep(0.,vZ*.01,l-vZ); gl_FragColor=vec4(col*(v*st*(.4+n)+base*(.6+.6*n))*al*sf,0.); }` }));
    this.mesh.frustumCulled = false; this.mesh.visible = false; this.mesh.renderOrder = 2; engine.fx.add(this.mesh);
  }
  set({ pos, quat, R, H, alpha, col, nf }) { const m = this.mesh; m.visible = alpha > .001; if (pos) m.position.copy(pos); if (quat) m.quaternion.copy(quat); else m.quaternion.identity(); this.U.R.value = R; this.U.H.value = H; this.U.al.value = alpha; if (col) this.U.col.value.copy(col); if (nf) this.U.nf.value = nf; }
}

/** Branching lightning bolts, camera-facing. */
export class Bolts {
  constructor(engine, max = 6) {
    this.items = []; for (let i = 0; i < max; i++) { const g = new THREE.BufferGeometry(); const N = 9 * 48; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3)); g.setAttribute('tan', new THREE.BufferAttribute(new Float32Array(N * 2 * 3), 3)); g.setAttribute('sd', new THREE.BufferAttribute(new Float32Array(N * 2 * 2), 2)); const idx = []; for (let b = 0; b < 9; b++) for (let k = 0; k < 47; k++) { const o = (b * 48 + k) * 2; idx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2); } g.setIndex(idx);
      const U = { w: u(1), al: u(0), col: u(new V3(8, 9, 14)) }; const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...PREMUL, uniforms: U, vertexShader: `attribute vec3 tan; attribute vec2 sd; uniform float w; varying vec2 v; void main(){ v=sd; vec4 mv=viewMatrix*vec4(position,1.); vec3 t=normalize((viewMatrix*vec4(tan,0.)).xyz); vec3 s=normalize(cross(t,mv.xyz)); mv.xyz+=s*sd.x*w*sd.y; gl_Position=projectionMatrix*mv; }`, fragmentShader: `varying vec2 v; uniform float al; uniform vec3 col; void main(){ float x=abs(v.x); float g=exp(-x*x*90.)*5.+exp(-x*5.)*.55*(1.-x); gl_FragColor=vec4(col*g*al*min(v.y*1.4,1.),0.); }` })); m.frustumCulled = false; m.visible = false; m.renderOrder = 1; engine.fx.add(m); this.items.push({ m, g, U, key: '' }); }
  }
  hideAll() { for (const b of this.items) b.m.visible = false; }
  strike(i, a, b, width, alpha, seed) {
    const it = this.items[i]; it.m.visible = alpha > .003; if (!it.m.visible) return; it.U.w.value = width; it.U.al.value = alpha; const key = [a.x, a.y, a.z, b.x, b.y, b.z, seed].map(x => x.toFixed(1)).join(); if (key === it.key) return; it.key = key;
    const R = rng(seed * 7919 + 13); const P = it.g.attributes.position.array, T = it.g.attributes.tan.array, S = it.g.attributes.sd.array; const len = a.distanceTo(b);
    const path = (p, q, amp) => { let pts = [p.clone(), q.clone()]; let A = amp; while (pts.length < 48) { const o = [pts[0]]; for (let k = 1; k < pts.length; k++) { const m = pts[k - 1].clone().lerp(pts[k], .5); m.x += (R() - .5) * A; m.y += (R() - .5) * A * .5; m.z += (R() - .5) * A; o.push(m, pts[k]); } pts = o; A *= .54; } return pts.slice(0, 48); };
    const main = path(a, b, len * .22); for (let br = 0; br < 9; br++) { let pts, w0 = 1; if (br === 0) pts = main; else { const k = 4 + Math.floor(R() * 38); const s = main[k]; const d = b.clone().sub(a).normalize().add(new V3((R() - .5) * 1.8, (R() - .5) * .8, (R() - .5) * 1.8)).normalize(); pts = path(s, s.clone().addScaledVector(d, len * (.12 + .3 * R())), len * .07); w0 = .5; }
      for (let k = 0; k < 48; k++) { const p = pts[k], n = pts[Math.min(k + 1, 47)], m = pts[Math.max(k - 1, 0)]; const o = (br * 48 + k) * 2; for (let s = 0; s < 2; s++) { P[(o + s) * 3] = p.x; P[(o + s) * 3 + 1] = p.y; P[(o + s) * 3 + 2] = p.z; T[(o + s) * 3] = n.x - m.x; T[(o + s) * 3 + 1] = n.y - m.y; T[(o + s) * 3 + 2] = n.z - m.z; S[(o + s) * 2] = s ? 1 : -1; S[(o + s) * 2 + 1] = w0 * (br === 0 ? 1 - .45 * k / 47 : 1 - k / 47); } } }
    for (const k of ['position', 'tan', 'sd']) it.g.attributes[k].needsUpdate = true;
  }
}
