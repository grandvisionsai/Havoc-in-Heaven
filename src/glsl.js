// Shared GLSL snippets (all analytic – no image files anywhere).
export const NOISE = /* glsl */`
#ifndef WK_NOISE
#define WK_NOISE
float hash11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float hash12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
vec2  hash22(vec2 p){ vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }
float hash13(vec3 p3){ p3=fract(p3*.1031); p3+=dot(p3,p3.zyx+31.32); return fract((p3.x+p3.y)*p3.z); }
vec3  hash33(vec3 p3){ p3=fract(p3*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yxz+33.33); return fract((p3.xxy+p3.yxx)*p3.zyx); }
vec3  hash31(float p){ vec3 p3=fract(vec3(p)*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yzx+33.33); return fract((p3.xxy+p3.yzz)*p3.zyx); }
float vnoise(vec3 x){ // 0..1
  vec3 i=floor(x), f=fract(x); f=f*f*f*(f*(f*6.-15.)+10.);
  return mix(mix(mix(hash13(i),hash13(i+vec3(1,0,0)),f.x),mix(hash13(i+vec3(0,1,0)),hash13(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash13(i+vec3(0,0,1)),hash13(i+vec3(1,0,1)),f.x),mix(hash13(i+vec3(0,1,1)),hash13(i+vec3(1,1,1)),f.x),f.y),f.z);
}
float vnoise2(vec2 x){ vec2 i=floor(x), f=fract(x); f=f*f*(3.-2.*f);
  return mix(mix(hash12(i),hash12(i+vec2(1,0)),f.x),mix(hash12(i+vec2(0,1)),hash12(i+vec2(1,1)),f.x),f.y); }
float fbm(vec3 p,int oct){ float a=.5,s=0.,n=0.; for(int i=0;i<oct;i++){ s+=a*vnoise(p); n+=a; p=p*2.03+vec3(17.1,3.7,9.2); a*=.5; } return s/n; }
float fbm2(vec2 p,int oct){ float a=.5,s=0.,n=0.; for(int i=0;i<oct;i++){ s+=a*vnoise2(p); n+=a; p=mat2(1.6,1.2,-1.2,1.6)*p+7.3; a*=.5; } return s/n; }
float ridged2(vec2 p,int oct){ float a=.5,s=0.,n=0.; for(int i=0;i<oct;i++){ float v=1.-abs(2.*vnoise2(p)-1.); s+=a*v*v; n+=a; p=mat2(1.6,1.2,-1.2,1.6)*p+3.1; a*=.5; } return s/n; }
vec2 voro(vec3 x){ // F1,F2
  vec3 i=floor(x), f=fract(x); float a=8.,b=8.;
  for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int k=-1;k<=1;k++){ vec3 g=vec3(k,y,z); vec3 r=g+hash33(i+g)-f; float d=dot(r,r); if(d<a){b=a;a=d;}else if(d<b)b=d; }
  return sqrt(vec2(a,b));
}
float smin(float a,float b,float k){ float h=max(k-abs(a-b),0.)/k; return min(a,b)-h*h*k*.25; }
#endif
`;

// Sky + sun model shared by background, clouds, fog and the environment map.
export const SKY = /* glsl */`
#ifndef WK_SKY
#define WK_SKY
uniform vec3 uSunDir, uSunCol, uZenith, uMid, uHorizon, uGround, uGlow;
uniform float uSunSize, uGlowPow, uHorizonPow, uCirrus, uSkyGain, uStars;
uniform float uTime;
vec3 skyBase(vec3 d){
  float h=d.y;
  float t=clamp(h,0.,1.);
  vec3 c=mix(uHorizon,uMid,1.-exp(-t*uHorizonPow));
  c=mix(c,uZenith,smoothstep(.0,.85,t));
  c=mix(c,uGround,smoothstep(.02,-.35,h));
  float s=max(dot(d,uSunDir),0.);
  float band=exp(-abs(h)*5.);
  c+=uGlow*(pow(s,uGlowPow)*.36+pow(s,uGlowPow*7.)*.75+pow(s,2.)*.14*band);
  return c*uSkyGain;
}
vec3 skyFull(vec3 d){
  vec3 c=skyBase(d);
  float s=dot(d,uSunDir);
  if(uStars>0.&&d.y>0.){ vec3 q=d*220.; vec3 id=floor(q); float r=hash13(id); vec3 f=fract(q)-.5; c+=uStars*smoothstep(.992,1.,r)*exp(-dot(f,f)*26.)*vec3(1.,.95,.85)*smoothstep(.05,.5,d.y); }
  if(uCirrus>0.&&d.y>.012){
    vec2 p=d.xz/(d.y+.09);
    vec2 w=vec2(fbm2(p*.7+uTime*.004,4),fbm2(p*.7+9.,4))-.5;
    float f=fbm2(vec2(p.x*.55,p.y*1.7)+w*2.2,6);
    float f2=fbm2(p*2.3+w*3.,5);
    float a=smoothstep(.46,.86,f*.75+f2*.3)*smoothstep(.012,.16,d.y);
    vec3 lit=mix(uHorizon*.72+uMid*.55+uGlow*.16,uSunCol*.10+uGlow*1.05,pow(max(s,0.),5.));
    c=mix(c,lit*uSkyGain,a*uCirrus);
  }
  float ang=acos(clamp(s,-1.,1.))/uSunSize; float disk=1.-smoothstep(.72,1.18,ang); c+=uSunCol*(disk*5.+.70*exp(-max(ang-.9,0.)*1.5)+.055*exp(-ang*.42));
  return c;
}
#endif
`;

// Aerial perspective: distance + height fog, tinted toward the sun.
export const FOG = /* glsl */`
#ifndef WK_FOG
#define WK_FOG
uniform vec3 uFogCol, uFogSun; uniform float uFogDen, uFogH, uFogBase, uFogMax;
vec4 aerial(vec3 ro, vec3 rd, float dist){ // rgb inscatter, a = transmittance
  float k=1./max(uFogH,1.);
  float y0=(ro.y-uFogBase)*k, dy=rd.y*k;
  float f=abs(dy*dist)<1e-3? exp(-max(y0,-4.))*dist : exp(-max(y0,-4.))*(1.-exp(-clamp(dy*dist,-12.,12.)))/dy;
  float od=max(f,0.)*uFogDen;
  float T=max(exp(-od),1.-uFogMax);
  float s=max(dot(rd,uSunDir),0.);
  vec3 c=mix(uFogCol,uFogSun,pow(s,3.)*.75+pow(s,24.)*.25);
  return vec4(c*(1.-T),T);
}
#endif
`;

export const FSQ_VERT = /* glsl */`
out vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`;
