// Giant materials: luminous emerald jade, bright engraved gold, ivory jade hair, celestial silk, the engraved blade, energy.
// He is lit like an actor: a cool-white key from the left (own shadow map), warm light of heaven's gate from the right, clouds from below,
// a painted studio reflection for metal and polish, and most of the air between him and the lens is taken back out (gPost).
import * as THREE from 'three';
import { proc as proc0 } from '../materials.js';
import { NOISE, SKY, FOG } from '../glsl.js';
import { HS } from './sculpt.js';

const c3 = (r, g, b) => new THREE.Color().setRGB(r, g, b);
export const KEYD = new THREE.Vector3(-.56, .60, .57).normalize();

const SH = ' { float hz=gHaze(), dz=fract(hash12(gl_FragCoord.xy+.5)+gSeed*.61803399); if(hz<dz*.98+.01) discard; }';
export function makeMaterials(engine) {
  const proc = (p, inj) => { const m = proc0(p, { ...inj, color: (inj.color || '') + SH }), f = m.onBeforeCompile; m.onBeforeCompile = (s) => { f(s); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'outgoingLight=gPost(outgoingLight);\n#include <opaque_fragment>'); }; return m; };
  const sea = engine.mSea.uniforms; const u = (v) => ({ value: v }), v3 = (x, y, z) => new THREE.Vector3(x, y, z), v4 = (x, y, z, w) => new THREE.Vector4(x, y, z, w);
  const U = {
    gKeyD: u(KEYD), gKey: u(v3(1.0, .98, .90).multiplyScalar(2.0)),
    gFillD: u(v3(.80, .10, .60).normalize()), gFill: u(v3(1.6, .78, .32).multiplyScalar(.42)),
    gUndD: u(v3(.15, -.78, .60).normalize()), gUnd: u(v3(.50, .46, .85).multiplyScalar(.26)),
    gHalo: u(v4(0, 2200, -5800, 900)), gHaloC: u(v3(3.2, 1.7, .62)),
    gBlade: u(v4(0, 0, 0, 500)), gBladeC: u(v3(0, 0, 0)),
    gCrack: u(0), gEyes: u(1), gT: u(0), gFlash: u(1), uPL: sea.uPL, uPLc: sea.uPLc, gSunL: engine.U.uSunDir, gSeed: sea.uSeed,
    gFogD: engine.U.uFogDen, gFogH: engine.U.uFogH, gFogB: engine.U.uFogBase, gFogC: engine.U.uFogCol, gFogS: engine.U.uFogSun,
    // face rig: [0] = his +X side, [1] = his −X side (rig space, before mirroring)
    fB: u([v4(0, 0, 0, 0), v4(0, 0, 0, 0)]), fE: u([v4(0, 0, 0, 0), v4(0, 0, 0, 0)]), fM: u([v4(0, 0, 0, 0), v4(0, 0, 0, 0)]), fS: u([v4(0, 0, 0, 0), v4(0, 0, 0, 0)]), fP: u(v4(.05, .22, 0, 0)),
    gLag: u(v3(0, 0, 0)), gBLag: u(v3(0, 0, 0)), gTLag: u(v3(0, 0, 0)), gHeat: u(0), gHead: u(v3(0, 2230, -5300)),
  };
  const LIGHT = /* glsl */`
    varying vec3 vC; float gMouth=0.;
    uniform vec3 gKeyD,gKey,gFillD,gFill,gUndD,gUnd,gHaloC,gBladeC,gSunL,gFogC,gFogS,gHead; uniform vec4 gHalo,gBlade; uniform float gCrack,gEyes,gT,gFlash,gSeed,gFogD,gFogH,gFogB,gHeat; uniform vec4 uPL[6]; uniform vec3 uPLc[6];
    // shadow of the giant's own key light (second, black directional light)
    #define KEYSH() keySh_
    float lam(vec3 N,vec3 L,float w){ float d=max((dot(N,L)+w)/(1.+w),0.); return mix(d,d*d,w); }
    float spc(vec3 N,vec3 V,vec3 L,float r){ vec3 h=normalize(L+V); float a=max(r*r,.03); float n=min(2./(a*a)-2.,900.); return min((n+4.)*.045*pow(max(dot(N,h),0.),n),9.)*smoothstep(-.05,.25,dot(N,L)); }
    // D = diffuse light arriving, S = highlight energy
    float gSpot(){ vec3 d=(vWP-gHead)*vec3(1.,1.,.55); d.y*=d.y<0.?1.:.6; return mix(.26,1.,exp(-dot(d,d)/2.7e6)); }
    void gLit(vec3 N,vec3 V,float r,float ao,float sh,float wrap,out vec3 D,out vec3 S){ float sp=gSpot();
      D=gKey*sp*lam(N,gKeyD,wrap)*mix(.13,1.,sh)*mix(.45,1.,ao); S=gKey*sp*spc(N,V,gKeyD,r)*sh;
      D+=(gFill*lam(N,gFillD,wrap)+gUnd*lam(N,gUndD,.4)+vec3(.030,.055,.095)*(.6+.4*N.y))*ao; S+=gFill*spc(N,V,gFillD,r)*ao;
      { vec3 d=gHalo.xyz-vWP; float q=dot(d,d)/(gHalo.w*gHalo.w); vec3 c=gHaloC/(1.+q*3.),L=normalize(d); D+=c*lam(N,L,wrap)*ao; S+=c*spc(N,V,L,r)*ao; }
      { vec3 d=gBlade.xyz-vWP; float q=dot(d,d)/(gBlade.w*gBlade.w); vec3 c=gBladeC/(1.+q*3.),L=normalize(d); D+=c*lam(N,L,wrap)*ao; S+=c*spc(N,V,L,r)*ao; }
      for(int k=0;k<6;k++){ vec3 lc=uPLc[k]; if(lc.x+lc.y+lc.z<=.001) continue; vec3 d=uPL[k].xyz-vWP; float q=dot(d,d)/(uPL[k].w*uPL[k].w); lc*=1.1*gFlash/(1.+q*2.+q*q*.6); vec3 L=normalize(d); D+=lc*lam(N,L,wrap)*ao; S+=lc*spc(N,V,L,r)*ao; } }
    // painted studio for polished things: ink sky, cloud light below, the burning slit behind him, one big soft box, one warm strip from heaven's gate
    vec3 gEnv(vec3 R,float r){ float y=R.y; float sp=gSpot(); vec3 c=mix(vec3(.15,.085,.075),vec3(.016,.026,.052),smoothstep(-.55,.0,y)); c=mix(c,vec3(.085,.14,.25),smoothstep(.25,.95,y));
      float s=max(dot(R,gSunL)*.5+.5,0.); c+=vec3(3.0,1.35,.42)*pow(s,7.)*exp(-abs(y-.08)*2.6);
      float w=.07+.42*r; c+=gKey*sp*.95*smoothstep(.82-w,.82+w*.5,dot(R,gKeyD)); c+=vec3(1.9,.92,.36)*(.35+.65*sp)*smoothstep(.84-w,.88+w*.4,dot(R,vec3(.913,.12,.39))); return c; }
    vec3 wN(vec3 n){ return normalize((vec4(n,0.)*viewMatrix).xyz); }
    float gHaze(){ if(vWP.y>900.&&vWP.z<-4400.) return 1.; float n=fbm(vWP*.0042+vec3(0.,-gT*.03,gT*.02),4); return smoothstep(40.,560.,vWP.y+420.*(n-.5)); }
    // take most of the haze between him and the lens back out: he must read through a storm
    vec3 gPost(vec3 c){ vec3 rv=vWP-cameraPosition; float l=length(rv); vec3 rd=rv/l; float k=1./gFogH,y0=(cameraPosition.y-gFogB)*k,dy=rd.y*k; float f=abs(dy*l)<1e-3?exp(-max(y0,-4.))*l:exp(-max(y0,-4.))*(1.-exp(-clamp(dy*l,-12.,12.)))/dy; float T=max(exp(-max(f,0.)*gFogD),.30);
      float s=max(dot(rd,gSunL),0.); vec3 ins=mix(gFogC,gFogS,pow(s,3.)*.75+pow(s,24.)*.25)*(1.-T); float hem=smoothstep(380.,1000.,vWP.y); return mix(c,max(c-ins*.62,c*.12)/T,hem); }
    float aa(float w){ return clamp(1.-w*1.6,0.,1.); }
    vec2 pl(vec3 p){ vec3 a=abs(vON); return a.z>=a.x&&a.z>=a.y*.8? p.xy : (a.x>=a.y? p.zy+7.3 : p.xz+3.1); }
    // engraved cloud scroll: spiral cells joined by flowing lines. returns 0..1 groove mask
    float scroll(vec2 q){ vec2 w=vec2(vnoise2(q*.5+3.),vnoise2(q*.5+19.))-.5; q+=w*.7; float row=floor(q.y); q.x+=mod(row,2.)*.5; vec2 id=floor(q); vec2 f=fract(q)-.5; float s=hash12(id)>.5?1.:-1.; f.x*=s; float r=length(f*vec2(1.,1.15)); float th=atan(f.y,f.x); float sp=abs(fract(th/6.2831853+r*3.1)-.5)*2.; float a=smoothstep(.62,.92,sp)*smoothstep(.52,.44,r); float e=smoothstep(.09,.03,abs(r-.47)); return max(a,e); }
    float glyph(vec2 q){ vec2 id=floor(q); vec2 f=fract(q); if(f.x<.12||f.x>.88||f.y<.08||f.y>.92) return 0.; f=(f-vec2(.12,.08))/vec2(.76,.84); float g=0.; for(int i=0;i<4;i++){ float h=hash12(id*1.7+float(i)*3.1); float y=(float(i)+.5)/4.; float x0=h*.35,x1=1.-hash12(id+float(i)*7.7)*.35; g=max(g,step(x0,f.x)*step(f.x,x1)*smoothstep(.075,.045,abs(f.y-y))*step(.18,h)); } for(int i=0;i<2;i++){ float h=hash12(id*2.3+float(i)*5.3); float x=.2+.6*h; g=max(g,smoothstep(.07,.04,abs(f.x-x))*step(h*.3,f.y)); } return g; }
    float crackF(vec3 p){ vec3 w=vec3(vnoise(p*1.7),vnoise(p*1.7+11.),vnoise(p*1.7+23.))-.5; p+=w*.9; vec2 v=voro(p*.40); float m=smoothstep(.50,.62,vnoise(p*.42+5.)); return (v.y-v.x)/max(m,.02)+.5*smoothstep(.30,.05,m); }
  `;
  const KEYS = `float keySh_=1.;\n#if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 1\n if(receiveShadow) keySh_=getShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,1.,directionalLightShadows[1].shadowBias,directionalLightShadows[1].shadowRadius,vDirectionalShadowCoord[1]);\n#endif\n`;
  const VP = 'attribute vec3 color; varying vec3 vC;', VV = 'vC=color;';

  // ---- face rig: a handful of soft handles that push brows, lids, lips and moustache in head units ----
  const FACEP = /* glsl */`uniform vec4 fB[2],fE[2],fM[2],fS[2];
    void hd(inout vec3 D,inout vec3 G,vec3 p,vec3 n,vec3 c,vec3 ir,vec3 d){ vec3 q=(p-c)*ir; float w=exp(-dot(q,q)); D+=w*d; G-=2.*q*ir*w*dot(d,n); }
    void faceWarp(inout vec3 p,inout vec3 n,float hair){ float s=p.x<0.?-1.:1.,k=smoothstep(-.14,.14,p.x); vec4 B=mix(fB[1],fB[0],k),E=mix(fE[1],fE[0],k),M=mix(fM[1],fM[0],k),Sx=mix(fS[1],fS[0],k); vec3 a=vec3(abs(p.x),p.yz),m=vec3(n.x*s,n.yz),D=vec3(0.),G=vec3(0.);
      if(hair<.5){ vec3 v=a-vec3(.375,.075,.735); float r=length(v),wr=1.-smoothstep(.285,.38,r); if(wr>0.){ float ph=atan(v.y,v.z),mid=-.015+.22*v.x-.47*v.x*v.x,co=smoothstep(-.155,-.05,v.x)*(1.-smoothstep(.11,.236,v.x)); float an=v.y>mid?E.x*(1.-smoothstep(.10,1.15,ph)):-E.y*(1.-smoothstep(.12,1.0,-ph)); an*=wr*co; float ca=cos(an),sa=sin(an); a.yz=vec2(.075,.735)+vec2(v.y*ca+v.z*sa,v.z*ca-v.y*sa); m.yz=vec2(m.y*ca+m.z*sa,m.z*ca-m.y*sa); } }
      vec3 a0=a; hd(D,G,a0,m,vec3(.15,.27,1.10),vec3(4.6,5.2,2.6),vec3(B.z,B.x,B.w)); hd(D,G,a0,m,vec3(.56,.42,.92),vec3(3.6,4.4,2.2),vec3(0.,B.y,0.));
      hd(D,G,a0,m,vec3(.50,-.60,.92),vec3(4.4,4.4,3.),vec3(M.x,M.y,0.)); hd(D,G,a0,m,vec3(.24,-.31,1.12),vec3(5.,6.,3.2),vec3(0.,M.z,M.z*.3)); hd(D,G,a0,m,vec3(.56,-.16,.82),vec3(4.,5.,3.),vec3(0.,M.w*.6,M.w));
      if(hair>.5) hd(D,G,a0,m,vec3(.86,-1.15,1.16),vec3(1.9,1.5,2.),Sx.xyz);
      a+=D; m=normalize(m-G); p=vec3(a.x*s,a.yz); n=vec3(m.x*s,m.yz); }`;
  const FACEV = (hu, hair) => `{ vec3 fp=position*${(1 / hu).toFixed(6)},fn=normal; faceWarp(fp,fn,${hair}.); transformed=fp*${hu.toFixed(4)}; vNormal=normalize(normalMatrix*fn); }`;

  // ---- JADE: deep emerald, cloudy celadon, white veins; light sinks in, turns green and comes out again ----
  const JCOL = (face) => /* glsl */`
    vec3 p=vOP*${face ? '1.55' : '1.'}; float w1=fbm(p*.55+2.,3); float n=fbm(p*vec3(.85,.50,.85)+w1*2.2,4);
    vec3 c=mix(vec3(.002,.060,.030),vec3(.006,.165,.078),smoothstep(.28,.52,n)); c=mix(c,vec3(.050,.360,.165),smoothstep(.54,.80,n));
    float v=abs(fbm(p*1.05+w1*1.9+31.,4)-.5); c=mix(c,vec3(.34,.66,.40),${face ? '.22' : '.45'}*smoothstep(.022,.0,v));
    float ao=vC.r; c*=mix(vec3(.30,.50,.52),vec3(1.),smoothstep(.0,.85,ao)); c*=mix(.62,1.,smoothstep(.10,.45,vC.g)); c=mix(c,c*1.35+vec3(.010,.035,.020),smoothstep(.58,.95,vC.g));
    ${face ? 'float mo=(1.-smoothstep(.44,.49,abs(vOP.x)))*smoothstep(.10,.17,1.16-1.45*vOP.x*vOP.x-vOP.z)*smoothstep(-.86,-.80,vOP.y)*(1.-smoothstep(-.47,-.42,vOP.y)); c=mix(c,vec3(.070,.006,.007),mo); gMouth=mo;' : ''}
    diffuseColor.rgb*=c;`;
  const JEMI = (face) => /* glsl */`${KEYS}
    vec3 N=wN(normal),Ng=wN(normalize(vNormal)),V=normalize(cameraPosition-vWP); float ao=vC.r; vec3 alb=diffuseColor.rgb,D,S; gLit(N,V,.24,ao,keySh_,.42,D,S);
    float nv=max(dot(Ng,V),0.),fr=pow(1.-nv,3.); float kl=dot(Ng,gKeyD);
    vec3 E=alb*D*${face ? '1.45' : '1.05'}+S*.055;
    E+=vec3(.004,.150,.060)*gKey*gSpot()*smoothstep(-.75,.15,kl)*(1.-smoothstep(.0,.75,kl))*mix(.4,1.,ao)*.22;            // light that wandered through the stone
    float cl=fbm(vOP*${face ? '1.7' : '.9'}+vec3(0.,gT*.02,7.),3); E+=(vec3(.004,.165,.068)+alb*.35)*(.14+.60*smoothstep(.42,.72,cl))*(.30+.70*ao)*.50; // glow from inside
    E+=vec3(.06,.80,.34)*fr*mix(.35,1.,ao)*.26+alb*gHaloC*.22*fr*ao;                                                // thin edges
    vec3 R=reflect(-V,N); float fz=.045+.75*pow(1.-max(dot(N,V),0.),5.); E+=gEnv(R,.10)*fz*mix(.2,1.,ao)*1.35;       // polish
    totalEmissiveRadiance+=E;
    ${face ? 'totalEmissiveRadiance*=1.-.9*gMouth; totalEmissiveRadiance+=vec3(1.,.26,.03)*gHeat*(1.-smoothstep(.08,.50,length((vOP-vec3(0.,-.62,.80))*vec3(.85,1.1,1.))))*.30;' : /* glsl */`float cr=crackF(vOP); float pul=.75+.25*sin(gT*2.1+vOP.y*.8+4.*vnoise(vOP*.5)); float fw=fwidth(cr)*1.1; float ln=smoothstep(.0085+fw,.002,cr); float hal=exp(-cr*20.);
    totalEmissiveRadiance+=vec3(.95,.62,.22)*.55*ln+gCrack*pul*(vec3(1.,.62,.20)*2.6*ln+vec3(1.,.45,.08)*.16*hal);`}`;
  const JH = `float h=.010*fbm(p*2.6,3);`;
  const jade = proc({ color: c3(1, 1, 1), metalness: 0, roughness: .30 }, { vpars: VP, vert: VV, pars: LIGHT, uniforms: U, color: JCOL(0), height: JH + ' float cr=crackF(p); h-=.014*smoothstep(.04,.0,cr); return h;', bump: 100, emissive: JEMI(0) });
  const jadeFace = proc({ color: c3(1, 1, 1), metalness: 0, roughness: .30 }, { vpars: VP + FACEP, vert: VV + FACEV(1, 0), pars: LIGHT, uniforms: U, color: JCOL(1), height: JH + ' return h;', bump: 100 / 1.0, emissive: JEMI(1) });

  // ---- ivory jade for beard, moustache, mane, brows ----
  const PCOL = `float st=.5+.5*sin(vUU.x*75.+2.*sin(vUU.y*9.+vOP.x*3.)); st=mix(.6,st,aa(fwidth(vUU.x)*16.)); vec3 p=vOP; float n=fbm(p*vec3(1.1,.45,1.1)+3.,3); vec3 c=mix(vec3(.80,.72,.52),vec3(1.06,.96,.74),smoothstep(.25,.70,n)); c=mix(c*vec3(.55,.62,.44),c,smoothstep(.0,.40,vC.b)); c*=mix(.58,1.10,st); c*=mix(vec3(.13,.15,.12),vec3(1.),smoothstep(.50,.90,vC.r)); diffuseColor.rgb*=c;`;
  const PEMI = `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP); float ao=smoothstep(.45,1.,vC.r); vec3 alb=diffuseColor.rgb,D,S; gLit(N,V,.36,mix(.45,1.,ao),mix(.48,1.,keySh_),.50,D,S); float fr=pow(1.-max(dot(N,V),0.),3.); totalEmissiveRadiance+=alb*D*.80+S*.07+alb*vec3(.125,.110,.080)*ao+alb*(vec3(.34,.40,.30)+gHaloC*.20)*fr*ao; vec3 R=reflect(-V,N); totalEmissiveRadiance+=gEnv(R,.35)*(.03+.4*pow(1.-max(dot(N,V),0.),5.))*ao;`;
  const PH = `return .012*fbm(p*vec3(9.,1.5,9.),2)+.010*sin(uv.x*75.+2.*sin(uv.y*9.+p.x*3.))*aa(fwidth(uv.x)*16.);`;
  const mkPale = (vp, vv) => proc({ color: c3(1, 1, 1), metalness: 0, roughness: .45 }, { vpars: VP + vp, vert: VV + vv, pars: LIGHT, uniforms: U, color: PCOL, height: PH, bump: 100, emissive: PEMI });
  const pale = mkPale('', ''), paleFace = mkPale(FACEP, FACEV(HS, 1)), paleBrow = mkPale(FACEP, FACEV(HS, 0));
  // the beard hangs: slow travelling waves plus the drag of the blow (gBLag, body units at the tips)
const BW = `{ float d=clamp((-position.y-2.3)/6.2,0.,1.3); float k=d*d; float ph=gT*.80-d*2.6; vec3 o=vec3(sin(ph+position.x*.35)*.42+sin(ph*2.1+position.x*1.3)*.10,abs(gBLag.x)*.16,cos(ph*.7+position.x*.5)*.30)*d+gBLag*k; transformed+=o; }`, BWP = 'uniform vec3 gBLag; uniform float gT;';
  const beard = mkPale(BWP, BW);

  // ---- GOLD ----
  const GCOL = (o) => /* glsl */`
    vec3 p=vOP*${(o.f ?? 1).toFixed(3)}; float ao=vC.r; float n=fbm(p*.9+${(o.s ?? 0).toFixed(1)},3), n2=vnoise(p*9.); vec2 q=pl(p);
    vec3 c=mix(vec3(.96,.50,.105),vec3(1.05,.66,.205),smoothstep(.25,.65,n)); float zone=smoothstep(.40,.60,fbm(p*.42+17.,3));
    float g=scroll(q*2.2)*aa(fwidth(q.x)*8.)*zone*${(o.eng ?? 1).toFixed(2)}; c*=mix(vec3(1.),vec3(.40,.24,.16),g*.85); float g2=scroll(q*7.7+5.)*aa(fwidth(q.x)*30.)*(1.-zone*.7)*${(o.eng ?? 1).toFixed(2)}; c*=mix(vec3(1.),vec3(.62,.50,.42),g2*.55);
    c*=.88+.20*n2; c*=mix(vec3(.24,.085,.050),vec3(1.),smoothstep(.10,.80,ao)); c=mix(c,vec3(1.25,.90,.42),smoothstep(.60,.95,vC.g)*.45); c*=mix(vec3(.45,.26,.18),vec3(1.),smoothstep(.10,.45,vC.g)); ${o.color || ''}
    diffuseColor.rgb*=c;`;
  const GEMI = /* glsl */`${KEYS}
    vec3 N=wN(normal),V=normalize(cameraPosition-vWP); float ao=vC.r; vec3 F0=diffuseColor.rgb,D,S; float r=max(roughnessFactor,.22); gLit(N,V,r,ao,keySh_,.15,D,S);
    vec3 R=reflect(-V,N); float fz=pow(1.-max(dot(N,V),0.),5.); vec3 F=F0+(1.-F0)*fz; totalEmissiveRadiance+=F0*D*.20+F*S*.30+F*gEnv(R,r)*mix(.25,1.,ao)*mix(.62,1.,keySh_)*1.02+F0*vec3(.075,.055,.050)*ao;`;
  const mkGold = (o = {}) => proc({ color: o.tint || c3(1, 1, 1), metalness: 1, roughness: .32, side: o.side || THREE.FrontSide }, {
    vpars: VP + (o.vpars || ''), vert: VV + (o.vert || ''), pars: LIGHT + (o.pars || ''), uniforms: { ...U, ...(o.uniforms || {}) }, color: GCOL(o), rough: `roughnessFactor=mix(.20,.42,vnoise(vOP*4.3+3.)); roughnessFactor=mix(.7,roughnessFactor,smoothstep(0.,.6,vC.r));`,
    height: `p*=${(o.f ?? 1).toFixed(3)}; vec2 q=pl(p); float zone=smoothstep(.40,.60,fbm(p*.42+17.,3)); float h=${(o.eng ?? 1) > 0 ? '-.016*scroll(q*2.2)*aa(fwidth(q.x)*13.)*zone-.006*scroll(q*7.7+5.)*aa(fwidth(q.x)*44.)*(1.-zone*.7)' : '0.'}; ${o.height || ''} return h/${(o.f ?? 1).toFixed(3)};`, bump: 100, emissive: GEMI + (o.emissive || ''),
  });
  const goldM = mkGold(), goldC = mkGold({ s: 2, color: 'float bg=scroll(vec2(abs(p.x)*.60+.31,p.y*.60+.12))*aa(fwidth(q.x)*2.2)*(1.-smoothstep(1.55,2.0,abs(vON.y)*2.4))*smoothstep(9.8,10.6,p.y); c*=mix(vec3(1.),vec3(.44,.25,.15),bg*.85);', height: 'h-=.050*scroll(vec2(abs(p.x)*.60+.31,p.y*.60+.12))*aa(fwidth(q.x)*2.8)*smoothstep(9.8,10.6,p.y);' }), goldS = mkGold({ f: 1.7, s: 9 }), goldP = mkGold({ f: 1.2, s: 14, eng: 0 });
  const clasp = mkGold({ f: 1.7, s: 9, eng: 0, vpars: BWP, vert: BW }); // rides on the beard
  // small lamellar plates: border + central boss engraved from uv; every plate catches the light a little differently
  const lamel = mkGold({ f: 1.0, s: 3, color: `vec2 e=abs(vUU-.5)*2.; float b=max(e.x,e.y); c*=mix(1.,.45,smoothstep(.70,.76,b)*smoothstep(.90,.84,b)); c*=.72+.42*vIR; c*=mix(vec3(.30,.13,.09),vec3(1.05),smoothstep(.0,.60,vUU.y));` });
  // jade inlay plates / gems
  const inlay = proc({ color: c3(1, 1, 1), metalness: 0, roughness: .2 }, { vpars: VP, vert: VV, pars: LIGHT, uniforms: U, color: `float n=fbm(vOP*2.+vIR*9.,3); diffuseColor.rgb*=mix(vec3(.010,.20,.12),vec3(.10,.60,.36),n)*mix(.4,1.,vC.r);`, emissive: `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP),D,S; gLit(N,V,.16,vC.r,keySh_,.45,D,S); float nv=max(dot(N,V),0.); totalEmissiveRadiance+=diffuseColor.rgb*D+S*.08+vec3(.03,.55,.28)*(.18+.4*pow(nv,3.))*(.5+.5*gCrack)+gEnv(reflect(-V,N),.06)*(.05+.8*pow(1.-nv,5.))*1.4;` });

  // heavy cloth with gold thread. hang = 1: billows with the wind and drags behind the blow (uv.y = down)
  const HANG = `{ float d=uv.y*uv.y; float ph=gT*.55-uv.y*3.1+uv.x*HF; float w=sin(ph)*.9+sin(ph*2.3+uv.x*HF*1.7)*.28; vec3 nn=normalize(normal); transformed+=nn*w*d*HA+gLag*d*HL; float dw=(cos(ph)*.9+cos(ph*2.3+uv.x*HF*1.7)*.64)*d; vNormal=normalize(normalMatrix*normalize(nn+vec3(nn.z,.55,-nn.x)*dw*.10*HA)); }`;
  const cloth = (base, trim, o = {}) => proc({ color: c3(1, 1, 1), metalness: 0, roughness: .72, side: THREE.DoubleSide }, {
    vpars: VP + (o.vpars || '') + (o.hang ? 'uniform vec3 gLag; uniform float gT;' : ''), vert: VV + (o.vert || '') + (o.hang ? HANG.replace(/HF/g, (o.hf ?? 9).toFixed(2)).replace(/HA/g, o.hang.toFixed(3)).replace(/HL/g, (o.hl ?? 1).toFixed(2)) : ''), pars: LIGHT, uniforms: { ...U, ...(o.uniforms || {}) },
    color: `vec2 uv=vUU; float e=min(uv.x,1.-uv.x); vec2 q=vec2(uv.x*${(o.rx ?? 2).toFixed(2)},uv.y*${(o.ry ?? 12).toFixed(2)}); float g=scroll(q)*aa(fwidth(q.x)*3.); vec3 c=vec3(${base.join(',')})*(.7+.6*vnoise(vOP*1.3)); vec3 t=vec3(${trim.join(',')}); float tr=${(o.edge ?? .09) > 0 ? '1.' : '0.'}*smoothstep(${(o.edge ?? .09).toFixed(3)},${((o.edge ?? .09) * .8).toFixed(3)},e); c=mix(c,t*.75,max(g*${(o.pat ?? .35).toFixed(2)},tr)); c*=mix(.16,1.,vC.r); diffuseColor.rgb*=c;`,
    emissive: `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP),D,S; gLit(N,V,.55,vC.r,keySh_,.55,D,S); float fr=pow(1.-abs(dot(N,V)),2.5); totalEmissiveRadiance+=diffuseColor.rgb*(D+vec3(.05,.06,.09))+S*.035*vC.r+vec3(${trim.join(',')})*fr*.050*vC.r; float th=pow(max(dot(-V,gSunL),0.),2.); totalEmissiveRadiance+=diffuseColor.rgb*vec3(2.6,1.35,.65)*th*.8*vC.r; ${o.emissive || ''}`, height: `return .02*vnoise(p*5.);`, bump: 60,
  });

  // celestial scarf silk: thin, lit through; gold hem with running light
  const silk = (o) => proc({ color: c3(1, 1, 1), metalness: 0, roughness: .8, side: THREE.DoubleSide }, { vpars: VP + (o.vpars || ''), vert: VV + (o.vert || ''), pars: LIGHT, uniforms: { ...U },
    color: `vec2 uv=vUU; float e=min(uv.x,1.-uv.x); float n=vnoise(vOP*.5); vec3 c=mix(vec3(${(o.a || [.004, .085, .085]).join(',')}),vec3(${(o.b || [.006, .022, .080]).join(',')}),smoothstep(.20,.85,uv.x+.6*(n-.5))); vec2 q=vec2(uv.x*6.,uv.y*78.); float g=scroll(q)*aa(fwidth(q.x)*3.)*smoothstep(.42,.62,vnoise2(q*.22)); float hem=smoothstep(.030,.024,e)+smoothstep(.050,.046,e)*smoothstep(.038,.042,e); c=mix(c,vec3(.36,.155,.030),clamp(g*.30+hem*.85,0.,1.)); c*=mix(.16,1.15,vC.r); diffuseColor.rgb*=c;`,
    rough: `roughnessFactor=.8;`,
    emissive: `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP),D,S; gLit(N,V,.38,vC.r,keySh_,.60,D,S); float e=min(vUU.x,1.-vUU.x); float thin=.30+.70*vC.r; totalEmissiveRadiance+=diffuseColor.rgb*D*1.15+S*.07*vC.r; float th=pow(max(dot(-V,gSunL),0.),1.5); totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.9,1.35,1.1)*th*thin; float fr=pow(1.-abs(dot(N,V)),2.5); totalEmissiveRadiance+=vec3(.16,.34,.36)*fr*.40*thin; float run=pow(.5+.5*sin(vUU.y*38.-gT*1.3),3.); totalEmissiveRadiance+=vec3(1.,.50,.14)*exp(-e*70.)*(.03+.22*run*(.3+gCrack));` });

  // ---- eyes: white-gold fire, readable iris and pupil when the lens is near ----
  const eye = proc({ color: c3(0, 0, 0), roughness: .1, metalness: 0 }, { vpars: VP, vert: VV, pars: LIGHT + 'uniform vec4 fP;', uniforms: U,
    emissive: `vec3 d=normalize(vOP),V=normalize(cameraPosition-vWP); float z=length(cameraPosition-vWP),far=smoothstep(1500.,3000.,z); float r=length(d.xy); float st=vnoise2(vec2(atan(d.y,d.x)*7.,r*9.-gT*.6)); float sl=length(d.xy/fP.xy); float pu=smoothstep(.92,1.10,sl); float ir=smoothstep(.40,.36,r);
      vec3 c=mix(mix(vec3(1.,.86,.62)*(1.0-.50*r),vec3(1.,.44,.07)*(1.35-.45*r+.5*st),fP.z),vec3(1.,.34,.035)*(1.0+.9*st)*mix(.85,1.5,fP.z),ir); c+=vec3(1.,.70,.25)*1.6*exp(-pow((sl-1.25)*2.6,2.)); c*=1.-.75*exp(-pow((r-.385)*26.,2.)); c*=mix(.012,1.,max(pu,far)); c*=smoothstep(1.02,.55,abs(d.y)+.35*abs(d.x)); float k=mix(1.9*(1.-exp(-gEyes*.55)),gEyes*.9,far); totalEmissiveRadiance+=c*k+gEnv(reflect(-V,wN(normal)),.02)*.05;` });
  const flame = (o = {}) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...U, uK: u(o.k ?? 1) }, vertexShader: `attribute vec3 color; varying vec2 vUu; varying vec3 vC2,vP; uniform float gT; ${NOISE} void main(){ vUu=uv; vC2=color; vec3 p=position; float t=color.b; float a=gT*2.2+dot(p,vec3(1.3,1.7,.9)); p.xy+=t*t*.28*vec2(sin(a),cos(a*1.3)); vP=p; gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.); }`,
    fragmentShader: `varying vec2 vUu; varying vec3 vC2,vP; uniform float gT,uK; ${NOISE} void main(){ float t=vC2.b; float ac=abs(cos(vUu.x*6.2831853)); float n=fbm(vec3(vUu.x*3.,t*3.2-gT*1.5,floor(dot(vP,vec3(.37))*2.)),3); float n2=fbm(vec3(vUu.x*8.,t*8.-gT*2.6,3.+vP.x*.2),2); if(n*.80+n2*.45<t*.90+ac*.30-.14) discard; float h=clamp(1.-t*1.05+.45*(n-.5)-ac*.25,0.,1.); vec3 c=mix(vec3(.85,.10,.006),vec3(1.,.42,.06)*1.9,smoothstep(.08,.45,h)); c=mix(c,vec3(1.,.76,.34)*3.0,smoothstep(.45,1.,h)); c*=mix(.45,1.35,smoothstep(.30,.68,n2)); c*=mix(.35,1.,smoothstep(0.,.10,t)); gl_FragColor=vec4(c*uK,1.); }` });

  // ---- THE BLADE. color.g = part (0 jade body, .33 spine, .66 bead, 1 bevel), uv = (distance along, signed distance from the mid line) in body units, color.b = across 0..1, color.r = half width ----
  const BLADE = /* glsl */`
    float seg2(vec2 p,vec2 a,vec2 b,float r0,float r1){ vec2 q=p-a,d=b-a; float h=clamp(dot(q,d)/dot(d,d),0.,1.); return length(q-d*h)-mix(r0,r1,h); }
    // a long carved dragon: x = height 0..1, y = gold line, z = scale edge, w = body mask
    vec4 dragonR(vec2 q){ float s=q.x; float am=.78*smoothstep(.6,3.2,s)*(1.-.45*smoothstep(8.,12.,s)),k=1.95; float c=am*sin(s*k+.4),dc=am*k*cos(s*k+.4); float sl=1./sqrt(1.+dc*dc); float d=(q.y-c)*sl; float hw=.34*smoothstep(1.0,3.6,s)*(1.-.35*smoothstep(8.2,9.6,s)); float on=smoothstep(.95,1.2,s)*(1.-smoothstep(9.55,9.7,s)); float b=d/max(hw,.02); float h=sqrt(max(1.-b*b,0.))*on;
      float L=s*1.32; vec2 g=vec2(L*5.4,(d+.5)*7.5); float row=floor(g.y); g.x+=mod(row,2.)*.5; vec2 f=fract(g)-vec2(.0,.5); float e=length(vec2(f.x,f.y*1.0)); float sc=smoothstep(.62,.95,e)*step(b,.55)*step(-.92,b); float belly=step(.55,b)*smoothstep(.30,.42,abs(fract(L*3.2)-.5));
      float fin=0.; { float z=fract(L*2.1),y=-d-hw*.92; fin=smoothstep(.02,-.02,y-.30*(1.-z)*z*3.2*smoothstep(1.4,3.,s))*step(-.03,y)*on; }
      float line=max(smoothstep(.040,.012,abs(abs(d)-hw))*on,0.); h=max(h*(1.-.32*max(sc,belly)*h),fin*.42);
      // head
      vec2 o=vec2(9.7,.78*(1.-.45*smoothstep(8.,12.,9.7))*sin(9.7*k+.4)); vec2 r=q-o; float an=-.20; r=mat2(cos(an),sin(an),-sin(an),cos(an))*r; float D=seg2(r,vec2(-.10,0.),vec2(.42,.03),.34,.27); D=smin(D,seg2(r,vec2(.40,.10),vec2(1.10,.22),.20,.13),.14); D=smin(D,length((r-vec2(1.16,.30))*vec2(1.,1.1))-.13,.08); float jw=seg2(r,vec2(.25,-.20),vec2(.92,-.34),.13,.07); D=min(D,jw); D=smin(D,length(r-vec2(.38,.30))-.13,.08);
      float hn=min(seg2(r,vec2(.10,.28),vec2(-.62,.70),.085,.05),seg2(r,vec2(-.62,.70),vec2(-1.15,.62),.05,.012)); hn=min(hn,seg2(r,vec2(-.45,.58),vec2(-.58,.92),.04,.010)); D=min(D,hn); for(int i=0;i<5;i++){ float a=float(i); vec2 m0=vec2(-.12-.05*a,.20-.17*a),m1=m0+vec2(-.62-.10*sin(a*2.),.10-.10*a); D=min(D,seg2(r+vec2(0.,.06*sin(r.x*8.+a)),m0,m1,.075,.008)); }
      float wh=abs(r.y-.36-.22*sin(r.x*2.6-1.2))-.018; if(r.x>1.05&&r.x<2.35) D=min(D,wh+.03*max(0.,r.x-1.9)); float hh=smoothstep(.0,-.16,D); if(s>8.) { h=max(h*smoothstep(-.02,.04,D),hh); line=max(line*step(.0,D),smoothstep(.032,.010,abs(D))); }
      float ey=length(r-vec2(.43,.22)); if(s>8.){ h=mix(h,.55,smoothstep(.085,.06,ey)); } return vec4(h,line,max(sc*step(D,9.)*step(.02,D+step(s,8.)),belly)*on,smoothstep(.075,.05,ey)*step(8.,s)); }
  `;
  const blade = proc({ color: c3(1, 1, 1), metalness: 0, roughness: .2, side: THREE.DoubleSide }, { vpars: VP, vert: VV, pars: LIGHT + 'uniform float uBl;' + BLADE, uniforms: { ...U, uBl: U.uBl = u(1) },
    color: `float pt=vC.g; vec3 c; if(pt<.15){ vec3 p=vec3(vOP.xy,vOP.z*2.); float w1=fbm(p*.7,3),n=fbm(p*vec3(1.3,.55,1.3)+w1*2.,4); c=mix(vec3(.002,.036,.022),vec3(.007,.130,.066),smoothstep(.30,.60,n)); c=mix(c,vec3(.050,.330,.170),smoothstep(.62,.84,n)); float M=smoothstep(4.6,5.4,vC.r*10.); if(M>.0){ vec4 d=dragonR(vUU); c=mix(c,vec3(.13,.50,.28)*(.35+.85*d.x),smoothstep(.05,.30,d.x)*.9); c*=1.-.55*d.z*step(.2,d.x); c=mix(c,vec3(.70,.36,.085),d.y*.9); float cl=scroll(vUU*1.35)*aa(length(fwidth(vUU))*4.5)*step(d.x,.05)*(1.-d.y); c=mix(c,vec3(.62,.31,.075),cl*.70); } else { float cl=scroll(vUU*1.7)*aa(length(fwidth(vUU))*6.); c=mix(c,vec3(.62,.31,.075),cl*.75); } }
      else { c=mix(vec3(.96,.52,.115),vec3(1.05,.68,.22),vnoise(vOP*vec3(3.,9.,3.))); if(pt>.85){ float b=vC.b; c=mix(vec3(.98,.56,.13),vec3(1.10,.72,.24),smoothstep(.0,.70,b)); float gr=vnoise(vec3(vUU.x*30.,b*1.5,1.))*.6+vnoise(vec3(vUU.x*85.,b*2.,4.))*.4; c*=mix(1.,.84+.32*gr,aa(fwidth(vUU.x)*40.)); c=mix(c,vec3(1.16,.84,.36),smoothstep(.70,.72,b)); c*=1.-.65*smoothstep(.022,.0,abs(b-.712)); } else { float k=smoothstep(.36,.46,abs(fract(vUU.x*2.4)-.5)); c*=mix(1.,.45,k*step(.2,pt)*step(pt,.5)); } } diffuseColor.rgb*=c;`,
    metal: `metalnessFactor=vC.g<.15?0.:1.;`, rough: `roughnessFactor=.24;`,
    height: `if(vC.g>.15) return 0.; float M=smoothstep(4.6,5.4,vC.r*10.); float cl=scroll(uv*(M>0.?1.35:1.7))*aa(length(fwidth(uv))*7.); if(M>0.){ vec4 d=dragonR(uv); return .085*d.x-.018*d.z-.020*d.y-.022*cl*step(d.x,.05); } return -.022*cl;`, bump: 100,
    emissive: `${KEYS} vec3 N=wN(normal)*(dot(wN(normalize(vNormal)),cameraPosition-vWP)<0.?-1.:1.),V=normalize(cameraPosition-vWP),D,S; float pt=vC.g; vec3 R=reflect(-V,N); float nv=max(dot(N,V),0.); vec3 b=diffuseColor.rgb;
      if(pt<.15){ gLit(N,V,.16,1.,keySh_,.4,D,S); vec3 E=b*D+S*.016+min(gEnv(R,.06),vec3(1.6))*(.04+.5*pow(1.-nv,5.))*1.2+(vec3(.006,.110,.055)+b*.20)*.8;
        vec3 q=vec3(vOP.xy*.62,0.); float w=fbm(q*1.3+4.,3); float v=abs(fbm(q+w*1.5+vec3(0.,0.,gT*.05),4)-.5); float fl=.35+.65*smoothstep(.35,.75,fbm(vec3(vOP.xy*.55+vec2(0.,-gT*1.1),2.),3)); float px=length(fwidth(vOP.xy)),ds=v*px/max(fwidth(v),1e-5); float ln=smoothstep(.030+px,.006,ds),ha=exp(-ds*7.); E+=uBl*fl*(vec3(.20,1.,.50)*2.2*ln+vec3(.02,.70,.30)*.55*ha);
        float M=smoothstep(4.6,5.4,vC.r*10.); if(M>0.){ vec4 d=dragonR(vUU); E+=uBl*vec3(1.,.55,.14)*5.*d.w; E+=uBl*vec3(.10,.95,.50)*.35*d.z*fl; } totalEmissiveRadiance+=E; }
      else { gLit(N,V,.22,1.,keySh_,.15,D,S); vec3 F=b+(1.-b)*pow(1.-nv,5.); vec3 E=b*D*.16+F*S*.045+F*min(gEnv(R,.34)*.62,vec3(.72,.66,.58))+b*vec3(.10,.065,.04); if(pt>.85){ float e=vC.b; float hot=smoothstep(.95,.997,e); float sw=dot(V,normalize(vec3(.5,.8,.3)))*5.; float sh=pow(.5+.5*sin(vUU.x*.9+sw*3.),10.)+.5*pow(.5+.5*sin(vUU.x*2.3-sw*4.+1.),18.); E+=b*sh*mix(.45,1.1,step(.712,e))*(.6+.4*keySh_); E+=uBl*(vec3(1.,.78,.38)*7.*hot+vec3(1.,.70,.28)*.7*pow(e,14.)); } totalEmissiveRadiance+=E; }` });

  const uHF = u(1); const haloFlame = mkGold({ f: .9, s: 5, eng: 0, pars: 'uniform float uHF;', vpars: 'uniform float gT; ', vert: '{ float a=gT*1.1+dot(position,vec3(.9,1.2,.4)); transformed.xy+=color.b*color.b*.16*vec2(sin(a),cos(a*1.3)); }', uniforms: { uHF }, color: 'c=mix(vec3(1.,.22,.030),c,smoothstep(.02,.50,vC.b+.25*(n-.5)));', emissive: `{ float t=vC.b; float fl=.6+.4*vnoise(vOP*1.6+vec3(0.,-gT*1.4,gT*.3)); totalEmissiveRadiance+=uHF*fl*(vec3(1.,.24,.025)*1.5*exp(-t*3.4)+vec3(1.,.46,.09)*.55*smoothstep(.55,.95,vC.g)); }` }); haloFlame.userData.uK = uHF;
  const lights = new THREE.MeshBasicMaterial({ color: c3(9, 4.4, 1.3), toneMapped: false });
  const teeth = proc({ color: c3(.90, .85, .70), roughness: .3, metalness: 0 }, { vpars: VP, vert: VV, pars: LIGHT, uniforms: U, color: `diffuseColor.rgb*=vC.r;`, emissive: `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP),D,S; gLit(N,V,.2,1.,mix(.45,1.,keySh_),.4,D,S); totalEmissiveRadiance+=diffuseColor.rgb*(D*.62+vec3(.05))+S*.06+diffuseColor.rgb*vec3(1.,.35,.08)*gHeat*.16;` });
  const tongue = proc({ color: c3(.46, .040, .036), roughness: .3, metalness: 0 }, { vpars: VP, vert: VV, pars: LIGHT, uniforms: U, color: `diffuseColor.rgb*=.75+.25*smoothstep(.0,.10,abs(vOP.x)); diffuseColor.rgb*=.8+.3*vnoise(vOP*22.);`, emissive: `${KEYS} vec3 N=wN(normal),V=normalize(cameraPosition-vWP),D,S; gLit(N,V,.2,1.,mix(.5,1.,keySh_),.5,D,S); totalEmissiveRadiance+=diffuseColor.rgb*(D*.55+vec3(.06))+S*.05+vec3(1.,.16,.01)*gHeat*.16;` });
  const throat = proc({ color: c3(.06, .008, .006), roughness: .6, metalness: 0 }, { vpars: VP, vert: VV, pars: LIGHT, uniforms: U, emissive: `float n=vnoise(vOP*5.+vec3(0.,-gT*2.,0.)); totalEmissiveRadiance+=vec3(1.,.17,.012)*(.05+gHeat*(.35+1.7*n*n));` });

  // ---- silhouette light: a hard backlight painted from the depth buffer, constant in screen width, behind clouds and mist ----
  const rim = new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { tLin: engine.U.tLin, uRes: engine.U.uRes, tSea: u(engine.rtSea.texture), tJin: u(engine.rtJin.texture), uOn: u(new THREE.Vector2()), uInvVP: u(new THREE.Matrix4()), uCam: u(v3(0, 0, 0)), uCamF: u(v3(0, 0, -1)), uL: u(v4(1, 0, 1, 0)), uK: u(1), uProj: u(1), gFogD: U.gFogD, gFogH: U.gFogH, uSunCol: engine.U.uSunCol, uPLc: U.uPLc },
    vertexShader: `varying vec2 vUu; void main(){ vUu=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`,
    fragmentShader: `varying vec2 vUu; uniform highp sampler2D tLin; uniform sampler2D tSea,tJin; uniform vec2 uRes,uOn; uniform mat4 uInvVP; uniform vec3 uCam,uCamF,uSunCol; uniform vec4 uL; uniform float uK,uProj,gFogD,gFogH; uniform vec3 uPLc[6];
      void main(){ float z=texture2D(tLin,vUu).r; if(z<250.||z>9000.) discard; vec4 w=uInvVP*vec4(vUu*2.-1.,.5,1.); vec3 rd=normalize(w.xyz/w.w-uCam); vec3 P=uCam+rd*z/max(dot(rd,uCamF),1e-3); if(P.y<420.||P.y>5200.||abs(P.x)>6200.||P.z>-1750.||P.z<-7400.) discard;
        float px=clamp(6.*uProj*uRes.y/z,1.3,uRes.y*.0036); vec2 R=px/uRes; vec2 a=vec2(0.); float lo=90.+z*.030,hi=lo*5.;
        for(int i=0;i<12;i++){ float t=float(i)*.5235988+.13; vec2 d=vec2(cos(t),sin(t)); float r=i%2==0?1.:.55; float q=textureLod(tLin,vUu+d*R*r,0.).r-z; float f=smoothstep(lo,hi,q)*(i%2==0?.7:1.); a+=f*max(vec2(dot(d,uL.xy),dot(d,uL.zw)),0.); }
        a=min(a*.34,1.); float T=1.; if(uOn.x>0.) T*=texture2D(tSea,vUu).a; if(uOn.y>0.) T*=texture2D(tJin,vUu).a; T*=smoothstep(760.,1150.,P.y)*mix(1.,exp(-z*gFogD*exp(-P.y/gFogH)),.6);
        vec3 fl=(uPLc[0]+uPLc[1]+uPLc[2])*.10; vec3 c=(mix(vec3(1.,.70,.34),uSunCol/max(uSunCol.r,.01),.5)*2.6)*a.x+(vec3(.36,.86,1.05)*.80+fl)*a.y; gl_FragColor=vec4(c*T*uK*.82,1.); }` });
  rim.onBeforeRender = () => {};
  return { U, LIGHT, KEYS, VP, VV, jade, jadeFace, pale, paleFace, paleBrow, beard, silk, gold: goldM, goldC, goldS, goldP, clasp, lamel, inlay, cloth, patchSun: (m) => m, eye, flame, blade, lights, teeth, throat, tongue, mkGold, rim, haloFlame };
}
export { NOISE, SKY, FOG };
