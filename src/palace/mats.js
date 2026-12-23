// Palace materials. One "uber" material shades every architectural part by per-vertex id (attribute aM.x) and baked occlusion (aM.y).
import * as THREE from 'three';
import { proc } from '../materials.js';
import { NOISE, SKY, FOG } from '../glsl.js';

const COMMON = /* glsl */`
varying vec2 vM; uniform float uPT,uAzure,uCol,uPat; uniform vec4 uWarm; uniform vec3 uSunDir,uSunCol; float gInl=0.;
float aa(float d,float w){ return smoothstep(w,-w,d); }
float ln(float x,float c,float hw){ float f=fwidth(x)+1e-5; return clamp((hw-abs(x-c))/f+.5,0.,1.); }
// distance-faded periodic line: |fract(x)-.5| based
float grid1(float x,float hw){ float f=fwidth(x); float d=abs(fract(x)-.5); float l=clamp((d-(.5-hw))/max(f,1e-5)+.5,0.,1.); return mix(l,hw*2.,smoothstep(.25,.8,f)); }
// ruyi cloud scroll: spirals in a tiled cell
float scroll(vec2 p){ vec2 i=floor(p),f=fract(p)-.5; f.x*=mod(i.x+i.y,2.)<.5?1.:-1.; vec2 q=f-vec2(.08,-.04); float r=length(q),a=atan(q.y,q.x); float s=sin(a+r*26.)*.5+.5; float m=smoothstep(.46,.34,r); float t=smoothstep(.10,.0,abs(f.y+.28+.08*sin(f.x*6.283))-.02); return clamp(s*m*smoothstep(.35,.65,s)+t*(1.-m)*.8,0.,1.); }
// thunder pattern (leiwen): concentric squares
float leiwen(vec2 p){ vec2 f=abs(fract(p)-.5); float d=max(f.x,f.y); float a=step(.5,fract(d*5.+(fract(p.x)>.5?.0:.5)*step(f.y,f.x))); return a; }
float scl(vec2 q){ float r=floor(q.y); vec2 f=vec2(fract(q.x+.5*mod(r,2.))-.5,fract(q.y)); float d=length(f*vec2(1.,.86)); return d<.64?mix(1.12,.78,smoothstep(.25,.64,d)):mix(.16,.74,smoothstep(.64,.90,d)); }
float dsc(vec2 p,vec2 c,float r){ return length(p-c)-r; }
#ifdef STATUE
// heavenly general (local metres, 9 m plinth, 46 m tall): returns gilding, s=(unused, relief 0..1, height)
float statue(vec3 p,out vec3 s){ float y=(p.y-9.)/46.; float a=atan(p.x,p.z); float r=length(p.xz)/46.; float g=0.,h=.75;
  float plate=step(.505,y)*step(y,.735)+step(.285,y)*step(y,.455); vec2 q=vec2(a*(y<.48?9.5:8.),y*62.); q.x+=.5*mod(floor(q.y),2.); vec2 f=fract(q)-vec2(.5,.62); float sc=length(f*vec2(1.,.9)); float sh=smoothstep(.62,.50,sc)*(.55+.45*smoothstep(-.6,.4,-f.y)); h=mix(h,sh,plate); g=max(g,plate*smoothstep(.40,.47,sc)*smoothstep(.60,.52,sc));
  float fold=.5+.5*sin(a*22.+sin(y*14.)*1.5); float skirt=step(y,.285); h=mix(h,.45+.55*fold,skirt); vec2 e=vec2(a*7.,(y-.045)*24.); float hem=step(.03,y)*step(y,.085); g=max(g,hem*scroll(e)); h=mix(h,.5+.5*scroll(e),hem);
  float band=0.; band=max(band,smoothstep(.012,.008,abs(y-.497))); band=max(band,smoothstep(.006,.003,abs(y-.283))); band=max(band,smoothstep(.006,.003,abs(y-.458))); band=max(band,smoothstep(.005,.002,abs(y-.09))); band=max(band,smoothstep(.007,.004,abs(y-.738))); g=max(g,band); h=mix(h,1.,band);
  float helm=smoothstep(.862,.870,y); g=max(g,helm); h=mix(h,.55+.45*step(.4,fract(a*2.6)),helm*step(y,.95)); float sash=max(smoothstep(.185,.20,r)*step(.46,y),step(p.z/46.,-.070)*step(.70,y)); { float hal=step(p.z/46.,-.070)*step(.70,y); vec2 hq=vec2(p.x/46.,(y-.86)*.92); float hr=length(hq),ha=atan(hq.x,hq.y); float fl=smoothstep(-.35,.25,sin(ha*26.+sin(hr*70.)*2.2)); fl=max(fl,smoothstep(.006,.003,abs(hr-.112))); fl=max(fl,smoothstep(.005,.002,abs(hr-.138))); h=mix(h,mix(.18,1.,fl),hal); } g=max(g,sash*.9); float sw=step(abs(p.x)/46.,.022)*step(.150,p.z/46.)*step(y,.52); g=max(g,sw); h=mix(h,.6+.4*step(.35,abs(p.x)/1.0),sw); s=vec3(0.,h,y); return g; }
#endif
`;

const COLOR = /* glsl */`
 int id=int(vM.x+.5); float ao=vM.y; vec3 c=vec3(.8); vec2 uv=vUU; float fw=max(fwidth(uv.x),fwidth(uv.y));
 float nW=fbm(vWP*.35,3), nB=fbm(vWP*.021+vec3(0.,vWP.y*.02,0.),4);
 if(id==0||id==8||id==13||id==14){ // white jade family
   float vn=fbm(vWP*.045+fbm(vWP*.03,3)*2.2,4); c=mix(vec3(.58,.60,.47),vec3(.25,.43,.31),smoothstep(.42,.76,vn)); c*=mix(.74,1.,smoothstep(.0,.035,abs(vn-.5))); c*=.84+.24*nW;
   if(id==8){ float s=scroll(uv*.9); c=mix(vec3(.045,.17,.115),vec3(.20,.42,.27),smoothstep(.40,.70,vn))*mix(.55,1.10,s); c=mix(c,vec3(1.,.60,.17),mix(smoothstep(.70,.95,s)*.80,.13,smoothstep(.2,.9,fw))); }
#ifdef COLF
   if(id==13){ // colonnade: dark polished jade, pale aisles under the pillars, gold inlay and a lotus medallion in every bay
     float X=abs(vWP.x),bz=(2000.-vWP.z)/24.; vec3 deep=mix(vec3(.012,.048,.038),vec3(.040,.135,.092),smoothstep(.35,.72,vn)); deep=mix(deep,vec3(.16,.30,.20),smoothstep(.030,.0,abs(vn-.52))*.8); vec3 pale=mix(vec3(.50,.55,.42),vec3(.20,.36,.26),smoothstep(.42,.76,vn)); float th=hash12(floor(vec2(vWP.x/3.,bz*8.)));
     float bnd=step(11.4,X)*step(X,18.6)+step(26.4,X)*step(X,33.6); vec2 m=vec2(vWP.x,(fract(bz)-.5)*24.); float r=length(m),a=atan(m.y,m.x); vec2 pc=vec2(min(abs(X-15.),abs(X-30.)),(fract(bz+.5)-.5)*24.); float pr=length(pc);
     float pt=3.0+1.55*pow(abs(cos(a*4.)),.6), pt2=2.0+1.2*pow(abs(sin(a*4.)),.7); float md=step(r,5.6); c=mix(deep,pale,max(bnd,md*step(pt,r)*.0+step(r,pt)*step(pt2,r))); c*=.82+.34*th;
     float g=ln(X,11.4,.13)+ln(X,18.6,.13)+ln(X,26.4,.13)+ln(X,33.6,.13)+ln(X,10.7,.045)+ln(X,19.3,.045); g+=ln(r,5.6,.12)+ln(r,5.15,.04)+ln(r,pt,.07)+ln(r,pt2,.06)+ln(r,.9,.10)+step(r,.5)+ln(abs(m.x)+abs(m.y),8.9,.07)*step(5.6,r)+ln(abs(m.y),11.75,.07)*step(X,10.7)*step(8.9,abs(m.x)+abs(m.y)); g+=ln(pr,4.3,.10)+ln(pr,4.75,.04); { float lw=step(.5,leiwen(vec2(vWP.z*.62,(X-10.85)/.42*1.0)))*step(10.86,X)*step(X,11.24); g+=lw*(1.-smoothstep(.1,.5,fwidth(vWP.z*.62)))*.9; } g+=step(5.15,r)*step(r,5.6)*step(.5,fract(a*7.64))*.8;
     vec2 jn=vec2(grid1(vWP.x/3.,.006),grid1(bz*8.,.006)); c*=1.-.5*max(jn.x,jn.y)*(1.-smoothstep(.1,.5,fw/3.)); g=clamp(g,0.,1.); c=mix(c,vec3(1.,.60,.19),g); gInl=g; }
#else
   if(id==13){ vec2 q=uv/6.; float l=max(grid1(q.x,.012),grid1(q.y,.012)); vec2 g=fract(q+.5)-.5; float dm=abs(length(g)-.33); float in1=ln(length(g),.33,.012)+ln(length(g),.24,.006)+ln(abs(g.x)+abs(g.y),.17,.008); float th=hash12(floor(q+.5)); c*=.93+.12*th; l=clamp(max(l,in1),0.,1.)*(1.-smoothstep(.05,.35,fwidth(q.x)+fwidth(q.y))); c=mix(c,vec3(1.,.60,.19),l*.9); gInl=l*.9; vec2 pq=vWP.xz*2.2; vec2 pi=floor(pq); vec2 pf=fract(pq)-.5-(hash22(pi)-.5)*.6; float pr=hash12(pi+7.); float dn=smoothstep(.42,.75,fbm(vWP*.07+3.,3)); float a2=pr*6.28; vec2 pp=mat2(cos(a2),sin(a2),-sin(a2),cos(a2))*pf; float pet=smoothstep(.22,.15,length(pp*vec2(1.,1.9)))*step(1.-.55*dn,hash12(pi+19.)); c=mix(c,vec3(.85,.36,.42),mix(pet,.12*dn,smoothstep(.2,.7,fwidth(pq.x)))); }
#endif
   if(id==14){ float s=fract(uv.y); c=mix(c,vec3(.80,.72,.58),.6); c*=mix(.70,1.08,smoothstep(.0,.5,s)); }
 }
#ifndef LITE
 else if(id==18){ // coursed jade masonry
   float vn=fbm(vWP*.02+fbm(vWP*.013,3)*2.2,4); vec2 b=vec2(dot(vWP.xz,abs(vON.x)>.5?vec2(0.,1.):vec2(1.,0.)),vWP.y)/vec2(17.,7.5); b.x+=.5*mod(floor(b.y),2.); float r=hash12(floor(b)), r2=hash12(floor(b)+41.); c=mix(vec3(.30,.41,.29),vec3(.050,.150,.112),smoothstep(.34,.66,vn+(r2-.5)*.34)); vec2 bf=abs(fract(b)-.5); float jx=smoothstep(.480,.497,bf.x),jy=smoothstep(.455,.49,bf.y); float fd=1.-smoothstep(.15,.6,fwidth(b.y)); c*=.72+.46*r; c*=1.-.52*max(jx,jy)*fd; c*=1.+.35*smoothstep(.40,.45,fract(b.y))*smoothstep(.97,.90,fract(b.y))*step(.8,fract(b.y))*fd; { float cr=floor(b.y); float gs=step(.5,mod(cr,8.))<.5?1.:0.; float gg=gs*smoothstep(.36,.44,bf.y)*.85*mix(.35,1.,fd); c=mix(c,vec3(1.,.58,.16),gg); gInl=gg; } float streak=fbm(vec3(vWP.x*.10,vWP.y*.008,vWP.z*.10),4); c*=mix(.55,1.16,smoothstep(.3,.7,streak)); }
#endif
 else if(id==1){ c=vec3(.46,.018,.010)*(.75+.5*fbm(vWP*vec3(.5,.08,.5),3)); vec2 q=vec2(uv.x*.42,uv.y*.42); float s=scroll(q); float bd=step(3.5,mod(floor(q.y),6.)); c=mix(c,vec3(.75,.38,.09),smoothstep(.82,.98,s)*bd*.8*(1.-smoothstep(.12,.5,fwidth(q.x)))); }
 else if(id==21){ // deep crimson lacquer with gilt cloud scrolls drifting round the dragons
   c=vec3(.300,.0085,.0055)*(.8+.4*fbm(vWP*vec3(.6,.10,.6),3)); vec2 q=uv*.46*uPat; float s=scroll(q)*smoothstep(.50,.62,vnoise(vec3(uv*.21*uPat,floor(vWP.z/24.)))); gInl=smoothstep(.70,.92,s)*(1.-smoothstep(.12,.5,fwidth(q.x))); c=mix(c,vec3(1.,.58,.17),gInl); }
#ifndef LITE
 else if(id==19){ // war banner: crimson silk, gold border, cloud medallions
   vec2 q=vec2(uv.x-.5,uv.y); c=vec3(.50,.018,.012)*(.8+.4*nW); float bdr=step(.40,abs(q.x)); float md=length(vec2(q.x*2.2,(fract(uv.y*3.)-.5)*1.7)); float g=max(ln(abs(q.x),.36,.012),max(bdr*.9*step(.45,scroll(vec2(uv.x*6.,uv.y*22.))),ln(md,.55,.05)+smoothstep(.45,.40,md)*step(.5,scroll(vec2(uv.x*4.,uv.y*9.))))); c=mix(c,vec3(.95,.58,.16),clamp(g,0.,1.)); }
#endif
#ifdef STATUE
 else if(id==20){ // carved jade general in gilded lamellar armour, patterns laid out in statue space
   vec3 s; float gd=statue(vOP,s); float vn=fbm(vOP*.09+fbm(vOP*.05,3)*2.,4); c=mix(vec3(.40,.50,.38),vec3(.13,.35,.23),smoothstep(.40,.72,vn)); c=mix(c,vec3(1.,.58,.17),gd); c*=mix(.42,1.08,s.y); }
#endif
 else if(id==2||id==16){ c=mix(vec3(.88,.43,.085),vec3(1.08,.67,.20),smoothstep(.25,.7,nW)); c*=.80+.32*nB; if(id==16){ c*=mix(.72,scl(uv),1.-smoothstep(.2,.8,fwidth(uv.y))); } }
#ifndef LITE
 else if(id==3){ // glazed tiles
   vec2 t=vec2(uv.x,uv.y*.55); vec2 ci=floor(t); float r=hash12(ci+3.); float r2=hash12(floor(t*vec2(.25,.2))+9.);
   c=mix(vec3(.96,.44,.045),vec3(1.10,.62,.085),r); c=mix(c,vec3(.70,.25,.03),smoothstep(.7,1.,r2)*.45); c=mix(c,mix(vec3(.010,.085,.30),vec3(.015,.16,.40),r),uAzure); float f=fract(uv.x); float gap=smoothstep(.5,.62,f)*smoothstep(1.,.9,f); float fd=1.-smoothstep(.35,1.1,fwidth(uv.x)); c*=mix(.80,mix(1.08,.42,gap),fd); float co=smoothstep(.86,1.,fract(t.y)); c*=1.-.35*co*fd; c*=.8+.35*nB; }
#endif
 else if(id==4){ // polychrome painted beams: azurite / malachite panels with gilded lines
   float k=uv.x*.16; float cell=floor(k),f=fract(k); float odd=mod(cell,2.); vec3 A=vec3(.012,.060,.30),B=vec3(.010,.22,.17); c=mix(A,B,odd); float ed=abs(f-.5); float yy=fract(uv.y*.5+.25)-.5; float ch=ed+abs(yy)*.35; float bnd=ln(ch,.40,.018)+ln(ch,.46,.010)+ln(ch,.33,.008); c=mix(c,mix(B,A,odd),step(.43,ch)); float s=scroll(vec2(uv.x*.55,uv.y*.55)); c=mix(c,vec3(.95,.60,.16),clamp(bnd+smoothstep(.8,1.,s)*.55*step(ch,.3),0.,1.)); c=mix(c,vec3(.45,.03,.02),ln(ch,.37,.012)); }
#ifndef LITE
 else if(id==5){ // lattice windows
   c=vec3(.33,.028,.016); }
#endif
#ifndef LITE
 else if(id==6){ // rafters
   float f=abs(fract(uv.x)-.5); float raf=smoothstep(.20,.26,f); float fd=1.-smoothstep(.3,1.,fwidth(uv.x)); c=mix(vec3(.20,.035,.02),vec3(.012,.16,.13),raf); c=mix(vec3(.08,.08,.06),c,fd); }
#endif
#ifndef LITE
 else if(id==7){ float stk=fbm(vec3(vWP.x*.16,vWP.y*.014,vWP.z*.16),4); c=mix(vec3(.36,.022,.010),vec3(.62,.070,.024),smoothstep(.3,.7,stk))*(.8+.35*nW); }
#endif
#ifndef LITE
 else if(id==9){ c=mix(vec3(.30,.20,.09),vec3(.10,.26,.20),smoothstep(.45,.75,nW)); }
#endif
 else if(id==10){ c=vec3(1.,.72,.30); }
#ifndef LITE
 else if(id==11){ // round tile ends + drip tiles
   vec2 q=vec2(fract(uv.x+.25)-.5,uv.y-.45); float d=length(q*vec2(1.,.8)); float dd=smoothstep(.40,.36,d); float fd=1.-smoothstep(.3,.9,fwidth(uv.x)); c=mix(vec3(.10,.035,.02),vec3(1.,.62,.16)*(.7+.4*ln(d,.24,.04)),mix(.55,dd,fd)); }
#endif
#ifndef LITE
 else if(id==12){ // bracket band seen from afar
   vec2 q=vec2(uv.x*.5,uv.y); float f=abs(fract(q.x)-.5); float arm=step(f,.12+.30*floor(q.y*3.+.01)/3.+.05); float gd=smoothstep(.10,.0,abs(fract(q.y*3.)-.12)); float fd=1.-smoothstep(.25,.8,fwidth(q.x)); vec3 pt=mix(vec3(.012,.05,.22),vec3(.01,.20,.15),step(.5,fract(q.y*1.5))); vec3 cc=mix(vec3(.05,.012,.01),pt,arm); cc=mix(cc,vec3(.95,.60,.17),gd*arm); c=mix(vec3(.13,.10,.08),cc,fd); }
#endif
#ifndef LITE
 else if(id==15){ c=vec3(.75,.05,.02); }
#endif
#ifndef LITE
 else if(id==17){ c=vec3(.05,.03,.025); }
#endif
 diffuseColor.rgb=c*mix(1.,ao,.92);
`;
const ROUGH = /* glsl */`
 int id=int(vM.x+.5); float n=fbm(vWP*1.3,3);
 if(id==0||id==8||id==14||id==18) roughnessFactor=.48+.2*n; else if(id==13) roughnessFactor=mix(mix(.16+.22*n,.07+.10*n,step(.5,uCol)),.26,gInl); else if(id==21) roughnessFactor=mix(.09+.10*n,.30,gInl); else if(id==1) roughnessFactor=.56+.2*n; else if(id==2||id==16) roughnessFactor=.22+.26*n; else if(id==3) roughnessFactor=.26+.2*n; else if(id==11) roughnessFactor=.35; else if(id==9) roughnessFactor=.5; else roughnessFactor=.62;
`;
const METAL = /* glsl */`
 int id=int(vM.x+.5); 
#ifdef STATUE
 if(id==20){ vec3 s; metalnessFactor=statue(vOP,s); } else
#endif
 if(id==13||id==18||id==21) metalnessFactor=gInl; else if(id==2||id==16) metalnessFactor=1.; else if(id==3) metalnessFactor=.42; else if(id==11) metalnessFactor=.5; else if(id==9) metalnessFactor=.8; else metalnessFactor=0.; metalnessFactor*=smoothstep(.0,.35,vM.y);
`;
const HEIGHT = /* glsl */`
 int id=int(vM.x+.5); float h=0.; float f1=1.-smoothstep(.12,.45,fwidth(uv.x)); float f2=1.-smoothstep(.12,.45,fwidth(uv.y));
#ifndef LITE
 if(id==3){ float f=fract(uv.x); float r=f<.5?sqrt(max(0.,1.-pow(f*4.-1.,2.))):.0; h=r*.24*uTileM*f1+.05*uTileM*smoothstep(0.,1.,fract(uv.y*.55))*f2; }
 else if(id==18){ vec2 b=vec2(dot(vWP.xz,abs(vON.x)>.5?vec2(0.,1.):vec2(1.,0.)),vWP.y)/vec2(17.,7.5); b.x+=.5*mod(floor(b.y),2.); vec2 bf=abs(fract(b)-.5); float fd=1.-smoothstep(.12,.5,fwidth(b.y)); h=fd*(1.1*(1.-max(smoothstep(.46,.497,bf.x),smoothstep(.42,.49,bf.y)))+.8*fbm(vWP*.35,3)+.5*hash12(floor(b)+9.)); }
 else if(id==14){ h=fract(uv.y)*.12*f2; } else
#endif
 if(id==8){ h=scroll(uv*.9)*.12*(1.-smoothstep(.1,.5,fwidth(uv.x))); }
 else if(id==2){ h=leiwen(uv*.55)*.05*(1.-smoothstep(.08,.35,fwidth(uv.x*.55))); }
 else if(id==16){ h=scl(uv)*.13*(1.-smoothstep(.15,.6,fwidth(uv.x))); }
#ifdef STATUE
 else if(id==20){ vec3 s; statue(vOP,s); h=s.y*.55*(1.-smoothstep(.10,.6,length(fwidth(vOP)))); }
#endif
 else if(id==0){ h=.02*fbm(vWP*1.7,2); }
 else if(id==21){ vec2 q=uv*.46*uPat; h=scroll(q)*smoothstep(.50,.62,vnoise(vec3(uv*.21*uPat,floor(vWP.z/24.))))*.10/uPat*(1.-smoothstep(.1,.45,fwidth(q.x))); }
 return h;
`;
const EMIS = /* glsl */`
 int id=int(vM.x+.5); vec2 uv=vUU;
 // sculpting: faces turned from the sun sink into cool dusk, gold and tile keep an inner fire, jade lets light bleed round the edge
 vec3 nw=inverseTransformDirection(normal,viewMatrix); float ndl=dot(nw,uSunDir), wl=.5+.5*ndl, fr=pow(1.-abs(dot(normalize(vViewPosition),normal)),3.); float aoE=vM.y; vec3 D0=diffuseColor.rgb;
 bool jade=id==0||id==8||id==13||id==14||id==18, gild=id==2||id==16||id==3||id==11;
 diffuseColor.rgb*=mix(gild?vec3(.92,.84,.78):vec3(.60,.70,.84),vec3(1.),smoothstep(-.45,.35,ndl));
 if(jade) totalEmissiveRadiance+=uSunCol*(D0*vec3(1.,.92,.72)*(.010+.036*wl*wl)+vec3(.030,.075,.040)*exp(-pow((ndl-.05)*3.2,2.))*.42*aoE+vec3(.050,.060,.030)*fr*wl);
 if(gild) totalEmissiveRadiance+=D0*uSunCol*vec3(1.,.70,.30)*(.022+.040*wl+.10*fr*wl+uGild*(.05+.05*wl))*aoE;
 if(id==1||id==7||id==21) totalEmissiveRadiance+=D0*uSunCol*vec3(1.,.62,.50)*(.050-.012*wl+uGild*.05); if(id==4||id==12) totalEmissiveRadiance+=D0*uSunCol*(.028+uGild*.05)*aoE; if(id==20) totalEmissiveRadiance+=D0*uSunCol*vec3(1.,.80,.52)*(.020+.03*wl); if(id==19) totalEmissiveRadiance+=D0*uSunCol*(.05+.07*(1.-wl));
#ifndef LITE
 if(id==5){ // warm light behind paper lattice
   vec2 p=uv*1.0; float pn=floor(p.x/3.); vec2 q=vec2(fract(p.x/3.)*3.-1.5,p.y); float fd=1.-smoothstep(.08,.35,fwidth(p.x)); vec2 r=mat2(.7071,.7071,-.7071,.7071)*q*2.6; float mun=max(grid1(r.x,.085),grid1(r.y,.085)); float frm=step(1.30,abs(q.x)); float low=step(q.y,uLatLow); float g=(1.-max(max(mun*fd+(1.-fd)*.33,frm),low)); float gl=.75+.5*hash12(vec2(pn,floor(vWP.y*.05)+floor(vWP.z*.03))); vec3 lc=mix(vec3(1.0,.26,.045),vec3(1.,.50,.14),vnoise(vWP*.12)); gl*=.55+.9*exp(-pow((uv.y-2.2)*.5,2.)); totalEmissiveRadiance+=lc*g*gl*uLamp*mix(.6,1.,vM.y); totalEmissiveRadiance+=vec3(.6,.3,.08)*ln(abs(q.x),1.30,.05)*.25*fd; }
#endif
#ifdef REFL
 if(id==13||id==21){ // polished floor and lacquer mirror the colonnade itself: analytic rays against the four pillar rows, the lantern plane and the aisle roofs
   vec3 vd=normalize(vWP-cameraPosition), nf=nw; if(id==13) nf=normalize(mix(nw,vec3(0.,1.,0.),.6)); else { vec2 pc=vWP.xz-vec2(sign(vWP.x)*(abs(vWP.x)<22.5?15.:30.),2000.-24.*floor((2000.-vWP.z)/24.+.5)); nf=normalize(vec3(pc.x,nw.y*.3,pc.y)); } vec3  rd=reflect(vd,nf); float F=.06+.94*pow(clamp(1.+dot(vd,nf),0.,1.),5.); float T=1e6; vec3 rc=vec3(0.);
   for(int k=0;k<4;k++){ float X=k==0?-30.:k==1?-15.:k==2?15.:30.; float dx=abs(rd.x)<1e-3?(rd.x<0.?-1e-3:1e-3):rd.x; float tx=(X-vWP.x)/dx; float K0=floor((2000.-(vWP.z+rd.z*tx))/24.+.5);
     for(int j=-1;j<2;j++){ vec2 o=vWP.xz-vec2(X,2000.-24.*(K0+float(j))); float a=dot(rd.xz,rd.xz),b=dot(o,rd.xz),q=b*b-a*(dot(o,o)-7.3); if(q>0.){ float t0=(-b-sqrt(q))/a; float y=vWP.y+rd.y*t0-300.; if(t0>.4&&t0<T&&y>0.&&y<74.){ T=t0; vec2 n2=(o+rd.xz*t0)/2.7; float an=atan(n2.x,n2.y)/6.2832; float hx=abs(fract(y/(y<16.?4.9:7.6)+an*(mod(K0+float(j),2.)<.5?1.:-1.))-.5); float gd=max(smoothstep(.19,.14,hx)*step(4.,y),max(step(y,4.),step(63.,y))); float nl=max(dot(vec3(n2.x,0.,n2.y),uSunDir),0.); gd=mix(gd,.42,smoothstep(12.,70.,t0)); rc=mix(vec3(.46,.012,.007),vec3(.85,.40,.09),gd)*(.07+.55*nl+.06*(.5+.5*n2.y))*uSunCol*.62*mix(.55,1.,smoothstep(0.,3.,y)); } } } }
   float ty=(358.-vWP.y)/max(rd.y,1e-3); if(rd.y>0.&&ty<T){ vec2 h=vWP.xz+rd.xz*ty; float ax=abs(h.x); if(ax>12.5&&ax<34.){ T=ty; rc=vec3(.055,.022,.014)*uSunCol*.3; } float zz=(fract((2000.-h.y)/24.)-.5)*24.; float zn=(fract((2000.-h.y)/24.+.5)-.5)*24.; vec2 l1=vec2(ax-22.5,zz), l2=vec2(ax-3.4,zn), l3=vec2(ax-9.5,zn); float gl=exp(-dot(l1,l1)*.22)+exp(-dot(l2,l2)*.22)+exp(-dot(l3,l3)*.22); rc+=vec3(1.,.30,.06)*gl*3.2; if(gl>.05) T=min(T,ty); }
   if(T<1e5){ roughnessFactor=1.; } totalEmissiveRadiance+=rc*F*(id==13?1.25:1.)*mix(.5,1.,vM.y); }
#endif
 if(uWarm.w>0.){ vec3 lv=uWarm.xyz-vWP; lv.x*=.72; float l2=dot(lv,lv); totalEmissiveRadiance+=(D0+vec3(.03))*vec3(1.,.40,.10)*uWarm.w*(.25+.75*max(dot(nw,normalize(lv)),0.))*exp(-l2/9000.)*mix(.3,1.,aoE); } // lamplight pooled inside the arch
 if(id==10) totalEmissiveRadiance+=vec3(1.,.50,.12)*uGlowK;
#ifndef LITE
 if(id==15){ float v=.6+.4*sin(uv.x*14.); float co=pow(clamp(dot(normalize(vViewPosition),normal),0.,1.),1.6); totalEmissiveRadiance+=mix(vec3(.62,.022,.008),vec3(1.35,.27,.050),co)*(1.45+.45*v)*uLantern; }
#endif
`;

export function makeMats(engine) {
  const uT = { value: 0 }; const uni = { uSunDir: engine.U.uSunDir, uSunCol: engine.U.uSunCol, uAzure: { value: 0 }, uPT: uT, uTileM: { value: 1 }, uLatLow: { value: .9 }, uLamp: { value: .85 }, uGlowK: { value: 4 }, uLantern: { value: .95 }, uGild: { value: 0 }, uCol: { value: 0 }, uPat: { value: 1 }, uWarm: { value: new THREE.Vector4(0, 0, 0, 0) } };
  // flags: STATUE (heavenly generals) · COLF (colonnade floor inlay) · REFL (analytic colonnade reflections) · LITE (drops ids a mesh never uses; every distinct program costs seconds of D3D compile)
  const uber = (over = {}, params = {}, vert = '', flags = []) => proc({ color: 0xffffff, metalness: 0, roughness: .5, side: THREE.FrontSide, ...params }, {
    vpars: 'attribute vec2 aM; varying vec2 vM; uniform float uPT;', vert: 'vM=aM;' + vert, pars: flags.map(f => '\n#define ' + f).join('') + COMMON + 'uniform float uTileM,uLatLow,uLamp,uGlowK,uLantern,uGild;', color: COLOR, rough: ROUGH, metal: METAL, height: HEIGHT, emissive: EMIS, uniforms: { ...uni, ...over },
  });
  // all cloth shares one small program: uMode 0 mast banner, 1 great hanging silk, 2 wind-borne streamer
  const IM = 'mat3 im=mat3(normalize(instanceMatrix[0].xyz),normalize(instanceMatrix[1].xyz),normalize(instanceMatrix[2].xyz)); vNormal=normalize(normalMatrix*(im*nn));';
  const cloth = (mode) => proc({ color: 0xffffff, metalness: 0, roughness: .6, side: THREE.DoubleSide }, { vpars: 'attribute vec2 aM; varying vec2 vM; uniform float uPT,uMode;', pars: COMMON,
    vert: `vM=aM; vec3 o=instanceMatrix[3].xyz; if(uMode<.5){ float ph=o.z*.21; float k=1.-uv.y; float w=uPT*4.2+ph; float a=.35+1.9*k; transformed.z+=a*sin(w-k*8.+uv.x*2.6)+.4*a*sin(w*1.7-k*15.+uv.x*4.); transformed.x+=.5*k*sin(w*.9-k*5.); }
      else if(uMode<1.5){ float Lm=length(instanceMatrix[1].xyz), Wm=length(instanceMatrix[0].xyz); float ph=dot(o,vec3(.021,.013,.017)), k=1.-uv.y, w=uPT*(16./sqrt(Lm))+ph; float A=Lm*.030*(.08+k); float q=k*8.5+uv.x*1.1; float a1=sin(w-q), a2=sin(w*1.63-k*17.+uv.x*2.3+ph); transformed.z+=A*(a1+.35*a2)+Lm*.05*k*k; transformed.x+=.10*k*sin(w*.6-k*3.);
        float dz=-(Lm*.030*(a1+.35*a2)+A*(-8.5*cos(w-q)-.35*17.*cos(w*1.63-k*17.+uv.x*2.3+ph)))/Lm; float dx=A*(-1.1*cos(w-q)+.35*2.3*cos(w*1.63-k*17.+uv.x*2.3+ph))/Wm; vec3 nn=normalize(vec3(-dx,-dz,1.)); ${IM} }
      else { float Lm=length(instanceMatrix[0].xyz), k=uv.y; float ph=dot(o,vec3(.031,.017,.023)), w=uPT*(20./sqrt(Lm))+ph; float A=Lm*.085*k*(1.-.25*k); float t1=w-k*7.5, t2=w*1.7-k*15.+ph; float Wm=length(instanceMatrix[1].xyz); transformed.y*=1.-.45*k; transformed.y+=(A*(sin(t1)+.30*sin(t2))-Lm*.10*k*k)/Wm; transformed.z+=A*(.8*cos(t1*.8+1.)+.25*sin(t2+1.7));
        float dy=(A*(-7.5*cos(t1)-.30*15.*cos(t2)))/Lm, dz=A*(.8*.8*7.5*sin(t1*.8+1.)-.25*15.*cos(t2+1.7))/Lm; vec3 nn=normalize(vec3(-dz,.25*dy,1.)); ${IM} }`,
    color: `vec2 uv=vUU; vec2 q=vec2(uv.x-.5,uv.y); vec3 c=vec3(.50,.018,.012)*(.8+.4*vnoise(vWP*.4)); float bdr=step(.40,abs(q.x)); float md=length(vec2(q.x*2.2,(fract(uv.y*3.)-.5)*1.7)); float g=max(ln(abs(q.x),.36,.012),max(bdr*.9*step(.45,scroll(vec2(uv.x*6.,uv.y*22.))),ln(md,.55,.05)+smoothstep(.45,.40,md)*step(.5,scroll(vec2(uv.x*4.,uv.y*9.))))); diffuseColor.rgb=mix(c,vec3(.95,.58,.16),clamp(g,0.,1.));`,
    emissive: `vec3 nw=inverseTransformDirection(normal,viewMatrix); float ndl=dot(nw,uSunDir); vec3 D0=diffuseColor.rgb; diffuseColor.rgb*=mix(vec3(.60,.70,.84),vec3(1.),smoothstep(-.45,.35,ndl)); totalEmissiveRadiance+=D0*uSunCol*(.05+.07*(.5-.5*ndl));`, uniforms: { ...uni, uMode: { value: mode } } });
  const silk = cloth(0);
  const paper = proc({ color: 0xffffff, roughness: .6, metalness: 0 }, { vpars: 'attribute vec2 aM; varying vec2 vM; uniform float uPT;', pars: COMMON, vert: `vM=aM; { vec3 o=instanceMatrix[3].xyz; float ph=dot(o,vec3(.37,.11,.23)); float s=length(instanceMatrix[0].xyz); transformed+=vec3(sin(uPT*.23+ph)*9.,sin(uPT*.31+ph*1.7)*7.,cos(uPT*.19+ph*1.3)*9.)/s; }`,
    color: `diffuseColor.rgb=vM.x<5.?vec3(1.,.62,.17):vec3(.75,.05,.02);`, emissive: `float co=pow(clamp(dot(normalize(vViewPosition),normal),0.,1.),1.6); if(vM.x>12.) totalEmissiveRadiance+=mix(vec3(.62,.022,.008),vec3(1.35,.27,.050),co)*2.6; else if(vM.x>8.) totalEmissiveRadiance+=vec3(1.,.50,.12)*7.;`, uniforms: uni }); // drifting sky-lanterns
  // --- jade cliffs: attribute aM = (kind 0 rock · 1 may carry moss · 2 root, occlusion/convexity)
  const cliff = proc({ color: 0xffffff, roughness: .55, metalness: 0 }, {
    vpars: 'attribute vec2 aM; varying vec2 vM;', vert: 'vM=aM;', pars: COMMON + 'float gVein,gMoss;',
    color: `vec3 p=vWP; float ao=vM.y; vec3 N=normalize(vON); float pl=max(length(fwidth(p)),1e-3); vec3 wq=vec3(vnoise(p*.0065+3.),vnoise(p*.0065+17.),vnoise(p*.0065+31.))-.5;
      float big=fbm(p*vec3(.0046,.0019,.0046)+wq*1.1,4); float st=fbm(vec3(p.x*.045,p.y*.0042,p.z*.045),3); float st2=vnoise(vec3(p.x*.17,p.y*.015,p.z*.17)); float cx=smoothstep(.30,.90,ao);
      // body of the stone: bottle green in the clefts, translucent jade on the swells, celadon and honey where it is worn thin
      float hy=smoothstep(60.,760.,p.y); vec3 c=mix(vec3(.010,.034,.036),vec3(.050,.122,.098),cx); c=mix(c,vec3(.150,.285,.205),cx*smoothstep(.32,.56,big)); c=mix(c,vec3(.50,.60,.455),cx*smoothstep(.48,.70,big)*.92); c=mix(c,vec3(.44,.325,.170),smoothstep(.80,1.,ao)*smoothstep(.56,.80,vnoise(p*vec3(.011,.019,.011)+7.))*.50); c*=mix(vec3(.66,.84,.92),vec3(1.10,1.03,.92),hy);
      c*=mix(.52,1.18,smoothstep(.28,.70,st))*mix(.80,1.14,st2); float ck=ridged2(vec2((p.x+p.z)*.030+wq.x*2.,p.y*.0085+wq.y),3); c*=1.-.62*smoothstep(.62,.86,ck)*(1.-.4*smoothstep(3.,9.,pl)); c*=.84+.32*vnoise(p*vec3(.21,.34,.21));
      // kintsugi: gold runs along warped contour lines, metres wide on the great faces, hair-fine near the lens
      float vv=abs(fbm(p*vec3(.0062,.0030,.0062)+wq*1.6+7.,3)-.5); float w=fwidth(vv); float gw=vv*pl/max(w,1e-6); float gm=smoothstep(.56,.70,vnoise(p*.0036+3.)+.30*(vnoise(p*.045+5.)-.5)); float vt=smoothstep(.34,.78,vnoise(p*.026+13.)*.65+.35*vnoise(p*.11+2.)); gVein=smoothstep((1.15+pl*.8)*vt+.05,.20*vt,gw)*step(.02,vt)*smoothstep(.0006,.0018,w/pl)*(1.-.80*smoothstep(2.5,9.,pl))*gm*mix(.45,1.,cx); c=mix(c,vec3(1.,.56,.12),gVein);
      gMoss=smoothstep(.45,.70,N.y+(fbm(p*.03,3)-.5)*.5)*step(.5,vM.x)*step(vM.x,1.5); vec3 mc=mix(vec3(.022,.110,.040),vec3(.150,.255,.045),fbm(p*.045,3)); mc=mix(mc,vec3(.80,.215,.300),smoothstep(.55,.66,vnoise(p*.018+4.)*.7+.3*vnoise(p*.07))*.85); c=mix(c,mc,gMoss*.94); gVein*=1.-gMoss;
      c=mix(c,vec3(.10,.060,.030)*(.6+.8*st2),step(1.5,vM.x)); c*=mix(vec3(.16,.26,.27),vec3(1.),smoothstep(.0,.85,ao)); diffuseColor.rgb=c;`,
    rough: `roughnessFactor=mix(.30+.30*vnoise(vWP*.05),.85,gMoss); roughnessFactor=mix(roughnessFactor,.28,gVein);`, metal: `metalnessFactor=gVein*.85;`,
    height: `vec3 q=vWP; float pw=length(fwidth(q)); float f=1.-smoothstep(1.,6.,pw), f2=1.-smoothstep(.12,.55,pw), f3=1.-smoothstep(.4,1.6,pw); float sl=q.y*.034+vnoise(q*.014)*2.4; return (fbm(vec3(q.x*.05,q.y*.006,q.z*.05),4)*7.+ridged2(vec2(q.x+q.z,q.y*.22)*.05,3)*4.*f+1.5*smoothstep(0.,.22,fract(sl))*smoothstep(.42,.66,vnoise(q*vec3(.012,.03,.012)+5.))*(1.-smoothstep(.25,.95,pw))+fbm(q*vec3(.10,.07,.10),3)*5.*f+ridged2(vec2(q.x-q.z,q.y*.7)*.13,3)*1.5*f3+fbm(q*.34,3)*1.1*f2);`,
    emissive: `vec3 nw=inverseTransformDirection(normal,viewMatrix), vd=normalize(vWP-cameraPosition); float ndl=dot(nw,uSunDir), wl=.5+.5*ndl, fr=pow(1.-abs(dot(vd,nw)),3.), bk=pow(max(dot(vd,uSunDir),0.),3.), cx=smoothstep(.40,.95,vM.y); vec3 D0=diffuseColor.rgb;
      diffuseColor.rgb*=mix(vec3(.48,.66,.76),vec3(1.),smoothstep(-.35,.40,ndl)); // the side away from the sun falls into teal dusk
      vec3 em=D0*vec3(1.,.95,.70)*(.010+.030*wl*wl); em+=vec3(.060,.300,.120)*exp(-pow((ndl-.04)*3.0,2.))*.050*cx*(1.-gMoss); // light carried through the stone round the terminator
      em+=(D0+vec3(.012,.030,.034))*vec3(.80,.92,1.)*smoothstep(.15,-.9,nw.y)*.085; em+=vec3(.16,.42,.16)*bk*(.03+.30*fr)*cx+vec3(1.,.62,.20)*smoothstep(.20,.85,ndl)*fr*.10*cx+vec3(1.,.50,.10)*gVein*(.06+.10*wl); totalEmissiveRadiance+=em*uSunCol;`,
    uniforms: uni });  // --- foliage: aM.x hue selector (0 pine, 1 blossom)
  const leaf = proc({ color: 0xffffff, roughness: .8, metalness: 0, side: THREE.DoubleSide }, {
    vpars: 'attribute vec2 aM; varying vec2 vM; uniform float uPT;', vert: 'vM=aM; {float ph=dot(instanceMatrix[3].xyz,vec3(.13,.07,.11)); transformed+=vec3(sin(uPT*1.7+ph+position.y*.4),0.,cos(uPT*1.3+ph+position.x*.5))*.05*position.y*.35;}', pars: 'varying vec2 vM;',
    color: `float r=hash13(floor(vOP*3.)+vIR*57.); vec3 g=mix(vec3(.030,.105,.050),vec3(.085,.19,.060),r); vec3 b=mix(vec3(.92,.30,.36),vec3(1.,.66,.66),r); vec3 c=mix(g,b,step(.5,vM.x)); c=mix(c,vec3(.10,.05,.03),step(1.5,vM.x)); diffuseColor.rgb=c*mix(.35,1.05,vM.y);`,
    emissive: `float bl=step(.5,vM.x)*step(vM.x,1.5); totalEmissiveRadiance+=diffuseColor.rgb*mix(vec3(.05),vec3(.30,.20,.17),bl);`, uniforms: uni });
  return { uber, silk, cloth, paper, cliff, leaf, uT, uni, engU: engine.U, uRad: { value: .9 } };
}

// ---- transparent cloud-falls & mist (engine.fx: applies its own aerial perspective) ----------------------------------
export function makeFallMat(engine, uT) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: { ...engine.U, uPT: uT },
    vertexShader: /* glsl */`attribute vec4 aF; varying vec2 vUu; varying vec4 vF; varying vec3 vW,vN; varying float vZ; void main(){ vUu=uv; vF=aF; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); vec4 mv=viewMatrix*w; vZ=-mv.z; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: /* glsl */`precision highp float; varying vec2 vUu; varying vec4 vF; varying vec3 vW,vN; varying float vZ; uniform float uPT; uniform sampler2D tLin; uniform vec2 uRes;
      ${NOISE}${SKY}${FOG}
      void main(){ // aF = (seed, width m, length m, opacity)
        float x=vUu.x*2.-1.; float y=vUu.y; float L=vF.z, W=vF.y; float fall=pow(y,.62);
        vec2 q=vec2(vUu.x*W/70.,y*L/330.-uPT*(.23+.10*fall)); float sd=vF.x*17.;
        vec2 wp=vec2(vnoise2(q*1.3+sd),vnoise2(q*1.3+sd+31.))-.5; float n=fbm2(vec2(q.x*2.3,q.y*.8)+wp*.9+sd,5); float n2=fbm2(vec2(q.x*7.,q.y*1.5)+sd+wp,4);
        float edge=1.-smoothstep(.35,1.,abs(x)+ (n-.5)*.9*(.35+y)); float top=smoothstep(0.,.035,y); float thin=1.-smoothstep(.45,.6,vF.w); float bot=1.-smoothstep(mix(.72,.25,thin),mix(1.,.85,thin),y+(n-.5)*mix(.25,.6,thin));
        float d=smoothstep(.30,.72,n*.72+n2*.38+.10*(1.-y)); d*=mix(1.,smoothstep(.42,.62,vnoise2(vec2(q.x*1.6,q.y*2.3)+sd)),thin*y); float a=clamp(edge*top*bot*(d*.95+.10*(1.-thin)),0.,1.)*vF.w;
        float lz=texture2D(tLin,gl_FragCoord.xy/uRes).r; a*=clamp((lz-vZ)/45.,0.,1.); a*=smoothstep(20.,160.,vZ);
        vec3 rd=normalize(vW-uCamPos_()); float s=max(dot(rd,uSunDir),0.);
        float st2=fbm2(vec2(q.x*19.,q.y*1.1)+sd*2.+wp*.6,3), foam=smoothstep(.40,.72,n*.5+n2*.35+st2*.35); float lit=.5+.5*dot(normalize(vN*sign(dot(vN,-rd))),uSunDir); vec3 c=(uZenith*.55+uMid*.70+uHorizon*.22)*uSkyGain*mix(vec3(.42,.66,.74),vec3(1.05),foam)+uSunCol*(mix(.018,.200,foam)*mix(.35,1.,lit)+.13*pow(s,5.)*foam);
        vec4 aer=aerial(uCamPos_(),rd,length(vW-uCamPos_())); c=c*aer.a+aer.rgb; gl_FragColor=vec4(c*a,a); }`.replace(/uCamPos_\(\)/g, 'uCamPos').replace('uniform vec2 uRes;', 'uniform vec2 uRes; uniform vec3 uCamPos;'),
  });
}
export function makePuffMat(engine, uT) { // soft instanced mist billboards: instance attribute aI=(x,y,z,size) aJ=(seed,opacity,driftx,warm)
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: { ...engine.U, uPT: uT },
    vertexShader: /* glsl */`attribute vec4 aI,aJ; varying vec2 vP; varying vec4 vJ; varying vec3 vW; varying float vZ,vS; uniform float uPT; void main(){ vP=position.xy; vJ=aJ; vS=aI.w; vec3 c=aI.xyz+vec3(aJ.z*uPT,sin(uPT*.2+aJ.x*20.)*aI.w*.03,0.); vec4 mv=viewMatrix*vec4(c,1.); mv.xy+=position.xy*aI.w*vec2(1.35,.8); vZ=-mv.z; vW=(inverse(viewMatrix)*mv).xyz; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: /* glsl */`precision highp float; varying vec2 vP; varying vec4 vJ; varying vec3 vW; varying float vZ,vS; uniform float uPT; uniform sampler2D tLin; uniform vec2 uRes; uniform vec3 uCamPos;
      ${NOISE}${SKY}${FOG}
      void main(){ float r=length(vP); vec2 q=vP*1.5+vJ.x*37.; float n=fbm2(q+vec2(-uPT*.05,uPT*.03),5); float a=smoothstep(1.,.15,r+(n-.5)*1.1); a*=smoothstep(.25,.75,n+.12); a=a*vJ.y; float lz=texture2D(tLin,gl_FragCoord.xy/uRes).r; a*=clamp((lz-vZ)/(vS*.45),0.,1.); a*=smoothstep(vS*.3,vS*1.3,vZ);
        vec3 rd=normalize(vW-uCamPos); float s=max(dot(rd,uSunDir),0.); float up=smoothstep(-.8,.8,vP.y+(n-.5)*1.2);
        vec3 c=(uZenith*.32+uMid*.5+uHorizon*.42)*uSkyGain*(.6+.4*up)+uSunCol*(.03+.10*up*n+.12*pow(s,5.)); vec4 aer=aerial(uCamPos,rd,length(vW-uCamPos)); c=c*aer.a+aer.rgb; gl_FragColor=vec4(c*a,a); }`,
  });
}
