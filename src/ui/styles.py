"""Paper-and-ink design tokens and CSS for all SSR pages."""

from __future__ import annotations

_DARK_TOKENS = (
    'color-scheme:dark;--paper:#171614;--paper-2:#1e1c19;--raised:#22201c;--sunken:#12110f;'
    '--ink:#f1ece3;--ink-2:#c3bbae;--ink-3:#8e877c;--line:#34302a;--line-2:#4a443b;'
    '--accent:#f08a4b;--accent-ink:#ffb27e;--accent-wash:#3a2417;--accent-fg:#1a120c;'
    '--ok:#7fd39a;--ok-wash:#17301f;--warn:#f2bf5e;--warn-wash:#352a14;'
    '--bad:#f38b82;--bad-wash:#3a1b18;--shadow:0 1px 0 rgba(0,0,0,.35),0 18px 40px -18px rgba(0,0,0,.6)'
)

_CSS = """
:root{color-scheme:light;--paper:#f6f3ec;--paper-2:#efeadf;--raised:#fffdf8;--sunken:#ece7db;
--ink:#1f1d1a;--ink-2:#5f5950;--ink-3:#8d867a;--line:#e1dacd;--line-2:#cdc4b5;
--accent:#c2410c;--accent-ink:#9a3412;--accent-wash:#fbe9dc;--accent-fg:#fff;
--ok:#1f7a3d;--ok-wash:#e5f3e8;--warn:#8a5a0b;--warn-wash:#faf0d7;--bad:#b42318;--bad-wash:#fbe6e3;
--shadow:0 1px 0 rgba(60,48,30,.04),0 16px 36px -20px rgba(60,48,30,.28);
--r-sm:8px;--r:12px;--r-lg:18px;
--sans:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
--serif:"Iowan Old Style","Palatino Linotype","Songti SC","Noto Serif SC","Source Han Serif SC",Georgia,serif;
--mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace}
:root[data-resolved-theme="dark"]{__DARK__}
@media (prefers-color-scheme:dark){:root:not([data-resolved-theme]){__DARK__}}
*,*::before,*::after{box-sizing:border-box}
*{margin:0}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%}
body{background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:14px;line-height:1.55;-webkit-font-smoothing:antialiased;min-height:100vh}
a{color:var(--accent-ink);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:6px}
svg{flex:none;display:block}
code,.mono{font-family:var(--mono);font-size:12.5px}
code{background:var(--sunken);border-radius:6px;padding:1px 6px;word-break:break-all}
.tabular{font-variant-numeric:tabular-nums}
.visually-hidden{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}

/* ---- brand ---- */
.brand{display:inline-flex;align-items:center;gap:10px;color:var(--ink);font-weight:720;font-size:14px;letter-spacing:-.02em}
.brand:hover{text-decoration:none}
.brand img{width:30px;height:30px;object-fit:contain}

/* ---- app shell ---- */
.contour-backdrop{display:block;position:fixed;inset:0;z-index:0;pointer-events:none;opacity:.11;mix-blend-mode:multiply}
.contour-backdrop canvas{position:fixed;inset:0;width:100%;height:100%;pointer-events:none}
:root[data-resolved-theme="dark"] .contour-backdrop{opacity:.08;mix-blend-mode:screen}
.app-layout{position:relative;z-index:1;display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
.sidebar{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;gap:22px;padding:24px 14px 18px;border-right:1px solid var(--line);background:color-mix(in srgb,var(--paper) 88%,transparent);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);overflow-y:auto}
.sidebar>.brand{padding:0 8px}
.sidebar-status{padding:0 8px}
.side-nav-heading{margin:0 10px 6px;color:var(--ink-3);font-size:11px;font-weight:650;letter-spacing:.08em}
.side-nav-group{margin:0;padding:0;list-style:none;display:grid;gap:2px}
.side-nav-group+.side-nav-heading{margin-top:18px}
.side-nav-button{display:flex;width:100%;align-items:center;gap:10px;padding:8px 10px;border:0;border-radius:var(--r-sm);background:transparent;color:var(--ink-2);font:inherit;font-size:13.5px;font-weight:560;text-align:left;cursor:pointer;transition:background .15s,color .15s}
.side-nav-button svg{color:var(--ink-3)}
.side-nav-button:hover{background:var(--paper-2);color:var(--ink);text-decoration:none}
.side-nav-button[aria-current="page"]{background:var(--raised);color:var(--ink);box-shadow:inset 3px 0 0 var(--accent),0 1px 2px rgba(0,0,0,.04)}
.side-nav-button[aria-current="page"] svg{color:var(--accent)}
.sidebar-bottom{margin-top:auto;display:grid;gap:12px;padding:16px 8px 0;border-top:1px solid var(--line)}
.service-caption{color:var(--ink-3);font-size:12px;line-height:1.6}
.sidebar-bottom form .side-nav-button{padding-left:2px}
.content-column{min-width:0;padding:40px clamp(20px,4vw,56px) 96px}
.content-inner{max-width:1080px;margin:0 auto}
.mobile-bar,.mobile-drawer{display:none}
.mobile-drawer-summary{display:none}
.mobile-drawer-panel{position:relative;z-index:1;width:min(300px,86vw);height:100%;display:flex;flex-direction:column;gap:22px;padding:20px 16px;background:var(--paper);box-shadow:var(--shadow);overflow-y:auto;animation:drawer-in .2s ease-out}
@keyframes drawer-in{from{transform:translateX(-14px);opacity:.4}to{transform:none;opacity:1}}
.mobile-drawer-top{display:flex;align-items:center;justify-content:space-between}
.drawer-close,.mobile-menu-button{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:36px;padding:0 10px;border:1px solid var(--line);border-radius:var(--r-sm);background:var(--raised);color:var(--ink);font:inherit;font-size:13px;font-weight:600;cursor:pointer}
@media (max-width:900px){
  .app-layout{grid-template-columns:minmax(0,1fr)}
  .sidebar{display:none}
  .content-column{padding:14px 16px 72px}
  .mobile-bar{display:flex;align-items:center;justify-content:space-between;padding:2px 0 20px}
  .mobile-drawer[open]{position:fixed;inset:0;z-index:60;display:block;background:rgba(18,16,13,.42)}
  .mobile-drawer[open] .mobile-drawer-summary{position:absolute;inset:0;display:block;list-style:none}
  .mobile-drawer-summary::-webkit-details-marker{display:none}
}

/* ---- page head ---- */
.page-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px 24px;flex-wrap:wrap;margin-bottom:26px}
.eyebrow{display:inline-flex;align-items:center;gap:6px;color:var(--ink-3);font-size:12px;font-weight:600;letter-spacing:.06em;margin-bottom:8px}
h1,.display{font-family:var(--serif);font-weight:600;letter-spacing:-.01em;color:var(--ink)}
h1{font-size:clamp(26px,3.2vw,34px);line-height:1.15}
h2{font-size:15px;font-weight:680;letter-spacing:-.005em}
h3{font-size:13.5px;font-weight:650}
.lede{color:var(--ink-2);font-size:14px;margin-top:8px;max-width:62ch}
.page-actions{display:flex;gap:8px;flex-wrap:wrap}
.muted{color:var(--ink-2)}
.faint{color:var(--ink-3);font-size:12.5px}

/* ---- surfaces ---- */
.panel{background:var(--raised);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.panel-body{padding:22px 24px}
.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:18px 24px;border-bottom:1px solid var(--line)}
.panel-head h2{display:flex;align-items:center;gap:8px}
.panel-head h2 svg{color:var(--accent)}
.panel+.panel,.stack>*+*{margin-top:16px}
.section{padding:20px 24px}
.section+.section{border-top:1px solid var(--line)}
.section-title{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:650;color:var(--ink);margin-bottom:4px}
.section-title svg{color:var(--ink-3)}
.grid-2{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:16px;align-items:start}
.grid-2>.panel+.panel{margin-top:0}
@media (max-width:1100px){.grid-2{grid-template-columns:minmax(0,1fr)}.grid-2>.panel+.panel{margin-top:0}}

/* ---- stats ---- */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:12px;margin-bottom:16px}
.stat{background:var(--raised);border:1px solid var(--line);border-radius:var(--r);padding:16px 18px}
.stat-label{display:flex;align-items:center;gap:6px;color:var(--ink-3);font-size:12px;font-weight:600}
.stat-value{font-family:var(--serif);font-size:26px;line-height:1.2;font-weight:600;margin-top:8px;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.stat-value small{font-family:var(--sans);font-size:13px;font-weight:500;color:var(--ink-2);margin-left:4px}
.stat-note{color:var(--ink-3);font-size:12px;margin-top:4px}
.meter{height:6px;border-radius:99px;background:var(--sunken);overflow:hidden;margin-top:10px}
.meter>span{display:block;height:100%;border-radius:inherit;background:var(--accent);transition:width .6s ease}
.meter.is-over>span{background:var(--bad)}
.meter.is-high>span{background:var(--warn)}

/* ---- usage detail page ---- */
.usage-chart{display:flex;align-items:flex-end;gap:6px;height:160px;padding-top:8px;min-width:0}
.usage-chart-scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
.usage-bar-col{flex:1 0 28px;min-width:28px;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:2px;height:100%;position:relative}
.usage-bar-track{flex:1;min-height:0;width:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:2px}
.usage-bar-up,.usage-bar-down{width:100%;max-width:26px;border-radius:3px 3px 0 0;min-height:0}
.usage-bar-up{background:var(--accent)}
.usage-bar-down{background:var(--accent-wash);border:1px solid var(--line-2);border-bottom:0}
.usage-bar-label{flex:none;font-size:10px;color:var(--ink-3);white-space:nowrap}
.usage-legend{display:inline-block;width:10px;height:10px;border-radius:2px;vertical-align:-1px}
.usage-legend-up{background:var(--accent)}
.usage-legend-down{background:var(--accent-wash);border:1px solid var(--line-2)}
.usage-table{width:100%;border-collapse:collapse;font-size:13px}
.usage-table th{text-align:left;color:var(--ink-3);font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line-2)}
.usage-table td{padding:8px 10px;border-bottom:1px solid var(--line);word-break:break-all}
.usage-table .num{text-align:right;font-variant-numeric:tabular-nums}
.usage-table .strong{font-weight:600}
.chip.usage-chip-active{border-color:var(--accent);color:var(--accent)}
@media (max-width:640px){.usage-table th:nth-child(2),.usage-table td:nth-child(2){display:none}}

/* ---- buttons & inputs ---- */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:7px;height:36px;padding:0 14px;border-radius:var(--r-sm);border:1px solid var(--line-2);background:var(--raised);color:var(--ink);font:inherit;font-size:13px;font-weight:600;white-space:nowrap;cursor:pointer;transition:background .15s,border-color .15s,transform .05s}
.btn:hover{background:var(--paper-2);text-decoration:none}
.btn:active{transform:translateY(1px)}
.btn:disabled{opacity:.55;cursor:not-allowed}
.btn-primary{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.btn-primary:hover{background:color-mix(in srgb,var(--ink) 86%,var(--accent))}
.btn-accent{background:var(--accent);border-color:var(--accent);color:var(--accent-fg)}
.btn-accent:hover{background:var(--accent-ink);border-color:var(--accent-ink)}
.btn-ghost{border-color:transparent;background:transparent;color:var(--ink-2)}
.btn-ghost:hover{background:var(--paper-2);color:var(--ink)}
.btn-danger{border-color:color-mix(in srgb,var(--bad) 35%,var(--line));color:var(--bad);background:var(--raised)}
.btn-danger:hover{background:var(--bad-wash)}
.btn-sm{height:30px;padding:0 10px;font-size:12.5px}
.btn-block{width:100%}
.field{display:grid;gap:6px}
.field+.field{margin-top:14px}
.label{font-size:12.5px;font-weight:600;color:var(--ink-2)}
.hint{font-size:12px;color:var(--ink-3)}
.input,input[type=text],input[type=password],input[type=number],input[type=search],select{width:100%;height:38px;padding:0 12px;border:1px solid var(--line-2);border-radius:var(--r-sm);background:var(--paper);color:var(--ink);font:inherit;font-size:14px;transition:border-color .15s,box-shadow .15s}
select{padding-right:28px}
input:focus,select:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent) 22%,transparent)}
.input-icon{position:relative}
.input-icon svg{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--ink-3);pointer-events:none}
.input-icon input{padding-left:34px}
.form-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px}
.form-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:18px}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.toolbar .input-icon{flex:1;min-width:200px}
.copy-field{display:flex;gap:8px;align-items:stretch}
.copy-field input{flex:1;min-width:0;font-family:var(--mono);font-size:12.5px;height:42px;background:var(--sunken)}
.copy-field .btn{height:42px}
@media (max-width:560px){.copy-field{flex-direction:column}.copy-field input{flex:none;width:100%}}

/* ---- notices ---- */
.notice{display:flex;gap:10px;align-items:flex-start;border-radius:var(--r);padding:12px 14px;font-size:13.5px;line-height:1.6;margin-bottom:14px;border:1px solid transparent}
.notice svg{margin-top:2px}
.notice-ok{background:var(--ok-wash);color:var(--ok);border-color:color-mix(in srgb,var(--ok) 18%,transparent)}
.notice-warn{background:var(--warn-wash);color:var(--warn);border-color:color-mix(in srgb,var(--warn) 20%,transparent)}
.notice-bad{background:var(--bad-wash);color:var(--bad);border-color:color-mix(in srgb,var(--bad) 18%,transparent)}
.notice b,.notice strong{font-weight:700}

/* ---- pills / badges ---- */
.pill{display:inline-flex;align-items:center;gap:5px;height:22px;padding:0 9px;border-radius:99px;font-size:11.5px;font-weight:650;white-space:nowrap}
.pill::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.pill-ok{background:var(--ok-wash);color:var(--ok)}
.pill-off{background:var(--bad-wash);color:var(--bad)}
.pill-warn{background:var(--warn-wash);color:var(--warn)}
.pill-plain{background:var(--sunken);color:var(--ink-2)}
.pill-plain::before{display:none}
.type-badge{display:inline-flex;align-items:center;height:20px;padding:0 7px;border-radius:6px;background:var(--sunken);color:var(--ink-2);font-family:var(--mono);font-size:11px;font-weight:600;text-transform:lowercase}

/* status-indicator (awesome-ui StatusIndicator, local tokens) */
.status-pill{display:inline-flex;align-items:center;gap:7px;height:26px;padding:0 10px;border-radius:99px;font-size:12px;font-weight:650}
.status-ok{background:var(--ok-wash);color:var(--ok)}
.status-warn{background:var(--warn-wash);color:var(--warn)}
.status-bad{background:var(--bad-wash);color:var(--bad)}
.status-dot{position:relative;display:inline-flex;width:7px;height:7px}
.status-core{position:relative;width:7px;height:7px;border-radius:50%;background:currentColor}
.status-ping{position:absolute;inset:0;border-radius:50%;background:currentColor;opacity:.5;animation:ping 1.8s cubic-bezier(0,0,.2,1) infinite}
.status-ms{font-family:var(--mono);font-size:10.5px;opacity:.75}
@keyframes ping{75%,100%{transform:scale(2.4);opacity:0}}
@media (prefers-reduced-motion:reduce){.status-ping{animation:none}.mobile-drawer-panel{animation:none}}

/* theme-toggle (awesome-ui ThemeToggle, local tokens) */
.theme-toggle{display:inline-flex;gap:2px;padding:3px;border-radius:10px;background:var(--sunken)}
.theme-toggle button{display:grid;place-items:center;width:30px;height:26px;border:0;border-radius:7px;background:transparent;color:var(--ink-3);cursor:pointer}
.theme-toggle button:hover{color:var(--ink)}
.theme-toggle button.is-active{background:var(--raised);color:var(--ink);box-shadow:0 1px 2px rgba(0,0,0,.08)}

/* toast-stack (awesome-ui ToastStack, local tokens) */
toast-stack{position:fixed;right:16px;bottom:16px;z-index:80;display:flex;flex-direction:column;gap:8px;width:min(320px,calc(100vw - 32px))}
.toast{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:var(--r);background:var(--ink);color:var(--paper);font-size:13px;box-shadow:var(--shadow);animation:toast-in .18s ease-out}
.toast-msg{flex:1;min-width:0}
.toast-success .toast-icon{color:var(--ok)}
.toast-error .toast-icon{color:var(--bad)}
.toast-warning .toast-icon{color:var(--warn)}
.toast-x{display:grid;place-items:center;border:0;background:transparent;color:inherit;opacity:.6;cursor:pointer;padding:2px}
.toast-x:hover{opacity:1}
@keyframes toast-in{from{transform:translateY(6px);opacity:0}to{transform:none;opacity:1}}

/* ---- landing ---- */
.hero{padding:clamp(16px,5vw,56px) 0 8px;max-width:820px}
.hero h1{font-size:clamp(34px,5.4vw,58px);line-height:1.08;letter-spacing:-.02em}
.hero h1 em{font-style:normal;color:var(--accent)}
.hero .lede{font-size:15.5px;margin-top:18px}
.hero-actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:28px}
.hero-actions .btn{height:42px;padding:0 18px;font-size:14px}
.figure-row{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;margin:44px 0 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.figure{padding:20px 4px}
.figure+.figure{border-left:1px solid var(--line);padding-left:22px}
.figure-num{font-family:var(--serif);font-size:clamp(30px,4vw,42px);font-weight:600;line-height:1;font-variant-numeric:tabular-nums}
.figure-cap{color:var(--ink-3);font-size:12.5px;margin-top:8px}
@media (max-width:560px){.figure-row{grid-template-columns:1fr}.figure+.figure{border-left:0;border-top:1px solid var(--line);padding-left:4px}}
.region-badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.region-badge{display:inline-flex;align-items:center;gap:8px;height:32px;padding:0 12px;border-radius:99px;background:var(--raised);border:1px solid var(--line);font-size:13px;font-weight:560}
.region-badge .count{color:var(--ink-3);font-size:12px;font-variant-numeric:tabular-nums}
.landing-block{margin-top:48px}
.landing-block>h2{font-family:var(--serif);font-size:20px;font-weight:600}
.flow{list-style:none;padding:0;margin:18px 0 0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;counter-reset:flow}
.flow li{counter-increment:flow;padding:18px;border-radius:var(--r);background:var(--raised);border:1px solid var(--line)}
.flow li::before{content:counter(flow,decimal-leading-zero);display:block;font-family:var(--mono);font-size:12px;color:var(--accent);margin-bottom:10px}
.flow strong{display:block;font-size:14px;margin-bottom:4px}
.client-list{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.client-list span{display:inline-flex;align-items:center;height:30px;padding:0 12px;border-radius:var(--r-sm);background:var(--sunken);color:var(--ink-2);font-size:13px;font-weight:560}

/* ---- dashboard ---- */
.identity{display:flex;align-items:center;gap:14px}
.avatar{display:grid;place-items:center;width:52px;height:52px;border-radius:14px;background:var(--accent-wash);color:var(--accent-ink);font-family:var(--serif);font-size:24px;font-weight:600;text-transform:uppercase;flex:none}
.avatar-sm{width:32px;height:32px;border-radius:9px;font-size:15px}
.meta-line{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px}
.primary-action{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:18px;border-radius:var(--r);background:var(--accent-wash)}
.primary-action strong{display:block;font-size:14px;color:var(--ink)}
.primary-action p{color:var(--ink-2);font-size:13px;margin-top:2px}
.client-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin-top:12px}
.client-tile{display:flex;align-items:center;justify-content:space-between;gap:8px;height:46px;padding:0 14px;border-radius:var(--r);border:1px solid var(--line);background:var(--paper);color:var(--ink);font-weight:600;font-size:13px;transition:border-color .15s,background .15s}
.client-tile svg{color:var(--ink-3);transition:transform .15s,color .15s}
.client-tile:hover{border-color:var(--accent);background:var(--raised);text-decoration:none}
.client-tile:hover svg{color:var(--accent);transform:translate(1px,-1px)}
.qr-box{margin-top:16px;padding-top:16px;border-top:1px solid var(--line)}
.qr-head{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
.qr-head .section-title{margin-bottom:0}
.qr-tabs{margin-top:10px}
.qr-stage{display:grid;justify-items:center;margin-top:14px}
.qr-frame{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:10px;display:inline-flex;box-shadow:0 1px 2px rgba(0,0,0,.04)}
.qr-panel{display:block}
.qr-code{width:clamp(196px,50vw,232px);max-width:100%;height:auto;display:block}
.qr-caption{text-align:center;margin-top:8px}
.qr-actions{display:flex;justify-content:center;margin-top:8px}
.client-app{padding:18px 24px}
.client-app+.client-app{border-top:1px solid var(--line)}
.client-app-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.client-app-head strong{font-size:15px}
.client-app-head .repo{margin-left:auto;display:inline-flex;align-items:center;gap:5px;color:var(--ink-3);font-size:12.5px}
.client-app>p{margin-top:6px;line-height:1.65}
.dl-rows{display:grid;gap:6px;margin-top:12px}
.dl-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px;padding:8px 10px 8px 14px;border:1px solid var(--line);border-radius:var(--r);background:var(--paper)}
.dl-label{flex:1 1 200px;min-width:0;font-size:13px;font-weight:600}
.dl-size{color:var(--ink-3);font-size:12.5px;font-variant-numeric:tabular-nums}
.sha-list{margin-top:10px}
.sha-list summary{cursor:pointer;color:var(--ink-3);font-size:12.5px}
.sha-list code{display:block;margin-top:6px;padding:6px 8px;border-radius:6px;background:var(--sunken);font-size:11.5px;overflow-wrap:anywhere}
@media (max-width:640px){.client-app{padding:16px 18px}}
.chip-row{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{display:inline-flex;align-items:center;gap:6px;height:30px;padding:0 11px;border-radius:99px;border:1px solid var(--line);background:var(--paper);color:var(--ink-2);font-size:12.5px;font-weight:600}
.chip:hover{color:var(--ink);border-color:var(--line-2);text-decoration:none}
.chip.is-active{background:var(--ink);color:var(--paper);border-color:var(--ink)}
button.chip{font:inherit;font-size:12.5px;font-weight:600;cursor:pointer}
.disclosure{border-top:1px solid var(--line)}
.disclosure summary{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:14px 24px;cursor:pointer;list-style:none;color:var(--ink-2);font-size:13px;font-weight:600}
.disclosure summary::-webkit-details-marker{display:none}
.disclosure summary svg{transition:transform .2s}
.disclosure[open] summary svg{transform:rotate(180deg)}
.disclosure-body{padding:0 24px 18px;color:var(--ink-2);font-size:13px;line-height:1.75}
.disclosure-body p+p{margin-top:8px}
.danger-zone{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.kv{display:grid;grid-template-columns:auto 1fr;gap:8px 16px;font-size:13px}
.kv dt{color:var(--ink-3)}
.kv dd{margin:0;font-variant-numeric:tabular-nums}

/* ---- nodes ---- */
.node-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}
.node-card{display:grid;gap:10px;padding:14px 16px;border-radius:var(--r);border:1px solid var(--line);background:var(--raised)}
.node-card.is-dead{opacity:.62}
.node-top{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.node-name{font-size:13.5px;font-weight:650;line-height:1.4;word-break:break-word}
.node-meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--ink-3)}
.latency{display:grid;gap:5px}
.latency-row{display:flex;justify-content:space-between;font-size:12px}
.latency .meter{margin-top:0;height:4px}
.delay-fast{color:var(--ok);font-weight:700}
.delay-mid{color:var(--warn);font-weight:700}
.delay-slow{color:var(--bad);font-weight:700}
.delay-dead{color:var(--ink-3)}
.meter.lat-fast>span{background:var(--ok)}
.meter.lat-mid>span{background:var(--warn)}
.meter.lat-slow>span{background:var(--bad)}
.empty{display:grid;justify-items:center;gap:8px;padding:44px 16px;text-align:center;color:var(--ink-3)}
.empty svg{color:var(--line-2)}
.empty strong{color:var(--ink-2);font-size:14px}

/* ---- docs ---- */
.docs-layout{display:grid;grid-template-columns:200px minmax(0,1fr);gap:28px;align-items:start}
.toc{position:sticky;top:28px;display:grid;gap:2px}
.toc-title{color:var(--ink-3);font-size:11.5px;font-weight:650;letter-spacing:.06em;margin:0 10px 6px}
.toc a{display:block;padding:6px 10px;border-radius:7px;color:var(--ink-2);font-size:13px}
.toc a:hover{background:var(--paper-2);color:var(--ink);text-decoration:none}
.endpoint{display:grid;grid-template-columns:minmax(180px,260px) minmax(0,1fr);gap:6px 20px;padding:14px 24px}
.endpoint+.endpoint{border-top:1px dashed var(--line)}
.endpoint code{align-self:start;justify-self:start;background:var(--sunken)}
.endpoint p{color:var(--ink-2);font-size:13px;line-height:1.7;overflow-wrap:anywhere}
@media (max-width:900px){.docs-layout{grid-template-columns:minmax(0,1fr)}.toc{display:none}}
@media (max-width:640px){.endpoint{grid-template-columns:minmax(0,1fr)}}

/* ---- tables ---- */
.table-wrap{overflow-x:auto;position:relative}
table{width:100%;border-collapse:collapse;font-size:13px}
th{position:sticky;top:0;text-align:left;color:var(--ink-3);font-size:11.5px;font-weight:650;letter-spacing:.04em;padding:10px 12px;border-bottom:1px solid var(--line);background:var(--raised);white-space:nowrap}
td{padding:12px;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover td{background:color-mix(in srgb,var(--paper-2) 55%,transparent)}
.user-cell{display:flex;gap:10px;align-items:flex-start;min-width:180px}
.user-cell strong{font-size:13.5px}
.user-sub{display:block;color:var(--ink-3);font-size:12px;word-break:break-all}
.row-actions{display:flex;gap:6px;align-items:center;min-width:300px}
.row-actions select{width:auto;height:32px;font-size:12.5px}
.row-actions input{width:110px;height:32px;font-size:12.5px}
.detail-cell{max-width:300px;word-break:break-all;color:var(--ink-3);font-family:var(--mono);font-size:11.5px}

/* ---- narrow (login) ---- */
.auth-wrap{position:relative;z-index:1;min-height:100vh;display:grid;grid-template-rows:auto 1fr auto;padding:22px clamp(16px,4vw,40px)}
.auth-top{display:flex;justify-content:space-between;align-items:center}
.auth-main{display:grid;place-items:center;padding:32px 0}
.auth-card{width:min(400px,100%)}
.auth-card h1{font-size:30px}
.auth-card .panel-body{padding:28px}
.auth-foot{text-align:center;color:var(--ink-3);font-size:12px}
footer.site-foot{margin-top:56px;padding-top:18px;border-top:1px solid var(--line);color:var(--ink-3);font-size:12px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media (max-width:640px){.panel-body,.section{padding:18px}.panel-head{padding:14px 18px}.disclosure summary{padding:14px 18px}.disclosure-body{padding:0 18px 16px}}
""".replace('__DARK__', _DARK_TOKENS)
