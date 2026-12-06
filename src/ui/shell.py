"""Shared SSR layout shell, navigation chrome, badges, and formatting helpers."""

from __future__ import annotations

import base64
import html
import itertools
import json
import time
from typing import Any, Dict, List, Tuple
from urllib.parse import quote

from share_constants import public_host as _public_host_default
from ui.icons import icon
from ui.qr import qr_svg
from ui.scripts import _APP_JS, _BACKDROP_JS, _COMPONENTS_JS, _THEME_HEAD, _THEME_TOGGLE
from ui.styles import _CSS

VISIBLE_BRAND = 'mango-connect'
_BRAND_MARK = '/brand/mango-connect-mark.png'
_QR_SEQ = itertools.count(1)


def public_host() -> str:
    """Public base URL, read lazily so tests can override SHARE_PUBLIC_HOST."""
    return _public_host_default()


def _esc(v: Any) -> str:
    return html.escape(str(v if v is not None else ''), quote=True)


def _brand() -> str:
    return (f'<a class="brand" href="/"><img class="brand-mark" src="{_BRAND_MARK}" '
            f'alt="" width="30" height="30"><span>{VISIBLE_BRAND}</span></a>')


def _page_head(title: str, *, eyebrow: str = '', eyebrow_icon: str = '',
               lede: str = '', actions: str = '', title_html: str = '') -> str:
    eb = (f'<p class="eyebrow">{icon(eyebrow_icon, 14) if eyebrow_icon else ""}'
          f'{_esc(eyebrow)}</p>') if eyebrow else ''
    ld = f'<p class="lede">{lede}</p>' if lede else ''
    act = f'<div class="page-actions">{actions}</div>' if actions else ''
    return (f'<header class="page-head"><div>{eb}<h1>{title_html or _esc(title)}</h1>{ld}</div>'
            f'{act}</header>')


_NOTICE_ICON = {'ok': 'check-circle', 'warn': 'alert-triangle', 'bad': 'circle-x'}


def _notice(kind: str, text_html: str, icon_name: str = '') -> str:
    role = 'status' if kind == 'ok' else 'alert'
    return (f'<div class="notice notice-{kind}" role="{role}">'
            f'{icon(icon_name or _NOTICE_ICON.get(kind, "alert-triangle"), 16)}'
            f'<div>{text_html}</div></div>')


def _flash(msg: str, err: str) -> str:
    out = ''
    if msg:
        out += _notice('ok', _esc(msg))
    if err:
        out += _notice('bad', _esc(err))
    return out


def _stat(label: str, value_html: str, *, icon_name: str = '', note: str = '',
          extra: str = '', icon: str = '') -> str:
    ic_name = icon_name or icon
    ic = globals()['icon'](ic_name, 14) if ic_name else ''
    nt = f'<p class="stat-note">{note}</p>' if note else ''
    return (f'<div class="stat"><p class="stat-label">{ic}{_esc(label)}</p>'
            f'<p class="stat-value">{value_html}</p>{nt}{extra}</div>')


def _counter(n: int, suffix: str = '') -> str:
    s = f' suffix="{_esc(suffix)}"' if suffix else ''
    return f'<animated-counter target="{int(n)}"{s}>{int(n)}{_esc(suffix)}</animated-counter>'


def _meter(pct: float) -> str:
    cls = 'meter is-over' if pct >= 100 else ('meter is-high' if pct >= 85 else 'meter')
    return f'<div class="{cls}" role="presentation"><span style="width:{pct:.1f}%"></span></div>'


def usage_summary(user: Dict[str, Any], fmt_bytes_fn) -> Tuple[str, str, str, str]:
    """Return (plain_text, value_html, note_text, meter_html) for a user's quota."""
    quota = int((user or {}).get('quota_bytes') or 0)
    used = int((user or {}).get('used_bytes') or 0)
    if quota > 0:
        pct = min(100.0, used / quota * 100)
        plain = f'{fmt_bytes_fn(used)} / {fmt_bytes_fn(quota)}'
        value_html = f'{_esc(fmt_bytes_fn(used))}<small>/ {_esc(fmt_bytes_fn(quota))}</small>'
        note = f'本期剩余 {_esc(fmt_bytes_fn(max(0, quota - used)))} · 已用 {pct:.0f}%'
        meter = _meter(pct)
    else:
        plain = f'{fmt_bytes_fn(used)} / 不限量'
        value_html = f'{_esc(fmt_bytes_fn(used))}<small>不限量</small>'
        note = '本期累计用量'
        meter = ''
    return plain, value_html, note, meter


def _with_fmt(url: str, fmt: str) -> str:
    return f'{url}{"&" if "?" in url else "?"}fmt={fmt}'


def _deep_link_map(url: str) -> Dict[str, str]:
    enc = quote(url, safe='')
    surge = quote(_with_fmt(url, 'surge'), safe='')
    singbox = quote(_with_fmt(url, 'singbox'), safe='')
    qx = 'quantumult-x:///add-resource?remote-resource=' + quote(
        json.dumps({'server_remote': [f'{_with_fmt(url, "qx")}, tag={VISIBLE_BRAND}']},
                   separators=(',', ':'), ensure_ascii=False), safe='')
    rocket = base64.b64encode(url.encode('utf-8')).decode('ascii')
    return {
        'clash': f'clash://install-config?url={enc}',
        'singbox': f'sing-box://import-remote-profile?url={singbox}#{quote(VISIBLE_BRAND)}',
        'stash': f'stash://install-config?url={enc}',
        'shadowrocket': f'sub://{rocket}#{quote(VISIBLE_BRAND)}',
        'surge': f'surge:///install-config?url={surge}',
        'qx': qx,
    }


def _client_links(url: str) -> List[Tuple[str, str]]:
    """Deep links per client."""
    links = _deep_link_map(url)
    return [
        ('Clash / Mihomo', links['clash']),
        ('Sing-Box', links['singbox']),
        ('Stash', links['stash']),
        ('Shadowrocket', links['shadowrocket']),
        ('Surge', links['surge']),
        ('Quantumult X', links['qx']),
    ]


def _client_tiles(url: str) -> str:
    return '<div class="client-tiles deep-links">' + ''.join(
        f'<a class="client-tile" href="{_esc(href)}"><span>{_esc(name)}</span>'
        f'{icon("external-link", 15)}</a>' for name, href in _client_links(url)) + '</div>'


def _qr_targets(url: str) -> List[Tuple[str, str, str, str]]:
    """Scannable QR payloads: generic URL first, followed by client deep links."""
    links = _deep_link_map(url)
    return [
        ('raw', '通用订阅', url, '适合 Clash / FlClash / Mihomo / Stash 等客户端内扫码导入'),
        ('shadowrocket', 'Shadowrocket', links['shadowrocket'], '小火箭内扫码或相机直达订阅导入'),
        ('clash', 'Clash 唤起', links['clash'], '手机系统相机扫码直接唤起 Clash / Stash / Mihomo'),
        ('singbox', 'Sing-Box', links['singbox'], 'Sing-Box 客户端或相机扫码导入（JSON 格式）'),
        ('surge', 'Surge', links['surge'], 'Surge 客户端或相机扫码导入（CONF 格式）'),
        ('qx', 'Quantumult X', links['qx'], 'Quantumult X 扫码导入远程配置'),
        ('uri', 'v2rayNG', _with_fmt(url, 'uri'), 'v2rayNG / v2rayN 扫码导入（URI 列表，不含中继链节点）'),
    ]


def _qr_import_block(url: str) -> str:
    """Render tabbed inline SVG QR code block for importing a subscription URL."""
    if not url:
        return ''
    uid = f'qr-{next(_QR_SEQ)}'
    tabs: List[str] = []
    panels: List[str] = []
    first_desc = ''
    for key, label, payload, desc in _qr_targets(url):
        try:
            svg = qr_svg(payload, label=f'{label}订阅二维码')
        except ValueError:
            continue
        idx = len(tabs)
        if idx == 0:
            first_desc = desc
        active_cls = 'chip is-active' if idx == 0 else 'chip'
        sel = 'true' if idx == 0 else 'false'
        tabindex = '0' if idx == 0 else '-1'
        hidden_attr = '' if idx == 0 else ' hidden'
        tid = f'{uid}-t-{key}'
        pid = f'{uid}-p-{key}'
        tabs.append(
            f'<button type="button" id="{tid}" class="{active_cls}" role="tab" '
            f'aria-selected="{sel}" aria-controls="{pid}" tabindex="{tabindex}" '
            f'data-qr-tab="{key}" data-qr-desc="{_esc(desc)}" '
            f'data-qr-payload="{_esc(payload)}">{_esc(label)}</button>'
        )
        panels.append(
            f'<div id="{pid}" class="qr-panel" role="tabpanel" '
            f'aria-labelledby="{tid}" tabindex="0" data-qr-panel="{key}"{hidden_attr}>'
            f'{svg}</div>'
        )
    if not tabs:
        return ''
    return (
        '<div class="qr-box" data-qr-box>'
        f'<div class="qr-head"><p class="section-title">{icon("qrcode", 14)}扫码导入订阅</p></div>'
        f'<div class="chip-row qr-tabs" role="tablist" aria-label="选择扫码导入格式">{"".join(tabs)}</div>'
        f'<div class="qr-stage"><div class="qr-frame">{"".join(panels)}</div>'
        f'<p class="faint qr-caption" data-qr-caption>{_esc(first_desc)}</p>'
        f'<div class="qr-actions"><button type="button" class="btn btn-sm" data-qr-copy '
        f'data-copy-toast="扫码链接已复制">{icon("copy", 13)}<span class="btn-label">复制当前链接</span></button></div>'
        '</div>'
        '</div>'
    )


def _sidebar(active: str, role: str, logout_csrf: str) -> str:
    """Site navigation, role-aware."""
    authed = role in ('user', 'admin')

    def item(href: str, icon_name: str, label: str, key: str) -> str:
        cur_attr = ' aria-current="page"' if active == key else ''
        return (f'<li class="side-nav-item"><a class="side-nav-button"{cur_attr} '
                f'href="{_esc(href)}">{icon(icon_name, 17)}<span>{_esc(label)}</span></a></li>')

    site = item('/', 'home', '首页', 'home')
    if authed:
        site += item('/dashboard', 'user', '用户中心', 'dashboard')
        site += item('/nodes', 'activity', '节点列表', 'nodes')
        site += item('/clients', 'download', '客户端下载', 'clients')
        site += item('/docs', 'file-text', '技术文档', 'docs')
    else:
        site += item('/login', 'login', '登录', 'login')
    groups = f'<p class="side-nav-heading">站点</p><ul class="side-nav-group">{site}</ul>'
    if role == 'admin':
        adm = item('/admin', 'users', '用户管理', 'admin')
        adm += item('/admin/audit', 'history', '审计流水', 'audit')
        groups += f'<p class="side-nav-heading">管理</p><ul class="side-nav-group">{adm}</ul>'

    caption = ('受邀制节点订阅。未获取链接？联系分享者。' if not authed
               else '受邀用户专用。节点与规则与站长自用配置保持一致。')
    logout = ''
    if authed:
        logout = f"""
    <form method="post" action="/logout">
      <input type="hidden" name="csrf" value="{_esc(logout_csrf)}">
      <button type="submit" class="side-nav-button">{icon('logout', 17)}<span>退出登录</span></button>
    </form>"""
    return f"""
  {_brand()}
  <div class="sidebar-status"><status-indicator status="online" label="服务在线"></status-indicator></div>
  <nav aria-label="站点导航">{groups}</nav>
  <div class="sidebar-bottom">
    <p class="service-caption">{_esc(caption)}</p>
    {_THEME_TOGGLE}{logout}
  </div>"""


def _head(title: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN" data-theme="auto">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f6f3ec">
<meta name="color-scheme" content="light dark">
<link rel="icon" type="image/png" sizes="192x192" href="{_BRAND_MARK}">
<title>{_esc(title)}</title>
{_THEME_HEAD}
<style>{_CSS}</style>
</head>"""


def _shell(title: str, body: str, *, narrow: bool = False,
           app: bool = False, active: str = '', role: str = 'user',
           logout_csrf: str = '', extra_js: str = '') -> str:
    if narrow:
        return f"""{_head(title)}
<body>
<fluid-contour-backdrop class="contour-backdrop" speed="0.012" interactive="false"></fluid-contour-backdrop>
<div class="auth-wrap">
  <header class="auth-top">{_brand()}</header>
  <main class="auth-main">
{body}
  </main>
  <footer class="auth-foot">{VISIBLE_BRAND} · 受邀订阅 · 未授权访问将被拒绝</footer>
</div>
<toast-stack></toast-stack>
{_COMPONENTS_JS}
{_BACKDROP_JS}
{extra_js}
</body></html>"""
    sidebar = _sidebar(active, role, logout_csrf)
    return f"""{_head(title)}
<body>
<fluid-contour-backdrop class="contour-backdrop" speed="0.012" interactive="false"></fluid-contour-backdrop>
<details class="mobile-drawer">
  <summary class="mobile-drawer-summary" aria-label="关闭侧栏遮罩"></summary>
  <div class="mobile-drawer-panel">
    <div class="mobile-drawer-top">
      <span class="faint">导航</span>
      <button type="button" class="drawer-close" aria-label="关闭侧栏">{icon('x', 16)}</button>
    </div>
    {sidebar}
  </div>
</details>
<div class="app-layout">
  <aside class="sidebar" aria-label="{VISIBLE_BRAND} 侧栏导航">
  {sidebar}
  </aside>
  <div class="content-column">
    <header class="mobile-bar">
      {_brand()}
      <button type="button" class="mobile-menu-button" id="mobile-menu-button" aria-label="打开侧栏菜单" aria-expanded="false">{icon('menu', 16)}菜单</button>
    </header>
    <main class="content-inner">
{body}
    </main>
  </div>
</div>
<toast-stack></toast-stack>
{_COMPONENTS_JS}
{_BACKDROP_JS}
{_APP_JS}
{extra_js}
</body></html>"""


def _fmt_date(ts: int) -> str:
    return time.strftime('%Y-%m-%d', time.localtime(ts)) if ts else '—'


def _fmt_ts(ts: int) -> str:
    return time.strftime('%Y-%m-%d %H:%M', time.localtime(ts)) if ts else '—'


def _status_banner(reason: str) -> str:
    texts = {
        'disabled': ('bad', '账号已被停用，订阅已停止服务。请联系分享者。'),
        'expired': ('bad', '账号已到期，订阅已停止服务。续期请联系分享者。'),
        'quota_exceeded': ('warn', '本期流量已用完，订阅已暂停。等待下个周期自动恢复，或联系分享者调整配额。'),
    }
    kind, text = texts.get(reason, ('warn', f'服务受限：{_esc(reason)}'))
    return _notice(kind, text)


def _next_reset(reset_day: int) -> str:
    t = time.localtime()
    if t.tm_mday < reset_day:
        ny, nm = t.tm_year, t.tm_mon
    else:
        nm = t.tm_mon + 1
        ny = t.tm_year + (1 if nm > 12 else 0)
        nm = 1 if nm > 12 else nm
    return _fmt_date(int(time.mktime((ny, nm, reset_day, 0, 0, 0, 0, 0, -1))))
