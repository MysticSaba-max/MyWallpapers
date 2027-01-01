'use strict';
// GLSL for the letter renderer. Every cell on screen is one character: glyph number + colour.
const SHADERS = {};

SHADERS.quad = `#version 300 es
void main(){ vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2)); gl_Position=vec4(p*2.-1.,0.,1.); }`;

SHADERS.color = `
uniform vec4 uGrade;      // hue shift (turns), saturation, brightness, contrast
uniform int  uPal;        // 0 original, 1 one colour, 2 two colours, 3 rainbow
uniform vec3 uColA, uColB;
uniform vec4 uAcc;        // accent swap: on, source hue, range, strength
uniform vec3 uAccTo;
uniform vec4 uNeu;        // tint of the grey/white letters: rgb, on
uniform float uTime;
vec3 toHsv(vec3 c){ vec4 K=vec4(0.,-1./3.,2./3.,-1.); vec4 p=mix(vec4(c.bg,K.wz),vec4(c.gb,K.xy),step(c.b,c.g)); vec4 q=mix(vec4(p.xyw,c.r),vec4(c.r,p.yzx),step(p.x,c.r)); float d=q.x-min(q.w,q.y); return vec3(abs(q.z+(q.w-q.y)/(6.*d+1e-6)),d/(q.x+1e-6),q.x); }
vec3 toRgb(vec3 c){ vec3 p=abs(fract(c.xxx+vec3(1.,2./3.,1./3.))*6.-3.); return c.z*mix(vec3(1.),clamp(p-1.,0.,1.),c.y); }
float lum(vec3 c){ return dot(c,vec3(.299,.587,.114)); }
vec3 grade(vec3 c, vec2 uv){
  if(uAcc.x>.5||uNeu.w>.5){
    vec3 h=toHsv(c);
    if(uAcc.x>.5){ float d=abs(fract(h.x-uAcc.y+.5)-.5); float k=(1.-smoothstep(uAcc.z*.8,uAcc.z*1.25,d))*smoothstep(.22,.42,h.y);
      vec3 t=toHsv(uAccTo); vec3 n=toRgb(vec3(t.x,clamp(h.y*t.y*1.05,0.,1.),h.z*mix(.35,1.,t.z))); c=mix(c,n,k*uAcc.w); }
    if(uNeu.w>.5){ float k=1.-smoothstep(.16,.34,h.y); c=mix(c,h.z*uNeu.rgb,k); }
  }
  if(uGrade.x!=0.){ vec3 h=toHsv(c); h.x=fract(h.x+uGrade.x); c=toRgb(h); }
  float l=lum(c);
  if(uPal==1) c=uColA*l*1.25;
  else if(uPal==2) c=mix(uColA,uColB,smoothstep(.05,.8,l))*(.15+l*1.1)*step(.004,l);
  else if(uPal==3) c=toRgb(vec3(fract(uv.x*.6+uv.y*.35+uTime*.04),.75,1.))*l*1.3;
  c=mix(vec3(lum(c)),c,uGrade.y);
  c=(c-.5)*uGrade.w+.5; c=max(c,0.)*uGrade.z;
  return c;
}`;

SHADERS.cells = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
layout(location=0) out vec4 oLet;   // letters (premultiplied) with their fading trail
layout(location=1) out vec4 oPix;   // coloured cells behind the letters
uniform vec2 uRes, uOff, uScl, uVirt;    // screen size, view offset, device px per virtual px, virtual canvas size
uniform vec2 uFlip;
uniform float uMix; uniform int uMixMode;  // 0 none, 1 dissolve, 2 blend
uniform float uTick, uSeed;
// letters
uniform int uHasTx; uniform vec2 uTxO, uTxC; uniform ivec2 uTxN;
uniform sampler2D tT0,tT1,tOcc;   // one texel = y,u,v,glyph number
uniform float uOccMin; uniform vec2 uTxShift;
uniform sampler2D aTx; uniform vec4 uATx;  // atlas: cell w,h in px, columns, pad
uniform int uChar; uniform int uRampN; uniform float uScr, uLetGain; uniform int uEdge;
uniform float uTxK; uniform int uCap;      // letter scale: size of a cell in table cells; row of the caption (always at its own size)
// scenes typed from a colour table: one letter per cell, chosen by the pick pass
uniform int uHasPx; uniform ivec2 uPxN; uniform vec2 uLC, uPxShift; uniform sampler2D tPick,tGly,aPx; uniform vec4 uAPx; uniform float uPxFill, uPxGain, uInk;
// live letters (weather, clock, text, spectrum)
uniform int uHasOv; uniform vec2 uOvO, uOvC; uniform ivec2 uOvN; uniform sampler2D tOv; uniform sampler2D aOv; uniform vec4 uAOv;
// trail, mouse, sound
uniform sampler2D tPrev; uniform vec2 uTrail;
uniform vec4 uMouse;      // position (virtual), radius, strength
uniform int uMouseFx; uniform vec4 uRip[4];  // ripples: position, age, power
uniform float uWave;
${SHADERS.color}
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec3 ycc(float y,float u,float v){ y*=255.; float co=u*255.-128., cg=v*255.-128.; float t=y-cg; return clamp(vec3(t+co,y+cg,t-co)/255.,0.,1.); }
vec2 warp(vec2 p){
  vec2 w=vec2(0.);
  if(uMouseFx==1||uMouseFx==2){ vec2 d=p-uMouse.xy; float r=length(d)+1e-3; float k=exp(-r*r/(uMouse.z*uMouse.z)); w+=(uMouseFx==1?-1.:1.)*d/r*k*uMouse.w*uMouse.z*.55; }
  for(int i=0;i<4;i++) if(uRip[i].w>0.){ vec2 d=p-uRip[i].xy; float r=length(d)+1e-3; float R=uRip[i].z*1500.; float k=exp(-pow((r-R)/110.,2.))*uRip[i].w*exp(-uRip[i].z*1.7); w-=d/r*k*70.; }
  if(uWave>0.) w.y+=sin(p.x*.004+uTime*2.)*uWave*40.;
  return w;
}
float glyph(sampler2D a, vec4 A, int id, vec2 f, vec2 cell){
  vec2 o=vec2(float(id%int(A.z)),float(id/int(A.z)))*(A.xy+2.*A.w)+A.w;
  return texture(a,(o+f*cell)/vec2(textureSize(a,0))).r;
}
int remap(int id,vec3 c,vec2 cell){
  if(uScr>0.&&id>0&&hash(cell+floor(uTime*12.)*7.13)<uScr) return uRampN>0&&uChar!=0? 128+int(hash(cell+uTime)*float(uRampN)) : 1+int(hash(cell*1.7+floor(uTime*12.))*93.);
  if(uChar==0||id==0) return id;
  if(uChar==1) return 128+int(clamp(max(c.r,max(c.g,c.b))*float(uRampN),0.,float(uRampN)-1.));
  return 128+int(hash(cell+float(id))*float(uRampN));
}
// one character of the table: colour + glyph number (0 = nothing there)
vec4 at(ivec2 s, bool cap){
  if(uEdge==2) s=ivec2(mod(vec2(s),vec2(uTxN))); else if(s.x<0||s.y<0||s.x>=uTxN.x||s.y>=uTxN.y) return vec4(0.);
  if(!cap&&s.y==uCap) return vec4(0.);
  vec4 e=uMixMode==1&&hash(vec2(s)+.5)<uMix?texelFetch(tT1,s,0):texelFetch(tT0,s,0); float id=floor(e.a*255.+.5);
  if(id<.5||(uOccMin>0.&&texelFetch(tOcc,s,0).r<uOccMin)) return vec4(0.); return vec4(ycc(e.r,e.g,e.b),id);
}
void main(){
  vec2 fc=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y);
  vec2 P=(fc-uOff)/uScl;
  if(uFlip.x>.5) P.x=uVirt.x-P.x; if(uFlip.y>.5) P.y=uVirt.y-P.y;
  vec2 uv=P/uVirt; vec2 W=warp(P);
  float mBoost=1.;
  if(uMouseFx==3||uMouseFx==4){ float r=length(P-uMouse.xy)/uMouse.z; float k=exp(-r*r); mBoost=uMouseFx==3? 1.+k*uMouse.w*1.8 : mix(1.-.92*uMouse.w,1.,smoothstep(0.,1.,k*1.6)); }

  vec3 px=vec3(0.), L=vec3(0.); float A=0.;
  // ---- letters chosen from the colour table
  if(uHasPx==1){
    vec2 q=(P-uPxShift+W)/uLC; vec2 cell=floor(q), f=q-cell; if(uEdge==2) cell=mod(cell,vec2(uPxN)); ivec2 s=ivec2(cell);
    if(s.x>=0&&s.y>=0&&s.x<uPxN.x&&s.y<uPxN.y){
      vec4 k=texelFetch(tPick,s,0); int id=int(k.a*255.+.5); vec3 c=grade(k.rgb,uv)*uPxGain*mBoost;
      if(uScr>0.&&hash(cell+floor(uTime*12.)*7.13)<uScr) id=128+int(hash(cell+uTime)*float(uRampN));
      // the ink is as strong as needed for letter + paper to give back the colour of the cell
      float a=glyph(aPx,uAPx,id,f,uLC*uScl), cov=max(texelFetch(tGly,ivec2(id-128,2),0).b,.02); vec3 ink=c*min((1.-uPxFill*(1.-cov))/cov,uInk)*uLetGain; float m=max(ink.r,max(ink.g,ink.b)); if(m>1.) ink=mix(ink/m,vec3(1.),min(.35,(m-1.)*.12));
      px=c*uPxFill*(1.-a); L=ink*a; A=a;
    }
  }
  // ---- letters read from the table
  if(uHasTx==1){
    vec2 q=(P-uTxO-uTxShift)/uTxC; ivec2 w=ivec2(round(W/uTxC)); vec4 e=vec4(0.); vec2 id2=vec2(0.);
    bool one=uTxK==1.; ivec2 c=ivec2(floor(q)); if(one||c.y==uCap) e=at(c+w,true);
    if(e.a>.5){
      int id=remap(int(e.a),e.rgb,vec2(c+w)); vec2 f=q-floor(q); A=one?glyph(aTx,uATx,id,f,uTxC*uScl):glyph(aOv,uAOv,id,f,uTxC*uScl); L=grade(e.rgb,uv)*uLetGain*mBoost*A;
    } else if(!one){
      // another letter size: the cells grow or shrink with the letters, so nothing overlaps and nothing is cut
      vec2 g=q/uTxK, cc=floor(g), m=(cc+.5)*uTxK; vec3 col=vec3(0.); float sum=0., id=0.;
      if(uTxK>1.){
        vec2 a=m-uTxK*.5, b=m+uTxK*.5; ivec2 o=ivec2(floor(a+1e-3)); float top=0.;
        for(int j=0;j<3;j++) for(int i=0;i<3;i++){ ivec2 s=o+ivec2(i,j); vec2 v=min(b,vec2(s)+1.)-max(a,vec2(s)); if(v.x<=1e-3||v.y<=1e-3) continue; vec4 t=at(s+w,false); if(t.a<.5) continue;
          float k=v.x*v.y, z=k*(.15+lum(t.rgb)); col+=t.rgb*k; sum+=k; if(z>top){ top=z; id=t.a; } }
        float cov=sum/(uTxK*uTxK); if(cov<.24) id=0.; else col=col/sum*mix(.55,1.,min(1.,cov*1.25));
      } else {
        ivec2 s=ivec2(floor(m)); vec4 t=at(s+w,false);
        if(t.a>.5){
          vec2 h=m-.5, b=floor(h), r=h-b; for(int j=0;j<2;j++) for(int i=0;i<2;i++){ vec4 n=at(ivec2(b)+ivec2(i,j)+w,false); float k=(i==0?1.-r.x:r.x)*(j==0?1.-r.y:r.y); if(n.a>.5){ col+=n.rgb*k; sum+=k; } }
          col=sum>.01?col/sum:t.rgb; ivec2 d=ivec2(floor(vec2(hash(cc+3.1),hash(cc+9.7))*3.))-1; vec4 n=at(s+d+w,false); id=n.a>.5?n.a:t.a;
        }
      }
      if(id>.5){ int i=remap(int(id),col,cc); A=glyph(aTx,uATx,i,g-cc,uTxC*uTxK*uScl); L=grade(col,uv)*uLetGain*mBoost*A; }
    }
  }
  // ---- live letters
  if(uHasOv==1){
    vec2 q=(P-uOvO)/uOvC; ivec2 c=ivec2(floor(q)); vec2 f=q-floor(q);
    if(c.x>=0&&c.y>=0&&c.x<uOvN.x&&c.y<uOvN.y){ vec4 k=texelFetch(tOv,c,0); int id=int(k.a*255.+.5); if(id>0){ float a=glyph(aOv,uAOv,id,f,uOvC*uScl); L=mix(L,k.rgb,a); A=max(A,a); px*=1.-a; } }
  }
  vec4 prev=texelFetch(tPrev,ivec2(gl_FragCoord.xy),0);
  vec3 old=max(prev.rgb*uTrail.x-uTrail.y,0.);
  oLet=vec4(L+old*(1.-A),A); oPix=vec4(px,1.);
}`;

// The colour table as a small texture (a second moment can be mixed in; the still plate removes the falling things).
SHADERS.pre = `#version 300 es
precision highp float; uniform sampler2D pY0,pC0,pY1,pC1,plY,plC; uniform float uMix,uPlate; uniform vec2 uPx; out vec4 o;
vec3 ycc(float y,vec2 h){ y*=255.; float co=h.x*255.-128., cg=h.y*255.-128., t=y-cg; return clamp(vec3(t+co,y+cg,t-co)/255.,0.,1.); }
void main(){ vec2 u=gl_FragCoord.xy*uPx; vec3 c=ycc(texture(pY0,u).r,texture(pC0,u).rg); if(uMix>0.) c=mix(c,ycc(texture(pY1,u).r,texture(pC1,u).rg),uMix); if(uPlate>0.) c=mix(c,ycc(texture(plY,u).r,texture(plC,u).rg),uPlate); o=vec4(c,1.); }`;

// Chooses the letter of every cell. The cell is cut in 9 parts; the letter whose ink falls in the same parts wins,
// so a slope becomes / or \\, a top edge becomes " or ^, a line becomes _ or -.
SHADERS.pick = `#version 300 es
precision highp float; precision highp int; uniform sampler2D tPre,tGly,tOld; uniform vec2 uCell; uniform int uN,uMode; uniform float uEdgeK,uKeep; out vec4 o;
float hash(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float val(vec3 c){ return pow(clamp(max(dot(c,vec3(.299,.587,.114)),max(c.r,max(c.g,c.b))*.8),0.,1.),.8); }
float far(int i,vec4 a,vec4 b,float c){ vec4 g=texelFetch(tGly,ivec2(i,0),0)-a, h=texelFetch(tGly,ivec2(i,1),0)-b; float k=texelFetch(tGly,ivec2(i,2),0).r-c; return dot(g,g)+dot(h,h)+k*k; }
void main(){
  vec2 cell=floor(gl_FragCoord.xy), d=uCell/6.; vec2 n=vec2(textureSize(tPre,0)); float lod=max(0.,log2(max(d.x*n.x,d.y*n.y))); vec3 avg=vec3(0.); float v[9]; float mx=0.;
  for(int k=0;k<9;k++){ vec2 b=vec2(float(k%3),float(k/3))*2.; vec3 c=vec3(0.); for(int i=0;i<4;i++) c+=textureLod(tPre,cell*uCell+d*(b+vec2(float(i&1),float(i>>1))+.5),lod).rgb; c*=.25; avg+=c/9.; v[k]=val(c); mx=max(mx,v[k]); }
  int id=0;
  if(uMode==1) id=int(clamp(val(avg)*float(uN),0.,float(uN)-1.)); else if(uMode==2) id=int(hash(cell)*float(uN));
  else {
    for(int k=0;k<9;k++) v[k]=clamp(mx*pow(v[k]/max(mx,1e-3),uEdgeK),0.,1.);
    vec4 a=vec4(v[0],v[1],v[2],v[3]), b=vec4(v[4],v[5],v[6],v[7]); float best=1e9, old=1e9; int was=int(texelFetch(tOld,ivec2(cell),0).a*255.+.5)-128;
    for(int i=0;i<uN;i++){ float e=far(i,a,b,v[8]); if(e<best){ best=e; id=i; } if(i==was) old=e; }
    // flat areas: any letter with the right amount of ink will do, so they are mixed like in real text; elsewhere the shape decides
    float lo=1.,m=0.,pickN=0.,r=hash(cell+17.3); for(int k=0;k<9;k++){ lo=min(lo,v[k]); m+=v[k]/9.; } float lim=best*1.12+.035; bool even=mx-lo<.16+.22*mx;
    for(int i=0;i<uN;i++){ if(even?abs(texelFetch(tGly,ivec2(i,2),0).g-m)<.045+.05*m:far(i,a,b,v[8])<=lim){ pickN+=1.; if(hash(cell+float(i)*3.7)*pickN<1.) id=i; } }
    if(uKeep>0.&&was>=0&&was<uN&&(even?abs(texelFetch(tGly,ivec2(was,2),0).g-m)<.1+.07*m:old<best*1.4+.07)) id=was;      // a letter stays until another one is clearly better: no flicker
  }
  o=vec4(avg,float(id+128)/255.);
}`;

SHADERS.down = `#version 300 es
precision highp float; uniform sampler2D tA,tB; uniform float uB; uniform vec2 uPx; out vec4 o;
vec3 g(vec2 u){ return texture(tA,u).rgb+(uB>0.?texture(tB,u).rgb*uB:vec3(0.)); }
void main(){ vec2 u=gl_FragCoord.xy*uPx; vec2 d=uPx*.25; o=vec4((g(u+d)+g(u-d)+g(u+vec2(d.x,-d.y))+g(u+vec2(-d.x,d.y)))*.25,1.); }`;

SHADERS.blur = `#version 300 es
precision highp float; uniform sampler2D tA; uniform vec2 uD; uniform float uS; out vec4 o;
void main(){ vec2 u=gl_FragCoord.xy/vec2(textureSize(tA,0)); vec3 c=texture(tA,u).rgb; float w=1.; int n=int(min(ceil(uS*3.),24.));
  for(int i=1;i<=n;i++){ float k=exp(-.5*float(i*i)/(uS*uS)); c+=(texture(tA,u+uD*float(i)).rgb+texture(tA,u-uD*float(i)).rgb)*k; w+=2.*k; } o=vec4(c/w,1.); }`;

SHADERS.final = `#version 300 es
precision highp float; uniform sampler2D tLet,tPix,tG1,tG2; uniform vec2 uRes; uniform vec4 uGlow; uniform vec3 uBase; uniform vec4 uFx; // vignette, scanlines, curve, colour split
uniform vec2 uFx2; uniform float uTime, uVh; out vec4 o;
float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
vec3 S(vec2 u){ return uBase+texture(tPix,u).rgb+texture(tLet,u).rgb+texture(tG1,u).rgb*uGlow.x+texture(tG2,u).rgb*uGlow.y; }
void main(){
  vec2 u=gl_FragCoord.xy/uRes; float m=1.;
  if(uFx.z>0.){ vec2 c=u*2.-1.; c*=1.+uFx.z*.18*(c.yx*c.yx); u=c*.5+.5; vec2 e=smoothstep(vec2(0.),vec2(.004),u)*smoothstep(vec2(0.),vec2(.004),1.-u); m=e.x*e.y; }
  vec3 c; if(uFx.w>0.){ vec2 d=(u-.5)*uFx.w*.012; c=vec3(S(u+d).r,S(u).g,S(u-d).b); } else c=S(u);
  if(uFx.x>0.){ vec2 v=u-.5; c*=1.-uFx.x*smoothstep(.12,.62,dot(v,v)*1.25); }
  if(uFx.y>0.) c*=1.-uFx.y*.55*(.5+.5*cos(gl_FragCoord.y*6.2831853/uVh));
  if(uFx2.x>0.) c+=(h(gl_FragCoord.xy+fract(uTime)*311.)-.5)*uFx2.x*.16;
  o=vec4(c*m,1.);
}`;

SHADERS.strokeV = `#version 300 es
layout(location=0) in vec4 aP; layout(location=1) in float aU; uniform vec2 uRes,uOff,uScl,uVirt,uFlip; uniform float uW; out float vU; out float vS;
void main(){ vec2 P=aP.xy*uVirt; float side=aU>=0.?1.:-1.; P+=aP.zw*side*uW; if(uFlip.x>.5)P.x=uVirt.x-P.x; if(uFlip.y>.5)P.y=uVirt.y-P.y; vec2 s=P*uScl+uOff; gl_Position=vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,0.,1.); vU=abs(aU)-1000.; vS=side; }`;
SHADERS.strokeF = `#version 300 es
precision highp float; in float vU,vS; uniform float uT,uA,uL; uniform vec3 uC; out vec4 o;
void main(){ float d=abs(vU-uT); float a=.76*clamp(1.-(d-1.5*uL)/(7.*uL),0.,1.); float e=1.-smoothstep(.55,1.,abs(vS)); a*=e*uA; if(a<=0.) discard; o=vec4(uC*a,a); }`;

// Daisies drawn with formulas: 13 petals, a heart, no picture. One instance = one flower.
SHADERS.flowerV = `#version 300 es
layout(location=0) in vec4 aA;   // x, y, radius, kind + opacity
layout(location=1) in vec4 aP;   // petal colour, opacity
layout(location=2) in vec4 aH;   // heart colour
uniform vec2 uRes,uOff,uScl,uVirt,uFlip,uShift; uniform float uSize; uniform vec2 uKind[8]; uniform float uK; // flattening, turn
out vec2 vU; flat out vec4 vP; flat out vec3 vH; flat out float vA;
void main(){
  vec2 q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.; float r=aA.z*uSize; vec2 k=uKind[int(aA.w+.5)]; float c=cos(k.y),s=sin(k.y);
  vec2 g=q*1.08; vec2 P=(aA.xy+vec2(g.x,g.y*k.x)*r)*uK+uShift; vU=vec2(c*g.x+s*g.y,-s*g.x+c*g.y);
  if(uFlip.x>.5)P.x=uVirt.x-P.x; if(uFlip.y>.5)P.y=uVirt.y-P.y; vec2 S=P*uScl+uOff;
  gl_Position=vec4(S.x/uRes.x*2.-1.,1.-S.y/uRes.y*2.,0.,1.); vP=aP; vH=aH.rgb; vA=k.x;
}`;
SHADERS.flowerF = `#version 300 es
precision highp float; in vec2 vU; flat in vec4 vP; flat in vec3 vH; flat in float vA; out vec4 o;
uniform float uFade;
void main(){
  const float ST=.483321947; float r=length(vU), aa=max(length(vec2(dFdx(vU.x),dFdy(vU.x))),length(vec2(dFdx(vU.y),dFdy(vU.y))))*.95;
  float an=atan(vU.y,vU.x)+1.67726; float k=floor(an/ST+.5); float a=an-k*ST; k=mod(k,13.); float u=r*cos(a), v=abs(r*sin(a));
  // petal outline: a wedge, then a rounded tip
  float t=clamp(abs(u-.55)/.425,0.,.9995), q=sqrt(1.-pow(t,2.5)), w=.156*q, dw=.156*1.25*pow(t,1.5)/(q*.425), wd=u*.246427+.003;
  float d=u<.55?v-wd:max((v-w)/sqrt(1.+dw*dw),v-wd); if(u>.975) d=length(vec2(u-.975,v)); w=u<.55?wd:min(w,wd);
  float al=clamp(.5-d/aa,0.,1.);
  vec3 c=mix(vec3(.957,.945,.93),vec3(.905,.955,1.),smoothstep(.30,.50,u)); c=mix(c,vec3(.80,.92,.988),smoothstep(.55,.74,u)); c=mix(c,vec3(.675,.86,.85),smoothstep(.72,.90,u));
  float e=(1.-smoothstep(0.,max(.05,aa*1.2),w-v))*(1.-smoothstep(.60,.84,u)); c=mix(c,vec3(.588,.612,.745),e*.85/max(1.,aa*14.));
  bool odd=k==0.||k==2.||k==4.||k==7.||k==9.||k==11.; c*=odd?.965:1.02;
  c*=1.+.022*(sin(v*95.+k*1.7)*.5+exp(-v*v*3000.))*smoothstep(.32,.42,u)*(1.-smoothstep(.72,.88,u))*clamp(1.-aa*22.,0.,1.);
  c=min(c,1.)*vP.rgb;
  float ha=clamp(.5-(r-.268)/max(aa,.02),0.,1.); vec2 g=vU;
  vec3 h=vec3(.98,.898,.275)+vec3(-.07*g.x-.075*g.y,-.10*g.x-.16*g.y,-.38*g.y); h=mix(h,vec3(.865,.79,.34),smoothstep(.13,.29,r)); h+=vec3(.025,.065,.16)*exp(-dot(g+vec2(.02,.10),g+vec2(.02,.10))/.012);
  h*=1.-.07*(sin(r*88.)*sin(atan(g.y,g.x)*floor(4.+r*60.)))*clamp(1.-aa*26.,0.,1.);
  c=mix(c,clamp(h,0.,1.)*vH,ha); al=max(al,ha)*vP.a*uFade; if(al<=0.) discard;
  o=vec4(c*al,al);
}`;
