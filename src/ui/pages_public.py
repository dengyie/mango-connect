"""Public & reference SSR pages: login, landing, clients, docs."""

from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import clients
from ui.icons import icon
from ui.shell import (
    VISIBLE_BRAND,
    _counter,
    _esc,
    _fmt_ts,
    _notice,
    _page_head,
    _shell,
)

_CLIENTS = ('Clash / Mihomo', 'Sing-Box', 'Shadowrocket', 'Stash', 'Surge', 'Quantumult X')

_DOC_SECTIONS: Sequence[Tuple[str, str, Sequence[Tuple[str, str]]]] = (
    ('formats', '订阅端点与格式', (
        ('GET /sub/<token>', 'Clash / Mihomo YAML（默认）。full 模式无剔除时为网关客户端导出的字节级镜像，whitelist 或中继模式按策略裁剪。'),
        ('GET /sub/<token>?fmt=singbox', 'Sing-Box JSON（1.12+ 新版 schema：策略组、中继链 detour、规则集全量转换；vless/vmess/trojan/ss/anytls/tuic/hysteria2/http/socks5，mieru 无对应自动省略）。'),
        ('GET /sub/<token>?fmt=surge', 'Surge CONF（托管配置，策略组/中继 underlying-proxy/规则全量转换；ss/vmess/trojan/http/socks5/tuic/hysteria2，vless/anytls/mieru 无 Surge 对应自动省略）。'),
        ('GET /sub/<token>?fmt=qx', 'Quantumult X（server_local + 策略组 + filter_local 规则；ss/vmess/trojan/http/socks5，中继链与 reality 节点省略）。'),
        ('GET /sub/<token>?fmt=uri', 'URI 列表（v2rayN 风格 base64，vless/vmess/trojan/ss/hysteria2/tuic/anytls）。'),
    )),
    ('auth', '导出认证模型', (
        ('下载 /sub/download', '登录会话直接导出 yml/JSON，不需要订阅链接，文件名带用户名。'),
        ('签名导出 /sub/export?u&e&k&s', '用于兼容旧版令牌或按需签名导出——使用 HMAC(secret.key, export:uid:exp:token_id) 签名链接（自生成起 30 天有效）；重置订阅链接换 token_id 即全废，深链泄露可即时吊销。'),
        ('token /sub/<token>', '长期订阅凭据：支持在用户中心随时查看、复制与扫码导入（旧版随机令牌仅展示一次），重置即失效。'),
    )),
    ('align', '对齐机制（与 3x-ui）', (
        ('字节镜像', 'full 模式 /sub 输出 = gateway 客户端导出逐字节复制（mixed-port/tun/dns 与站长自用一致）；仅在节点池有死亡节点时去掉这些节点及其策略组成员。'),
        ('10 分钟对齐拉取', 'cron 触发 gateway /sub/clash 重生成（指纹不变秒回），面板改节点/规则后 ≤10 分钟自动传导。'),
        ('边界', 'rules-reconciler 的 user-rules 只进网关运行时，不进客户端导出（站长自用设备同样如此）。'),
    )),
    ('status', '节点状态数据', (
        ('/nodes/api', '站点自维护节点池（可用/存疑/死亡/未纳管），经网关 controller 逐节点真实链路探测；死亡节点自动移出订阅。只含名称/协议/延迟/状态，永不含 server 地址与凭据。'),
        ('节点池状态机', '可用 10 分钟/次，连续 3 次失败→存疑；存疑 30 分钟/次，连续 2 次成功→可用，连续 10 次失败→死亡；死亡每天复测，成功→存疑。失败需两次尝试确认，网关侧故障触发熔断不计数；剔除后少于 25% 时不剔除。'),
        ('对齐徽章', '与 3x-ui 对齐状态 = 本站输出 sha256 与 gateway mango-clash.meta.json 比对。'),
    )),
    ('clients', '客户端下载镜像', (
        ('GET /clients', '登录后可见（未登录 303 到 /login，侧栏与首页对匿名访客不出现入口）：按平台列出推荐客户端（Clash Verge Rev / FlClash / Clash Meta for Android / sing-box / v2rayN / v2rayNG）与 iOS App Store 客户端，每个安装包给出本站镜像与 GitHub 官方下载两个入口。'),
        ('镜像同步', 'scripts/client-mirror.py 在下载站侧每 6 小时读取各项目 GitHub latest release，按目录逐字节镜像到版本化路径（新版本 = 新路径，CDN 无需清缓存），校验大小与 GitHub sha256 digest 后原子落盘，每个应用保留最近 2 个版本。'),
        ('manifest.json', '镜像清单（版本/文件/大小/sha256/镜像与 GitHub 链接），本站每 10 分钟拉取并持久化；镜像链接必须位于清单目录下、GitHub 链接必须属于对应仓库，否则丢弃。清单缺失时页面自动回落到 GitHub 发布页。'),
    )),
    ('ops', '运维端点', (
        ('GET /health', '存活/节点数/scope/对齐状态（无鉴权，无敏感信息）。'),
        ('state_backup.py pack', '全状态 tar 包（排除 backups/logs），供容器回收前离线拷贝。'),
        ('bootstrap.sh', '容器重建后一键恢复运行时（目录/权限/supervisor/cron）。'),
    )),
)

_PLATFORM_ICON = {'android': 'device-mobile', 'ios': 'device-mobile'}

_ANDROID_GUIDE = (
    ('选哪个安装包', '近几年的手机选 <code>arm64-v8a</code>；不确定架构就选「通用包 universal」（体积大一些，任何手机都能装；'
                 'FlClash 不提供通用包，直接选 arm64-v8a）；'
                 'armeabi-v7a 只给老旧 32 位机型，x86_64 只给模拟器 / Chromebook。'),
    ('允许安装', '下载完成后在通知栏或「文件管理 · 下载」里点开 APK，按提示允许浏览器「安装未知应用」；'
               '小米 / 华为 / OPPO / vivo 的「纯净模式 / 安全守护」拦截时选「继续安装」或临时关闭。'),
    ('首次连接', '在客户端里导入订阅并开启代理时，系统会弹出「网络连接请求（VPN）」，点「确定」。'),
    ('防止掉线', '在系统「电池 / 应用启动管理」里把客户端设为「不限制」或允许后台运行，避免锁屏后被杀进程断网。'),
    ('系统要求', 'FlClash / v2rayNG / sing-box 需 Android 7 及以上；Android 5–6 旧机请用 Clash Meta for Android '
               '或 sing-box「Android 5–6 旧系统」通用包；华为 HarmonyOS NEXT（纯血鸿蒙）无法安装 APK。'),
)

_ANDROID_TIP = (
    '<div class="client-app"><p class="muted" style="margin:0">选包：近几年的手机选 <code>arm64-v8a</code>，'
    '不确定就选「通用包 universal」（FlClash 无通用包，选 arm64-v8a）；'
    '安装与防掉线步骤见本节末尾<a href="#android-guide">「Android 安装指引」</a>。</p></div>'
)


def login_page(csrf: str, error: str = '', username: str = '') -> str:
    banner = _notice('bad', _esc(error)) if error else ''
    body = f"""
  <div class="auth-card">
    <div class="panel"><div class="panel-body">
      <p class="eyebrow">{icon('lock', 14)}受邀用户</p>
      <h1>登录</h1>
      <p class="lede">登录后管理订阅：查看用量与到期、一键导入客户端、重置密码。</p>
      <div style="margin-top:22px">{banner}</div>
      <form method="post" action="/login">
        <input type="hidden" name="csrf" value="{_esc(csrf)}">
        <div class="field">
          <label class="label" for="f-user">用户名</label>
          <input type="text" id="f-user" name="username" autocomplete="username" autocapitalize="none" spellcheck="false" required value="{_esc(username)}"{'' if username else ' autofocus'}>
        </div>
        <div class="field">
          <label class="label" for="f-pass">密码</label>
          <input type="password" id="f-pass" name="password" autocomplete="current-password" required{' autofocus' if username else ''}>
        </div>
        <div class="form-actions">
          <button type="submit" class="btn btn-primary btn-block">登录{icon('arrow-right', 15)}</button>
        </div>
      </form>
    </div></div>
    <p class="faint" style="margin-top:16px;text-align:center">没有账号？向分享者索取订阅链接或账号；本站不开放注册。<br><a href="/">返回首页</a></p>
  </div>"""
    return _shell(f'{VISIBLE_BRAND} · 登录', body, narrow=True)


def landing_page(node_count: int, regions: List[Dict[str, Any]],
                 role: str = 'anon', logout_csrf: str = '') -> str:
    """Public landing: editorial hero, public region badges, entry CTAs."""
    authed = role in ('user', 'admin')
    badge_parts = []
    for r in regions:
        flag_span = (f'<span class="flag">{_esc(r.get("flag") or "")}</span>'
                     if r.get('flag') else '')
        badge_parts.append(
            f'<span class="region-badge">{flag_span}'
            f'<span>{_esc(r.get("region") or "")}</span>'
            f'<span class="count">{int(r.get("count") or 0)} 节点</span></span>')
    badges = ''.join(badge_parts)
    if authed:
        ctas = (f'<a class="btn btn-primary" href="/dashboard">进入用户中心{icon("arrow-right", 15)}</a>'
                f'<a class="btn" href="/nodes">{icon("activity", 15)}节点列表</a>')
    else:
        ctas = (f'<a class="btn btn-primary" href="/login">登录{icon("arrow-right", 15)}</a>'
                '<span class="muted">未获取链接？联系分享者。</span>')
    region_block = (
        f'<section class="landing-block"><h2>覆盖地区</h2>'
        f'<div class="region-badges">{badges}</div></section>'
    ) if badges else '<div class="region-badges"></div>'
    clients_html = ''.join(f'<span>{_esc(c)}</span>' for c in _CLIENTS)
    install_hint = (
        '<a href="/clients">客户端下载</a>提供本站镜像与 GitHub 官方链接。' if authed
        else '登录后在「客户端下载」获取本站镜像与 GitHub 官方链接。'
    )
    dl_btn = (f'<p style="margin-top:14px"><a class="btn" href="/clients">{icon("download", 15)}下载客户端</a></p>'
              if authed else '')
    body = f"""
  <section class="hero">
    <p class="eyebrow">{icon('lock', 14)}Private access · 受邀制</p>
    <h1>受邀制节点订阅。<br>配置下载与节点现状，<em>都在用户中心。</em></h1>
    <p class="lede">与站长自用配置逐字节对齐：同一套节点、同一套分流规则，客户端自动按周期更新。</p>
    <div class="hero-actions">{ctas}</div>
  </section>
  <div class="figure-row">
    <div class="figure"><p class="figure-num">{_counter(node_count)}</p><p class="figure-cap">当前分享节点</p></div>
    <div class="figure"><p class="figure-num">{_counter(len(regions))}</p><p class="figure-cap">覆盖地区</p></div>
    <div class="figure"><p class="figure-num">{_counter(5)}</p><p class="figure-cap">订阅格式 · Clash / Sing-Box / Surge / QX / URI</p></div>
  </div>
  {region_block}
  <section class="landing-block">
    <h2>四步接入</h2>
    <ol class="flow">
      <li><strong>获取账号</strong><span class="muted">由分享者开通，本站不开放注册。</span></li>
      <li><strong>安装客户端</strong><span class="muted">{install_hint}</span></li>
      <li><strong>登录用户中心</strong><span class="muted">选择客户端一键导入，或直接下载配置文件。</span></li>
      <li><strong>自动更新</strong><span class="muted">客户端按周期拉取，节点与规则变更自动传导。</span></li>
    </ol>
  </section>
  <section class="landing-block">
    <h2>支持的客户端</h2>
    <div class="client-list">{clients_html}</div>
    {dl_btn}
    <p class="faint" style="margin-top:12px">共 {int(node_count)} 个节点 · 实际线路以登录后节点状态页为准。</p>
  </section>
  <footer class="site-foot"><span>{VISIBLE_BRAND} · 受邀订阅</span><span>未授权访问将被拒绝</span></footer>"""
    return _shell(f'{VISIBLE_BRAND} · 受邀订阅', body,
                  app=True, active='home', role=role,
                  logout_csrf=logout_csrf)


def _dl_row(app: Dict[str, Any], f: Dict[str, Any]) -> str:
    m = f.get('mirror')
    if m:
        size = clients.fmt_size(int(m['size']))
        btns = (f'<a class="btn btn-sm btn-primary" href="{_esc(m["url"])}" rel="noopener">'
                f'{icon("download", 14)}镜像下载</a>'
                f'<a class="btn btn-sm" href="{_esc(m["github_url"])}" rel="noopener noreferrer">'
                f'GitHub{icon("external-link", 13)}</a>')
    else:
        size = ''
        btns = (f'<a class="btn btn-sm" href="{_esc(app["releases_url"])}" rel="noopener noreferrer">'
                f'{icon("download", 14)}GitHub 发布页{icon("external-link", 13)}</a>')
    sz = f'<span class="dl-size">{_esc(size)}</span>' if size else ''
    return f'<div class="dl-row"><span class="dl-label">{_esc(f["label"])}</span>{sz}{btns}</div>'


def _client_app(app: Dict[str, Any]) -> str:
    rec = '<span class="pill pill-ok">推荐</span>' if app.get('recommended') else ''
    hint = f'<p class="faint">导入方式：{_esc(clients.FORMAT_HINT.get(app["fmt"], ""))}</p>'
    if app['store']:
        return (f'<div class="client-app"><div class="client-app-head"><strong>{_esc(app["name"])}</strong>'
                f'{rec}<span class="pill pill-plain">{_esc(app["price"])}</span></div>'
                f'<p class="muted">{_esc(app["blurb"])}</p>{hint}'
                f'<div class="dl-rows"><div class="dl-row"><span class="dl-label">App Store（美区等非国区）</span>'
                f'<a class="btn btn-sm btn-primary" href="{_esc(app["url"])}" rel="noopener noreferrer">'
                f'App Store{icon("external-link", 13)}</a></div></div></div>')
    ver = ''
    if app.get('version'):
        date = f' · {app["published"]}' if app.get('published') else ''
        ver = f'<span class="pill pill-plain">v{_esc(app["version"])}{_esc(date)}</span>'
    rows = ''.join(_dl_row(app, f) for f in app['files'])
    shas = [(f['mirror']['name'], f['mirror']['sha256']) for f in app['files'] if f.get('mirror')]
    sha_block = ''
    if shas:
        sha_block = ('<details class="sha-list"><summary>SHA-256 校验值</summary>'
                     + ''.join(f'<code>{_esc(h)}  {_esc(n)}</code>' for n, h in shas)
                     + '</details>')
    return (f'<div class="client-app"><div class="client-app-head"><strong>{_esc(app["name"])}</strong>'
            f'{rec}{ver}<a class="repo" href="{_esc(app["repo_url"])}" rel="noopener noreferrer">'
            f'源码仓库{icon("external-link", 13)}</a></div>'
            f'<p class="muted">{_esc(app["blurb"])}</p>{hint}'
            f'<div class="dl-rows">{rows}</div>{sha_block}</div>')


def _android_guide() -> str:
    steps = ''.join(f'<li><strong>{_esc(t)}</strong><span class="muted">{d}</span></li>'
                    for t, d in _ANDROID_GUIDE)
    return (f'<div class="client-app" id="android-guide"><div class="client-app-head"><strong>Android 安装指引</strong></div>'
            f'<ol class="flow" style="margin-top:0">{steps}</ol></div>')


def clients_page(manifest: Dict[str, Any], *, mirror_enabled: bool = False,
                 role: str = 'user', logout_csrf: str = '', device: str = '') -> str:
    """Members-only client download page."""
    view = clients.platform_view(manifest)
    if device and any(p['key'] == device for p in view):
        view.sort(key=lambda p: p['key'] != device)
    gen = float(manifest.get('generated') or 0)
    if manifest.get('apps'):
        status = _notice('ok', f'镜像同步于 {_esc(_fmt_ts(int(gen)))}：安装包与 GitHub 官方 release '
                               '逐字节一致，可展开「SHA-256 校验值」核对。镜像国内直连，GitHub 链接为官方原址。')
    elif mirror_enabled:
        status = _notice('warn', '镜像暂不可用，下方链接指向各项目 GitHub 官方发布页。')
    else:
        status = ''
    nav = ''.join(
        f'<a class="chip{" is-active" if p["key"] == device else ""}" href="#p-{p["key"]}">'
        f'{icon(_PLATFORM_ICON.get(p["key"], "monitor"), 13)}{_esc(p["label"])}</a>'
        for p in view)
    sections = []
    for p in view:
        picks = [a['name'] for a in p['apps'] if a.get('recommended')]
        bits = (['已按你的设备置顶'] if device and p['key'] == device else []) \
            + ([f'推荐 {" / ".join(picks)}'] if picks else [])
        note = f'<span class="faint">{_esc(" · ".join(bits))}</span>' if bits else ''
        extra = ''
        lead = _ANDROID_TIP if p['key'] == 'android' else ''
        if p['key'] == 'android':
            extra = _android_guide()
        if p['key'] == 'ios':
            extra = _notice('warn', '以上应用均未在中国大陆区 App Store 上架，需使用其他地区（如美区）Apple ID 购买 / 下载。')
            extra = f'<div class="client-app">{extra}</div>'
        sections.append(
            f'<section class="panel" id="p-{p["key"]}"><div class="panel-head"><h2>'
            f'{icon(_PLATFORM_ICON.get(p["key"], "monitor"), 16)}{_esc(p["label"])}</h2>{note}</div>'
            + lead + ''.join(_client_app(a) for a in p['apps']) + extra + '</section>')
    action = f'<a class="btn" href="/dashboard">{icon("user", 15)}去用户中心导入</a>'
    body = f"""
  {_page_head('客户端下载', eyebrow='下载', eyebrow_icon='download',
              lede='按平台挑一个客户端安装，再到用户中心「一键导入」订阅。桌面端推荐 Clash Verge Rev，Android 推荐 FlClash，iOS 推荐 Shadowrocket。',
              actions=action)}
  {status}
  <div class="chip-row" style="margin:0 0 16px">{nav}</div>
  {''.join(sections)}
  <section class="panel"><div class="panel-head"><h2>{icon('zap', 16)}装好之后</h2></div>
    <div class="panel-body"><ol class="flow" style="margin-top:0">
      <li><strong>登录用户中心</strong><span class="muted">在「订阅控制台 · 一键导入」点你的客户端，订阅自动写入。</span></li>
      <li><strong>不支持一键导入？</strong><span class="muted">复制「订阅链接」粘贴到客户端的订阅 / 配置 URL；v2rayN / v2rayNG 在链接末尾加 <code>?fmt=uri</code>（链接已含 <code>?</code> 时用 <code>&amp;fmt=uri</code>）。</span></li>
      <li><strong>开启代理</strong><span class="muted">选「自动选择」或按地区挑节点；客户端会按周期自动更新订阅。</span></li>
    </ol></div>
  </section>"""
    return _shell(f'{VISIBLE_BRAND} · 客户端下载', body,
                  app=True, active='clients', role=role,
                  logout_csrf=str(logout_csrf or ''))


def docs_page(role: str = 'user', logout_csrf: str = '') -> str:
    toc = ''.join(f'<a href="#doc-{key}">{_esc(title)}</a>' for key, title, _ in _DOC_SECTIONS)
    panels = ''.join(
        f'<section class="panel" id="doc-{key}"><div class="panel-head"><h2>{_esc(title)}</h2></div>'
        + ''.join(f'<div class="endpoint"><code>{_esc(ep)}</code><p>{_esc(desc)}</p></div>'
                  for ep, desc in items)
        + '</section>'
        for key, title, items in _DOC_SECTIONS)
    body = f"""
  {_page_head('技术文档', eyebrow='参考', eyebrow_icon='file-text',
              lede='订阅端点、格式适配、认证模型、对齐机制与运维工具的完整说明。',
              actions=f'<a class="btn" href="/dashboard">{icon("user", 15)}返回我的面板</a>')}
  <div class="docs-layout">
    <nav class="toc" aria-label="文档目录"><p class="toc-title">目录</p>{toc}</nav>
    <div>{panels}</div>
  </div>"""
    return _shell(f'{VISIBLE_BRAND} · 技术文档', body,
                  app=True, active='docs', role=role,
                  logout_csrf=str(logout_csrf or ''))
