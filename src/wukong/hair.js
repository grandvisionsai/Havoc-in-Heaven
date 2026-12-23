// Real strand fur: instanced camera-facing tapered ribbons with groom, clumping, wind and a dual-lobe hair light model.
import * as THREE from 'three';
import { wmat, col } from './mat.js';

const SEG = 5;
function strandGeo() {
  const g = new THREE.InstancedBufferGeometry(), P = [], I = [], N = [], U = [];
  for (let i = 0; i <= SEG; i++) { const t = i / SEG; P.push(-1, t, 0, 1, t, 0); N.push(0, 0, 1, 0, 0, 1); U.push(0, t, 1, t); }
  for (let i = 0; i < SEG; i++) { const a = i * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); return g;
}

/**
 * strands: { root:[], nrm:[], dir:[], prm:[len,width,curl,rand], colr:[r,g,b,glow], clump:[dx,dy,dz] } flat arrays (object space, metres)
 * opts.deform: GLSL providing vec3 rootDef(vec3 p) · opts.spline: roots are (s, angle, radius) on a uniform curve uTail[]
 */
export function makeHair(S, opts = {}) {
  const n = S.prm.length / 4, g = strandGeo(); const A = (k, a, s) => g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(a), s));
  A('iRoot', S.root, 3); A('iNrm', S.nrm, 3); A('iDir', S.dir, 3); A('iPrm', S.prm, 4); A('iCol', S.colr, 4); A('iClump', S.clump, 3); g.instanceCount = n;
  const uniforms = { uCamL: { value: new THREE.Vector3() }, uHT: { value: 0 }, uWindL: { value: new THREE.Vector3() }, uWindT: { value: 0 }, uLod: { value: 1 }, ...(opts.uniforms || {}) };
  const spline = opts.spline;
  const m = wmat({ color: 0xffffff, roughness: .62, metalness: 0, side: THREE.DoubleSide, ...opts.params }, {
    uniforms,
    vpars: `attribute vec3 iRoot,iNrm,iDir,iClump; attribute vec4 iPrm,iCol; uniform vec3 uCamL,uWindL; uniform float uHT,uWindT,uLod; varying vec4 vHC; varying vec3 vT; varying float vH;
      ${opts.deform || 'vec3 rootDef(vec3 p){return vec3(0.);}'}
      ${spline ? `uniform vec3 uTail[${spline}]; uniform vec3 uTailX[${spline}];
      void frame(float s,out vec3 c,out vec3 t,out vec3 x){ float f=clamp(s,0.,.9999)*float(${spline - 1}); int i=int(f); float k=f-float(i); int a=max(i-1,0),b=min(i+1,${spline - 1}),d=min(i+2,${spline - 1}); vec3 p0=uTail[a],p1=uTail[i],p2=uTail[b],p3=uTail[d]; float k2=k*k,k3=k2*k;
        c=.5*((2.*p1)+(-p0+p2)*k+(2.*p0-5.*p1+4.*p2-p3)*k2+(-p0+3.*p1-3.*p2+p3)*k3); t=normalize((-p0+p2)+2.*(2.*p0-5.*p1+4.*p2-p3)*k+3.*(-p0+3.*p1-3.*p2+p3)*k2); x=normalize(mix(uTailX[i],uTailX[b],k)); x=normalize(x-t*dot(x,t)); }` : ''}
      void strand(float t,out vec3 P,out vec3 T,out vec3 N){
        vec3 r=iRoot,n=iNrm,d=iDir;
        ${spline ? `vec3 c,tt,xx; frame(r.x,c,tt,xx); vec3 yy=cross(tt,xx); n=xx*cos(r.y)+yy*sin(r.y); r=c+n*r.z; d=normalize(tt*d.x+n*d.y+cross(tt,n)*d.z);` : 'r+=rootDef(r);'}
        float L=iPrm.x; vec3 a=normalize(mix(n,d,mix(.42,.74,smoothstep(.045,.11,L))));
        vec3 w=uWindL*(.35+.65*vnoise(r*14.+vec3(0.,uHT*2.3,uHT*1.7)))+uWindT*(vec3(vnoise(r*22.+uHT*vec3(5.1,3.3,4.2)),vnoise(r*22.+9.+uHT*vec3(4.1,5.3,3.2)),vnoise(r*22.+5.+uHT*vec3(3.1,4.7,5.2)))-.5);
        w-=n*min(dot(w,n),0.);
        vec3 e=normalize(d+w*.55);
        float c1=iPrm.z*sin(iPrm.w*40.); vec3 b=normalize(cross(n,d)+1e-4);
        P=r+L*(a*t+(e-a)*t*t*.72)+b*c1*L*t*t+iClump*t*t;
        T=normalize(L*(a+(e-a)*t*1.44)+b*c1*L*2.*t+iClump*2.*t); N=n;
      }`,
    vnormal: `vec3 sP,sT,sN; strand(position.y,sP,sT,sN); objectNormal=normalize(sN+.0001);`,
    vert: `vec3 vd=normalize(uCamL-sP); vec3 sd=normalize(cross(sT,vd)); float tw=iPrm.y*uLod*(1.-pow(position.y,1.7)*.92); transformed=sP+sd*position.x*tw; vHC=iCol; vH=position.y; vT=normalize(normalMatrix*sT);`,
    pars: `varying vec4 vHC; varying vec3 vT; varying float vH;`,
    color: `diffuseColor.rgb=vHC.rgb*mix(mix(vec3(.22,.13,.10),vec3(.95,.90,.95),max(-vHC.a,0.)),vec3(1.10,1.06,1.),smoothstep(0.,.85,vH));`,
    normal: `{ vec3 vd=normalize(vViewPosition); vec3 bn=normalize(vN0()); normal=bn; }`.replace('vN0()', 'vNormal'),
    emissive: `vec3 V=normalize(vViewPosition),N=normalize(vNormal),T=normalize(vT); float occ=smoothstep(0.,.55,vH); vec3 h1=hairSpec(T,V,N,-.10,90.),h2=hairSpec(T,V,N,.12,18.); vec3 tr=hairTrans(T,V,N);
      totalEmissiveRadiance+=occ*(h1*vec3(1.,.80,.50)*.026+h2*vHC.rgb*.070+tr*vHC.rgb*vec3(1.25,.92,.60)*.21)+vHC.rgb*max(vHC.a,0.)*(.35+.65*vH);`,
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.castShadow = false; mesh.receiveShadow = true;
  const inv = new THREE.Matrix4(); mesh.onBeforeRender = (r, s, cam) => { const c = uniforms.uCamL.value.setFromMatrixPosition(cam.matrixWorld).applyMatrix4(inv.copy(mesh.matrixWorld).invert());
    const z = c.length() / (cam.projectionMatrix.elements[5] || 1), k = Math.min(1, Math.max(.22, 1.35 / Math.max(z, .01))); g.instanceCount = Math.max(1, Math.round(n * k)); uniforms.uLod.value = Math.pow(k, -.62); };
  mesh.userData.count = n; return mesh;
}
export const emptyStrands = () => ({ root: [], nrm: [], dir: [], prm: [], colr: [], clump: [] });

/** Area/density weighted random surface samples from an indexed geometry. cb(p,n,paint,rnd) */
export function scatter(geom, count, R, density, cb) {
  const P = geom.attributes.position.array, N = geom.attributes.normal.array, C = geom.attributes.paint ? geom.attributes.paint.array : null, I = geom.index.array, m = I.length / 3, cum = new Float32Array(m); let s = 0; const p = new THREE.Vector3(), n = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let i = 0; i < m; i++) { a.fromArray(P, I[i * 3] * 3); b.fromArray(P, I[i * 3 + 1] * 3); c.fromArray(P, I[i * 3 + 2] * 3); p.copy(a).add(b).add(c).multiplyScalar(1 / 3); n.fromArray(N, I[i * 3] * 3); const w = density(p, n, C ? C[I[i * 3] * 4 + 3] : 0); b.sub(a); c.sub(a); s += w > 0 ? b.cross(c).length() * w : 0; cum[i] = s; }
  for (let k = 0; k < count; k++) { const x = R() * s; let lo = 0, hi = m - 1; while (lo < hi) { const q = lo + hi >> 1; if (cum[q] < x) lo = q + 1; else hi = q; } let u = R(), v = R(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const i0 = I[lo * 3] * 3, i1 = I[lo * 3 + 1] * 3, i2 = I[lo * 3 + 2] * 3, w = 1 - u - v; p.set(P[i0] * w + P[i1] * u + P[i2] * v, P[i0 + 1] * w + P[i1 + 1] * u + P[i2 + 1] * v, P[i0 + 2] * w + P[i1 + 2] * u + P[i2 + 2] * v); n.set(N[i0] * w + N[i1] * u + N[i2] * v, N[i0 + 1] * w + N[i1 + 1] * u + N[i2 + 1] * v, N[i0 + 2] * w + N[i1 + 2] * u + N[i2 + 2] * v).normalize(); cb(p, n); }
}
