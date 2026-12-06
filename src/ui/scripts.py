"""Inline vanilla Web Components, WebGL contour backdrop, and drawer scripts."""

from __future__ import annotations

import json

from ui.icons import _ICONS, icon

_THEME_STORAGE_KEY = 'mango-connect-theme'
_THEME_HEAD = (
    '<script>try{var m=localStorage.getItem("' + _THEME_STORAGE_KEY + '")||"auto";'
    'document.documentElement.dataset.resolvedTheme='
    '(m==="dark"||(m==="auto"&&matchMedia("(prefers-color-scheme: dark)").matches))'
    '?"dark":"light"}catch(e){document.documentElement.dataset.resolvedTheme='
    'matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}</script>'
)

_THEME_TOGGLE = (
    f'<theme-toggle storage-key="{_THEME_STORAGE_KEY}"><div class="theme-toggle" role="group" aria-label="主题切换">'
    + ''.join(
        f'<button type="button" data-mode="{m}" title="{t}" aria-label="{t}" aria-pressed="false">'
        f'{icon(ic, 14)}</button>'
        for m, ic, t in (('auto', 'monitor', '跟随系统'), ('light', 'sun', '浅色主题'),
                         ('dark', 'moon', '深色主题')))
    + '</div></theme-toggle>'
)

_COMPONENTS_JS = """  <script>
  var UI_ICONS=__ICONS__;
  function escHtml(s){return String(s==null?'':s).replace(/[&<>'"]/g,function(c){
    return {'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c];});}
  function uiIcon(name,o){o=o||{};var s=Number(o.size)||16,l=o.label?escHtml(o.label):'',c=o.className?escHtml(o.className):'';
    return '<svg width="'+s+'" height="'+s+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
      +(c?' class="'+c+'"':'')+(l?' role="img" aria-label="'+l+'"':' aria-hidden="true"')+'>'+(UI_ICONS[name]||'')+'</svg>';}

  /* awesome-ui ThemeToggle: auto / light / dark, persisted, multi-instance */
  (function(){
    var root=document.documentElement;
    function resolve(m){return (m==='dark'||(m==='auto'&&matchMedia('(prefers-color-scheme: dark)').matches))?'dark':'light';}
    function apply(key,m){var r=resolve(m);root.dataset.theme=m;root.dataset.resolvedTheme=r;root.style.colorScheme=r;
      var mc=document.querySelector('meta[name="theme-color"]');if(mc)mc.setAttribute('content',r==='dark'?'#171614':'#f6f3ec');
      try{localStorage.setItem(key,m);}catch(e){}
      document.querySelectorAll('theme-toggle [data-mode]').forEach(function(b){
        var on=b.getAttribute('data-mode')===m;b.classList.toggle('is-active',on);b.setAttribute('aria-pressed',on?'true':'false');});
      document.dispatchEvent(new CustomEvent('mango-connect-theme-change',{detail:{mode:m,resolved:r}}));}
    class ThemeToggle extends HTMLElement{
      connectedCallback(){
        this.storageKey=this.getAttribute('storage-key')||'mango-theme';
        var m='auto';try{m=localStorage.getItem(this.storageKey)||'auto';}catch(e){}
        var self=this;
        this.addEventListener('click',function(e){var b=e.target.closest('[data-mode]');if(b)apply(self.storageKey,b.getAttribute('data-mode'));});
        apply(this.storageKey,m);
        var mq=matchMedia('(prefers-color-scheme: dark)');
        if(mq.addEventListener&&!ThemeToggle._mq){ThemeToggle._mq=true;mq.addEventListener('change',function(){
          var cur='auto';try{cur=localStorage.getItem(self.storageKey)||'auto';}catch(e){}if(cur==='auto')apply(self.storageKey,'auto');});}
      }
    }
    if(!customElements.get('theme-toggle'))customElements.define('theme-toggle',ThemeToggle);
  })();

  /* awesome-ui StatusIndicator: online | connecting | busy | error | offline */
  class StatusIndicator extends HTMLElement{
    static get observedAttributes(){return ['status','label','ping-ms','show-dot'];}
    connectedCallback(){this.render();}
    attributeChangedCallback(){if(this.isConnected)this.render();}
    render(){
      var st=this.getAttribute('status')||'online',label=this.getAttribute('label'),ping=this.getAttribute('ping-ms');
      var dot=this.getAttribute('show-dot')!=='false';
      var tone=(st==='connecting'||st==='busy')?'warn':((st==='error'||st==='offline')?'bad':'ok');
      var def={online:'在线',connecting:'连接中',busy:'繁忙',error:'异常',offline:'离线'}[st]||'在线';
      this.innerHTML='<span class="status-pill status-'+tone+'">'
        +(dot?'<span class="status-dot">'+(st==='online'?'<span class="status-ping"></span>':'')+'<span class="status-core"></span></span>':'')
        +'<span>'+escHtml(label||def)+'</span>'+(ping!=null?'<span class="status-ms">'+escHtml(ping)+'ms</span>':'')+'</span>';
    }
  }
  if(!customElements.get('status-indicator'))customElements.define('status-indicator',StatusIndicator);

  /* awesome-ui AnimatedCounter: eased count-up once visible */
  (function(){
    var ease=function(t){return 1-Math.pow(1-t,3);};
    var reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    class AnimatedCounter extends HTMLElement{
      static get observedAttributes(){return ['target','start','duration','delay','suffix','prefix'];}
      constructor(){super();this._animated=false;this._raf=0;this._to=null;this._obs=null;}
      connectedCallback(){this.classList.add('tabular');this.renderInitial();this.initObserver();}
      disconnectedCallback(){if(this._obs){this._obs.disconnect();this._obs=null;}if(this._to)clearTimeout(this._to);if(this._raf)cancelAnimationFrame(this._raf);}
      attributeChangedCallback(){if(!this.isConnected)return;if(this._animated)this.finish();else this.renderInitial();}
      attr(n,d){return this.getAttribute(n)||d;}
      finish(){this.textContent=this.attr('prefix','')+parseFloat(this.attr('target','0'))+this.attr('suffix','');}
      renderInitial(){this.textContent=this.attr('prefix','')+parseFloat(this.attr('start','0'))+this.attr('suffix','');}
      initObserver(){
        if(this._animated)return;
        var self=this,target=parseFloat(this.attr('target','0')),start=parseFloat(this.attr('start','0'));
        var dur=parseFloat(this.attr('duration','1200')),delay=parseFloat(this.attr('delay','0'));
        var pre=this.attr('prefix',''),suf=this.attr('suffix','');
        if(reduced||typeof IntersectionObserver==='undefined'){this._animated=true;this.finish();return;}
        this._obs=new IntersectionObserver(function(es){es.forEach(function(en){
          if(!en.isIntersecting||self._animated)return;self._animated=true;self._obs.unobserve(en.target);
          self._to=setTimeout(function(){var t0=performance.now(),range=target-start;
            var tick=function(now){var p=Math.min(1,Math.max(0,(now-t0)/dur));
              self.textContent=pre+Math.round(start+ease(p)*range)+suf;
              if(p<1)self._raf=requestAnimationFrame(tick);else self.textContent=pre+target+suf;};
            self._raf=requestAnimationFrame(tick);},delay);});},{threshold:0.2});
        this._obs.observe(this);
      }
    }
    if(!customElements.get('animated-counter'))customElements.define('animated-counter',AnimatedCounter);
  })();

  /* awesome-ui ToastStack: transient feedback, aria-live polite */
  (function(){
    var META={success:'check-circle',error:'circle-x',warning:'alert-triangle',info:'check-circle'};
    class ToastStack extends HTMLElement{
      constructor(){super();this._t=[];this._timers=new Map();this._seq=0;}
      get duration(){var d=parseInt(this.getAttribute('duration')||'3200',10);return isNaN(d)?3200:d;}
      connectedCallback(){this.setAttribute('aria-live','polite');this.render();}
      push(message,type){var id=++this._seq,self=this;this._t=this._t.concat([{id:id,message:message,type:type||'info'}]);
        if(this.duration>0)this._timers.set(id,setTimeout(function(){self.dismiss(id);},this.duration));this.render();return id;}
      dismiss(id){var tm=this._timers.get(id);if(tm){clearTimeout(tm);this._timers.delete(id);}
        this._t=this._t.filter(function(t){return t.id!==id;});this.render();}
      disconnectedCallback(){this._timers.forEach(function(t){clearTimeout(t);});this._timers.clear();}
      render(){var self=this;
        this.innerHTML=this._t.map(function(t){return '<div class="toast toast-'+escHtml(t.type)+'" role="status">'
          +uiIcon(META[t.type]||META.info,{size:16,className:'toast-icon'})+'<span class="toast-msg">'+escHtml(t.message)+'</span>'
          +'<button type="button" class="toast-x" data-toast-id="'+t.id+'" aria-label="关闭提示">'+uiIcon('x',{size:14})+'</button></div>';}).join('');
        this.querySelectorAll('.toast-x').forEach(function(b){b.addEventListener('click',function(){self.dismiss(Number(b.getAttribute('data-toast-id')));});});}
    }
    if(!customElements.get('toast-stack'))customElements.define('toast-stack',ToastStack);
  })();
  function uiToast(msg,type){var s=document.querySelector('toast-stack');if(s&&s.push)s.push(msg,type);}

  /* copy-to-clipboard for any [data-copy-target] or [data-qr-copy] button */
  function copyTextWithFeedback(v,b,el){
    var done=function(){
      if(!b.dataset.origLabel){var lab0=b.querySelector('.btn-label');b.dataset.origLabel=lab0?lab0.textContent:'';}
      var lab=b.querySelector('.btn-label');
      if(lab){lab.textContent='已复制';if(b._copyTimer)clearTimeout(b._copyTimer);
        b._copyTimer=setTimeout(function(){lab.textContent=b.dataset.origLabel||'复制';b._copyTimer=0;},1600);}
      uiToast(b.getAttribute('data-copy-toast')||'已复制到剪贴板','success');
    };
    var fallback=function(){
      var ok=false;
      try{
        if(el&&el.select){el.focus();el.select();if(el.setSelectionRange)el.setSelectionRange(0,v.length);ok=document.execCommand('copy');}
        else{var ta=document.createElement('textarea');ta.value=v;ta.setAttribute('readonly','');
          ta.style.position='fixed';ta.style.opacity='0';document.body.appendChild(ta);
          ta.select();if(ta.setSelectionRange)ta.setSelectionRange(0,v.length);ok=document.execCommand('copy');document.body.removeChild(ta);}
      }catch(err){ok=false;}
      if(ok)done();else uiToast('请手动复制','warning');
    };
    if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(v).then(done,fallback);}
    else{fallback();}
  }
  document.addEventListener('click',function(e){
    var b=e.target.closest('[data-copy-target]');
    if(b){var el=document.getElementById(b.getAttribute('data-copy-target'));if(!el)return;
      var v=el.value!=null?el.value:el.textContent;copyTextWithFeedback(v,b,el);return;}
    var qb=e.target.closest('[data-qr-copy]');
    if(qb){var box=qb.closest('[data-qr-box]');var active=box&&box.querySelector('[data-qr-tab].is-active');
      var payload=active&&active.getAttribute('data-qr-payload');if(payload)copyTextWithFeedback(payload,qb,null);}
  });
  /* QR format switcher for [data-qr-box] (click + arrow/Home/End keyboard) */
  function activateQrTab(box,b,focus){
    var key=b.getAttribute('data-qr-tab');
    box.querySelectorAll('[data-qr-tab]').forEach(function(t){
      var on=t.getAttribute('data-qr-tab')===key;
      t.classList.toggle('is-active',on);t.setAttribute('aria-selected',on?'true':'false');
      t.setAttribute('tabindex',on?'0':'-1');
    });
    box.querySelectorAll('[data-qr-panel]').forEach(function(p){
      p.hidden=p.getAttribute('data-qr-panel')!==key;
    });
    var cap=box.querySelector('[data-qr-caption]');
    if(cap){cap.textContent=b.getAttribute('data-qr-desc')||'';}
    if(focus)b.focus();
  }
  document.addEventListener('click',function(e){
    var b=e.target.closest('[data-qr-tab]');if(!b)return;
    var box=b.closest('[data-qr-box]');if(box)activateQrTab(box,b,false);
  });
  document.addEventListener('keydown',function(e){
    var b=e.target.closest&&e.target.closest('[data-qr-tab]');if(!b)return;
    var k=e.key;if(k!=='ArrowLeft'&&k!=='ArrowRight'&&k!=='Home'&&k!=='End')return;
    var box=b.closest('[data-qr-box]');if(!box)return;
    var tabs=Array.prototype.slice.call(box.querySelectorAll('[data-qr-tab]'));
    var idx=tabs.indexOf(b);if(idx<0||!tabs.length)return;
    e.preventDefault();
    var next=k==='Home'?0:(k==='End'?tabs.length-1:(idx+(k==='ArrowRight'?1:-1)+tabs.length)%tabs.length);
    activateQrTab(box,tabs[next],true);
  });
  /* Mask password value field on admin reset-password action */
  document.addEventListener('change',function(e){
    var sel=e.target.closest('.row-actions select[name="action"]');if(!sel)return;
    var row=sel.closest('.row-actions');var inp=row&&row.querySelector('input[name="value"]');if(!inp)return;
    if(sel.value==='reset-password'){inp.type='password';inp.placeholder='新密码（至少 8 位）';}
    else{inp.type='text';inp.placeholder='值';}
  });
  </script>""".replace('__ICONS__', json.dumps(_ICONS, ensure_ascii=False))

_BACKDROP_JS = """  <script>
(function(){
  const VERT = `
attribute vec2 a_pos;
void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }
`;

  const FRAG = `
#extension GL_OES_standard_derivatives : enable
precision highp float;
uniform vec2 u_res;
uniform float u_time;
uniform vec2 u_mouse;
uniform vec3 u_ink;
uniform vec3 u_paper;

vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec4 mod289(vec4 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec4 permute(vec4 x) { return mod289(((x * 34.0) + 1.0) * x); }
vec4 taylorInvSqrt(vec4 r) { return 1.79284291400159 - 0.85373472095314 * r; }

float snoise(vec3 v) {
  const vec2 C = vec2(1.0 / 6.0, 1.0 / 3.0);
  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
  vec3 i = floor(v + dot(v, C.yyy));
  vec3 x0 = v - i + dot(i, C.xxx);
  vec3 g = step(x0.yzx, x0.xyz);
  vec3 l = 1.0 - g;
  vec3 i1 = min(g.xyz, l.zxy);
  vec3 i2 = max(g.xyz, l.zxy);
  vec3 x1 = x0 - i1 + C.xxx;
  vec3 x2 = x0 - i2 + C.yyy;
  vec3 x3 = x0 - D.yyy;
  i = mod289(i);
  vec4 p = permute(permute(permute(
    i.z + vec4(0.0, i1.z, i2.z, 1.0)) +
    i.y + vec4(0.0, i1.y, i2.y, 1.0)) +
    i.x + vec4(0.0, i1.x, i2.x, 1.0));
  float n_ = 0.142857142857;
  vec3 ns = n_ * D.wyz - D.xzx;
  vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
  vec4 x_ = floor(j * ns.z);
  vec4 y_ = floor(j - 7.0 * x_);
  vec4 x = x_ * ns.x + ns.yyyy;
  vec4 y = y_ * ns.x + ns.yyyy;
  vec4 h = 1.0 - abs(x) - abs(y);
  vec4 b0 = vec4(x.xy, y.xy);
  vec4 b1 = vec4(x.zw, y.zw);
  vec4 s0 = floor(b0) * 2.0 + 1.0;
  vec4 s1 = floor(b1) * 2.0 + 1.0;
  vec4 sh = -step(h, vec4(0.0));
  vec4 a0 = b0.xzyw + s0.xzyw * sh.xxyy;
  vec4 a1 = b1.xzyw + s1.xzyw * sh.zzww;
  vec3 p0 = vec3(a0.xy, h.x);
  vec3 p1 = vec3(a0.zw, h.y);
  vec3 p2 = vec3(a1.xy, h.z);
  vec3 p3 = vec3(a1.zw, h.w);
  vec4 norm = taylorInvSqrt(vec4(dot(p0, p0), dot(p1, p1), dot(p2, p2), dot(p3, p3)));
  p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;
  vec4 m = max(0.6 - vec4(dot(x0, x0), dot(x1, x1), dot(x2, x2), dot(x3, x3)), 0.0);
  m = m * m;
  return 42.0 * dot(m * m, vec4(dot(p0, x0), dot(p1, x1), dot(p2, x2), dot(p3, x3)));
}

float cursorHill(vec2 frag, float radius) {
  vec2 d = (frag - u_mouse) / u_res.y;
  return exp(-dot(d, d) / (2.0 * radius * radius));
}

vec4 inkAt(float a) {
  float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
  a = max(0.0, a + (n - 0.5) / 255.0);
  return vec4(u_ink * a, a);
}

void main() {
  vec2 p = gl_FragCoord.xy / u_res.y;
  float f = snoise(vec3(p * 1.6, u_time)) + 0.5 * snoise(vec3(p * 3.4, u_time * 1.3));
  f += 0.45 * cursorHill(gl_FragCoord.xy, 0.16);
  float bands = f * 6.0;
  float line = abs(fract(bands) - 0.5) / fwidth(bands);
  float a = 1.0 - smoothstep(0.0, 1.2, line);
  float index = 1.0 - step(0.5, mod(floor(bands + 0.5), 4.0));
  a *= mix(0.045, 0.08, index);
  gl_FragColor = inkAt(a);
}
`;

  class FluidContourBackdrop extends HTMLElement {
    static get observedAttributes() {
      return ["speed", "interactive", "ink-color", "paper-color"];
    }

    constructor() {
      super();
      this._cleanup = null;
    }

    connectedCallback() {
      this.init();
    }

    disconnectedCallback() {
      if (this._cleanup) {
        this._cleanup();
        this._cleanup = null;
      }
    }

    attributeChangedCallback() {
      if (this.isConnected) {
        this.disconnectedCallback();
        this.init();
      }
    }

    init() {
      this.innerHTML = "";
      const canvas = document.createElement("canvas");
      canvas.setAttribute("aria-hidden", "true");
      canvas.className = "fixed inset-0 pointer-events-none w-full h-full z-0";
      this.appendChild(canvas);

      const gl = canvas.getContext("webgl", {
        alpha: true,
        antialias: false,
        premultipliedAlpha: true,
        powerPreference: "low-power",
      });
      if (!gl) return;

      if (!gl.getExtension("OES_standard_derivatives")) return;

      function compile(type, src) {
        const s = gl.createShader(type);
        if (!s) return null;
        gl.shaderSource(s, src);
        gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
          gl.deleteShader(s);
          return null;
        }
        return s;
      }

      try {
        const vs = compile(gl.VERTEX_SHADER, VERT);
        const fs = compile(gl.FRAGMENT_SHADER, FRAG);
        const prog = gl.createProgram();
        if (!vs || !fs || !prog) return;

        gl.attachShader(prog, vs);
        gl.attachShader(prog, fs);
        gl.linkProgram(prog);
        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
          gl.deleteShader(vs);
          gl.deleteShader(fs);
          gl.deleteProgram(prog);
          return;
        }
        gl.useProgram(prog);

        const buf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        gl.bufferData(
          gl.ARRAY_BUFFER,
          new Float32Array([-1, -1, 3, -1, -1, 3]),
          gl.STATIC_DRAW
        );

        const aPos = gl.getAttribLocation(prog, "a_pos");
        gl.enableVertexAttribArray(aPos);
        gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

        const uRes = gl.getUniformLocation(prog, "u_res");
        const uTime = gl.getUniformLocation(prog, "u_time");
        const uMouse = gl.getUniformLocation(prog, "u_mouse");
        const uInk = gl.getUniformLocation(prog, "u_ink");
        const uPaper = gl.getUniformLocation(prog, "u_paper");

        const speed = parseFloat(this.getAttribute("speed") || "0.035");
        const interactive = this.getAttribute("interactive") !== "false";

        const applyInk = () => {
          const dark = document.documentElement.dataset.resolvedTheme === "dark";
          gl.uniform3fv(uInk, dark ? [0.93, 0.90, 0.84] : [0.17, 0.23, 0.19]);
        };
        applyInk();
        gl.uniform3fv(uPaper, [0.98, 0.98, 0.96]);

        const dpr = typeof window !== "undefined" ? window.devicePixelRatio || 1 : 1;
        const scale = Math.min(dpr, 2) * 0.75;

        const resize = () => {
          const w = Math.max(1, Math.round(window.innerWidth * scale));
          const h = Math.max(1, Math.round(window.innerHeight * scale));
          if (canvas.width !== w || canvas.height !== h) {
            canvas.width = w;
            canvas.height = h;
            gl.viewport(0, 0, w, h);
            gl.uniform2f(uRes, w, h);
          }
        };

        const mouse = { x: -1e4, y: -1e4, tx: -1e4, ty: -1e4 };

        const onPointerMove = (e) => {
          if (!interactive) return;
          mouse.tx = e.clientX * scale;
          mouse.ty = (window.innerHeight - e.clientY) * scale;
          if (mouse.x < -1e3) {
            mouse.x = mouse.tx;
            mouse.y = mouse.ty;
          }
        };

        const onPointerLeave = () => {
          mouse.tx = -1e4;
          mouse.ty = -1e4;
        };

        window.addEventListener("pointermove", onPointerMove, { passive: true });
        document.documentElement.addEventListener("pointerleave", onPointerLeave);

        const reducedQuery = typeof window.matchMedia === "function"
          ? window.matchMedia("(prefers-reduced-motion: reduce)")
          : { matches: false };
        let t = 17;
        let last = performance.now();
        let raf = 0;

        const draw = () => {
          mouse.x += (mouse.tx - mouse.x) * 0.06;
          mouse.y += (mouse.ty - mouse.y) * 0.06;
          gl.uniform1f(uTime, t);
          gl.uniform2f(uMouse, mouse.x, mouse.y);
          gl.drawArrays(gl.TRIANGLES, 0, 3);
        };

        const loop = (now) => {
          raf = requestAnimationFrame(loop);
          t += Math.min(0.05, (now - last) / 1000) * speed;
          last = now;
          draw();
        };

        const start = () => {
          stop();
          last = performance.now();
          if (reducedQuery.matches) draw();
          else if (!document.hidden) raf = requestAnimationFrame(loop);
        };

        const stop = () => {
          if (raf) {
            cancelAnimationFrame(raf);
            raf = 0;
          }
        };

        const applyInkAndDraw = () => {
          applyInk();
          if (reducedQuery.matches) draw();
        };
        document.addEventListener("mango-connect-theme-change", applyInkAndDraw);

        const onVisibility = () => {
          if (document.hidden) stop();
          else start();
        };

        const onResize = () => {
          resize();
          if (reducedQuery.matches) draw();
        };

        window.addEventListener("resize", onResize);
        document.addEventListener("visibilitychange", onVisibility);

        resize();
        start();

        this._cleanup = () => {
          stop();
          document.removeEventListener("mango-connect-theme-change", applyInkAndDraw);
          window.removeEventListener("pointermove", onPointerMove);
          document.documentElement.removeEventListener("pointerleave", onPointerLeave);
          window.removeEventListener("resize", onResize);
          document.removeEventListener("visibilitychange", onVisibility);

          if (buf) gl.deleteBuffer(buf);
          if (prog) {
            if (vs) gl.deleteShader(vs);
            if (fs) gl.deleteShader(fs);
            gl.deleteProgram(prog);
          }
        };
      } catch {
        // Fallback when WebGL is unavailable
      }
    }
  }

  if (typeof customElements !== "undefined" && !customElements.get("fluid-contour-backdrop")) {
    customElements.define("fluid-contour-backdrop", FluidContourBackdrop);
  }
})();
  </script>"""

_APP_JS = """  <script>
  (function(){
    var d=document.querySelector('.mobile-drawer');
    var open=document.getElementById('mobile-menu-button');
    function close(restore){if(d){d.removeAttribute('open');if(open){open.setAttribute('aria-expanded','false');if(restore)open.focus();}}}
    if(open&&d)open.addEventListener('click',function(){d.setAttribute('open','');open.setAttribute('aria-expanded','true');
      var f=d.querySelector('.side-nav-button');if(f)f.focus();});
    if(d)d.addEventListener('toggle',function(){if(open)open.setAttribute('aria-expanded',d.open?'true':'false');});
    document.querySelectorAll('.drawer-close').forEach(function(b){b.addEventListener('click',function(){close(true);});});
    document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d&&d.open)close(true);});
    if(d)d.addEventListener('click',function(e){if(e.target.closest('a'))close(false);});
    if(window.matchMedia){var mq=window.matchMedia('(min-width:901px)');
      var onMq=function(ev){if(ev.matches)close(false);};
      if(mq.addEventListener)mq.addEventListener('change',onMq);else if(mq.addListener)mq.addListener(onMq);}
  })();
  </script>"""
