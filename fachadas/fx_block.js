 /*FX-BEGIN*/
 /* Fachadas procedurales. El sombreador dibuja cada muro a partir de su posición en metros (a lo largo del perímetro y en altura) y
    del estilo del edificio: el material (enfoscado, sillería, ladrillo, paneles, muro cortina, chapa), las ventanas metidas en su hueco
    (las jambas y el dintel dan sombra al cristal según dónde esté el sol), el vidrio que refleja el cielo con Fresnel, la habitación de
    detrás en paralaje (paredes, suelo, techo, muebles, cortinas y luces: se mueve con el punto de vista), persianas de librillo o
    enrollables, comercios en los bajos y la suciedad que deja la lluvia bajo los alféizares. Nada se repite: cada ventana sale de un
    hash de su vano, su planta y el edificio, el mismo que usa el programa para colocar balcones y alféizares en 3D. */
 let FXU = null;
 const fxU = () => FXU || (FXU = {
  uFxSun: {
   value: new THREE.Vector3(-.62, .56, -.49)
  },
  uFxNight: {
   value: 0
  },
  uFxInt: {
   value: .12
  },
  uFxLit: {
   value: 1.4
  }
 });
 /* estilos: A = (ancho de vano, ancho de ventana, alto, antepecho) B = (fondo del hueco, marco, arco, carpintería)
    C = (muro, persiana, bajos, vidrio) F = (color del marco, fondo de la habitación) — en metros y colores lineales */
 const FX_STY = [
  /* 0 mediterráneo: balconeras con persianas de librillo */ [3, 1.1, 2.15, .12, .17, .065, 0, 1, 0, 1, 0, 0, .85, .82, .76, 4.5],
  /* 1 clásico de piedra (Mónaco, belle époque) */ [3, 1.2, 2.3, .1, .24, .075, 0, 1, 1, 1, 2, 0, .8, .77, .7, 5],
  /* 2 italiano con arcos */ [3, 1.05, 1.95, .6, .22, .065, 1, 1, 0, 1, 0, 0, .83, .8, .73, 4.5],
  /* 3 bloque moderno con persiana enrollable */ [3, 1.75, 1.45, .95, .12, .055, 0, 1, 6, 2, 0, 0, .66, .67, .68, 4.5],
  /* 4 oficinas en banda */ [3, 3, 1.5, .95, .1, .05, 0, 2, 3, 0, 0, 1, .05, .055, .065, 7],
  /* 5 muro cortina */ [1.5, 1.5, 0, 0, .03, .045, 0, 0, 4, 0, 0, 1, .03, .035, .04, 8],
  /* 6 ladrillo */ [3, 1.1, 1.55, .9, .13, .07, 0, 1, 2, 0, 0, 0, .87, .87, .85, 4],
  /* 7 paneles prefabricados */ [3, 1.45, 1.45, .9, .09, .06, 0, 1, 3, 0, 0, 0, .8, .8, .8, 4.5],
  /* 8 casa del norte */ [3, 1, 1.35, .95, .11, .075, 0, 3, 6, 0, 0, 0, .9, .9, .9, 4],
  /* 9 nave industrial */ [3, 3, 1, 2.6, .03, .05, 0, 2, 5, 0, 3, 3, .09, .1, .11, 9],
  /* 10 desierto */ [3, 1, 1.5, .85, .3, .06, 0, 1, 6, 0, 0, 2, .48, .41, .3, 4.5],
  /* 11 Asia */ [3, 1.6, 1.45, .9, .1, .05, 0, 1, 6, 2, 0, 0, .62, .64, .66, 4.5]
 ];
 /* hash entero compartido con el sombreador (lowbias32): decide qué ventanas son balconeras */
 const fxH = x => (x ^= x >>> 16, x = Math.imul(x, 2146121005), x ^= x >>> 15, x = Math.imul(x, 2221713035), (x ^ x >>> 16) >>> 0),
  fxR = (a, b, c) => (fxH(((a + 65536) ^ fxH(((b + 65536) ^ fxH(c >>> 0)) >>> 0)) >>> 0) >>> 8) / 16777216;
 /* hash y ruido de valor (enteros: idénticos en todas las GPU) */
 const FX_NOISE = `
uint fxH(uint x){x^=x>>16u;x*=0x7feb352du;x^=x>>15u;x*=0x846ca68bu;x^=x>>16u;return x;}
float fxR(float a,float b,float c){return float(fxH(uint(int(floor(a+.5))+65536)^fxH(uint(int(floor(b+.5))+65536)^fxH(uint(int(floor(c+.5))))))>>8u)/16777216.;}
float fxQ(vec2 i,float s){return float(fxH((uint(int(i.x)+262144)*0x8da6b343u)^(uint(int(i.y)+262144)*0xd8163841u)^uint(int(s)))>>8u)/16777216.;}
float fxNz(vec2 p,float s){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(fxQ(i,s),fxQ(i+vec2(1.,0.),s),f.x),mix(fxQ(i+vec2(0.,1.),s),fxQ(i+vec2(1.,1.),s),f.x),f.y);}
vec3 fxLin(float r,float g,float b){return vec3(r*r,g*g,b*b);}
`;
 const FX_GLSL = (() => {
  const v = k => FX_STY.map(s => "vec4(" + s.slice(k, k + 4).map(x => (+x).toFixed(3)).join(",") + ")").join(",");
  return `
#define FXN ${FX_STY.length}
const vec4 FXA[FXN]=vec4[FXN](${v(0)});
const vec4 FXB[FXN]=vec4[FXN](${v(4)});
const vec4 FXC[FXN]=vec4[FXN](${v(8)});
const vec4 FXF[FXN]=vec4[FXN](${v(12)});
uniform vec3 uFxSun;uniform float uFxNight;uniform float uFxInt;uniform float uFxLit;
flat varying vec4 vFxA;flat varying vec2 vFxS;varying vec2 vFxP;varying vec3 vFxN;varying vec3 vFxW;
` + FX_NOISE + `
/* estanterías de tienda: baldas cada 42 cm con género de colores apagados */
vec3 fxShelf(float x,float y,float rs,vec3 c){
 if(y<.25||y>2.15)return c;
 if(fract(rs*3.1)<.35&&y<1.)return vec3(.25,.22,.2);
 float row=floor((y-.25)/.42),fy=fract((y-.25)/.42);
 if(fy<.07)return vec3(.2,.19,.18);
 float cw=.11+.09*fract(rs*17.);
 float ci=floor(x/cw);
 float q=fxR(ci,row,rs*997.);
 float hh=.45+.5*fract(q*13.);
 if(fy>hh||fract(x/cw)<.08)return c*.55;
 vec3 pc=q<.2?vec3(.55,.18,.12):q<.35?vec3(.15,.25,.45):q<.5?vec3(.7,.62,.4):q<.62?vec3(.2,.4,.22):q<.8?vec3(.75,.74,.7):vec3(.35,.3,.26);
 return mix(pc*(.7+.3*fract(q*7.)),c,.25);
}
/* el tipo de comercio cambia lo que se ve dentro: tienda con estantes, ropa colgada, bar con barra o local diáfano */
vec3 fxShop(float x,float y,float rs,vec3 c,float side){
 float k=fract(rs*7.31);
 if(k<.4)return fxShelf(x,y,rs+side*.37,c);
 if(k<.62){
  c=vec3(.8,.78,.74);
  if(side>.5&&y>.75&&y<1.62){float ci=floor(x/.09);float q=fxR(ci,3.,rs*991.);if(fract(x/.09)>.15&&y>1.62-(.55+.3*q))return (q<.3?vec3(.1):q<.5?vec3(.5,.1,.12):q<.7?vec3(.2,.25,.4):vec3(.72,.68,.6))*(.8+.2*fract(q*5.));}
  if(abs(y-1.66)<.015)return vec3(.4);
  return c;
 }
 if(k<.85){
  c=vec3(.36,.24,.15);
  if(side<.5&&y<1.1)return vec3(.18,.11,.07)*(y>1.05?1.6:1.);
  if(side<.5&&y>1.5&&y<2.)return mix(vec3(.5,.42,.3),vec3(.15,.35,.2),step(.5,fract(x*3.)))*.8;
  return c*(1.+.1*sin(y*30.));
 }
 c=vec3(.85,.85,.83);
 if(side<.5&&y<1.05)return vec3(.55,.56,.58);
 return c;
}
/* distancia con signo al borde del hueco (positiva dentro); arco de medio punto si ar>0 */
float fxHole(vec2 l,float hx,float y0,float y1,float ar){
 float d=min(hx-abs(l.x),min(l.y-y0,y1-l.y));
 if(ar>.5){float yc=y1-hx;if(l.y>yc)d=min(min(hx-abs(l.x),l.y-y0),hx-length(vec2(l.x,l.y-yc)));}
 return d;}
/* lamas de persiana: sombreado y relieve */
float fxSlat(float y,float pitch,float pw){float f=fract(y/pitch);float k=smoothstep(0.,.25,f)*(1.-smoothstep(.75,1.,f));return mix(.7,1.,mix(k,.6,smoothstep(.3*pitch,.9*pitch,pw)));}
/* la habitación de detrás del cristal: caja de hw de medio ancho, alto de planta fh y fondo D; o = punto del vidrio, d = rayo */
vec3 fxRoom(vec3 o,vec3 d,float hw,float fh,float D,float rs,float lit,int kind,out float dep){
 float yF=.02,yC=fh-.34;
 float sx=d.x>=0.?1.:-1.,sy=d.y>=0.?1.:-1.;
 float tx=(sx*hw-o.x)/(sx*max(abs(d.x),1e-4));
 float ty=((sy>0.?yC:yF)-o.y)/(sy*max(abs(d.y),1e-4));
 float tz=(-D-o.z)/min(d.z,-1e-4);
 float t=min(min(tx,ty),tz);
 vec3 h=o+d*t;dep=-h.z;
 float r1=fract(rs*13.17),r2=fract(rs*71.3),r3=fract(rs*5.7);
 vec3 wc=kind==1?vec3(.62,.63,.64):kind==2?vec3(.78,.76,.72):(r1<.3?vec3(.74,.71,.65):r1<.5?vec3(.64,.6,.5):r1<.65?vec3(.56,.6,.63):r1<.8?vec3(.66,.64,.53):r1<.9?vec3(.5,.36,.27):vec3(.8,.79,.76));
 vec3 c;float ao=1.;
 if(t==tz){
  c=wc*.92;
  /* muebles contra la pared del fondo y un cuadro */
  float fx0=-hw+hw*2.*r2*.5,fx1=fx0+hw*(.7+r3*.9);
  if(kind==0&&h.y<.82&&h.x>fx0&&h.x<fx1)c=r3<.5?vec3(.16,.11,.07):vec3(.3,.29,.28);
  if(kind==0&&r2>.35&&abs(h.x-(fx0+fx1)*.5)<.32&&abs(h.y-1.55)<.24)c=vec3(.1,.12,.16)+vec3(.5,.4,.25)*r3;
  if(kind==1&&h.y<1.1)c=vec3(.2,.21,.23);
  if(kind==2)c=fxShop(h.x,h.y,rs,c,0.);
  ao=smoothstep(0.,.5,hw-abs(h.x))*.3+.7;
 }else if(t==ty){
  if(sy<0.){c=kind==1?vec3(.12,.13,.15):kind==2?vec3(.5,.49,.46)*(.85+.15*step(.04,min(fract(h.x*1.6),fract(h.z*1.6)))):(r2<.45?vec3(.28,.16,.08):r2<.75?vec3(.45,.33,.2):vec3(.52,.48,.42));
   if(kind==0&&r3>.5&&abs(h.x)<hw*.55&&h.z<-.8&&h.z>-D+.6)c=mix(c,vec3(.45,.12,.1)+vec3(.1,.3,.4)*r1,.8);}
  else{c=vec3(.82,.82,.8);if(kind!=0){vec2 q=fract(vec2(h.x*.5,h.z*.42));c=mix(c,vec3(1.,1.,.97),step(.7,q.x)*step(.55,q.y));}}
 }else{
  c=wc;
  if(kind==2)c=fxShop(h.z,h.y,rs,c,1.);
  ao=smoothstep(0.,.6,-h.z)*.25+.75;
 }
 ao*=smoothstep(0.,.25,h.y)*.2+.8;
 /* luz: la del día entra por la ventana y se apaga hacia el fondo; de noche, la lámpara del techo */
 float day=uFxInt*exp(-max(dep-.3,0.)*.42)*(t==ty&&sy>0.?.55:1.);
 vec3 lc=kind==1?vec3(1.,.97,.9):vec3(1.,.78,.5);
 float lamp=lit*uFxLit*(t==ty&&sy>0.?.75+.6*(1.-smoothstep(0.,1.6,length(h.xz-vec2(0.,-D*.5)))):1.)*(kind==2?.07+.93*uFxNight:1.);
 return c*ao*(day*vec3(1.)+lamp*lc);
}
`
 })();

 function fxMat(lite) {
  const m = new THREE.MeshStandardMaterial({
   vertexColors: !0,
   roughness: .9,
   metalness: 0,
   envMapIntensity: .9,
   side: THREE.DoubleSide
  });
  m.userData.fx = 1;
  m.customProgramCacheKey = () => "fx" + (lite ? 1 : 0);
  m.onBeforeCompile = sh => {
   Object.assign(sh.uniforms, fxU());
   sh.vertexShader = "attribute vec4 aFxA;attribute vec2 aFxS;flat varying vec4 vFxA;flat varying vec2 vFxS;varying vec2 vFxP;varying vec3 vFxN;varying vec3 vFxW;\n" + sh.vertexShader.replace("#include <begin_vertex>", `#include <begin_vertex>
vFxA=aFxA;vFxS=aFxS;vFxP=uv;vFxN=normalize(mat3(modelMatrix)*objectNormal);vFxW=(modelMatrix*vec4(transformed,1.)).xyz;`);
   sh.fragmentShader = (lite ? "#define FX_LITE\n" : "") + FX_GLSL + sh.fragmentShader.replace("#include <color_fragment>", `#include <color_fragment>
vec3 fxAlb;float fxRough=.9,fxMetal=0.,fxF0=0.;vec3 fxNt=vec3(0.,0.,1.);vec3 fxEmi=vec3(0.);
vec3 fxV=normalize(cameraPosition-vFxW);
vec3 fxNw=normalize(vFxN);if(dot(fxNw,fxV)<0.)fxNw=-fxNw;
vec3 fxT=cross(fxNw,vec3(0.,1.,0.));fxT=length(fxT)>1e-3?normalize(fxT):vec3(1.,0.,0.);
vec3 fxBt=cross(fxT,fxNw);
{
 vec3 Vt=vec3(dot(fxV,fxT),dot(fxV,fxBt),max(dot(fxV,fxNw),.02));
 vec3 Lt=vec3(dot(uFxSun,fxT),dot(uFxSun,fxBt),dot(uFxSun,fxNw));
 int sf=int(vFxA.x+.5),st=sf&15,fl=sf>>4;
 vec4 A=FXA[st],Bq=FXB[st],Cq=FXC[st],Fq=FXF[st];
 float seed=vFxA.y,fh=max(vFxA.z,2.4),topW=vFxA.w;
 vec2 p=vFxP;
 vec2 pw=fwidth(p)+1e-5;float pm=max(pw.x,pw.y);
 vec3 base=diffuseColor.rgb;
 float bw=A.x,ww=A.y,wh=A.z,sill=A.w,rev=Bq.x,frw=Bq.y,arch=Bq.z;
 int mul=int(Bq.w+.5),wt=int(Cq.x+.5),sht=int(Cq.y+.5),gt=int(Cq.z+.5),glt=int(Cq.w+.5);
 float ix=floor(p.x/bw),iy=floor(p.y/fh);
 float cxw=(ix+.5)*bw;
 vec2 l=vec2(p.x-cxw,p.y-iy*fh);
 bool shop=(fl&1)!=0&&iy<.5&&p.y>=0.;
 bool door=(fl&2)!=0&&iy>.5&&mod(ix,(fl&4)!=0?2.:1.)<.5&&((fl&8)!=0||fxR(ix,iy,seed+7.)<.75);
 if(door){sill=.03;wh=min(fh-.55,2.25);}
 if(st==5){sill=.86;wh=fh-.9;}
 if(gt==2&&iy<.5){sill=max(sill,1.05);wh=min(wh,fh-1.45);}
 float marg=ww*.5+.45;
 bool inSeg=st==5||(cxw-vFxS.x>=marg&&vFxS.y-cxw>=marg);
 if(st==4||st==9)inSeg=p.x-vFxS.x>.5&&vFxS.y-p.x>.5;
 bool rowOK=iy*fh+sill+wh<=topW+.01&&p.y>=0.;
 bool hasWin=inSeg&&rowOK&&!shop&&!(gt==3&&iy<.5);
 float hx=ww*.5,y0w=sill,y1w=sill+wh;
 float dIn=hasWin?fxHole(l,hx,y0w,y1w,arch):-1.;
 float aa=pm*.7;
 float mWin=smoothstep(-aa,aa,dIn);
 float dirt=.6+.8*fract(seed*.000137);
 /* ---- muro ---- */
 vec3 wc=base*(.9+.2*fxNz(p*vec2(.09,.13)+seed*.013,seed));
 float fine=1.-smoothstep(.012,.06,pm);
 vec2 wdh=vec2(0.);
 float wRough=.92;
 if(wt==0||wt==6){
  float g=fxNz(p*3.3,seed+3.);
  wc*=1.+(g-.5)*(wt==0?.12:.05)*fine;
  float g2=fxNz(p*.9,seed+5.);wc*=1.+(g2-.5)*.06;
 }else if(wt==1||(gt==2&&iy<.5&&p.y<fh)){
  /* sillería: hiladas de 45 cm, sillares de 90 cm a matajunta; almohadillado en los bajos */
  float ch=(gt==2&&iy<.5)?.42:.45;
  float rr=floor(p.y/ch),fy=fract(p.y/ch);
  float bl=.9+.25*fxR(rr,3.,seed);
  float bx=p.x/bl+mod(rr,2.)*.5;float fx=fract(bx),bi=floor(bx);
  float jw=(gt==2&&iy<.5)?.045:.008;
  float jx=min(fx,1.-fx)*bl,jy=min(fy,1.-fy)*ch;
  float j=1.-smoothstep(jw*.5,jw*.5+pm*1.2,min(gt==2&&iy<.5?9.:jx,jy));
  float tint=.93+.14*fxR(bi,rr,seed+1.);
  wc*=mix(tint,1.,1.-fine*.9)*(1.-j*.22*(gt==2&&iy<.5?2.2:1.));
  /* bisel: la arista de arriba recibe luz y la de abajo queda en sombra */
  if(gt==2&&iy<.5)wc*=1.-.18*(1.-smoothstep(0.,.07,fy))*fine+.06*(1.-smoothstep(.0,.05,1.-fy))*fine;
 }else if(wt==2){
  /* ladrillo a soga: 24 x 7,5 cm con llaga de 1 cm */
  float ch=.075,cl=.24;
  float rr=floor(p.y/ch),fy=fract(p.y/ch);
  float bx=p.x/cl+mod(rr,2.)*.5;float fx=fract(bx),bi=floor(bx);
  float jx=min(fx,1.-fx)*cl,jy=min(fy,1.-fy)*ch;
  float j=1.-smoothstep(.005,.005+pm,min(jx,jy));
  float u=fxR(bi,rr,seed+2.);
  vec3 bc=base*(.78+.36*u)*vec3(1.,.96-.08*u,.94-.1*u);
  vec3 mort=vec3(.42,.4,.37);
  float bf=1.-smoothstep(.006,.025,pm);
  wc=mix(base*vec3(.95,.92,.9),mix(bc,mort,j),bf);
 }else if(wt==3){
  /* paneles de hormigón: junta en cada forjado y cada dos vanos */
  float jy=abs(fract(p.y/fh+.5)-.5)*fh,jx=abs(fract(p.x/(bw*2.)+.5)-.5)*bw*2.;
  float j=1.-smoothstep(.008,.008+pm*1.2,min(jx,jy));
  wc*=(.94+.12*fxR(floor(p.x/(bw*2.)),floor(p.y/fh),seed+4.))*(1.-.35*j);
  float st2=fxNz(vec2(p.x*2.2,p.y*.18),seed+9.);wc*=1.-.1*smoothstep(.55,.9,st2);
 }else if(wt==5){
  /* chapa grecada: nervios cada 25 cm */
  float f=fract(p.x/.25);
  float s=f<.18?-1.:f<.32?0.:f<.5?1.:0.;
  wdh.x=s*.35*fine;
  wc*=.9+.1*fine*(f>.18&&f<.32?1.1:1.);
  wRough=.5;
 }else if(wt==4){
  wc=vec3(.025,.03,.035);wRough=.12;
 }
 /* impostas: una banda moldurada en cada forjado (con su sombra debajo) y la cornisa de los bajos comerciales */
 if(wt<=2&&st!=6&&p.y>fh*.5){
  float yb=l.y<fh*.5?l.y:l.y-fh;
  float band=(st==1?.2:.13);
  if(yb>-band*.5&&yb<band*.5){wc=wc*1.08+.02;if(yb<-band*.5+.03)wc*=.72;}
  else if(yb<-band*.5&&yb>-band*.5-.06)wc*=.86;
 }
 /* recercado de las ventanas (moldura pintada) */
 if((st==0||st==2)&&hasWin&&fract(seed*.0131)<.55){float o=-dIn;if(o>0.&&o<.13){wc=mix(wc,base*1.25+.04,.85);if(o>.1)wc*=.85;}}
 /* pilastras (clásico): cada tres vanos una franja vertical en relieve, con la arista en sombra */
 if(st==1&&p.y>fh){float dp=min(fract(p.x/(bw*3.)),1.-fract(p.x/(bw*3.)))*bw*3.;if(dp<.32){wc*=1.06;if(dp>.28)wc*=.78;}}
 /* bajos chapados en piedra (travertino) en parte de los edificios sin comercio */
 if((st==0||st==3||st==11)&&!shop&&iy<.5&&p.y>0.&&fract(seed*.0173)<.35){
  float rr=floor(p.y/.62),fy=fract(p.y/.62),bx=p.x/1.24+mod(rr,2.)*.5,fx=fract(bx);
  float j=1.-smoothstep(.006,.006+pm,min(min(fy,1.-fy)*.62,min(fx,1.-fx)*1.24));
  wc=vec3(.6,.56,.48)*(.92+.12*fxR(floor(bx),rr,seed+51.))*(1.-.3*j*fine);
  if(l.y>fh-.12)wc*=.8;
 }
 /* suciedad: chorretones bajo los alféizares, zócalo salpicado y manchas */
 if(wt!=4){
  float below=y0w-l.y;
  bool winAbove=inSeg&&iy*fh+sill+wh<=topW+.01&&!shop;
  float s=0.;
  if(winAbove&&below>0.&&below<1.7&&abs(l.x)<hx*1.05){
   float n=fxNz(vec2(p.x*9.,iy*3.1),seed+21.);
   s=(1.-below/1.7)*(.35+.65*n)*(1.-smoothstep(hx*.75,hx*1.05,abs(l.x)));
   s+=(1.-smoothstep(0.,.07,abs(abs(l.x)-hx*.92)))*(1.-below/1.7)*.6;
  }
  float gnd=1.-smoothstep(0.,.9,p.y);
  wc*=1.-dirt*(.13*s*fine+.16*gnd);
  wc*=1.-.07*dirt*smoothstep(.62,.85,fxNz(p*vec2(.35,.18),seed+33.));
 }
 vec3 alb=wc;float rough=wRough;float metal=wt==4?.35:0.;vec3 nt=normalize(vec3(-wdh,1.));vec3 emi=vec3(0.);float f0=wt==4?.12:0.;
 /* persianas de librillo abiertas contra el muro, a los lados de la ventana */
 float shSt=fxR(ix,iy,seed+19.);
 int shType=sht;
 if(sht==1&&fract(seed*.0071)<.12)shType=0;
 vec3 shC=fxLin(.31,.42,.34);
 {float k=fract(seed*.00913);shC=k<.3?fxLin(.3,.43,.34):k<.45?fxLin(.23,.33,.27):k<.6?fxLin(.44,.32,.22):k<.72?fxLin(.4,.47,.53):k<.86?fxLin(.88,.86,.81):fxLin(.5,.53,.38);}
 bool shOpen=shType==1&&hasWin&&shSt<.62;
 if(shOpen&&abs(l.x)>hx&&abs(l.x)<hx*2.&&l.y>y0w&&l.y<y1w){
  float sl=fxSlat(l.y,.06,pw.y);
  float edge=min(min(abs(l.x)-hx,hx*2.-abs(l.x)),min(l.y-y0w,y1w-l.y));
  alb=shC*sl*(edge<.035?.8:1.);rough=.7;
  wc=alb;
 }
 /* cajón de la persiana enrollable */
 if(shType==2&&hasWin&&l.y>y1w&&l.y<y1w+.22&&abs(l.x)<hx+.06){alb=wc*vec3(1.04,1.03,1.)*(l.y<y1w+.03?.8:1.);}
 /* ---- bajos comerciales ---- */
 if(shop&&p.y<fh){
  float hb=bw*.5-.24;
  float sid=fxR(ix,0.,seed+41.);
  vec3 sc=sid<.18?fxLin(.62,.1,.1):sid<.32?fxLin(.1,.18,.4):sid<.45?fxLin(.12,.35,.2):sid<.6?fxLin(.08,.08,.08):sid<.72?fxLin(.9,.88,.84):sid<.86?fxLin(.75,.55,.15):fxLin(.85,.4,.12);
  float ys0=.3,ys1=min(2.55,fh-.62),sb0=ys1+.1,sb1=min(fh-.12,sb0+.4);
  if(abs(l.x)>hb){alb=base*.72;rough=.8;}
  else if(l.y>sb0&&l.y<sb1){
   alb=sc;rough=.5;
   vec2 q=vec2((l.x+hb*.62)/.16,(l.y-sb0)/(sb1-sb0));
   float let=step(abs(l.x),hb*.62)*step(.28,q.y)*step(q.y,.74)*step(.3,fract(q.x))*step(.45,fxR(floor(q.x),ix,seed+43.));
   vec3 lc=sid>.6&&sid<.72?fxLin(.1,.1,.12):fxLin(.95,.92,.85);
   alb=mix(alb,lc,let);emi=lc*let*uFxNight*1.2+sc*uFxNight*.25;
  }else if(l.y<ys0){alb=fxLin(.25,.25,.26);rough=.6;}
  else if(l.y<ys1){
   /* escaparate: cristal con la tienda detrás (o la persiana metálica bajada) */
   float cl=fxR(ix,1.,seed+44.);
   float fr2=min(min(hb-abs(l.x),l.y-ys0),ys1-l.y);
   if(cl<.08+.5*uFxNight){alb=fxLin(.55,.56,.57)*fxSlat(l.y,.08,pw.y);rough=.5;metal=.3;}
   else if(fr2<.05||abs(l.x-hb*.25)<.025){alb=fxLin(.12,.12,.13);rough=.45;metal=.5;}
   else{
    vec3 d=-Vt;vec3 o=vec3(l.x,l.y,-.06);float dep;
    vec3 rm=fxRoom(o,d,hb,fh,6.,fxR(ix,2.,seed),1.,2,dep);
    float F=.04+.96*pow(1.-Vt.z,5.);
    alb=vec3(.012);rough=.035;f0=.1;emi+=rm*(1.-F);
   }
  }
  wc=alb;
 }
 /* ---- ventana ---- */
 if(mWin>0.){
  vec3 walb;float wr=.05,wm=0.,wf0=0.;vec3 wnt=vec3(0.,0.,1.);vec3 wemi=vec3(0.);
  vec3 d=-Vt;
#ifdef FX_LITE
  float rv=0.;
#else
  float rv=rev*(1.-smoothstep(.03,.12,pm));
#endif
  vec2 g=l+d.xy*(rv/max(-d.z,.02));
  float gIn=fxHole(g,hx,y0w,y1w,arch);
  float lit=step(fxR(ix,iy,seed+3.),(st==4||st==5)?.22+.55*uFxNight:.04+.5*uFxNight);
  if(gIn<0.&&rv>0.){
   /* jamba, dintel o alféizar: el rayo choca con el lateral del hueco antes de llegar al cristal */
   float sx=d.x>=0.?1.:-1.,sy=d.y>=0.?1.:-1.;
   float tX=(sx*hx-l.x)/(sx*max(abs(d.x),1e-4)),tY=((sy>0.?y1w:y0w)-l.y)/(sy*max(abs(d.y),1e-4));
   float tH=min(tX,tY);vec3 hp=vec3(l+d.xy*tH,d.z*tH);
   wnt=tX<tY?vec3(-sx,0.,0.):vec3(0.,-sy,0.);
   walb=wc*(wnt.y>.5?1.12:.97);wr=.9;
   if(Lt.z>.01){vec2 q=hp.xy+Lt.xy*(-hp.z/Lt.z);if(fxHole(q,hx,y0w,y1w,arch)<0.&&dot(wnt,Lt)>0.)walb*=.45;}
  }else{
   /* plano del cristal: carpintería, persiana bajada o vidrio con la habitación detrás */
   float frm=gIn<frw?1.:0.;
   if(mul==1&&ww>.9&&abs(g.x)<frw*.5)frm=1.;
   if(mul==2&&abs(fract(g.x+.5)-.5)<frw*.5)frm=1.;
   if(mul==3&&(abs(g.x)<frw*.5||abs(g.y-(y0w+wh*.7))<frw*.5))frm=1.;
   if(st==5&&abs(fract(g.x/bw+.5)-.5)*bw<frw*.5)frm=1.;
   float sh=0.;
   if(Lt.z>.01&&rv>0.){vec2 q=g+Lt.xy*(rv/Lt.z);sh=fxHole(q,hx,y0w,y1w,arch)<0.?1.:0.;}
   float shut=0.;
   if(shType==1&&shSt>=.62&&shSt<.9){shut=shSt<.8?1.:step(g.x,0.);}
   float roll=shType==2?(shSt<.45?0.:shSt<.6?.18:shSt<.72?.35:shSt<.86?.62:1.):0.;
   if(frm>.5){
    vec3 fc=Fq.rgb;
    if(sht==1&&fract(seed*.0047)<.35)fc=fxLin(.42,.3,.2);
    walb=fc*(1.-.45*sh);wr=.45;
   }else if(shut>.5){
    walb=shC*fxSlat(g.y,.06,pw.y);wr=.7;
   }else if(roll>0.&&g.y>y1w-roll*wh){
    walb=fxLin(.82,.8,.76)*fxSlat(g.y,.045,pw.y);wr=.6;
    wemi=walb*lit*uFxNight*.35;
   }else{
    float rs=fxR(ix,iy,seed+5.);
    int kind=(st==4||st==5)?1:0;
    float hwR=(st==4||st==5)?bw*1.5:bw*.5-.08;
    vec3 o=vec3(g.x,g.y,-rv);
    float dep=0.;
    vec3 rm;
#ifdef FX_LITE
    rm=(kind==1?vec3(.3,.31,.33):vec3(.35,.3,.25))*(uFxInt*.55+lit*uFxLit*.7*vec3(1.,.8,.55));
#else
    rm=fxRoom(o,d,hwR,fh,Fq.w,rs,lit,kind,dep);
    /* cortinas, visillos y estores a 8 cm del cristal */
    float ct=fxR(ix,iy,seed+13.);
    if(kind==0){
     vec2 cp=g+d.xy*(.08/max(-d.z,.02));
     if(ct<.25){rm=mix(rm,vec3(.82,.8,.76)*(uFxInt*1.6+lit*uFxLit*.9*vec3(1.,.8,.55)),.62);}
     else if(ct<.45){float dr=hx*(.3+.4*fract(ct*37.));if(abs(cp.x)>dr){vec3 cc=fract(ct*91.)<.5?vec3(.6,.52,.4):fract(ct*91.)<.75?vec3(.45,.1,.08):vec3(.25,.3,.42);rm=cc*(.8+.2*sin(cp.x*38.))*(uFxInt*1.3+lit*uFxLit*.5*vec3(1.,.8,.55));}}
     else if(ct<.62){float bd=y1w-wh*(.15+.75*fract(ct*53.));if(cp.y>bd)rm=vec3(.85,.83,.78)*fxSlat(cp.y,.035,pw.y)*(uFxInt*1.5+lit*uFxLit*.8*vec3(1.,.82,.6));}
    }else if(ct<.3){float bd=y1w-wh*(.2+.7*fract(ct*29.));vec2 cp=g+d.xy*(.1/max(-d.z,.02));if(cp.y>bd)rm=vec3(.7,.7,.68)*fxSlat(cp.y,.08,pw.y)*(uFxInt*1.4+lit*uFxLit*.9);}
#endif
    float F=.04+.96*pow(1.-Vt.z,5.);
    vec3 tint=glt==1?vec3(.55,.68,.72):glt==2?vec3(.62,.5,.38):glt==3?vec3(.6,.62,.6):vec3(.9,.94,.95);
    walb=glt==1?vec3(.02,.035,.04):vec3(.012);wr=glt==3?.35:.035;wm=0.;wf0=glt==1?.22:glt==2?.14:.08;
    wemi=rm*tint*(1.-F)*(glt==1?.4:1.);
    /* cada hoja de vidrio queda un poco torcida: los reflejos no salen idénticos */
    float tq=fxR(ix,iy,seed+9.);
    wnt=normalize(vec3((tq-.5)*.025,(fract(tq*7.)-.5)*.02,1.));
   }
  }
  alb=mix(alb,walb,mWin);rough=mix(rough,wr,mWin);metal=mix(metal,wm,mWin);emi=mix(emi,wemi,mWin);nt=normalize(mix(nt,wnt,mWin));f0=mix(f0,wf0,mWin);
 }
 fxAlb=alb;fxRough=rough;fxMetal=metal;fxNt=nt;fxEmi=emi;fxF0=f0;
}
diffuseColor.rgb=fxAlb;`).replace("#include <roughnessmap_fragment>", "float roughnessFactor=fxRough;").replace("#include <metalnessmap_fragment>", "float metalnessFactor=fxMetal;").replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
normal=normalize(mat3(viewMatrix)*(fxT*fxNt.x+fxBt*fxNt.y+fxNw*fxNt.z));`).replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
totalEmissiveRadiance+=fxEmi;`).replace("#include <lights_physical_fragment>", `#include <lights_physical_fragment>
material.specularColor=mix(material.specularColor,vec3(fxF0),step(.001,fxF0));`)
  };
  return m
 }
 /* azoteas planas: grava, tela asfáltica clara con solapes o baldosa de terraza, según el color de cada cubierta, con manchas de
    agua estancada y suciedad; mismo ruido que las fachadas, en coordenadas del mundo (no se repite ni se nota la teja) */
 function fxRoofMat() {
  const m = new THREE.MeshStandardMaterial({
   vertexColors: !0,
   roughness: .92,
   metalness: 0,
   side: THREE.DoubleSide
  });
  m.userData.fx = 2;
  m.customProgramCacheKey = () => "fxroof";
  m.onBeforeCompile = sh => {
   sh.vertexShader = "varying vec3 vFxW;\n" + sh.vertexShader.replace("#include <begin_vertex>", `#include <begin_vertex>
vFxW=(modelMatrix*vec4(transformed,1.)).xyz;`);
   sh.fragmentShader = "varying vec3 vFxW;\n" + FX_NOISE + sh.fragmentShader.replace("#include <color_fragment>", `#include <color_fragment>
{
 vec2 q=vFxW.xz;vec2 pw=fwidth(q);float pm=max(pw.x,pw.y);
 vec3 c=diffuseColor.rgb;
 float lum=dot(c,vec3(.3,.59,.11));
 float fine=1.-smoothstep(.02,.12,pm);
 float n1=fxNz(q*.31,3.),n2=fxNz(q*2.3,5.),n3=fxNz(q*11.,7.);
 if(c.r>c.g*1.18&&c.r>.12){
  vec2 f=abs(fract(q/.33+.5)-.5)*.33;float j=1.-smoothstep(.005,.005+pm,min(f.x,f.y));
  c*=(.88+.24*fxQ(floor(q/.33),11.)*fine)*mix(1.,.7,j*fine)*(1.-.15*smoothstep(.6,.9,n1));
 }else if(lum>.33){
  float sx=abs(fract(q.x+.5)-.5);float j=1.-smoothstep(.012,.012+pm,sx);
  c*=(.93+.1*n2)*(1.-.1*j*fine)*(1.-.22*smoothstep(.58,.86,n1));
 }else{
  c*=(.78+.38*n3*fine+.14*n2)*(1.-.22*smoothstep(.6,.9,n1));
 }
 diffuseColor.rgb=c;
}`)
  };
  return m
 }
 /*FX-END*/
