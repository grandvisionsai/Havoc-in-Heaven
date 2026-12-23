// Ruyi Jingu Bang. The engraving lives in units of the staff's radius, so 1.6 m and 5 km staffs show equally crisp ornament.
import * as THREE from 'three';
import { wmat, col, ORN } from './mat.js';

const LATHE = (pts, seg = 48) => { const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(...p)), seg); return g; };
/** createStaff(engine) → { group, set({length,radius,glow,origin:'centre'|'tip'|'base', flute:0..1 (force the lengthwise flutes that normally only show when looking along a giant staff)}) } · axis +Y */
export function createStaff(engine) {
  const U = { uAsp: { value: 100 }, uR: { value: .02 }, uGl: { value: 1 }, uKind: { value: 0 }, uFl: { value: 0 } }, UC = { ...U, uKind: { value: 1 }, uAsp: { value: 1 } }, UK = { ...U, uKind: { value: 2 }, uAsp: { value: 1 } };
  // Everything is written in units of the staff's radius (y along the axis, r = arc round it) and box-filtered by the pixel footprint, so it stays crisp close up and melts into the right average far away.
  const PER = 22; // a gold collar every 22 radii
  const pars = ORN + /* glsl */`uniform float uAsp,uR,uGl,uKind,uFl;
    float gGold,gH,gGl,gRo,gFp; // gold inlay 0..1, relief (radii), glow, extra roughness, pixel footprint (radii)
    float slab(float d,float w,float f){ f=max(f,1e-4); return (clamp(d+f*.5,-w,w)-clamp(d-f*.5,-w,w))/f; } // |d|<w seen through a pixel f wide
    float fine(float f,float s){ return 1.-smoothstep(.22,.60,f/s); } // 1 while a feature of size s is resolved
    float leiwen(vec2 c,float f){ vec2 a=abs(c); float d=max(a.x,a.y), v=abs(fract(d*3.8+atan(c.y,c.x)/6.2831853)-.5); return smoothstep(.17,.31,v)*step(d,.47)*fine(f,.16); }
    void staffE(vec3 p){
      vec2 dir=normalize(p.xz+1e-6); float a=atan(p.x,p.z)/6.2831853, y=uKind<.5?p.y*uAsp:p.y; float fa=length(vec2(length(dFdx(dir)),length(dFdy(dir)))), fy=length(vec2(dFdx(y),dFdy(y))), f=max(fa,fy); gFp=f; gRo=0.; gGl=0.; gH=0.; gGold=1.;
      float big=smoothstep(.05,.25,uR);
      if(uKind>.5&&uKind<1.5){ // finials: lotus petals, a lacquered barrel with fretwork, a cloud-wrapped bud
        float bar=slab(y-3.45,1.75,fy), pt=abs(fract(a*12.)-.5);
        vec2 c=vec2(fract(a*10.)-.5,fract((y-1.70)/.62)-.5); float lw=leiwen(c,f)*slab(y-3.45,1.55,fy), ln=slab(abs(y-3.45)-1.66,.05,fy);
        float petal=slab(y-7.3,1.25,fy)*smoothstep(.02,.10,abs(pt-.5*sqrt(clamp(1.-(y-6.4)/2.3,0.,1.))))+(1.-slab(y-7.3,1.25,fy)); float cl=smoothstep(.45,.62,clouds2(vec2(a*9.,y*1.1)))*step(8.4,y)*fine(f,.5);
        gGold=1.-bar*(1.-clamp(lw+ln,0.,1.)); gH=.030*lw+.05*ln+.05*petal-.05*cl; gGl=.65*lw*bar+1.1*slab(y-1.42,.045,fy)+1.1*slab(y-5.48,.045,fy)+.25*(1.-petal)*fine(f,.3); gRo=.12*cl; return; }
      float seg=floor(y/${PER.toFixed(1)}+.5), l=uKind>1.5?y:y-seg*${PER.toFixed(1)}, al=abs(l), inC=slab(l,2.30,fy);
      // collar: two beads, two glowing grooves, a belt of thunder pattern
      vec2 lc=vec2(fract(a*8.)-.5,fract(l/.785)-.5); float belt=slab(l,.785,fy), lw=leiwen(lc,f)*belt; float gr=slab(al-1.12,.055,fy), bead=slab(al-1.72,.36,fy); float bq=clamp(1.-pow((al-1.72)/.36,2.),0.,1.);
      // the dragon: one scaled body coiling up the whole staff. d = distance across it, s = distance along it
      float w=fract(a-y*.115+.5)-.5, d=w*5.09, s=y*.8105+(y*.115+w)*3.68; float fd=max(fa*.81,fy*.59), hw=.74, body=slab(d,hw,fd), q=clamp(d/hw,-1.,1.);
      float sc=scales(vec2(d*3.1,s*2.6)), rs=fine(f,.36); float rim=slab(abs(d)-hw,.050,fd); 
      float ft=fract(s*.62), fh=.10+.40*ft*(1.-smoothstep(.80,1.,ft)), dd=d-hw-.05; float fin=slab(dd-fh*.5,fh*.5,fd)*mix(.55,1.,fine(f,.8)), finl=fin*smoothstep(.10,.28,abs(fract(s*.62*4.+dd*2.)-.5));
      float d2=(abs(w)-.5)*5.09, seam=slab(d2,.045,fd), sedge=slab(abs(d2)-.17,.028,fd); // the seam runs opposite the dragon
      float cs=clouds2(vec2(d2*1.05,s*1.05)+vec2(.5,0.)), fil=smoothstep(.40,.50,cs)*smoothstep(.80,.70,cs)*step(.26,abs(d2))*step(hw+.62,abs(d))*fine(f,.22);
      float gD=max(max(body*mix(.72,mix(.40,1.,smoothstep(.10,.40,sc)),rs),rim),max(finl,max(sedge,fil*.62)));
      // giant staffs: the same cloud scrolls again, 1/9 of the size, so a man standing on it still finds engraving
      float m2=0.; if(uR>.05){ float f9=fine(f,.035); if(f9>0.) m2=smoothstep(.42,.55,clouds2(vec2(d2*8.,s*8.)))*f9*big; }
      // looking along a giant staff the coils are too foreshortened to read: cross-fade to flutes that run its whole length
      float kf=max(uFl,max(smoothstep(.30,1.1,fy*.59),smoothstep(3.2,7.,fy/max(fa,1e-5))*smoothstep(.05,.25,uR))*(1.-smoothstep(.10,.32,fa))), fx=(fract(a*8.)-.5)*.785, ax=(fract(a*8.+.5)-.5)*.785, flu=slab(fx,.085,fa), fse=slab(ax,.022,fa), fed=slab(abs(ax)-.10,.016,fa);
      gD=mix(gD,max(flu,fed),kf); seam=mix(seam,fse,kf); body*=1.-kf; rim*=1.-kf; finl*=1.-kf; fil*=1.-kf; sedge*=1.-kf;
      gGold=mix(max(gD,m2*.55*(1.-body)),1.,inC); float hD=body*(.13*sqrt(max(1.-q*q,0.))+.055*sc*rs)+.05*rim+.05*finl+.025*fil+.03*sedge-.09*seam+.012*m2+kf*.05*flu; float hC=.10+.13*bead*sqrt(bq)-.07*gr+.035*lw+(uKind>1.5?0.:.05);
      gH=mix(hD,hC,inC); gGl=mix(1.25*seam+.10*smoothstep(.55,.0,abs(d2))*fine(f,.6)*(1.-kf)+.16*rim+.10*m2*(1.-body),1.25*gr+.22*(belt-lw)*belt*fine(f,.3),inC); gRo=mix(.05*(1.-body)*fil+.16*body*(1.-sc)*rs,.10*(belt-lw),inC); }`;
  const mk = (u) => wmat({ color: col(1, .56, .15), metalness: 1, roughness: .2 }, { uniforms: u, pars,
    // black lacquer over iron: a dark, slightly warm mirror. Gold: deep, brushed a little by age
    color: `staffE(vOP); vec3 np=vec3(vOP.x,vOP.y*(uKind<.5?uAsp:1.),vOP.z); float n=fbm(np*.9,3); vec3 gold=diffuseColor.rgb*mix(vec3(.66,.52,.40),vec3(1.02),smoothstep(.25,.7,n)); vec3 lac=mix(vec3(.020,.012,.012),vec3(.060,.022,.014),n); diffuseColor.rgb=mix(lac,gold*mix(1.,.72,clamp(gRo*4.,0.,1.)),gGold);`,
    rough: `float n=vnoise(vec3(vOP.x,vOP.y*(uKind<.5?uAsp:1.),vOP.z)*3.); roughnessFactor=mix(.10+.06*n,.17+.12*n,gGold)+gRo+.10*smoothstep(.10,.40,uR); roughnessFactor=mix(roughnessFactor,max(roughnessFactor,.34),smoothstep(.08,.6,gFp));`,
    normal: `{ float s0=gGold,s1=gH,s2=gGl,s3=gRo,s4=gFp; staffE(vOP+dFdx(vOP)); float hx=(gH-s1)*uR; staffE(vOP+dFdy(vOP)); float hy=(gH-s1)*uR; gGold=s0; gH=s1; gGl=s2; gRo=s3; gFp=s4; vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition); vec3 r1=cross(py,normal),r2=cross(normal,px); float dt=dot(px,r1); vec3 g=sign(dt)*(hx*r1+hy*r2); normal=normalize(abs(dt)*normal-g*(1.-.75*smoothstep(.10,.50,gFp))); }`,
    emissive: `float y=uKind<.5?vOP.y*uAsp:vOP.y; float pu=.70+.30*sin(y*.12-uT*3.); float fr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),2.5); totalEmissiveRadiance+=vec3(1.,.44,.085)*uGl*(gGl*2.3*pu+gGold*.030+.16*fr*mix(.35,1.,gGold));` });
  U.uT = UC.uT = UK.uT = { value: 0 }; const fix = (m) => { const f = m.onBeforeCompile; m.onBeforeCompile = (s) => { f(s); s.fragmentShader = s.fragmentShader.replace('uniform float uAsp,', 'uniform float uT,uAsp,'); }; return m; };
  const group = new THREE.Group(), inner = new THREE.Group(); group.add(inner);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 48, 1, true), fix(mk(U)));
  // cap in units of the radius, origin where it meets the shaft, growing +Y
  const prof = [[1.0, -.6], [1.16, -.55], [1.28, -.3], [1.16, -.05], [1.10, .1], [1.34, .35], [1.48, .7], [1.40, 1.1], [1.24, 1.3], [1.24, 5.6], [1.40, 5.8], [1.50, 6.2], [1.40, 6.6], [1.26, 6.8], [1.30, 7.2], [1.62, 7.7], [1.78, 8.4], [1.66, 9.1], [1.20, 9.7], [.62, 10.0], [.43, 10.2], [.60, 10.6], [.60, 10.79], [0, 10.80]]; // the flat lotus tip of the Blender staff (realm_staff.py): he stands on it, .15 radii below the nominal end
  const capM = fix(mk(UC)), cg = LATHE(prof), capA = new THREE.Mesh(cg, capM), capB = new THREE.Mesh(cg, capM); capB.rotation.x = Math.PI; inner.add(shaft, capA, capB);
  for (const m of [shaft, capA, capB]) { m.castShadow = m.receiveShadow = true; m.userData.bake = { color: [1, .62, .18], rough: .3, metal: 1, glow: .8 }; }
  // raised collars: real geometry, so they break the silhouette. Long staffs only get them near both ends
  const NC = 14, colG = LATHE([[.98, -2.34], [1.10, -2.30], [1.13, -2.12], [1.27, -2.02], [1.33, -1.72], [1.27, -1.42], [1.15, -1.30], [1.10, -1.12], [1.15, -.95], [1.17, -.80], [1.17, .80], [1.15, .95], [1.10, 1.12], [1.15, 1.30], [1.27, 1.42], [1.33, 1.72], [1.27, 2.02], [1.13, 2.12], [1.10, 2.30], [.98, 2.34]]), colM = fix(mk(UK)), cols = Array.from({ length: NC }, () => { const m = new THREE.Mesh(colG, colM); m.castShadow = m.receiveShadow = true; inner.add(m); return m; });
  const S = { length: 2.1, radius: .0185, glow: 1, origin: 'centre', flute: 0 };
  const set = (o = {}) => { Object.assign(S, o); const R = S.radius, cap = 10.95 * R, L = Math.max(S.length - cap * 2, R); shaft.scale.set(R, L, R); capA.scale.setScalar(R); capB.scale.setScalar(R); capA.position.y = L / 2; capB.position.y = -L / 2; const n = Math.max(0, Math.floor((L / 2 / R - 5) / PER)); for (let i = 0; i < NC; i++) { const m = cols[i], k = 2 * n + 1 <= NC ? i - n : i < NC - 4 ? n - i : -n + (NC - 1 - i); m.visible = Math.abs(k) <= n; m.position.y = k * PER * R; m.scale.setScalar(R); } U.uAsp.value = L / R; U.uR.value = R; U.uGl.value = S.glow; inner.position.y = S.origin === 'tip' ? -S.length / 2 : S.origin === 'base' ? S.length / 2 : 0; };
  set();
  // When the camera races along a giant staff (or the staff shoots out past it) motion blur would smear the coils to mud: show the lengthwise flutes instead.
  // Speed of the camera along the engraving, in radii per second, from one sub-frame to the next.
  const mo = { t: -1, y: 0, k: 0 }, ce = new THREE.Vector3(), ax = new THREE.Vector3(), cp = new THREE.Vector3();
  shaft.onBeforeRender = (r, sc, cam) => { const t = engine?.U?.uTime?.value || 0, dt = t - mo.t; U.uT.value = t;
    if (dt !== 0) { const R = S.radius; ce.setFromMatrixPosition(shaft.matrixWorld); ax.setFromMatrixColumn(shaft.matrixWorld, 1).normalize(); const y = cp.setFromMatrixPosition(cam.matrixWorld).sub(ce).dot(ax) / R; if (dt > 1e-5 && dt < .12 && R > .03) { const k = Math.min(Math.max((Math.abs(y - mo.y) / dt - 60) / 160, 0), 1); mo.k = k * k * (3 - 2 * k); } else mo.k = 0; mo.t = t; mo.y = y; }
    U.uFl.value = Math.max(S.flute, mo.k); };
  return { group, set, state: S, meshes: [shaft, capA, capB] };
}
