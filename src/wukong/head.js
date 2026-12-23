// Sun Wukong's head. Sculpted as an SDF in units of 10 cm (U), expression = one GLSL displacement field shared by skin, fur and teeth.
import * as THREE from 'three';
import { smin, smax, ell, sph, cap, curve, clamp, sat, mix, sstep, meshSDF, rng, vnoise, tube, sheet, merge, xf, geo, paintAll } from './sdf.js';
import { wmat, col, goldMat, ORN } from './mat.js';
import { makeHair, emptyStrands, scatter } from './hair.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const S = .1;                                   // U → metres
const E = [.435, .115, .60], ER = .34;                 // eye centre / radius
const MW = .585, MY = -.665;                             // mouth half width / height
const ym = (x) => MY + .42 * x * x, g0 = (x) => .12 * Math.max(1 - (x / MW) ** 2, 0);
const TI = -.86, TO = 1.02;                            // inner / outer canthus azimuth (rad)
const canth = (t) => mix(-.24, .27, t), bump = (t) => Math.pow(Math.max(Math.sin(Math.PI * clamp(Math.pow(t, .88), 0, 1)), 0), .72);
export const lidUp = (t, k) => canth(t) + bump(t) * mix(.45, -.16, k);   // k: 0 open … 1 shut
export const lidLo = (t, k) => canth(t) - bump(t) * mix(.36, .16, k);

let EARS = true; export const skullSDF = (x, y, z) => { EARS = false; const d = headSDF(x, y, z); EARS = true; return d; };
function headSDF(X, y, z) {
  const x = Math.abs(X);
  let d = ell(x, y, z, 0, .40, -.14, 1.04, 1.08, 1.14);
  d = smin(d, ell(x, y, z, 0, -.44, .10, .86, .76, .84), .45);
  d = smin(d, cap(x, y, z, 0, -.7, -.35, 0, -2.4, -.55, .52, .50), .30);
  d = smin(d, cap(x, y, z, .13, .47, .97, .82, .66, .58, .15, .11), .22);       // brow ridge, swept up
  d = smin(d, sph(x, y, z, .68, -.20, .62, .30), .32);                          // cheekbones
  const muz = ell(x, y, z, 0, -.56, .87, .71, .45, .57);                        // full, forward simian muzzle
  d = smin(d, muz, .24);
  d = smin(d, ell(x, y, z, 0, -1.02, .74, .33, .17, .28), .24);                 // short chin
  // orbit
  d = smin(d, sph(x, y, z, E[0], E[1], E[2], .392), .10);
  // nose: short, slightly upturned, with wings
  d = smin(d, cap(x, y, z, 0, .36, .99, 0, -.08, 1.17, .135, .13), .18);
  d = smin(d, ell(x, y, z, 0, -.175, 1.235, .135, .105, .125), .10);
  d = smin(d, ell(x, y, z, .165, -.215, 1.165, .098, .078, .11), .07);
  d = smax(d, -ell(x, y, z, .088, -.285, 1.29, .048, .040, .085), .035);
  // philtrum, nasolabial fold
  d = smax(d, -cap(x, y, z, 0, -.32, 1.385, 0, -.50, 1.455, .050), .06);
  d = smax(d, -cap(x, y, z, .25, -.16, 1.23, .82, -.50, .97, .006, .020), .16);
  // eye opening
  const qx = x - E[0], qy = y - E[1], qz = z - E[2], r = Math.hypot(qx, qy, qz) + 1e-6;
  if (qz > -.05 && r < .8) {
    const th = Math.atan2(qx, qz), ph = Math.asin(clamp(qy / r, -1, 1)), t = (th - TI) / (TO - TI), tc = clamp(t, 0, 1); let a;
    const a1 = Math.max(ph - lidUp(tc, 0), lidLo(tc, 0) - ph);
    if (t > 0 && t < 1) a = a1; else a = Math.hypot((t - tc) * (TO - TI), Math.max(a1, 0));
    d = smax(d, -Math.max((a - .115) * r * .92, r - .50), .035);
  }
  d = smin(d, ell(x, y, z, .188, .020, .790, .066, .056, .066), .045);          // caruncle closes the inner corner
  // ears
  if (x > .75 && EARS) {
    const es = 1.30, ex = (x - 1.10) * es, ey = (y - .10) * es, ez = (z + .16) * es, c = .84, s = .54; const u = ex * c + ez * s, w = -ex * s + ez * c; // normal u: outward + forward
    const pt = ey > 0 ? 1.18 : 1; let ear = ell(u, ey, w, .02, .02, -.08, .085, .46 * pt, .37);
    ear = smax(ear, -ell(u, ey, w, .130, .03, -.05, .120, .36, .27), .06); ear = smin(ear, ell(u, ey, w, .03, -.05, .06, .05, .15, .05), .06);
    ear = smin(ear, ell(u, ey - .40 , w + .20, .0, 0, 0, .05, .20, .10), .10); d = smin(d, ear / es, .08);
  }
  // mouth: rounded lips around a lens-shaped opening
  if (z > .2 && y < -.2 && y > -1.3) {
    const g = g0(x), sl = .84 * x; let dl;
    if (x < MW) dl = (Math.abs(y - ym(x)) - g) / Math.sqrt(1 + Math.pow(Math.max(sl, .24 * x / MW), 2) * .6); else dl = Math.hypot(x - MW, y - ym(MW));
    const taper = mix(.052, .022, sstep(.25, 1, x / MW)) * (y < ym(x) ? 1.35 : 1);
    const lip = Math.hypot(Math.max(d, -.02) * .9, dl - taper * .75) - taper; d = smin(d, lip, .055);
    d = smax(d, -Math.max(dl, .42 - z), .030);
  }
  return d;
}
// signed distance (U) outside the heart-shaped face mask – >0 is fur
const hw = curve([[-1.5, .02], [-1.28, .10], [-1.08, .30], [-.85, .54], [-.5, .74], [-.1, .88], [.25, .95], [.55, .90], [.8, .70], [.95, .45], [1.05, .2]]);
export function furD(x, y, z) {
  const ax = Math.abs(x); const top = .74 + .24 * sstep(.02, .42, ax) - .35 * sstep(.62, 1.0, ax);
  let d = Math.max(ax - hw(y), y - top, -1.13 - y); d = Math.max(d, (.18 - z) * .8);
  return d + (vnoise(x * 9 + 5, y * 9, z * 9) - .5) * .10 + (vnoise(x * 31 + 5, y * 31, z * 31) - .5) * .05;
}
function paintHead(X, y, z, nx, ny, nz, o) {
  const x = Math.abs(X), f = furD(X, y, z); const n1 = vnoise(X * 7, y * 7, z * 7), n2 = vnoise(X * 23 + 4, y * 23, z * 23);
  // warm peach base, lighter muzzle
  let r = .74, g = .335, b = .185; const m = (R, G, B, k) => { k = sat(k); r = mix(r, R, k); g = mix(g, G, k); b = mix(b, B, k); };
  m(.93, .64, .435, sstep(1.0, .50, Math.hypot(x / .84, (y + .62) / .60, (z - 1.08) / .7)) * .95);
  m(.80, .24, .14, sstep(.28, .0, Math.hypot(x, (y + .20) * 1.1, z - 1.3)) * .55);
  // crimson opera heart around the eyes, sweeping up and out
  const ex = (x - .47) / .44, ey = (y - .17 - .22 * (x - .4)) / .33; const e = Math.hypot(ex, ey), br = Math.hypot(x / .22, (y - .24) / .30);
  m(.50, .035, .022, sstep(1.42, .72, Math.min(e, br + .35) + (n1 - .5) * .12) * .93);
  m(.90, .50, .17, sstep(.085, .03, Math.abs(Math.min(e, br + .35) - 1.47)) * .55 * sstep(.4, .7, z));
  // lips
  if (z > .5) { const dl = x < MW ? Math.abs(Math.abs(y - ym(x)) - g0(x)) : Math.hypot(x - MW, y - ym(MW)); m(.50, .15, .11, sstep(.095, .03, dl) * .75); }
  // eyeliner
  const qx = x - E[0], qy = y - E[1], qz = z - E[2], rr = Math.hypot(qx, qy, qz), th = Math.atan2(qx, qz), ph = Math.asin(clamp(qy / rr, -1, 1)), t = (th - TI) / (TO - TI), tc = clamp(t, 0, 1);
  if (qz > -.2 && rr < .62) { const a = Math.max(ph - lidUp(tc, 0), lidLo(tc, 0) - ph, Math.abs(t - tc) * 2.6); const inr = sstep(.16, .02, t); m(mix(.018, .20, inr), mix(.006, .022, inr), mix(.005, .015, inr), sstep(.185, .125, a) * .9 * sstep(-.22, -.05, t)); if (x < .30) m(.30, .035, .024, sstep(.085, .05, Math.hypot(x - .195, y - .022, z - .84)) * .8); }
  if (z > 1.1) m(.16, .035, .025, sstep(.075, .030, Math.hypot(x - .090, (y + .288) * 1.2)) * .85); // nostrils
  // whisker follicles on the muzzle
  if (z > .8 && y < -.30 && y > -.62 && x > .14 && x < .58) { const gx = x * 11 + Math.floor(y * 13) * .5, gy = y * 13; const fx = gx - Math.floor(gx) - .5, fy = gy - Math.floor(gy) - .5; m(.30, .10, .06, sstep(.30, .12, Math.hypot(fx, fy)) * .75); }
  { const wx = x - .76, wy = y - .245, along = wx * .80 + wy * .60, acr = Math.abs(-wx * .60 + wy * .80 - along * along * .35); if (along > -.12 && along < .42 && z > .1) m(.02, .006, .005, sstep(.055 * (1 - along / .42) + .012, .0, acr) * .95); }
  // ears
  if (x > .98) { m(.66, .25, .15, .85); m(.36, .07, .045, sstep(.16, .02, Math.hypot(x - 1.16, (y - .10) * .6, (z + .16) * .8)) * .7); }
  r *= .90 + .2 * n1; g *= .88 + .2 * n1 + .06 * n2; b *= .88 + .2 * n1;
  // fur bed
  const earS = x > 1.03 && Math.abs(y - .13) < .46 && z > -.62 && nz > -.35;
  if (earS && nx * Math.sign(X) > 0) { const eu = Math.hypot((y - .12) / .25, (z + .16) / .21); m(.70, .29, .18, 1); m(.42, .09, .06, sstep(.95, .35, eu) * .8); }
  const k = sstep(-.02, .10, f) * (earS ? .1 : 1); m(.42, .17, .055, sstep(-.16, .02, f) * .55 * (earS ? 0 : 1)); m(.17, .055, .014, k); o[3] = k;
  // mouth cavity
  if (z > .3 && y < -.3 && y > -1.2) { const dl = (Math.abs(y - ym(x)) - g0(x)); if (x < MW + .02 && dl < .035) { const deep = sstep(1.28 - .95 * x * x, 1.15 - .95 * x * x, z); m(.10, .010, .008, deep); if (deep > .5) o[3] = -1; } }
  o[0] = r; o[1] = g; o[2] = b;
}

// ---- expression field -------------------------------------------------------------------------------------
export const FACE_GLSL = /* glsl */`
uniform vec4 fA,fB,fC; // fA grin smirk jaw blow · fB browUpL browUpR angry squint · fC cheek pucker earL earR
float fy0(float x){ return ${MY.toFixed(3)}+.42*x*x; }
vec3 jawRot(vec3 p,float a){ vec2 q=p.yz-vec2(-.18,-.05); float c=cos(a),s=sin(a); return vec3(p.x,vec2(q.x*c-q.y*s,q.x*s+q.y*c)+vec2(-.18,-.05)); }
vec3 faceU(vec3 p){
  vec3 d=vec3(0.); float sd=p.x>=0.?1.:-1., ax=abs(p.x); float fr=smoothstep(.15,.65,p.z);
  float sL=smoothstep(-.30,.45,p.x), sR=1.-sL; float g=clamp(fA.x+fA.y*sL,0.,1.35), blow=fA.w;
  float u=clamp(p.x/${MW.toFixed(3)},-1.25,1.25), u2=min(u*u,1.), q=pow(max(1.-u2,0.),.62); float y0=fy0(p.x), gg=.12*max(1.-u*u,0.);
  float k=mix(.82+.27*g,.34,blow);
  float lift=u2*(-.075+.235*g)-.02*g*(1.-u2)-.07*fA.y*sR*u2+.105*fA.y*sL*u2*u2;
  float up=q*(.004+.105*fA.x)+fA.y*.115*q*smoothstep(-.25,.65,u), lo=q*(.004+.100*fA.x)+fA.y*.045*q*smoothstep(-.1,.7,u);
  up=mix(up,.20*q,blow*.55); lo=mix(lo,.16*q,blow*.55);
  float ey=max(abs(p.y-y0)-gg,0.), ex=max(ax-${MW.toFixed(3)},0.); float ds=length(vec2(ey,ex*1.1)); float wm=exp(-ds*ds/.085)*fr;
  float s=clamp((p.y-y0)/max(gg*.55,.012),-1.,1.);
  float dy=lift+(s>0.?s*(up-gg):s*(lo-gg));
  d.x+=p.x*(k-1.)*wm; d.y+=dy*wm; d.z+=-(k-1.)*ax*.85*u2*wm;
  d.z+=blow*.17*exp(-ds*ds/.05)*fr*(1.-.35*u2);
  vec3 c=p-vec3(sd*.66,-.20,.78); float w=exp(-dot(c,c)/.085); d+=w*(g*vec3(sd*.055,.135,.075)+fC.x*vec3(sd*.10,.0,.10)-blow*vec3(sd*.05,0.,.04));
  c=p-vec3(sd*.77,-.47,.90); w=exp(-dot(c,c)/.0070); d+=-w*(fA.y*sL*.085+fA.x*.035)*vec3(sd*.7,0.,.75);
  c=p-vec3(sd*.15,-.24,1.17); w=exp(-dot(c,c)/.012); d+=w*g*vec3(sd*.035,.030,-.01);
  c=p-vec3(0.,-.18,1.25); w=exp(-dot(c,c)/.03); d+=w*vec3(0.,.03*g,0.);
  // brows
  float ub=p.x>=0.?fB.x:fB.y; c=(p-vec3(sd*.48,.56,.88))/vec3(.44,.22,.6); w=exp(-dot(c,c)); d+=w*ub*vec3(0.,.225,-.02);
  c=(p-vec3(sd*.17,.46,1.03))/vec3(.20,.20,.4); w=exp(-dot(c,c)); d+=w*fB.z*vec3(-sd*.055,-.155,.055);
  c=(p-vec3(sd*.82,.66,.58))/vec3(.26,.2,.4); w=exp(-dot(c,c)); d+=w*fB.z*vec3(.0,.085,0.);
  c=(p-vec3(sd*.45,-.16,.92))/vec3(.34,.16,.4); w=exp(-dot(c,c)); d+=w*(fB.w+.35*g)*vec3(0.,.085,.03);
  // ears swivel about their root
  float we=smoothstep(.98,1.16,ax)*smoothstep(.80,.55,abs(p.y-.12))*smoothstep(-1.,-.70,p.z); if(we>0.){ float ea=(p.x>=0.?fC.z:fC.w)*we; vec2 er=vec2(ax-1.02,p.z+.16); d+=vec3(sd*er.y*ea,-abs(ea)*er.x*.35,-er.x*ea*1.15); }
  // jaw
  float inM=1.-smoothstep(.85,1.25,abs(u)); float wj=smoothstep(mix(.42,.012,inM),mix(-.32,-.012,inM),p.y-y0)*smoothstep(-.45,.45,p.z)*smoothstep(-1.9,-1.35,p.y); vec3 pj=p+d; d+=(jawRot(pj,fA.z*.40)-pj)*wj;
  return d;
}
vec3 faceDef(vec3 p){ return faceU(p*${(1 / S).toFixed(1)})*${S.toFixed(2)}; }
`;

export function buildHead(engine) {
  const g = new THREE.Group(); const R = rng(77);
  const fu = { fA: { value: new THREE.Vector4() }, fB: { value: new THREE.Vector4() }, fC: { value: new THREE.Vector4() } };
  // ---- skin
  const geom = meshSDF(headSDF, [-1.62, -1.95, -1.42], [1.62, 1.6, 1.52], .024, { paint: paintHead, scale: S, lip: 1.45 });
  const skin = wmat({ color: 0xffffff, roughness: .52, metalness: 0, clearcoat: .06, clearcoatRoughness: .5 }, {
    paint: true, uniforms: fu, vpars: FACE_GLSL,
    vnormal: `vec3 fd0=faceDef(position); { vec3 t1=normalize(abs(normal.y)<.9?cross(normal,vec3(0.,1.,0.)):cross(normal,vec3(1.,0.,0.))),t2=cross(normal,t1); const float e=.0011; vec3 a=t1*e+faceDef(position+t1*e)-fd0,b=t2*e+faceDef(position+t2*e)-fd0; vec3 nn=cross(a,b); objectNormal=normalize(dot(nn,normal)<0.?-nn:nn); }`,
    vert: `transformed+=fd0;`,
    height: `float a=vnoise(p*900.)*.45+vnoise(p*2100.)*.25; float f=fbm(p*vec3(260.,120.,260.),3); vec3 q=p*10.; float ax=abs(q.x); vec2 e=(vec2(ax,q.y)-vec2(.44,.10)); float r=length(e*vec2(.82,1.25)); float un=smoothstep(-.10,-.24,e.y)*smoothstep(.62,.40,r)*smoothstep(.30,.36,r); float wr=sin(r*70.+vnoise(q*9.)*2.5)*un*2.2; float fo=smoothstep(.55,.70,q.y)*smoothstep(1.,.85,q.y)*smoothstep(.5,.2,ax); wr+=sin(q.y*62.+cos(q.x*4.)*3.+vnoise(q*6.)*2.)*fo*1.6; float mz=smoothstep(.10,.0,abs(length((vec2(ax,q.y)-vec2(0.,-.55))/vec2(.86,.60))-1.)); wr-=mz*1.2; float nb=smoothstep(.12,.05,ax)*smoothstep(.02,.14,q.y)*smoothstep(.42,.28,q.y); wr+=sin(q.y*85.)*nb*1.5; return (a+f*.5+wr)*(1.-smoothstep(.2,.8,vPaint.a));`, bump: .00024,
    rough: `roughnessFactor=mix(roughnessFactor+.14*vnoise(vOP*300.)-.05,.95,smoothstep(.1,.7,vPaint.a)); if(vPaint.a<-.5) roughnessFactor=.25;`,
    emissive: `float sk=1.-smoothstep(.0,.6,abs(vPaint.a)); totalEmissiveRadiance+=diffuseColor.rgb*wrapSSS(normal,vec3(.95,.30,.16),.55)*.22*sk; float fr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),3.); totalEmissiveRadiance+=diffuseColor.rgb*vec3(1.,.45,.25)*fr*.30*sk;
      { vec3 q=vOP*10.; float ear=smoothstep(1.02,1.18,abs(q.x))*smoothstep(.66,.46,abs(q.y-.13))*smoothstep(-.95,-.6,q.z); if(ear>0.){ vec3 tr=vec3(0.); vec3 V=normalize(vViewPosition);
        #if NUM_DIR_LIGHTS > 0
        for(int i=0;i<NUM_DIR_LIGHTS;i++){ vec3 Ld=directionalLights[i].direction; float b=max(dot(-normal,Ld),0.), f=pow(max(dot(-V,Ld),0.),2.); tr+=(b*.55+f*.75)*directionalLights[i].color; }
        #endif
        float vn=smoothstep(.62,.80,ridged2(vec2(q.y*3.2,q.z*4.1)+3.,3)); totalEmissiveRadiance+=tr*vec3(.95,.17,.045)*ear*.17*(1.-.55*vn); } }`,
  });
  const face = new THREE.Mesh(geom, skin); face.castShadow = face.receiveShadow = true; face.customDepthMaterial = skin.userData.depth; g.add(face); face.userData.bake = { rough: .6, metal: 0 };

  // ---- eyes
  const eyes = [], eyeU = { uGlow: { value: 1 }, uPupil: { value: 1 }, uTimeE: { value: 0 } };
  const eg = new THREE.SphereGeometry(ER * S, 64, 48);
  for (const s of [1, -1]) {
    const U = { ...eyeU, uUp: { value: .4 }, uLow: { value: -.3 }, uGz: { value: new THREE.Vector2() }, uSide: { value: s }, uKL: { value: 0 } };
    const m = wmat({ color: 0xffffff, roughness: .42, metalness: 0, specularIntensity: .4, clearcoat: .85, clearcoatRoughness: .05 }, {
      uniforms: U, vpars: `varying vec3 vEyeZ,vEyeY,vEyeX;`, vert: `vEyeZ=normalMatrix*vec3(0.,0.,1.); vEyeY=normalMatrix*vec3(0.,1.,0.); vEyeX=normalMatrix*vec3(1.,0.,0.);`, pars: `varying vec3 vEyeZ,vEyeY,vEyeX; uniform float uGlow,uPupil,uUp,uLow,uTimeE,uSide,uKL; uniform vec2 uGz;
        vec4 iris(vec3 d,vec3 vd){ float a=acos(clamp(d.z,-1.,1.)); float t=atan(d.y,d.x); return vec4(a,t,0.,0.); }`,
      color: `vec3 d=normalize(vOP); float a=acos(clamp(d.z,-1.,1.)),t=atan(d.y,d.x); float IR=.535;
        vec3 scl=mix(vec3(.46,.235,.070),vec3(.17,.036,.008),smoothstep(IR*.98,1.10,a)); float vein=smoothstep(.72,.95,ridged2(vec2(t*3.,a*4.),4))*smoothstep(IR+.05,1.1,a); scl=mix(scl,vec3(.50,.05,.02),vein*.6);
        float ir=a/IR; float fib=fbm(vec3(cos(t)*7.,sin(t)*7.,ir*1.4),4); float fine=vnoise(vec3(cos(t)*26.,sin(t)*26.,ir*2.6));
        vec3 ic=mix(vec3(.62,.30,.045),vec3(.42,.085,.006),smoothstep(.40,.85,ir+(fib-.5)*.35)); ic*=.35+.55*fine;
        float lim=smoothstep(.80,.93,ir)*(1.-smoothstep(1.01,1.13,ir)); vec3 c=mix(scl,ic,1.-smoothstep(.97,1.03,ir)); c=mix(c,vec3(.016,.004,.002),lim*.97);
        float pr=.40*uPupil; float pu=smoothstep(pr+.025,pr-.025,ir); c=mix(c,vec3(.002,.001,.001),pu); diffuseColor.rgb=c;`,
      emissive: `vec3 d=normalize(vOP); float a=acos(clamp(d.z,-1.,1.)),t=atan(d.y,d.x); float IR=.535; float ir=a/IR; vec2 dd=vec2(cos(t),sin(t)); float fine=vnoise(vec3(dd*34.,ir*2.2)); float fib=fbm(vec3(dd*8.,ir*1.3),4);
        float fl=vnoise(vec3(dd*13.,ir*1.6-uTimeE*.55)); fl=smoothstep(.38,.85,fl*.75+fine*.35); float pr=.40*uPupil; float body=smoothstep(pr,pr+.055,ir)*(1.-smoothstep(.76,.90,ir+(fib-.5)*.10));
        // glow lives in the iris only: compressed close up (keeps pupil and fibres), boosted at a distance so the eyes still burn in wide shots
        float far=smoothstep(2.2,9.,length(vViewPosition)); float gc=sqrt(max(uGlow,0.))*mix(1.,3.2,far);
        vec3 V=normalize(vViewPosition); float low=.65+.55*smoothstep(.3,-.6,d.y);
        float zz=smoothstep(.42,.80,ir+(fib-.5)*.30); vec3 em=mix(vec3(1.,.40,.045),vec3(.92,.115,.006),zz)*body*(.16+.55*fib*fine+1.20*fl*(1.-.30*zz))*low;
        em+=vec3(1.,.48,.075)*exp(-pow((ir-pr-.085-.05*(fine-.5))/.045,2.))*body*(.55+.9*fl); em+=vec3(1.,.40,.05)*exp(-pow((ir-.665-.07*(fib-.5))/.028,2.))*body*(.35+1.1*fine); em+=vec3(.9,.22,.02)*.05*smoothstep(1.45,1.05,ir)*smoothstep(1.,1.1,ir);
        vec3 wd=normalize(vec3(sin(uGz.x)*cos(uGz.y),sin(uGz.y),cos(uGz.x)*cos(uGz.y)));
        float ph=asin(clamp(dot(d,normalize(vec3(0.,cos(uGz.y),-sin(uGz.y)))),-1.,1.)); float sh=smoothstep(uUp+.02,uUp-.22,ph+uGz.y)*(.55+.45*smoothstep(uLow-.02,uLow+.12,ph+uGz.y));
        diffuseColor.rgb*=mix(.18,1.,sh); totalEmissiveRadiance+=em*gc*1.15*mix(.55,1.,sh);
        totalEmissiveRadiance+=diffuseColor.rgb*.12;
        #if NUM_DIR_LIGHTS > 0
        // catchlights: a soft window on the key's side, always inside the open part of the eye, a broad warm bounce opposite, and a wet line along the lower lid
        vec3 G=normalize(vEyeZ),Uy=normalize(vEyeY),Rx=normalize(vEyeX),kd=directionalLights[0].direction; float sx=dot(kd,Rx)>=0.?1.:-1.; float top=clamp(uUp-uGz.y-.17,.02,.27);
        vec2 el=vec2(dot(normal,Rx),dot(normal,Uy)); vec2 a1=(el-vec2(sx*.20,top))/vec2(.092,.115), a2=(el+vec2(sx*.23,.17))/vec2(.20,.13); float fr0=step(0.,dot(normal,G));
        float hl=smoothstep(1.12,.80,pow(pow(abs(a1.x),2.6)+pow(abs(a1.y),2.6),1./2.6))*fr0, h2=smoothstep(1.,.0,length(a2))*fr0;
        float cg=cos(uGz.y),sg=-sin(uGz.y); vec3 dh=vec3(d.x,d.y*cg-d.z*sg,d.y*sg+d.z*cg); cg=cos(uGz.x); sg=sin(uGz.x); dh=vec3(dh.x*cg+dh.z*sg,dh.y,dh.z*cg-dh.x*sg); float tl=clamp((atan(uSide*dh.x,dh.z)-(${TI.toFixed(3)}))/${(TO - TI).toFixed(3)},.001,.999); float pl=asin(clamp(dh.y,-1.,1.))-(mix(-.24,.27,tl)-pow(max(sin(3.14159*pow(tl,.88)),0.),.72)*mix(.36,.16,uKL)); float wet=exp(-pow((pl-.036)/.017,2.))*smoothstep(.04,.2,tl)*smoothstep(.98,.85,tl)*(.25+.75*exp(-pow((el.x-sx*.18)/.30,2.)));
        float kL=clamp(dot(directionalLights[0].color,vec3(.33)),.35,2.2); totalEmissiveRadiance+=(vec3(1.,.97,.91)*hl*4.6+vec3(1.,.62,.28)*h2*h2*.42+vec3(1.,.84,.62)*wet*.85)*mix(.55,1.,kL*.6);
        #endif`,
    });
    const e = new THREE.Mesh(eg, m); e.position.set(s * E[0] * S, E[1] * S, E[2] * S); e.receiveShadow = false; e.userData.bake = { color: [1, .62, .15], glow: 1.5, rough: .4, metal: 0 }; g.add(e); eyes.push({ mesh: e, U, side: s });
  }
  // ---- lids: parametric patches that slide over the eyeballs
  const NT = 30, NS = 11, lidCount = (NT + 1) * (NS + 1), lidP = new Float32Array(lidCount * 4 * 3), lidC = new Float32Array(lidCount * 4 * 4), lidI = [];
  for (let q = 0; q < 4; q++) { const up = q < 2, s = q % 2 ? -1 : 1, fl = up === (s > 0); for (let j = 0; j < NS; j++) for (let i = 0; i < NT; i++) { const a = q * lidCount + j * (NT + 1) + i, w = NT + 1; fl ? lidI.push(a, a + 1, a + w, a + 1, a + w + 1, a + w) : lidI.push(a, a + w, a + 1, a + 1, a + w, a + w + 1); }
    for (let j = 0; j <= NS; j++) for (let i = 0; i <= NT; i++) { const o = (q * lidCount + j * (NT + 1) + i) * 4, v = j / NS, t = i / NT; const line = 1 - sstep(.16, .40, v), wing = sstep(.55, 1, t) * .5; const c = [.42, .030, .02]; const gl = up ? sstep(.35, .5, v) * sstep(.72, .55, v) * .55 : 0; for (let k = 0; k < 3; k++) { let x = mix(c[k], [.95, .55, .16][k], gl); x = mix(x, [.016, .006, .005][k], Math.min(1, line + wing * (1 - v))); lidC[o + k] = x; } lidC[o + 3] = 0; } }
  const lidG = new THREE.BufferGeometry(); lidG.setAttribute('position', new THREE.BufferAttribute(lidP, 3)); lidG.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(lidP.length), 3)); const lidUV = new Float32Array(lidCount * 8); for (let i = 0; i < lidCount * 4; i++) { const k = i % lidCount; lidUV[i * 2] = (k % (NT + 1)) / NT; lidUV[i * 2 + 1] = Math.floor(k / (NT + 1)) / NS; } lidG.setAttribute('uv', new THREE.BufferAttribute(lidUV, 2)); lidG.setAttribute('paint', new THREE.BufferAttribute(lidC, 4)); lidG.setIndex(lidI);
  const lidM = wmat({ color: 0xffffff, roughness: .42, side: THREE.DoubleSide, clearcoat: .2, clearcoatRoughness: .35 }, { paint: true, uniforms: eyeU, pars: 'uniform float uGlow;', emissive: `totalEmissiveRadiance+=diffuseColor.rgb*wrapSSS(normal,vec3(.95,.30,.16),.5)*.2; totalEmissiveRadiance+=vec3(1.,.36,.05)*uGlow*.10*(1.-smoothstep(.0,.75,vUU.y));` });
  const lids = new THREE.Mesh(lidG, lidM); lids.frustumCulled = false; lids.castShadow = false; lids.receiveShadow = true; g.add(lids); lids.userData.bake = { rough: .6, metal: 0 };
  let lidSig = '';
  const setLids = (uL, uR, lL, lR) => {
    const sig = `${uL.toFixed(4)},${uR.toFixed(4)},${lL.toFixed(4)},${lR.toFixed(4)}`; if (sig === lidSig) return; lidSig = sig;
    for (let q = 0; q < 4; q++) { const up = q < 2, s = q % 2 ? -1 : 1, k = up ? (s > 0 ? uL : uR) : (s > 0 ? lL : lR);
      for (let j = 0; j <= NS; j++) for (let i = 0; i <= NT; i++) { const o = (q * lidCount + j * (NT + 1) + i) * 3, t = i / NT, v = j / NS; const tt = mix(-.05, 1.05, t), tc = clamp(tt, 0, 1), th = TI + (TO - TI) * tt;
        const rim = up ? lidUp(tc, k) : lidLo(tc, k), far = up ? lidUp(tc, 0) + .42 : lidLo(tc, 0) - .40; const vv = v < .22 ? 0 : (v - .22) / .78; const ph = mix(rim, far, Math.pow(vv, 1.1)) + (v < .22 ? 0 : 0);
        const r = v < .22 ? mix(ER * .985, ER * 1.085, Math.sin(v / .22 * Math.PI / 2)) : mix(ER * 1.085, ER * 1.105, vv) + .008 * Math.sin(vv * Math.PI); const c = Math.cos(ph);
        lidP[o] = s * (E[0] + Math.sin(th) * c * r) * S; lidP[o + 1] = (E[1] + Math.sin(ph) * r) * S; lidP[o + 2] = (E[2] + Math.cos(th) * c * r) * S; } }
    lidG.attributes.position.needsUpdate = true; lidG.computeVertexNormals();
  };
  // ---- teeth & tongue
  const teeth = [], TT = (x, top, h, w, fang, low) => { const q = new THREE.SphereGeometry(1, 14, 12), p = q.attributes.position; const zz = 1.195 - .95 * x * x - (low ? .05 : 0), an = Math.atan(-1.64 * x);
    for (let i = 0; i < p.count; i++) { let a = p.getX(i), b = p.getY(i), c = p.getZ(i); const se = (v, e) => Math.sign(v) * Math.pow(Math.abs(v), e); a = se(a, .46); b = se(b, .46); c = se(c, .7); if (fang) { const k = low ? sat(b * .5 + .5) : sat(.5 - b * .5); const f = 1 - .80 * k * k; a *= f; c *= f; } p.setXYZ(i, a * w, b * h, c * .055); }
    q.computeVertexNormals(); q.rotateY(-an); q.translate(x, top, zz); q.deleteAttribute('uv'); q.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(p.count * 2), 2)); return paintAll(q, low ? .86 : .93, low ? .80 : .87, low ? .64 : .73, low ? 1 : 0); };
  const ux = [.055, .165, .280, .385, .470]; for (const s of [1, -1]) ux.forEach((x, i) => { const y0 = ym(x * .9); const f = i === 2; teeth.push(TT(s * x, y0 + (f ? (s > 0 ? .020 : .082) : .105), f ? (s > 0 ? .235 : .170) : .137 - i * .004, f ? .068 : .060, f, false)); teeth.push(TT(s * x * .97, y0 - .112, f ? .100 : .108 - i * .004, f ? .060 : .059, false, true)); });
  const gum = tube([-.52, -.35, -.18, 0, .18, .35, .52].map(x => [x, ym(x) + .245, 1.115 - .95 * x * x]), .075, 10); paintAll(gum, .36, .055, .045, 0); teeth.push(gum); const gl = tube([-.50, -.33, -.17, 0, .17, .33, .50].map(x => [x, ym(x) - .21, 1.075 - .95 * x * x]), .07, 10); paintAll(gl, .33, .05, .04, 1); teeth.push(gl);
  const tong = new THREE.SphereGeometry(1, 20, 14); tong.scale(.26, .06, .34); tong.translate(0, -.86, .70); paintAll(tong, .50, .09, .075, 1); teeth.push(tong);
  const tg = merge(teeth); tg.scale(S, S, S);
  const tm = wmat({ color: 0xffffff, roughness: .22, clearcoat: .8, clearcoatRoughness: .12 }, { paint: true, uniforms: fu, vpars: FACE_GLSL, vert: `{ vec3 q=position*10.; float op=clamp(fA.x*1.5+fA.y*.9+fA.z*2.,0.,1.); transformed=mix(position,jawRot(q,fA.z*.40)*.1,vPaint.a); transformed.z-=(1.-op)*.016; transformed.x*=1.-(1.-op)*.25; transformed.y+=(vPaint.a>.5?1.:-1.)*(1.-op)*.004; transformed.z-=fA.w*.045; }`, color: `diffuseColor.rgb*=.86+.14*vnoise(vOP*600.);`, emissive: `totalEmissiveRadiance+=diffuseColor.rgb*vec3(.26,.22,.15);` });
  const tmesh = new THREE.Mesh(tg, tm); tmesh.receiveShadow = true; g.add(tmesh); tmesh.userData.bake = { rough: .4, metal: 0 };

  // ---- fur
  const H = emptyStrands(), nn = V(), d = V(), c0 = V(0, -.05, .95), q = V(), t1 = V();
  const cells = new Map(), clumpFor = (p, size, k, len) => { const key = `${Math.round(p.x / size)},${Math.round(p.y / size)},${Math.round(p.z / size)}`; let c = cells.get(key); if (!c) { c = p.clone(); cells.set(key, c); } return t1.copy(c).sub(p).multiplyScalar(k); };
  const push = (p, n, dir, len, wid, curl, colr, clump) => { H.root.push(p.x, p.y, p.z); H.nrm.push(n.x, n.y, n.z); H.dir.push(dir.x, dir.y, dir.z); H.prm.push(len, wid, curl, R()); H.colr.push(...colr); H.clump.push(clump.x, clump.y, clump.z); };
  scatter(geom, 124000, R, (p, n, a) => { const x = p.x / S, y = p.y / S, z = p.z / S; if (a < 0 || y < -1.75) return 0; const f = furD(x, y, z); if (f < -.13) return 0; if (Math.abs(x) > 1.05 && Math.abs(y - .12) < .44 && z > -.60) return n.x * Math.sign(x) > .25 && n.z > -.45 ? 0 : 1.1; if (f < 0) return .75 * (1 + f / .13); return .55 + 1.6 * sat(1 - f * 2.2) + (Math.abs(x) > .5 && y < .1 ? 1.5 * sstep(-.5, .1, z) + .4 : 0); }, (p, n) => {
    const x = p.x / S, y = p.y / S, z = p.z / S, ax = Math.abs(x), sg = Math.sign(x), f = furD(x, y, z); q.set(x, y, z);
    d.copy(q).sub(c0); d.addScaledVector(n, -d.dot(n)).normalize().multiplyScalar(.75);
    const cheek = sat(1 - Math.abs(y + .30) / .55) * sstep(.45, .85, ax) * sstep(-.45, .18, z), low = sstep(-.55, -1.0, y), crown = sstep(.55, .95, y);
    const mane = sstep(.35, -.55, z) * sstep(.75, .2, y); // behind the ears and down the nape
    const ear = sstep(.86, .97, ax) * sstep(.66, .46, Math.abs(y - .12)) * sstep(-.85, -.60, z) * sstep(.16, -.04, z); // tidy, short fur around the ear root
    d.x += sg * (cheek * 1.65 * (1 - ear) + mane * .30 * sstep(.2, .8, ax) - ear * .9); d.y += cheek * (.42 + .6 * (y + .3)) - low * .75 + crown * .25 - mane * .55; d.z += -.55 - cheek * .75 - crown * .55 + low * .35 * sstep(0, .6, z) - mane * .85 - ear * 1.2;
    const sp = .22 + .34 * cheek; d.x += (R() - .5) * sp; d.y += (R() - .5) * sp - cheek * .16 * R(); d.z += (R() - .5) * sp; d.addScaledVector(n, -d.dot(n) * mix(mix(.8, .95, mane), .35, cheek)); d.normalize();
    const rampIn = sstep(-.06, .34, f); let len = mix(.055, .42, rampIn); const lay = .55 + .75 * Math.pow(vnoise(x * 5.5 + 3, y * 7.5, z * 5.5), 1.4) * 1.5; len = mix(len, 1.55 * lay, cheek * rampIn); len = mix(len, 1.15 * lay, mane * sstep(.0, .3, f)); len = mix(len, .85 * mix(.7, 1.2, lay - .55), low * rampIn * sstep(.25, .8, z)); len = mix(len, .30, crown * .8); len = mix(len, .24, ear); if (ax > 1.05 && Math.abs(y - .12) < .56 && z > -.66) len = .13; len *= mix(.72, .42, cheek) + mix(.5, .78, cheek) * R();
    const v = R(), vv = vnoise(x * 3.3, y * 3.3 + 7, z * 3.3); const lite = mix(.62, 1.05, vv) * (.78 + .42 * v) * mix(1.12, .92, rampIn);
    const au = sat(v * .55 + vv * .75 - .25); const C = [mix(.27, .70, au) * lite, mix(.062, .285, au) * lite, mix(.009, .046, au) * lite, 0];
    const edge = 1 - rampIn; C[0] = mix(C[0], .74, edge * .6); C[1] = mix(C[1], .36, edge * .6); C[2] = mix(C[2], .12, edge * .6); C[3] = -edge;
    push(p, n, d, len * S, mix(.0034, mix(.0075, .0056, cheek), rampIn) * (.75 + .5 * R()) * S, .10 + .14 * R() + cheek * .10 * (R() - .3), C, clumpFor(p, mix(.014, .026, Math.max(cheek, mane)), mix(.70, .42, cheek) * rampIn));
  });
  // peach fuzz on the bare face – catches rim light
  if (0) scatter(geom, 14000, R, (p, n, a) => { const x = Math.abs(p.x / S), y = p.y / S, z = p.z / S; if (a < -.01 || a > .4 || z < .2) return 0; if (Math.abs(y - ym(x)) < .20 && x < .75) return 0; const e = Math.hypot((x - .47) / .44, (y - .15) / .34); if (e < 1.05) return 0; if (Math.hypot(x, y + .2, z - 1.25) < .26) return 0; return 1; }, (p, n) => {
    q.set(p.x / S, p.y / S, p.z / S); d.copy(q).sub(c0); d.addScaledVector(n, -d.dot(n)).normalize(); d.z -= .3; d.y -= .2; d.normalize(); const v = R(); push(p, n, d, (.022 + .03 * R()) * S, .0017 * S, .1, [.80, .44 + .1 * v, .26 + .1 * v, 0], V());
  });
  const fur = makeHair(H, { uniforms: fu, deform: FACE_GLSL + 'vec3 rootDef(vec3 p){ return faceDef(p); }' }); g.add(fur);
  // ---- flame brows
  const B = emptyStrands(); const bx = curve([[0, .125], [.5, .44], [1, .80]]), by = curve([[0, .425], [.5, .535], [1, .600]]);
  for (const s of [1, -1]) for (let i = 0; i < 3600; i++) { const t = Math.pow(R(), .85), w = (R() - .5) * (R() < .5 ? 1.25 : .8) * mix(.112, .085, t) * mix(1, .35, sstep(.50, 1, t)) * mix(.16, 1, sstep(0, .26, t)); const inn = 1 - sstep(0, .22, t); let x = bx(t) + w * -.3 + inn * (R() - .35) * .085, y = by(t) + w, z = 1.4; for (let k = 0; k < 24; k++) { const dd = headSDF(x, y, z); if (dd < .002) break; z -= dd * .8; }
    const e = .01; nn.set(headSDF(x + e, y, z) - headSDF(x - e, y, z), headSDF(x, y + e, z) - headSDF(x, y - e, z), headSDF(x, y, z + e) - headSDF(x, y, z - e)).normalize(); const p = V(s * x, y, z).multiplyScalar(S); nn.x *= s;
    const fl = Math.pow(Math.abs(Math.sin(t * 8.5 + (w > 0 ? .7 : 0))), 1.3); d.set(s * mix(.70, .92, t), mix(.40, .26, t) + w * 1.4 + fl * .30 + inn * (.25 + .55 * R()), mix(.02, -.62, t)); d.x += (R() - .5) * .16; d.y += (R() - .5) * .16; d.normalize(); const len = mix(.15, .40, Math.pow(t, 1.1)) * (1 - .35 * inn * R()) * (.50 + .70 * fl) * (.75 + .4 * R()); const v = R();
    push2(B, p, nn, d, len * S, (.0052 + .0035 * R()) * S, -.22 * s, [mix(.46, .86, v) * mix(.62, 1, t), mix(.105, .33, v) * mix(.5, 1, t), mix(.007, .036, v), .012 * t], V((bx(Math.round(t * 9) / 9) * s - s * x) * .35 * S, (by(Math.round(t * 9) / 9) - y) * .55 * S, 0)); }
  function push2(H2, p, n, dir, len, wid, curl, colr, clump) { H2.root.push(p.x, p.y, p.z); H2.nrm.push(n.x, n.y, n.z); H2.dir.push(dir.x, dir.y, dir.z); H2.prm.push(len, wid, curl, R()); H2.colr.push(...colr); H2.clump.push(clump.x, clump.y, clump.z); }
  const brow = makeHair(B, { uniforms: fu, deform: FACE_GLSL + 'vec3 rootDef(vec3 p){ return faceDef(p); }' }); g.add(brow);

  const F = { grin: 0, smirk: 0, jaw: 0, blow: 0, lidL: 0, lidR: 0, squint: 0, browUpL: 0, browUpR: 0, browAngry: .25, gaze: [0, 0], eyeGlow: 1, cheek: 0, pupil: 1, micro: 1 };
  // micro-life: a pure function of time, added on top of whatever the shot asks for. face({ micro: 0 }) switches it off
  const hh = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }, M = { lid: 0, gx: 0, gy: 0, eL: 0, eR: 0, bL: 0, bR: 0 };
  const BL = 3.4, blinkAt = (i) => (i + .2 + .6 * hh(i * 3 + 1)) * BL;
  const live = (t) => {
    M.lid = 0; const c = Math.floor(t / BL); for (let i = c - 1; i <= c; i++) { const u = t - blinkAt(i); if (u > 0 && u < .22) M.lid = Math.max(M.lid, sstep(0, .065, u) * (1 - sstep(.085, .22, u))); }
    const D = .74, k = Math.floor(t / D), f = t - k * D, tg = (n, s, a) => hh(n * 7 + s) < .42 ? 0 : (hh(n * 5 + s * 13) - .5) * a, e = sstep(0, .045, f); M.gx = mix(tg(k - 1, 1, .26), tg(k, 1, .26), e); M.gy = mix(tg(k - 1, 2, .13), tg(k, 2, .13), e); // quick darts with rests on the target
    const W = 1.7, q = Math.floor(t / W), u = t - (q + .15 + .5 * hh(q + 91)) * W, tw = u > 0 && u < .55 && hh(q + 57) > .35 ? Math.sin(u * 30) * Math.exp(-u * 7) * (.30 + .25 * hh(q + 5)) : 0; const s = hh(q + 23) > .5; M.eL = (s ? tw : tw * .15) + .035 * Math.sin(t * 1.7); M.eR = (s ? tw * .15 : tw) + .035 * Math.sin(t * 1.9 + 2.);
    M.bL = .07 * Math.sin(t * 1.31 + .4) + .05 * Math.sin(t * 2.9); M.bR = .06 * Math.sin(t * 1.13 + 2.2); setFace({}); };
  const setFace = (o) => { Object.assign(F, o); const mi = F.micro, soft = (v, m) => m * Math.tanh(v / m), gx = soft(F.gaze[0] + M.gx * mi, .62), gy = soft(F.gaze[1] + M.gy * mi, .34); /* the iris never leaves the opening */
    const sm = Math.max(F.smirk, .38 * F.grin * (1 - F.blow)), buL = F.browUpL + .22 * sm + M.bL * mi, buR = F.browUpR - .16 * sm + M.bR * mi, ang = F.browAngry + .12 * sm; // a grin is never symmetric: his left corner and brow ride higher
    fu.fA.value.set(F.grin, sm, F.jaw, F.blow); fu.fB.value.set(buL, buR, ang, F.squint); fu.fC.value.set(F.cheek, 0, M.eL * mi, M.eR * mi); eyeU.uGlow.value = F.eyeGlow; eyeU.uPupil.value = F.pupil;
    const bl = M.lid * mi * (1 - sstep(.45, .70, F.grin)) * (1 - sstep(.1, .4, F.blow)), /* never over a wide grin: those are the hero frames */ kL = Math.max(F.lidL, bl), kR = Math.max(F.lidR, bl);
    const g = Math.max(F.grin, 0), up = (l, b) => clamp(l + .16 * F.browAngry + .14 * F.squint - .10 * b, -.12, 1), lo = (l, e) => clamp(l * .9 + F.squint * .75 + e * .45, 0, 1.05); const look = (u, l) => clamp(u - gy * .55 * (1 - sat(l)), -.22, 1); const uL = look(up(kL, buL), kL), uR = look(up(kR, buR), kR), lL = lo(kL, g + F.smirk * .8), lR = lo(kR, g); setLids(uL, uR, lL, lR);
    for (const e of eyes) { e.mesh.rotation.set(-gy, gx, 0, 'YXZ'); e.U.uGz.value.set(gx, gy); e.U.uUp.value = lidUp(.5, e.side > 0 ? uL : uR); e.U.uKL.value = e.side > 0 ? lL : lR; e.U.uLow.value = lidLo(.5, e.side > 0 ? lL : lR); } };
  setFace({});
  return { group: g, setFace, live, blinkAt, F, hairs: [fur, brow], parts: { face, lids, eyes, tmesh }, sdf: skullSDF, geom, uTimeE: eyeU.uTimeE };
}
