// Volumetric clouds: (1) the endless cloud sea / storm walls, (2) Jindouyun – the golden somersault cloud.
import * as THREE from 'three';
import { NOISE, SKY, FOG, FSQ_VERT } from './glsl.js';

// ---- tiling Perlin-Worley volume, computed on the GPU at start-up ----
export function buildNoiseVolume(renderer, N = 128) {
  const rt = new THREE.WebGL3DRenderTarget(N, N, N, { type: THREE.UnsignedByteType, format: THREE.RGBAFormat, depthBuffer: false });
  const tx = rt.texture; tx.wrapS = tx.wrapT = tx.wrapR = THREE.RepeatWrapping; tx.minFilter = tx.magFilter = THREE.LinearFilter; tx.generateMipmaps = false;
  const mat = new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3, uniforms: { z: { value: 0 } }, depthTest: false, depthWrite: false,
    vertexShader: `in vec3 position; out vec2 vUv; void main(){vUv=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader: /* glsl */`precision highp float; in vec2 vUv; out vec4 o; uniform float z;
      vec3 h33(vec3 p,float r){ p=mod(p,r); p=fract(p*vec3(.1031,.1030,.0973)+.137); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
      float worley(vec3 u,float r){ vec3 p=u*r,i=floor(p),f=fract(p); float d=1.; for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){ vec3 g=vec3(a,b,c); vec3 q=g+h33(i+g,r)-f; d=min(d,dot(q,q)); } return 1.-sqrt(d); }
      float gr(vec3 u,float r){ vec3 p=u*r,i=floor(p),f=fract(p),w=f*f*f*(f*(f*6.-15.)+10.);
        #define G(o) dot(h33(i+o,r)*2.-1.,f-o)
        return mix(mix(mix(G(vec3(0,0,0)),G(vec3(1,0,0)),w.x),mix(G(vec3(0,1,0)),G(vec3(1,1,0)),w.x),w.y),mix(mix(G(vec3(0,0,1)),G(vec3(1,0,1)),w.x),mix(G(vec3(0,1,1)),G(vec3(1,1,1)),w.x),w.y),w.z); }
      float pfbm(vec3 u,float r){ float a=1.,s=0.; for(int i=0;i<5;i++){ s+=a*gr(u,r); r*=2.; a*=.5; } return s; }
      float wf(vec3 u,float r){ return worley(u,r)*.625+worley(u,r*2.)*.25+worley(u,r*4.)*.125; }
      void main(){ vec3 u=vec3(vUv,z); float p=clamp(pfbm(u,4.)*.75+.5,0.,1.); float w=wf(u,4.); float pw=clamp((p-(-(1.-w)))/(1.-(-(1.-w))),0.,1.);
        o=vec4(pw,wf(u,6.),wf(u,12.),p); }`,
  });
  const scene = new THREE.Scene(), cam = fsCamera(); const m = new THREE.Mesh(tri(), mat); m.frustumCulled = false; scene.add(m);
  for (let i = 0; i < N; i++) { mat.uniforms.z.value = (i + .5) / N; renderer.setRenderTarget(rt, i); renderer.render(scene, cam); }
  renderer.setRenderTarget(null); mat.dispose();
  return tx;
}
export function fsCamera() { const c = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); c._reversedDepth = true; c.updateProjectionMatrix(); return c; }
export function tri() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); return g; }

const PHASE = /* glsl */`
float hg(float c,float g){ float g2=g*g; return .0795775*(1.-g2)/pow(max(1.+g2-2.*g*c,1e-4),1.5); }
float phaseC(float c,float k){ return mix(hg(c,.78*k),hg(c,-.22*k),.42)+hg(c,.93*k)*.10; }
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
`;

export const MAX_PL = 6;
export function makeCloudSeaMaterial(noiseTex) {
  return new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, vertexShader: FSQ_VERT,
    uniforms: {
      tNoise: { value: noiseTex }, tLin: { value: null }, uInvVP: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() }, uCamF: { value: new THREE.Vector3() }, uSeed: { value: 0 }, uSteps: { value: 72 },
      cBase: { value: 0 }, cTop: { value: 0 }, cScale: { value: 0 }, cCover: { value: 0 }, cDens: { value: 0 }, cErode: { value: 0 }, cSoft: { value: 0 }, cAmb: { value: 1 }, cSun: { value: 1 }, cPowder: { value: 0 }, cTint: { value: new THREE.Vector3(1, 1, 1) }, cAmbT: { value: new THREE.Vector3() }, cAmbB: { value: new THREE.Vector3() },
      cWall: { value: new THREE.Vector4() }, cWallH: { value: 0 }, deckLo: { value: 0 }, deckHi: { value: 0 }, deck: { value: 0 }, deckScale: { value: 1 },
      uDrift: { value: new THREE.Vector3() },
      uHole: { value: new THREE.Vector4(0, 0, -1, 100) }, uRim: { value: new THREE.Vector4(0, 0, 0, 0) }, uRimCol: { value: new THREE.Vector3(3, 1.6, .5) },
      uWake: { value: new THREE.Vector4() }, uWakeP: { value: new THREE.Vector4(0, 0, 0, 0) },
      uClear: { value: new THREE.Vector4(0, 0, 0, 0) }, uSkirt: { value: new THREE.Vector4(0, 0, 1000, 0) }, uLane: { value: new THREE.Vector4(0, 0, 400, 0) }, uMinStep: { value: 9 }, uSlope: { value: .18 },
      uPL: { value: Array.from({ length: MAX_PL }, () => new THREE.Vector4(0, 0, 0, 1)) }, uPLc: { value: Array.from({ length: MAX_PL }, () => new THREE.Vector3()) },
    },
    fragmentShader: /* glsl */`precision highp float; precision highp sampler3D; in vec2 vUv; out vec4 o;
    uniform sampler3D tNoise; uniform sampler2D tLin; uniform mat4 uInvVP; uniform vec3 uCam,uCamF,uDrift; uniform float uSeed; uniform int uSteps;
    uniform float cBase,cTop,cScale,cCover,cDens,cErode,cSoft,cAmb,cSun,cPowder,cWallH,deckLo,deckHi,deck,deckScale; uniform vec3 cTint,cAmbT,cAmbB; uniform vec4 cWall,uHole,uRim,uWake,uWakeP,uClear,uLane,uSkirt; uniform float uMinStep,uSlope; uniform vec3 uRimCol;
    uniform vec4 uPL[${MAX_PL}]; uniform vec3 uPLc[${MAX_PL}];
    ${NOISE}${SKY}${FOG}${PHASE}
    float holeD(vec2 xz){ return length(xz-uHole.xy)-uHole.z; }
    // height of the billow tops above cBase
    float topH(vec2 xz){
      vec2 q=(xz+uDrift.xz)/cScale;
      float a=textureLod(tNoise,vec3(q*.11,.17),0.).r, b=textureLod(tNoise,vec3(q*.31+.37,.61),0.).r, c=textureLod(tNoise,vec3(q*.83+.11,.33),0.).g;
      float h=smoothstep(1.-cCover,1.05,a*.50+b*.38+c*.22);
      float H=(cTop-cBase)*(.42+.58*h*h*(1.6-.6*h));
      if(cWallH>0.){ float r=length(xz-cWall.xy); float n=textureLod(tNoise,vec3(xz/30000.,.8),0.).a*.75+textureLod(tNoise,vec3(xz/12000.,.2),0.).a*.35; H+=cWallH*smoothstep(cWall.z,cWall.w,r)*smoothstep(.38,.72,n)*1.3; }
      if(uSkirt.w>0.){ vec2 sd=(xz-uSkirt.xy)/uSkirt.z; float n=textureLod(tNoise,vec3(xz/9000.+.21,.45),0.).a*.8+b*.5; float k=exp(-dot(sd,sd)*1.1); H+=uSkirt.w*k*(.42+.85*smoothstep(.35,.95,n)); }
      if(uLane.w>0.){ float lx=(xz.x-uLane.x)/uLane.z; float k=uLane.w*exp(-lx*lx); H=mix(H,uLane.y-cBase+(c-.62)*130.+(b-.55)*110.,k); }
      if(uHole.z>0.){ float d=holeD(xz)+ (textureLod(tNoise,vec3(xz/ (uHole.w*7.),.5),0.).r-.5)*uHole.w*1.4; H*=smoothstep(-uHole.w*.6,uHole.w*.35,d); H+=uRim.x*exp(-pow((d-uHole.w*.7)/uHole.w,2.))*(.55+.9*c); }
      if(uWakeP.x>0.){ vec2 r=xz-uWake.xy; float s=dot(r,uWake.zw), l=abs(dot(r,vec2(-uWake.w,uWake.z))); float w=uWakeP.y+max(s,0.)*uWakeP.z; float on=smoothstep(-uWakeP.y*1.5,uWakeP.y*2.,s)*exp(-max(s,0.)/uWakeP.w);
        H-=uWakeP.x*on*exp(-l*l/(w*w)); H+=uWakeP.x*.55*on*exp(-pow((l-w*1.7)/(w*.7),2.)); }
      return H;
    }
    float densDeck(vec3 p,bool hi){
      float far=smoothstep(50000.,24000.,length(p.xz-uCam.xz)); if(far<=0.) far=0.;
      float hh=clamp((p.y-deckLo)/(deckHi-deckLo),-1.,1.);
      float n=textureLod(tNoise,(p+uDrift)/deckScale,0.).r*.7+textureLod(tNoise,(p+uDrift)/deckScale*3.1,0.).g*.4;
      float lo=smoothstep(-.12-.5*(1.-n),.30,hh)*(1.-smoothstep(.7,1.,hh));
      float d=clamp((n-(1.-deck)*.95)*2.2,0.,1.)*lo;
      if(hi){ float w=textureLod(tNoise,p/deckScale*7.3,0.).b; d=clamp((d-(1.-w)*.35)/.65,0.,1.); }
      return d*cDens*.55*far;
    }
    float bend(vec3 p){ vec2 q=p.xz-uCam.xz; return dot(q,q)/960000.; }
    float densSea(vec3 p,bool hi,float H){
      float wl=(cWallH>0.||uSkirt.w>0.)?smoothstep(cTop+100.,cTop+900.,H):0.; float v=min((H-p.y)/(cSoft*(1.+2.6*wl)),1.);
      float bot=smoothstep(cBase-60.,cBase+120.,p.y);
      vec3 q=(p+uDrift)/cScale;
      float w=textureLod(tNoise,q*1.15,0.).g*.60+textureLod(tNoise,q*3.3,0.).g*.40;
      float d=clamp((v-(1.-w)*cErode)/(1.-(1.-w)*cErode),0.,1.);
      if(hi){ float e=textureLod(tNoise,q*9.7,0.).b*.62+textureLod(tNoise,q*27.,0.).b*.38; float d2=clamp((d-(1.-e)*.36*(1.-d))/(1.-(1.-e)*.36),0.,1.); d=d>0.?d2:0.; }
      if(uClear.w>0.){ float r=length((p-uClear.xyz)*vec3(1.,1.4,1.)); d*=smoothstep(uClear.w*.7,uClear.w*1.3,r); }
      return d*bot*cDens;
    }
    // x = density, y = vertical gap to the nearest cloud (for empty-space skipping)
    vec2 densAt(vec3 p,bool hi){
      vec2 res=vec2(0.);
      float dy=deck>0.?p.y+bend(p):0.;
      if(deck>0.&&dy>deckLo-200.){
        if(dy>deckHi) res=vec2(0.,300.); else res=vec2(densDeck(vec3(p.x,dy,p.z),hi),0.);
      } else {
        float H=cBase+topH(p.xz);
        if(p.y>=H){ float g=p.y-H; if(deck>0.) g=min(g,max(deckLo-200.-dy,30.)); res=vec2(0.,g); }
        else res=vec2(densSea(p,hi,H),0.);
      }
      return res;
    }
    float lightOD(vec3 p,float jit){ float od=0.,ds=26.; float t=ds*(.35+.5*jit); for(int i=0;i<6;i++){ od+=densAt(p+uSunDir*t,i<2).x*ds; ds*=1.72; t+=ds; } return od; }
    void main(){
      vec4 wp=uInvVP*vec4(vUv*2.-1.,.5,1.); vec3 rd=normalize(wp.xyz/wp.w-uCam);
      float lin=textureLod(tLin,vUv,0.).r; float tMax=min(lin/max(dot(rd,uCamF),1e-3),52000.);
      float slabTop=max(cTop,uLane.w>0.?uLane.y+70.:cTop)+uRim.x*1.2+uWakeP.x*.6; if(cWallH>0.) slabTop=max(slabTop,cTop+cWallH*1.3); slabTop+=uSkirt.w*1.25; if(deck>0.) slabTop=max(slabTop,deckHi);
      float t0=0.,t1=tMax;
      if(abs(rd.y)>1e-5){ float a=(slabTop-uCam.y)/rd.y,b=(cBase-80.-uCam.y)/rd.y; t0=max(min(a,b),0.); t1=min(max(a,b),tMax); } else if(uCam.y>slabTop) t1=-1.;
      vec3 L=vec3(0.); float T=1.;
      if(t1>t0){
        float jit=fract(ign(gl_FragCoord.xy)+uSeed*.61803399);
        float jl=fract(ign(gl_FragCoord.yx+31.)+uSeed*.754877);
        float c=dot(rd,uSunDir);
        float t=t0; float ph1=phaseC(c,1.),ph2=phaseC(c,.5),ph3=phaseC(c,.22);
        vec3 ambTop=cAmbT*cAmb*uSkyGain, ambBot=cAmbB*cAmb*uSkyGain;
        for(int i=0;i<uSteps;i++){
          float ds=max(uMinStep,t*.024+ (t1-t0)*.0010);
          if(i==0) t+=ds*jit;
          if(t>t1||T<.012) break;
          vec3 p=uCam+rd*t; vec2 dg=densAt(p,t<16000.); float d=dg.x,gap=dg.y;
          if(d<=1e-6){ t+=max(ds,gap*.62/max(abs(rd.y),uSlope)*step(1.,gap)); continue; }
          float od=lightOD(p,jl);
          float up=clamp((p.y-cBase)/(cTop-cBase),0.,1.);
          float pw=mix(1.,1.-exp(-d*ds*1.6-od*.8),cPowder*(1.-max(c,0.)));
          vec3 sun=uSunCol*cSun*1.55*(exp(-od)*ph1+.52*exp(-od*.38)*ph2+.26*exp(-od*.13)*ph3)*pw; if(deck>0.&&p.y+bend(p)>deckLo-200.) sun*=.16;
          vec3 S=sun+mix(ambBot,ambTop,up*up)*(.30+.30*exp(-od*.05));
          for(int k=0;k<${MAX_PL};k++){ if(uPLc[k].x+uPLc[k].y+uPLc[k].z<=0.) continue; vec3 r=p-uPL[k].xyz; float q=dot(r,r)/(uPL[k].w*uPL[k].w); S+=uPLc[k]/(1.+q*q*4.+q*2.); }
          if(uRim.y>0.){ float hd=(length(p.xz-uHole.xy)-uHole.z-uHole.w*.5)/uHole.w; S+=uRimCol*uRim.y*exp(-hd*hd*1.1); }
          S*=cTint;
          float e=exp(-d*ds); vec3 si=S*(1.-e);
          vec4 aer=aerial(uCam,rd,t); si=si*aer.a+aer.rgb*(1.-e);
          L+=T*si; T*=e; t+=ds;
        }
      }
      o=vec4(L,T<.02?0.:T);
    }`,
  });
}

// ---- Jindouyun: a cluster of puffs (vec4 centre+radius) in world space ----
export const MAX_PUFF = 44;
export function makeHeroCloudMaterial(noiseTex) {
  return new THREE.ShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, vertexShader: FSQ_VERT,
    uniforms: {
      tNoise: { value: noiseTex }, tLin: { value: null }, uInvVP: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() }, uCamF: { value: new THREE.Vector3() }, uSeed: { value: 0 },
      uP: { value: Array.from({ length: MAX_PUFF }, () => new THREE.Vector4()) }, uN: { value: 0 }, uLo: { value: new THREE.Vector3() }, uHi: { value: new THREE.Vector3() },
      uFlow: { value: new THREE.Vector3() }, uNScale: { value: .30 }, uHDens: { value: 9 }, uHCol: { value: new THREE.Vector3(1, .66, .31) }, uHGlow: { value: new THREE.Vector3(1.0, .50, .12) }, uHSun: { value: 1 }, uHLight: { value: new THREE.Vector3(6, 4, 2) }, uHDir: { value: new THREE.Vector3(0, 1, 0) }, uHErode: { value: .92 }, uAmb: { value: 1 }, uHead: { value: new THREE.Vector3() }, uHF: { value: new THREE.Vector3(0, 0, -1) }, uHLen: { value: 1e6 },
    },
    fragmentShader: /* glsl */`precision highp float; precision highp sampler3D; in vec2 vUv; out vec4 o;
    uniform sampler3D tNoise; uniform sampler2D tLin; uniform mat4 uInvVP; uniform vec3 uCam,uCamF,uLo,uHi,uFlow,uHCol,uHGlow,uHLight,uHDir,uHead,uHF; uniform float uSeed,uNScale,uHDens,uHSun,uHErode,uAmb,uHLen; uniform vec4 uP[${MAX_PUFF}]; uniform int uN;
    ${NOISE}${SKY}${PHASE}
    // x = smooth-union distance, y = radius of the nearest puff
    vec2 field(vec3 p){ float d=1e5,rr=1.; for(int i=0;i<uN;i++){ vec4 s=uP[i]; float q=length(p-s.xyz)-s.w; float k=s.w*.62; float h=max(k-abs(d-q),0.)/k; if(q<d) rr=s.w; d=min(d,q)-h*h*k*.25; } return vec2(d,rr); }
    // x = density, y = distance
    vec2 dens(vec3 p,bool hi){ vec2 fr=field(p); float sd=fr.x; float soft=max(fr.y*.85,.05); float v=-sd/soft; float d=0.; float bk=clamp((dot(uHead-p,uHF)-1.6)/uHLen,0.,1.); v-=bk*.34; float ero=min(uHErode+bk*.07,.985);
      if(v>-.45){ vec3 q=(p+uFlow); q-=uHF*dot(q,uHF)*(.30+.34*step(1e-4,bk)*smoothstep(0.,.25,bk)*0.+.18); q*=uNScale; float w=textureLod(tNoise,q,0.).g*.58+textureLod(tNoise,q*2.7,0.).g*.42; w=clamp(w*1.9-.52,0.,1.); v+=.42;
        d=clamp((min(v,1.)-(1.-w)*ero)/(1.-(1.-w)*ero),0.,1.)*(1.-.55*bk);
        if(hi){ float e=textureLod(tNoise,q*6.3,0.).b*.65+textureLod(tNoise,q*15.7,0.).b*.35; float d2=clamp((d-(1.-e)*.46*(1.-d))/(1.-(1.-e)*.46),0.,1.); d=d>0.?d2:0.; } }
      return vec2(d*uHDens,sd); }
    void main(){
      vec4 wp=uInvVP*vec4(vUv*2.-1.,.5,1.); vec3 rd=normalize(wp.xyz/wp.w-uCam);
      vec3 inv=1./rd, a=(uLo-uCam)*inv, b=(uHi-uCam)*inv; vec3 mn=min(a,b),mx=max(a,b); float t0=max(max(mn.x,mn.y),max(mn.z,0.)), t1=min(min(mx.x,mx.y),mx.z);
      float lin=textureLod(tLin,vUv,0.).r; t1=min(t1,lin/max(dot(rd,uCamF),1e-3));
      vec3 L=vec3(0.); float T=1.;
      if(uN>0&&t1>t0){
        float jit=fract(ign(gl_FragCoord.xy)+uSeed*.61803399), jl=fract(ign(gl_FragCoord.yx+31.)+uSeed*.754877);
        float t=t0; float c=dot(rd,uSunDir);
        float ph=phaseC(c,.92), p2=phaseC(c,.4);
        vec3 amb=(uZenith*.35+uMid*.55+uHorizon*.5)*uAmb;
        for(int i=0;i<96;i++){
          vec3 p=uCam+rd*t; vec2 ds2=dens(p,true); float d=ds2.x,sd=ds2.y;
          float base=.045+t*.005;
          if(i==0){ t+=base*jit; continue; }
          if(t>t1||T<.012) break;
          if(d<=1e-5){ t+=max(base*(.55+.9*fract(jit+float(i)*.381966)),sd*(.42+.42*fract(jit+float(i)*.381966))); continue; }
          float ds=base; float od=0.,od2=0.,g=.12; float q=g*(.4+.5*jl);
          for(int k=0;k<4;k++){ od+=dens(p+uSunDir*q,k<1).x*g; od2+=dens(p+uHDir*q,false).x*g; g*=1.9; q+=g; }
          vec3 S=uSunCol*uHSun*(1.15*exp(-od*1.3)*ph+.40*exp(-od*.42)*p2+.03*exp(-od*.14));
          S+=uHLight*(.105*exp(-od2*1.4)+.022*exp(-od2*.35));
          S+=amb*.11;
          float lt=exp(-min(od,od2)*.55); S*=mix(uHCol*vec3(1.,.46,.18),uHCol*vec3(1.52,1.74,1.95),lt*lt); S+=uHGlow*(.05+.30*smoothstep(.0,.6,-sd));
          float e=exp(-d*ds); L+=T*S*(1.-e); T*=e; t+=ds;
        }
      }
      o=vec4(L,T<.02?0.:T);
    }`,
  });
}
