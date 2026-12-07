// 3 · fibre — a generative weave. Threads (ivory, some rose) arrive loose and slack, cross over and under
// each other, and tighten into cloth as the scroll advances; small warm lights drift in and settle between
// them. Rendered as one fragment shader: every thread is a little cylinder with ply twist, fibre noise,
// slubs and its own irregular spacing; the cloth has soft folds, over/under shading and a macro-lens
// falloff, so it reads as yarn and cloth, not as a grid.
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { $, $$, env, loop, watch } from '../lib/env.js';
import { createQuad } from '../lib/glquad.js';
import { addBoundary } from '../lib/theme.js';
import { docTop } from '../lib/scroll.js';

const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec2 vUv;
uniform vec2 uRes; uniform float uTime, uP, uDawn, uFlip; uniform vec2 uPointer, uPool;
const float PI = 3.14159265;

float h11(float n){ return fract(sin(n*127.1+1.7)*43758.5453); }
float h21(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1.,0.)),f.x),mix(h21(i+vec2(0.,1.)),h21(i+vec2(1.,1.)),f.x),f.y); }
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }
// plain weave: over one, under one. +1 riding over the crossing thread, -1 dipping under it
float ov(float t){ return cos(PI*t); }

float gT, gR, gSlack, gArr, gAmp;     // tighten, radius, slack, arrival, over-under amplitude

// centre line of warp i (runs along y) and weft j (runs along x). Slack threads hang in slow waves;
// even when tight, no two threads sit at exactly the same pitch (hand-loom irregularity).
float warpX(float i, float y){ float h=h11(i*1.7+3.1);
  return i + (h11(i*9.13)-.5)*0.16 + 0.035*sin(y*0.31+h*9.) + gSlack*(0.30*sin(y*0.83+h*6.28+uTime*0.22) + 0.11*sin(y*2.05+h*17.0-uTime*0.13)); }
float weftY(float j, float x){ float h=h11(j*2.3+9.4);
  return j + (h11(j*7.77)-.5)*0.16 + 0.035*sin(x*0.27+h*9.) + gSlack*(0.27*sin(x*0.74+h*6.28-uTime*0.19) + 0.12*sin(x*1.9+h*13.0+uTime*0.11)); }
float rad(float id, float along){ return gR*(0.80+0.22*h11(id*1.93))*(0.84+0.34*vnoise(vec2(id*7.31, along*0.45))); }   // slubs
bool isRose(float id, float kind){ return h11(id*5.17+kind*31.0) > (kind<.5 ? 0.76 : 0.9); }

// one thread, shaded. u: -1..1 across, along: position along it, zrel: -1 (dipping under) .. 1 (riding over)
vec3 yarn(float u, float along, float id, float kind, float zrel, float slope, float detail, float light, out float spec){
  float ply = sin(along*7.2 + u*2.9 + id*5.0);
  float fib = vnoise(vec2(along*30.0+id*9.0, u*4.5+ply*1.2));
  float fuzz = vnoise(vec2(along*90.0+id*3.0, u*9.0));
  vec3 n = normalize(vec3(u*1.05, -slope*1.15 + 0.55*ply*(1.-abs(u))*detail, sqrt(max(1.-u*u,0.03))));
  if(kind>0.5) n = n.yxz;                                     // weft runs along x
  bool rose = isRose(id, kind);
  vec3 alb = rose ? mix(vec3(.62,.40,.36), vec3(.93,.72,.68), .5+.5*ply*detail)
                  : mix(vec3(.76,.69,.59), vec3(.97,.94,.87), .55+.4*ply*detail) * (0.9+0.14*h11(id*3.3+kind));
  alb *= 0.80 + (0.26*fib + 0.14*fuzz)*detail + 0.16*(1.-detail);
  vec3 L = normalize(vec3(-0.46*uFlip, 0.52, 0.72));
  float diff = max(dot(n,L),0.);
  float occ = mix(0.22, 1.0, smoothstep(-0.95, 0.9, zrel));    // darker where it dips under its neighbour
  float edge = 0.28+0.72*sqrt(max(1.-u*u,0.));                   // self-shadow at the sides
  vec3 Hh = normalize(L+vec3(0.,0.,1.));
  spec = pow(max(dot(n,Hh),0.), rose?26.:9.) * (rose?1.3:.18) * occ * light;
  vec3 warm = vec3(1.0,.93,.82);
  return alb * (0.08 + (0.22+0.98*diff)*light*occ*edge) * warm;
}

void main(){
  vec2 p = (gl_FragCoord.xy - 0.5*uRes)/uRes.y;
  p.x *= uFlip;                                               // mirrored for right-to-left pages
  float P = uP;
  gT = smoothstep(0.24, 0.84, P);
  gArr = 0.62 + 0.38*smoothstep(0.0, 0.40, P);
  gSlack = pow(1.-gT, 1.4);
  gR = mix(0.165, 0.405, gT);
  gAmp = 0.62;
  float zoom = smoothstep(0.10, 0.92, P);

  // camera: a macro lens looking across the cloth, pulling back as it tightens
  float tilt = mix(0.95, 0.52, zoom);
  float persp = 1.0/(1.0 + p.y*tilt);
  vec2 q0 = rot(mix(-0.44, -0.20, zoom))*(p*persp);
  // the cloth is never flat: soft folds roll through it, bend the threads and catch the light
  float fa = q0.x*2.1 + q0.y*1.25 + 2.2*vnoise(q0*0.9+3.1) + uTime*0.05;
  float fb = q0.x*-1.3 + q0.y*2.6 + 1.7*vnoise(q0*0.7+8.3) - uTime*0.04;
  float fold = 0.62*sin(fa) + 0.38*sin(fb);
  vec2 foldG = 0.62*cos(fa)*vec2(2.1,1.25) + 0.38*cos(fb)*vec2(-1.3,2.6);
  float foldAmt = 0.25 + 0.75*gT;
  float dens = mix(4.4, 12.5, zoom*zoom*(3.-2.*zoom)*0.8+zoom*0.2);
  vec2 q = (q0 + foldG*0.018*foldAmt)*dens + vec2(3.37 + uTime*0.012, 1.61);
  q += (0.25+gSlack)*0.14*vec2(vnoise(q*0.19+uTime*0.06)-.5, vnoise(q*0.19+7.7-uTime*0.05)-.5);   // it breathes
  q.x *= mix(1.0, 1.16, gT);                                  // warp set a little closer than weft, as on a loom
  float px = dens*persp/uRes.y;                               // one pixel, in thread pitches
  float blur = smoothstep(0.05, 0.62, abs(p.y+0.06)*1.15+abs(p.x-uPool.x)*0.22) * mix(1.0, 0.7, zoom);
  float aa = px*1.4 + blur*0.20;
  float detail = clamp(1.0 - blur*0.85 - px*2.5, 0.12, 1.0);

  // light: one warm pool that opens as the cloth forms, nudged by the pointer; folds shade it
  vec2 lp = uPool + vec2(uPointer.x*uFlip, uPointer.y)*0.10;
  float pool = exp(-dot(p-lp,p-lp)*mix(1.6, 0.62, zoom));
  float light = (0.15 + 1.08*pool + uDawn*0.9) * (1.0 + foldAmt*(0.56*fold - 0.12));

  vec2 s01 = gl_FragCoord.xy/uRes;                            // for the arrival of each thread
  float sx = uFlip>0. ? s01.x : 1.-s01.x;

  // ---- nearest warp
  float wi0 = floor(q.x+0.5); float wA=0., wU=0., wZ=-9., wId=0.;
  for(int k=-1;k<=1;k++){
    float i = wi0+float(k);
    float r = rad(i, q.y)*(1.0 + 0.17*gT*ov(q.y+i));          // a float swells where it rides over and thins where it dives: rounded, not square
    float u = (q.x - warpX(i,q.y))/r;
    float a = smoothstep(1.0, 1.0-aa/r, abs(u) + (vnoise(vec2(q.y*13.+i*3.1, i*1.7))-.5)*0.16*detail);   // a slightly fuzzy edge
    float arrive = clamp((gArr - h11(i*3.31)*0.62)/0.38, 0., 1.)*1.3;
    a *= smoothstep(arrive, arrive-0.05, 1.-s01.y);          // warp threads come down from the top
    float z = sqrt(max(1.-u*u,0.))*r + gAmp*gR*ov(q.y+i);
    if(a>0.001 && z*a > wZ*wA){ wA=a; wU=u; wZ=z; wId=i; }
  }
  // ---- nearest weft
  float fj0 = floor(q.y+0.5); float fA=0., fU=0., fZ=-9., fId=0.;
  for(int k=-1;k<=1;k++){
    float j = fj0+float(k);
    float r = rad(j+57.0, q.x)*(1.0 - 0.17*gT*ov(q.x+j));
    float v = (q.y - weftY(j,q.x))/r;
    float a = smoothstep(1.0, 1.0-aa/r, abs(v) + (vnoise(vec2(q.x*13.+j*2.7, j*1.3+40.))-.5)*0.16*detail);
    float arrive = clamp((gArr - 0.16 - h11(j*4.77+2.0)*0.52)/0.34, 0., 1.)*1.3;
    float from = mod(j,2.)<0.5 ? sx : 1.-sx;                  // the shuttle: alternate sides
    a *= smoothstep(arrive, arrive-0.05, from);
    float z = sqrt(max(1.-v*v,0.))*r - gAmp*gR*ov(q.x+j);
    if(a>0.001 && z*a > fZ*fA){ fA=a; fU=v; fZ=z; fId=j; }
  }

  // ---- ground: warm dark, with the shadow side of the cloth showing through the gaps
  vec3 col = mix(vec3(0.045,0.034,0.036), vec3(0.19,0.12,0.085), pool*0.5);
  col += vec3(0.10,0.07,0.045)*pool*smoothstep(0.35,0.75,vnoise(q*0.6+3.0))*0.3;

  float sW, sF;
  float zrW = ov(q.y+wId), zrF = -ov(q.x+fId);
  float slW = (ov(q.y+wId+0.09)-ov(q.y+wId-0.09))/0.18*gAmp*0.5;
  float slF = -(ov(q.x+fId+0.09)-ov(q.x+fId-0.09))/0.18*gAmp*0.5;
  vec3 cW = yarn(wU, q.y, wId, 0., zrW, slW, detail, light, sW);
  vec3 cF = yarn(fU, q.x, fId, 1., zrF, slF, detail, light, sF);
  cW += sW*vec3(1.,.88,.62); cF += sF*vec3(1.,.88,.62);

  bool warpTop = wZ >= fZ;
  vec3 lowC = warpTop ? cF : cW; float lowA = warpTop ? fA : wA;
  vec3 topC = warpTop ? cW : cF; float topA = warpTop ? wA : fA;
  float topU = warpTop ? wU : fU;
  // the thread above throws a soft shadow on whatever lies under it
  float shadow = smoothstep(1.9, 0.9, abs(topU)) * step(0.001, warpTop ? wA : fA);
  col *= 1.0 - 0.6*shadow;
  col = mix(col, lowC*(1.0-0.55*shadow), lowA);
  col = mix(col, topC, topA);

  // ---- the lights that settle between the threads
  vec3 glow = vec3(0.);
  vec2 cq = floor(q);
  for(int a=-1;a<=1;a++){ for(int b=-1;b<=1;b++){
    vec2 c = cq + vec2(float(a),float(b));
    float h = h21(c+13.7);
    if(h < 0.3){
      float t0 = 0.24 + h21(c+5.1)*0.46;
      float s = smoothstep(t0, t0+0.2, P);
      vec2 home = c + 0.5 + 0.05*vec2(sin(uTime*1.3+h*40.), cos(uTime*1.1+h*31.));
      vec2 from = home + (vec2(h21(c+1.3), h21(c+2.9))-.5)*1.5 + vec2(0.3, 0.9);
      vec2 pos = mix(from, home, s*s*(3.-2.*s));
      float d = length(q-pos);
      float tw = 0.7+0.3*sin(uTime*2.1+h*60.);
      float size = mix(1.0, 1.7, gT);                         // lights read larger as the camera pulls back
      glow += vec3(1.0,0.80,0.46)*(exp(-d*d/(0.004*size))*1.6 + exp(-d*d/(0.07*size))*0.28)*s*tw;
    }
  }}
  col += glow*(0.3+0.95*pool)*(1.-0.75*uDawn);

  // ---- dawn: the cloth is finished and the light comes up, warm and even
  vec3 day = col*1.55 + vec3(0.16,0.14,0.105);
  col = mix(col, day, uDawn);
  // lens: vignette, a breath of grain
  float vig = smoothstep(1.3, 0.25, length((p-vec2(uPool.x*0.5,0.))*vec2(0.85,1.1)));
  col *= mix(0.5, 1.0, vig) + uDawn*0.35;
  col += (h21(gl_FragCoord.xy+fract(uTime)*91.)-.5)*0.018;
  gl_FragColor = vec4(pow(max(col,0.), vec3(0.94)), 1.0);
}`;

export function initFibre() {
  const section = $('#fibre'), stage = $('.fibre__stage'), canvas = $('.fibre__canvas');
  const body = $('.fibre__swap .body', stage), claims = $$('.claim', stage), dawn = $('.fibre__dawn'), copy = $('.fibre__copy');
  if (!env.motion) {
    // static page: the header and thread still need to know where daylight begins
    addBoundary(() => { const top = docTop($('#range')); return [top - innerHeight * 0.5, top - innerHeight * 0.38]; }, 'day');
    return;
  }

  const st = { p: 0, dawn: 0 };
  let quad = null;
  const ptr = { x: 0, y: 0, tx: 0, ty: 0 };

  if (env.webgl) quad = createQuad(canvas, FRAG);
  if (quad) {
    document.documentElement.classList.add('fibre-gl');
    const size = () => {
      const scale = env.small ? Math.min(env.dpr(2), 1.5) * 0.8 : Math.min(env.dpr(1.5), 1.5) * (innerWidth > 1700 ? 0.8 : 1);
      quad.resize(Math.round(stage.clientWidth * scale), Math.round(stage.clientHeight * scale));
      quad.set('uRes', [canvas.width, canvas.height]);
      // where the pool of light sits: beside the text on wide screens, below it on tall ones
      quad.set('uPool', env.portrait ? [0.0, -0.3] : [0.4, 0.0]);
    };
    quad.set('uFlip', env.rtl ? -1 : 1);
    const raf = loop((t, dt) => {
      ptr.x += (ptr.tx - ptr.x) * Math.min(1, dt * 2.5); ptr.y += (ptr.ty - ptr.y) * Math.min(1, dt * 2.5);
      quad.set('uTime', t % 600); quad.set('uP', st.p); quad.set('uDawn', st.dawn); quad.set('uPointer', [ptr.x, ptr.y]);
      quad.draw();
    });
    new ResizeObserver(size).observe(stage); size();
    watch(section, (vis) => { vis ? raf.start() : raf.stop(); }, '15%');
    if (env.fine) stage.addEventListener('pointermove', (e) => { ptr.tx = (e.clientX / innerWidth) * 2 - 1; ptr.ty = -((e.clientY / innerHeight) * 2 - 1); }, { passive: true });
  }

  // ---- scroll: tighten the weave; the body gives way to the maker's claims, one by one; then dawn
  gsap.set(claims, { autoAlpha: 0, x: env.rtl ? -24 : 24 });
  const tl = gsap.timeline({
    defaults: { ease: 'power2.out' },
    scrollTrigger: { trigger: section, start: 'top top', end: '+=300%', pin: stage, scrub: true, anticipatePin: 1, invalidateOnRefresh: true },
  });
  tl.to(st, { p: 1, duration: 1, ease: 'none' }, 0)
    .to(body, { autoAlpha: 0, y: -22, duration: 0.06, ease: 'power2.in' }, 0.2);
  // the five claims arrive by 0.68 and then all stay readable together for a sixth of the pin (about half a screen
  // of scroll) before the light comes up; the dawn veil stops short of opaque, so the finished cloth is still there,
  // lit, under the morning: the page turns to day on a texture of linen, not on a blank
  claims.forEach((el, i) => tl.to(el, { autoAlpha: 1, x: 0, duration: 0.08 }, 0.25 + i * 0.087));
  tl.to(copy, { autoAlpha: 0, duration: 0.05, ease: 'power1.in' }, 0.86)
    .to(st, { dawn: 1, duration: 0.13, ease: 'power1.in' }, 0.87)
    .to(dawn, { opacity: 0.9, duration: 0.11, ease: 'power2.in' }, 0.89);

  // the page itself turns to day while the dawn rises, so the next beat arrives on ivory
  addBoundary(() => {
    const t = ScrollTrigger.getAll().find((s) => s.trigger === section && s.pin);
    return t ? [t.start + (t.end - t.start) * 0.88, t.end - 2] : [1e9, 1e9 + 1];
  }, 'day');
}
