// Offline film renderer: N true sub-frames per output frame (motion blur + DOF + AA by accumulation),
// volumetric clouds, aerial perspective, bloom / streaks / god rays / filmic grade.
import * as THREE from 'three';
import { NOISE, SKY, FOG, FSQ_VERT } from './glsl.js';
import { buildNoiseVolume, makeCloudSeaMaterial, makeHeroCloudMaterial, MAX_PL, MAX_PUFF, tri, fsCamera } from './clouds.js';
import { LOOKS } from './looks.js';

const V3 = THREE.Vector3;
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };

export class Engine {
  constructor(w = 1920, h = 1080, { canvas } = {}) {
    this.w = w; this.h = h;
    this.canvas = canvas || document.createElement('canvas');
    const r = this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas, antialias: false, alpha: false, reversedDepthBuffer: true, powerPreference: 'high-performance', preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.setSize(w, h, false); r.autoClear = false; r.toneMapping = THREE.NoToneMapping; r.info.autoReset = false;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.gl = r.getContext(); this.gl.getExtension('EXT_color_buffer_float'); this.gl.getExtension('EXT_float_blend'); this.gl.getExtension('OES_texture_float_linear');

    // --- scenes: world (lit by sun), hero (own film-style light rig), fx (additive / alpha, after clouds)
    this.world = new THREE.Scene(); this.hero = new THREE.Scene(); this.fx = new THREE.Scene(); this.fxFar = new THREE.Scene(); // fxFar: distant wisps and lightning, drawn before the hero's own cloud
    this.camera = new THREE.PerspectiveCamera(40, w / h, .05, 200000); this.camera._reversedDepth = true; this.camera.matrixAutoUpdate = false;
    this.cam = { pos: new V3(0, 2, 6), target: new V3(0, 1, 0), roll: 0, fov: 40, focus: 6, aperture: 0 };

    const sh = (l, size) => { l.castShadow = true; l.shadow.mapSize.set(size, size); l.shadow.bias = 0; l.shadow.normalBias = 0; l.shadow.radius = 1.5; return l; };
    this.sunW = sh(new THREE.DirectionalLight(0xffffff, 1), 4096); this.world.add(this.sunW, this.sunW.target);
    this.keyH = sh(new THREE.DirectionalLight(0xffffff, 1), 2048); this.rimH = new THREE.DirectionalLight(0xffffff, 1); this.rim2H = new THREE.DirectionalLight(0xffffff, 1); this.fillH = new THREE.HemisphereLight(0xffffff, 0x332211, 1);
    this.hero.add(this.keyH, this.keyH.target, this.rimH, this.rimH.target, this.rim2H, this.rim2H.target, this.fillH);
    this.shadow = { center: new V3(), radius: 600, heroCenter: new V3(0, 1, 0), heroRadius: 2.2 };

    this.noise = buildNoiseVolume(r);

    // --- shared uniforms ---
    const u = (v) => ({ value: v });
    this.U = {
      uSunDir: u(new V3(0, 1, 0)), uSunCol: u(new V3()), uZenith: u(new V3()), uMid: u(new V3()), uHorizon: u(new V3()), uGround: u(new V3()), uGlow: u(new V3()),
      uSunSize: u(.02), uGlowPow: u(8), uHorizonPow: u(5), uCirrus: u(.5), uSkyGain: u(1), uStars: u(0), uTime: u(0),
      uFogCol: u(new V3()), uFogSun: u(new V3()), uFogDen: u(0), uFogH: u(1000), uFogBase: u(0), uFogMax: u(1),
      tLin: u(null), uRes: u(new THREE.Vector2(w, h)), uCamPos: u(new V3()), tNoise: u(this.noise),
    };
    this.UV = { uViewC: u(new THREE.Matrix4()), uViewP: u(new THREE.Matrix4()), uLens: u(new THREE.Vector4(0, 10, 1, 0)) }; this.subI = 0; // lens-centre view now / one sub-frame ago → particle streaks
    this.lookToU = { sunDir: 'uSunDir', sunCol: 'uSunCol', sunSize: 'uSunSize', zenith: 'uZenith', mid: 'uMid', horizon: 'uHorizon', ground: 'uGround', glow: 'uGlow', glowPow: 'uGlowPow', horizonPow: 'uHorizonPow', cirrus: 'uCirrus', skyGain: 'uSkyGain', stars: 'uStars', fogCol: 'uFogCol', fogSun: 'uFogSun', fogDen: 'uFogDen', fogH: 'uFogH', fogBase: 'uFogBase', fogMax: 'uFogMax' };

    // --- targets ---
    const HF = THREE.HalfFloatType, F = THREE.FloatType, LF = THREE.LinearFilter, NF = THREE.NearestFilter;
    const rt = (W, H, type, f = LF, extra = {}) => new THREE.WebGLRenderTarget(W, H, { type, format: THREE.RGBAFormat, minFilter: f, magFilter: f, depthBuffer: false, generateMipmaps: false, ...extra });
    const depth = new THREE.DepthTexture(w, h, THREE.FloatType); depth.minFilter = depth.magFilter = NF;
    this.rtScene = rt(w, h, HF, LF, { depthBuffer: true, depthTexture: depth });
    this.rtLin = new THREE.WebGLRenderTarget(w, h, { type: F, format: THREE.RedFormat, minFilter: NF, magFilter: NF, depthBuffer: false });
    const cw = this.cw = Math.ceil(w / 2), ch = this.ch = Math.ceil(h / 2);
    this.rtSea = rt(cw, ch, HF); this.rtJin = rt(w, h, HF);
    this.rtAcc = rt(w, h, F, LF); this.rtRayMask = rt(cw >> 1, ch >> 1, HF); this.rtRayA = rt(cw >> 1, ch >> 1, HF); this.rtRayB = rt(cw >> 1, ch >> 1, HF);
    this.bl = []; let bw = w, bh = h; for (let i = 0; i < 8; i++) { bw = Math.max(2, bw >> 1); bh = Math.max(2, bh >> 1); this.bl.push({ d: rt(bw, bh, HF), u: rt(bw, bh, HF) }); }
    this.rtSt = [rt(w >> 2, h >> 2, HF), rt(w >> 2, h >> 2, HF)];
    this.U.tLin.value = this.rtLin.texture;

    // --- fullscreen passes ---
    this.fsScene = new THREE.Scene(); this.fsCam = fsCamera(); this.fsMesh = new THREE.Mesh(tri(), null); this.fsMesh.frustumCulled = false; this.fsScene.add(this.fsMesh);
    const fs = (frag, uniforms = {}, extra = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, vertexShader: FSQ_VERT, uniforms, fragmentShader: 'precision highp float; in vec2 vUv; out vec4 o;\n' + frag, ...extra });
    this.mLin = fs(`uniform highp sampler2D tD; uniform vec2 uP; void main(){ float d=texture(tD,vUv).r; o=vec4(d<=0.?1e7:min(uP.y/(d+uP.x),1e7)); }`, { tD: u(depth), uP: u(new THREE.Vector2()) });
    this.mSea = makeCloudSeaMaterial(this.noise); this.mJin = makeHeroCloudMaterial(this.noise);
    for (const m of [this.mSea, this.mJin]) for (const k in this.U) if (k !== 'tNoise') m.uniforms[k] = this.U[k];
    this.mComp = fs(`uniform sampler2D tLin,tSea,tJin; uniform mat4 uInvVP; uniform vec3 uCam,uCamF; uniform vec2 uHalf; uniform float uSeaOn,uJinOn;
      ${NOISE}${SKY}${FOG}
      vec4 up(sampler2D t,float lin){ vec2 q=vUv*uHalf-.5; vec2 i=floor(q),f=q-i; vec4 s=vec4(0.); float ws=0.; for(int y=0;y<2;y++)for(int x=0;x<2;x++){ vec2 uv=(i+vec2(x,y)+.5)/uHalf; float l=texture(tLin,uv).r; float w=(x==0?1.-f.x:f.x)*(y==0?1.-f.y:f.y); w*=1./(1e-3+abs(l-lin)/max(lin,.01))+1e-4; s+=texture(t,uv)*w; ws+=w; } return s/ws; }
      void main(){ vec4 wp=uInvVP*vec4(vUv*2.-1.,.5,1.); vec3 rd=normalize(wp.xyz/wp.w-uCam); float lin=texture(tLin,vUv).r; vec3 c; float T;
        if(lin>9e6){ c=skyFull(rd); T=0.; } else { vec4 a=aerial(uCam,rd,lin/max(dot(rd,uCamF),1e-3)); c=a.rgb; T=a.a; }
        if(uSeaOn>0.){ vec4 k=up(tSea,lin); c=c*k.a+k.rgb; T*=k.a; }
        if(uJinOn>0.){ vec4 k=texture(tJin,vUv); c=c*k.a+k.rgb; T*=k.a; }
        o=vec4(c,T); }`,
      { ...this.U, tSea: u(this.rtSea.texture), tJin: u(this.rtJin.texture), uInvVP: u(new THREE.Matrix4()), uCam: u(new V3()), uCamF: u(new V3()), uHalf: u(new THREE.Vector2(cw, ch)), uSeaOn: u(1), uJinOn: u(0) },
      { transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.SrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.mJinOver = fs(`uniform sampler2D tJin; void main(){ o=texture(tJin,vUv); }`, { tJin: u(this.rtJin.texture) },
      { transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.SrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
    this.mAcc = fs(`uniform sampler2D t; uniform float w; void main(){ vec3 c=texture(t,vUv).rgb; c=min(max(c,vec3(0.)),vec3(60.)); if(any(isnan(c))) c=vec3(0.); o=vec4(c*w,w); }`, { t: u(this.rtScene.texture), w: u(1) },
      { transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor });
    // fills the gaps between lens samples: a small disc blur sized by circle-of-confusion / sqrt(samples)
    this.mDof = fs(`uniform sampler2D t; uniform highp sampler2D tLin; uniform vec2 res; uniform float k,foc,rn; float coc(vec2 uv){ float z=max(texture(tLin,uv).r,.05); return min(k*abs(1./foc-1./z),60.); }
      void main(){ vec3 c=texture(t,vUv).rgb; float w=1.; float c0=coc(vUv); float cm=c0; for(int i=0;i<8;i++){ float a=float(i)*.7854; cm=max(cm,coc(vUv+vec2(cos(a),sin(a))*c0*.6/res)); } float R=max(c0,cm*.0)*rn; if(R>.6){ for(int i=1;i<22;i++){ float a=float(i)*2.399963,r=sqrt(float(i)/22.)*R; vec2 uv=vUv+vec2(cos(a),sin(a))*r/res; float q=coc(uv)*rn; float g=smoothstep(r*.45,r*.95+.3,q); c+=texture(t,uv).rgb*g; w+=g; } } o=vec4(c/w,1.); }`, { t: u(this.rtAcc.texture), tLin: this.U.tLin, res: u(new THREE.Vector2(w, h)), k: u(0), foc: u(1), rn: u(.3) });
    this.rtDof = rt(w, h, HF, LF);
    this.mDown = fs(`uniform sampler2D t; uniform vec2 px; uniform float thr; vec3 g(vec2 k){ return texture(t,vUv+k*px).rgb; }
      void main(){ vec3 a=g(vec2(-2,2)),b=g(vec2(0,2)),c=g(vec2(2,2)),d=g(vec2(-2,0)),e=g(vec2(0)),f=g(vec2(2,0)),h=g(vec2(-2,-2)),i=g(vec2(0,-2)),j=g(vec2(2,-2)),k=g(vec2(-1,1)),l=g(vec2(1,1)),m=g(vec2(-1,-1)),n=g(vec2(1,-1));
        vec3 r=e*.125+(a+c+h+j)*.03125+(b+d+f+i)*.0625+(k+l+m+n)*.125; if(thr>0.){ float q=max(r.r,max(r.g,r.b)); float s=clamp(q-thr*.6,0.,thr*.8); s=s*s/(thr*1.6+1e-4); r*=max(s,q-thr)/max(q,1e-4); r=min(r,vec3(24.)); } o=vec4(r,1.); }`, { t: u(null), px: u(new THREE.Vector2()), thr: u(0) });
    this.mUp = fs(`uniform sampler2D t,b; uniform vec2 px; uniform float k; vec3 g(vec2 q){ return texture(t,vUv+q*px).rgb; }
      void main(){ vec3 s=g(vec2(0))*4.+(g(vec2(1,0))+g(vec2(-1,0))+g(vec2(0,1))+g(vec2(0,-1)))*2.+g(vec2(1,1))+g(vec2(-1,1))+g(vec2(1,-1))+g(vec2(-1,-1)); o=vec4(texture(b,vUv).rgb+s/16.*k,1.); }`, { t: u(null), b: u(null), px: u(new THREE.Vector2()), k: u(1) });
    this.mStreak = fs(`uniform sampler2D t; uniform float s; uniform vec2 px; uniform float first; void main(){ vec3 c=vec3(0.); float w=0.; for(int i=-8;i<=8;i++){ float g=exp(-float(i*i)/26.); vec3 v=texture(t,vUv+vec2(float(i)*s*px.x,0.)).rgb; if(first>0.) v=max(v-1.6,0.); c+=v*g; w+=g; } o=vec4(c/w,1.); }`, { t: u(null), s: u(1), px: u(new THREE.Vector2()), first: u(0) });
    this.mRayMask = fs(`uniform sampler2D t,tLin; uniform vec2 sun; uniform float asp; void main(){ vec3 c=texture(t,vUv).rgb; float l=texture(tLin,vUv).r; float sky=smoothstep(3000.,20000.,l); vec2 d=(vUv-sun)*vec2(asp,1.); float f=exp(-dot(d,d)*5.); o=vec4(min(max(c-.7,0.),vec3(9.))*sky*f,1.); }`, { t: u(this.rtAcc.texture), tLin: this.U.tLin, sun: u(new THREE.Vector2()), asp: u(w / h) });
    this.mRay = fs(`uniform sampler2D t; uniform vec2 sun; uniform float len; ${NOISE} void main(){ vec2 d=(sun-vUv)*len/24.; vec2 p=vUv+d*hash12(gl_FragCoord.xy)*.5; vec3 c=vec3(0.); float w=1.,s=0.; for(int i=0;i<24;i++){ c+=texture(t,clamp(p,vec2(.001),vec2(.999))).rgb*w; s+=w; w*=.965; p+=d; } o=vec4(c/s,1.); }`, { t: u(null), sun: u(new THREE.Vector2()), len: u(1) });
    this.P = { // per-shot post parameters that film code may override each update
      flash: new THREE.Vector4(1, .85, .5, 0), fade: 1, zoomBlur: 0, zoomC: new THREE.Vector2(.5, .5), caBoost: 0, bloomBoost: 1,
    };
    this.mFinal = fs(`uniform sampler2D tA,tB,tS,tR,tM; uniform highp sampler2D tLin; uniform float clarity,sharp,exposure,contrast,sat,bloom,streak,rays,vignette,ca,grain,uT,fade,zoomBlur; uniform vec3 lift,gain,shadowTint,highTint; uniform vec4 flash; uniform vec2 res,zoomC;
      ${NOISE}
      vec3 aces(vec3 v){ v=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777)*v; vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081; v=a/b; return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*v,0.,1.); }
      vec3 src(vec2 uv){ vec2 d=uv-.5; float r2=dot(d,d); vec2 o1=d*ca*(1.+4.*r2); return vec3(texture(tA,uv-o1).r,texture(tA,uv).g,texture(tA,uv+o1).b); }
      void main(){ vec3 c;
        if(zoomBlur>0.){ c=vec3(0.); float s=0.; vec2 d=(vUv-zoomC)*zoomBlur; float j=hash12(gl_FragCoord.xy); for(int i=0;i<14;i++){ float k=(float(i)+j)/14.; float w=1.-k*.6; c+=src(vUv-d*k)*w; s+=w; } c/=s; } else { c=src(vUv); if(sharp>0.){ vec2 p1=1./res; vec3 a1=texture(tA,vUv+vec2(p1.x,0.)).rgb,a2=texture(tA,vUv-vec2(p1.x,0.)).rgb,a3=texture(tA,vUv+vec2(0.,p1.y)).rgb,a4=texture(tA,vUv-vec2(0.,p1.y)).rgb; vec3 mn=min(c,min(min(a1,a2),min(a3,a4))),mx=max(c,max(max(a1,a2),max(a3,a4))); vec3 hi=c*4.-a1-a2-a3-a4; c=clamp(c+hi*sharp,mn*.86,mx*1.10); } }
        { float l0=dot(c,vec3(.2126,.7152,.0722)),lm=dot(texture(tM,vUv).rgb,vec3(.1063,.3576,.0361)); float q=clamp((l0+.02)/(lm+.02),.2,3.2); c*=pow(q,clarity*(1.-.6*smoothstep(1.2,4.,l0))); }
        c=mix(c,texture(tB,vUv).rgb,bloom); c+=texture(tS,vUv).rgb*streak*vec3(1.,.74,.42); float nr=0.; for(int i=0;i<8;i++){ float a=float(i)*.785+.3; nr+=smoothstep(4.,140.,texture(tLin,vUv+vec2(cos(a),sin(a))*(i%2==0?1.5:4.)/res).r); } nr/=8.; vec3 ry=texture(tR,vUv).rgb*rays; ry=ry/(1.+.55*max(ry.r,ry.g)); c+=ry*mix(.22,1.,nr);
        c+=flash.rgb*flash.a;
        c*=exposure; vec2 d=(vUv-.5)*vec2(1.,.82); c*=mix(1.,smoothstep(.95,.18,length(d)*1.12),vignette);
        float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,sat); c=max(c,0.);
        c*=mix(shadowTint,highTint,smoothstep(.03,1.1,l));
        float pk=max(c.r,max(c.g,c.b)); vec3 a=aces(c*1.18); vec3 hp=c/max(pk,1e-4)*aces(vec3(pk*1.18)).g; c=mix(a,hp,.22);
        c=c*gain+lift*(1.-c); c=pow(max(c,0.),vec3(1./2.2));
        c=mix(c,c*c*(3.-2.*c),(contrast-1.)*2.2);
        float g=(hash12(gl_FragCoord.xy+fract(uT*7.13)*517.)+hash12(gl_FragCoord.yx+fract(uT*3.77)*911.)-1.); c+=g*grain*(.35+.65*(1.-l/(1.+l)));
        o=vec4(c*fade,1.); }`,
      { tLin: this.U.tLin, tA: u(this.rtAcc.texture), tB: u(null), tS: u(null), tR: u(this.rtRayA.texture), tM: u(null), clarity: u(.12), sharp: u(.16), exposure: u(1), contrast: u(1), sat: u(1), bloom: u(.1), streak: u(.1), rays: u(.4), vignette: u(.3), ca: u(.001), grain: u(.03), uT: u(0), fade: u(1), zoomBlur: u(0), lift: u(new V3()), gain: u(new V3()), shadowTint: u(new V3()), highTint: u(new V3()), flash: u(this.P.flash), res: u(new THREE.Vector2(w, h)), zoomC: u(this.P.zoomC) });

    // --- environment map from our own sky ---
    this.pmrem = new THREE.PMREMGenerator(r); this.envScene = new THREE.Scene();
    const envMat = (strips) => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { ...this.U, uKeyD: u(new V3(0, 1, 0)), uStrip: u(strips) }, vertexShader: `varying vec3 vD; void main(){ vD=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
      fragmentShader: `varying vec3 vD; uniform vec3 uKeyD; uniform float uStrip; ${NOISE}${SKY} void main(){ vec3 d=normalize(vD); vec3 c=skyBase(d); float n=fbm(d*3.2+4.,4); float cl=smoothstep(.10,-.12,d.y+ (n-.5)*.45); vec3 lit=(uHorizon*.75+uGlow*.35*pow(max(dot(d,uSunDir),0.),2.)); c=mix(c,mix(uGround*.55,lit,smoothstep(.35,.8,n)),cl); c*=.72+.56*smoothstep(.3,.7,n);
        c+=uSunCol*pow(max(dot(d,uSunDir),0.),260.)*3.;
        if(uStrip>0.){ vec3 k=normalize(uKeyD); vec3 s=normalize(cross(k,vec3(0.,1.,0.)))*sign(uStrip); float a=dot(d,normalize(k+s*.55)); c+=uStrip*vec3(5.2,4.5,3.4)*smoothstep(.955,.985,a); float b=dot(d,normalize(k-s*1.4-vec3(0.,.2,0.))); c+=uStrip*vec3(1.5,1.9,2.9)*smoothstep(.95,.98,b); float bk=smoothstep(.2,.9,-dot(d,k)); c*=1.-.35*bk; }
        gl_FragColor=vec4(max(c,0.),1.); }` });
    this.envMatW = envMat(0); this.envMatH = envMat(1); this.envMesh = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), this.envMatW); this.envScene.add(this.envMesh);
    this.envSig = ''; this.frameNo = 0; this.seaOn = true; this.onCamera = null; // onCamera(engine): late hook after camera is final
    this.setLook(LOOKS.dawn);
  }

  setLook(L) {
    this.L = L;
    for (const k in this.lookToU) { const t = this.U[this.lookToU[k]]; if (L[k].isVector3) t.value.copy(L[k]); else t.value = L[k]; }
    const m = this.mSea.uniforms; for (const k of ['cBase', 'cTop', 'cScale', 'cCover', 'cDens', 'cErode', 'cSoft', 'cAmb', 'cSun', 'cPowder', 'cWallH', 'deckLo', 'deckHi', 'deck', 'deckScale']) m[k].value = L[k];
    m.cTint.value.copy(L.cTint); m.cAmbT.value.copy(L.cAmbT); m.cAmbB.value.copy(L.cAmbB); m.cWall.value.set(L.cWallX, L.cWallZ, L.cWallR0, L.cWallR1);
    const setL = (l, c) => { l.color.setRGB(c.x, c.y, c.z); l.intensity = 1; };
    setL(this.sunW, L.key); setL(this.keyH, L.hKey); setL(this.rimH, L.hRim); setL(this.rim2H, L.hRim2);
    this.fillH.color.setRGB(L.hFill.x, L.hFill.y, L.hFill.z); this.fillH.groundColor.setRGB(L.hFill.x * .7, L.hFill.y * .5, L.hFill.z * .4); this.fillH.intensity = 1.2;
    this.world.environmentIntensity = L.env; this.hero.environmentIntensity = L.hEnv;
  }

  /** Point lights that illuminate the cloud volume (lightning, golden blasts). */
  setCloudLight(i, pos, radius, color) { this.mSea.uniforms.uPL.value[i].set(pos.x, pos.y, pos.z, radius); this.mSea.uniforms.uPLc.value[i].copy(color); }
  clearCloudLights() { for (let i = 0; i < MAX_PL; i++) this.mSea.uniforms.uPLc.value[i].set(0, 0, 0); }

  /** Jindouyun puffs: array of Vector4(x,y,z,r) in world space (max MAX_PUFF). Pass [] to hide. */
  setPuffs(list, opts = {}) {
    const m = this.mJin.uniforms, n = Math.min(list.length, MAX_PUFF); m.uN.value = n; if (!n) return;
    m.uLo.value.set(1e9, 1e9, 1e9); m.uHi.value.set(-1e9, -1e9, -1e9);
    for (let i = 0; i < n; i++) { const p = list[i]; m.uP.value[i].copy(p); const e = p.w * 1.35; m.uLo.value.min(_v.set(p.x - e, p.y - e, p.z - e)); m.uHi.value.max(_v.set(p.x + e, p.y + e, p.z + e)); }
    for (const k in opts) { const t = m[k]; if (t.value && t.value.copy) t.value.copy(opts[k]); else t.value = opts[k]; }
  }

  setCam(o) { const c = this.cam; if (o.pos) c.pos.copy(o.pos); if (o.target) c.target.copy(o.target); for (const k of ['roll', 'fov', 'focus', 'aperture']) if (o[k] !== undefined) c[k] = o[k]; }

  _applyCam(i, n) {
    const c = this.cam, cam = this.camera;
    cam.fov = c.fov; cam.aspect = this.w / this.h;
    const z = _a.copy(c.pos).sub(c.target).normalize(), up = _b.set(0, 1, 0); if (Math.abs(z.y) > .9995) up.set(0, 0, -1);
    const x = _c.crossVectors(up, z).normalize(), y = _d.crossVectors(z, x);
    if (c.roll) { const cr = Math.cos(c.roll), sr = Math.sin(c.roll); _v.copy(x).multiplyScalar(cr).addScaledVector(y, sr); y.multiplyScalar(cr).addScaledVector(x, -sr); x.copy(_v); }
    const jx = halton(i + 1, 2) - .5, jy = halton(i + 1, 3) - .5;
    let lx = 0, ly = 0; if (c.aperture > 0) { const a = i * 2.399963 + .6, r = Math.sqrt((i + .5) / n) * c.aperture; lx = Math.cos(a) * r; ly = Math.sin(a) * r; }
    this.UV.uViewP.value.copy(this.UV.uViewC.value); this.UV.uViewC.value.makeBasis(x, y, z).setPosition(c.pos).invert(); if (i === 0) this.UV.uViewP.value.copy(this.UV.uViewC.value); this.UV.uLens.value.set(c.aperture || 0, Math.max(.05, c.focus || 10), n, i === 0 && n > 1 ? 1 : 0);
    const m = cam.matrix; m.makeBasis(x, y, z); const px = c.pos.x + x.x * lx + y.x * ly, py = c.pos.y + x.y * lx + y.y * ly, pz = c.pos.z + x.z * lx + y.z * ly; m.setPosition(px, py, pz);
    cam.position.set(px, py, pz); cam.quaternion.setFromRotationMatrix(m); cam.matrixWorld.copy(m); cam.matrixWorldInverse.copy(m).invert(); cam.matrixWorldNeedsUpdate = false;
    cam.updateProjectionMatrix(); const e = cam.projectionMatrix.elements; e[8] += jx * 2 / this.w; e[9] += jy * 2 / this.h;
    if (c.aperture > 0) { e[8] -= lx * e[0] / c.focus; e[9] -= ly * e[5] / c.focus; }
    cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
    this.U.uCamPos.value.set(px, py, pz);
    this.invVP = (this.invVP || new THREE.Matrix4()).multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); this.camF = (this.camF || new V3()).copy(z).negate();
  }

  _lights(i, n) {
    const s = this.shadow, L = this.L, sd = L.sunDir;
    // jitter light directions over sub-frames → soft penumbrae
    const a = i * 2.399963, r = Math.sqrt((i + .5) / n);
    const place = (l, dir, center, rad, soft) => { const u = _a.set(0, 1, 0).cross(dir).normalize(), v = _b.crossVectors(dir, u); const d = _c.copy(dir).addScaledVector(u, Math.cos(a) * r * soft).addScaledVector(v, Math.sin(a) * r * soft).normalize();
      l.target.position.copy(center); l.position.copy(center).addScaledVector(d, rad * 3); l.target.updateMatrixWorld(); l.updateMatrixWorld(); const c = l.shadow.camera; if (c.right !== rad) { c.left = -rad; c.right = rad; c.top = rad; c.bottom = -rad; c.near = rad * .2; c.far = rad * 6; c.updateProjectionMatrix(); l.shadow.normalBias = rad / l.shadow.mapSize.x * 2.4; } };
    place(this.sunW, sd, s.center, s.radius, .012);
    // hero key is camera-relative (azimuth 0 = from camera)
    const cam = this.camera; const kd = L.hKeyDir; const f = _d.set(-this.camF.x, 0, -this.camF.z); if (f.lengthSq() < 1e-4) f.set(0, 0, 1); f.normalize(); const rt = _e.set(f.z, 0, -f.x);
    this.heroKeyDir = (this.heroKeyDir || new V3()).set(f.x * kd.z + rt.x * kd.x, kd.y, f.z * kd.z + rt.z * kd.x).normalize(); if (s.heroKey) this.heroKeyDir.copy(s.heroKey).normalize();
    place(this.keyH, this.heroKeyDir, s.heroCenter, s.heroRadius, .05);
    this.rimH.target.position.copy(s.heroCenter); this.rimH.position.copy(s.heroCenter).addScaledVector(s.heroRim || sd, 50); this.rimH.updateMatrixWorld(); this.rimH.target.updateMatrixWorld();
    this.rim2H.target.position.copy(s.heroCenter); this.rim2H.position.copy(s.heroCenter).addScaledVector(rt, -30).addScaledVector(f, -22).add(_a.set(0, 9, 0)); this.rim2H.updateMatrixWorld(); this.rim2H.target.updateMatrixWorld();
    this.mJin.uniforms.uHDir.value.copy(this.heroKeyDir); this.mJin.uniforms.uHLight.value.copy(L.hKey);
  }

  _env() {
    const L = this.L; const f = (v) => v.isVector3 ? `${v.x.toFixed(2)},${v.y.toFixed(2)},${v.z.toFixed(2)}` : v.toFixed(2);
    const q = this.heroKeyDir || new V3(0, 1, 0); const sig = ['sunDir', 'sunCol', 'zenith', 'mid', 'horizon', 'ground', 'glow'].map(k => f(L[k])).join('|') + `|${q.x.toFixed(1)},${q.y.toFixed(1)},${q.z.toFixed(1)}`;
    if (sig === this.envSig) return; this.envSig = sig;
    const oldW = this.envW, oldH = this.envH;
    this.envMesh.material = this.envMatW; this.envW = this.pmrem.fromScene(this.envScene, .02, .1, 100);
    this.envMatH.uniforms.uKeyD.value.copy(q); this.envMesh.material = this.envMatH; this.envH = this.pmrem.fromScene(this.envScene, .01, .1, 100);
    this.world.environment = this.envW.texture; this.hero.environment = this.envH.texture; oldW && oldW.dispose(); oldH && oldH.dispose();
  }

  pass(mat, target) { this.fsMesh.material = mat; this.renderer.setRenderTarget(target); this.renderer.render(this.fsScene, this.fsCam); }

  /** Render one output frame. update(ts, i, n) must pose everything for time ts and call setCam/setLook. */
  render(t, { samples = 16, shutter = 1 / 120, update, seaSteps = 72 } = {}) {
    const r = this.renderer, gl = this.gl; const n = samples;
    r.setRenderTarget(this.rtAcc); r.setClearColor(0, 0); r.clear();
    for (let i = 0; i < n; i++) {
      const ts = t + ((i + .5) / n - .5) * shutter;
      this.subI = i; update && update(ts, i, n);
      this.U.uTime.value = ts;
      this._applyCam(i, n); this.onCamera && this.onCamera(this); this._lights(i, n); if (i === 0) this._env();
      const cam = this.camera;
      r.setRenderTarget(this.rtScene); r.setClearColor(0, 1); r.clear(true, true, false);
      r.render(this.world, cam);
      r.setRenderTarget(this.rtScene); r.render(this.hero, cam);
      const e = cam.projectionMatrix.elements; this.mLin.uniforms.uP.value.set(e[10], e[14]); this.pass(this.mLin, this.rtLin);
      const jinOn = this.mJin.uniforms.uN.value > 0;
      for (const m of [this.mSea, this.mJin, this.mComp]) { m.uniforms.uInvVP.value.copy(this.invVP); m.uniforms.uCam.value.copy(cam.position); m.uniforms.uCamF.value.copy(this.camF); }
      const seed = i + (this.frameNo % 61) * n; this.mSea.uniforms.uSeed.value = seed; this.mJin.uniforms.uSeed.value = seed; this.mSea.uniforms.uSteps.value = seaSteps;
      if (this.seaOn) this.pass(this.mSea, this.rtSea); if (jinOn) this.pass(this.mJin, this.rtJin);
      this.mComp.uniforms.uSeaOn.value = this.seaOn ? 1 : 0; const far = this.fxFar.children.some(m => m.visible); this.mComp.uniforms.uJinOn.value = jinOn && !far ? 1 : 0;
      this.pass(this.mComp, this.rtScene);
      if (far) { r.setRenderTarget(this.rtScene); r.render(this.fxFar, cam); if (jinOn) this.pass(this.mJinOver, this.rtScene); }
      if (this.fx.children.length) { r.setRenderTarget(this.rtScene); r.render(this.fx, cam); }
      this.mAcc.uniforms.w.value = 1 / n; this.pass(this.mAcc, this.rtAcc);
    }
    this.frameNo++; const c = this.cam; this.src = this.rtAcc;
    if (c.aperture > 0) { const q = this.mDof.uniforms; q.k.value = c.aperture * this.h * .5 / Math.tan(c.fov * Math.PI / 360); q.foc.value = c.focus; q.rn.value = 1.45 / Math.sqrt(n); this.pass(this.mDof, this.rtDof); this.src = this.rtDof; }
    this.mFinal.uniforms.tA.value = this.src.texture; this.mRayMask.uniforms.t.value = this.src.texture;
    this._post(t);
  }

  _post(t) {
    const L = this.L, P = this.P; const px = (rt) => _p.set(1 / rt.width, 1 / rt.height);
    let src = this.src; this.bl.forEach((b, i) => { const m = this.mDown.uniforms; m.t.value = src.texture; m.px.value.copy(px(src)); m.thr.value = 0; this.pass(this.mDown, b.d); src = b.d; });
    let up = this.bl[7].d; const KK = [.75, .85, .95, 1.0, 1.0, .9, .8]; for (let i = 6; i >= 0; i--) { const m = this.mUp.uniforms; m.t.value = up.texture; m.b.value = this.bl[i].d.texture; m.px.value.copy(px(up)); m.k.value = KK[i]; this.pass(this.mUp, this.bl[i].u); up = this.bl[i].u; }
    this.mUp.uniforms.t.value = this.bl[5].d.texture; this.mUp.uniforms.b.value = this.bl[4].d.texture; this.mUp.uniforms.px.value.copy(px(this.bl[5].d)); this.mUp.uniforms.k.value = 1; this.rtMid = this.rtMid || this.bl[4].u.clone(); this.pass(this.mUp, this.rtMid);
    // energy normalise: sum of octave weights
    let norm = 1; for (let i = 6; i >= 0; i--) norm = 1 + KK[i] * norm; this.bloomNorm = norm;
    const st = this.mStreak.uniforms; let s0 = this.bl[1].d; for (let k = 0; k < 4; k++) { const dst = this.rtSt[k % 2]; st.t.value = s0.texture; st.s.value = [1, 4, 11, 24][k]; st.px.value.copy(px(this.rtSt[0])); st.first.value = k === 0 ? 1 : 0; this.pass(this.mStreak, dst); s0 = dst; }
    // god rays
    const sd = _a.copy(L.sunDir); const f = sd.dot(this.camF); let raysK = 0;
    if (f > .02) { _v.copy(this.camera.position).addScaledVector(L.sunDir, 1e5).project(this.camera); const sx = _v.x * .5 + .5, sy = _v.y * .5 + .5; raysK = THREE.MathUtils.smoothstep(f, .15, .6) * L.rays; const off = Math.max(Math.abs(sx - .5), Math.abs(sy - .5)); raysK *= 1 - THREE.MathUtils.smoothstep(off, .7, 1.5);
      this.mRayMask.uniforms.sun.value.set(sx, sy); this.pass(this.mRayMask, this.rtRayMask); this.mRay.uniforms.sun.value.set(sx, sy);
      this.mRay.uniforms.t.value = this.rtRayMask.texture; this.mRay.uniforms.len.value = .25; this.pass(this.mRay, this.rtRayB); this.mRay.uniforms.t.value = this.rtRayB.texture; this.mRay.uniforms.len.value = .95; this.pass(this.mRay, this.rtRayA); }
    const u = this.mFinal.uniforms; for (const k of ['exposure', 'contrast', 'sat', 'vignette', 'grain', 'streak']) u[k].value = L[k]; for (const k of ['lift', 'gain', 'shadowTint', 'highTint']) u[k].value.copy(L[k]);
    u.bloom.value = 1; u.rays.value = raysK; u.ca.value = L.ca + P.caBoost; u.uT.value = t; u.fade.value = P.fade; u.zoomBlur.value = P.zoomBlur;
    // bloom mixes the normalised pyramid
    const bk = Math.min(L.bloom * P.bloomBoost, .6); u.bloom.value = bk; this.mUpNorm = norm;
    u.tB.value = this._normBloom(up, 1 / norm); u.tS.value = s0.texture; u.tM.value = this.rtMid.texture; u.clarity.value = L.clarity; u.sharp.value = L.sharp;
    this.pass(this.mFinal, null);
  }
  _normBloom(rt, k) { if (!this.mNorm) { this.mNorm = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, vertexShader: FSQ_VERT, uniforms: { t: { value: null }, s: { value: 1 } }, fragmentShader: 'precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D t; uniform float s; void main(){ o=vec4(texture(t,vUv).rgb*s,1.); }' }); this.rtBN = this.bl[0].u.clone(); } this.mNorm.uniforms.t.value = rt.texture; this.mNorm.uniforms.s.value = k; this.pass(this.mNorm, this.rtBN); return this.rtBN.texture; }

  readPixels() { const gl = this.gl; const b = new Uint8Array(this.w * this.h * 4); this.renderer.setRenderTarget(null); gl.readPixels(0, 0, this.w, this.h, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; }
}
const _v = new V3(), _a = new V3(), _b = new V3(), _c = new V3(), _d = new V3(), _e = new V3(), _p = new THREE.Vector2();
