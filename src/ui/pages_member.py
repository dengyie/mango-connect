"""Member SSR pages: dashboard, reveal, live nodes status, usage detail."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any, Dict, List
from urllib.parse import quote

from users import fmt_bytes
from ui.icons import icon
from ui.shell import (
    VISIBLE_BRAND,
    _client_tiles,
    _counter,
    _esc,
    _flash,
    _fmt_date,
    _fmt_ts,
    _next_reset,
    _notice,
    _page_head,
    _qr_import_block,
    _shell,
    _stat,
    _status_banner,
    usage_summary,
)


_DASHBOARD_ERR_TEXT = {
    'disabled': '账号已停用，无法下载配置',
    'expired': '账号已到期，无法下载配置',
    'quota_exceeded': '本期流量已用完，无法下载配置',
}


def _fmt_iso_local(val: str) -> str:
    s = str(val or '').strip()
    if not s:
        return ''
    try:
        dt = datetime.fromisoformat(s[:-1] + '+00:00' if s.endswith('Z') else s)
        return dt.astimezone().strftime('%Y-%m-%d %H:%M')
    except ValueError:
        return s


def dashboard_page(user: Dict[str, Any], csrf: str, *, status_reason: str = '',
                   masked_url: str = '', sub_url: str = '', sub_kind: str = 'token',
                   node_count: int = 0, last_used: int = 0,
                   export_url: str = '', msg: str = '', err: str = '') -> str:
    _, usage_value, usage_note, usage_meter = usage_summary(user, fmt_bytes)
    expire_ts = int(user.get('expire_ts') or 0)
    expire = _fmt_date(expire_ts) if expire_ts else '长期'
    if expire_ts:
        days = int((expire_ts - time.time()) // 86400)
        expire_note = f'剩余 {days} 天' if days >= 0 else '已到期'
    else:
        expire_note = '不设到期'
    cycle = _fmt_date(int(user.get('cycle_start') or 0))
    reset_day = int(user.get('reset_day', 1) or 1)
    next_reset = _next_reset(reset_day)
    is_admin = user.get('role') == 'admin'
    uname = str(user.get('username') or '')

    err_display = _DASHBOARD_ERR_TEXT.get(err, err)
    banner = (_status_banner(status_reason) if status_reason else '') + _flash(msg, err_display)
    state_pill = ('<span class="pill pill-ok">状态正常</span>' if not status_reason
                  else '<span class="pill pill-warn">服务受限</span>')
    role_pill = f'<span class="pill pill-plain">{"管理员" if is_admin else "成员"}</span>'
    admin_link = (f'<a class="btn" href="/admin">{icon("users", 15)}管理页</a>'
                  if is_admin else '')
    usage_link = f'<a class="btn" href="/dashboard/usage">{icon("activity", 15)}流量明细</a>'
    head = f"""
  <header class="page-head">
    <div class="identity">
      <div class="avatar" aria-hidden="true">{_esc(uname[:1] or '?')}</div>
      <div>
        <p class="eyebrow">用户中心</p>
        <h1>{_esc(uname)}</h1>
        <div class="meta-line">{role_pill}{state_pill}</div>
      </div>
    </div>
    <div class="page-actions">{admin_link}{usage_link}<a class="btn" href="/nodes">{icon('globe', 15)}节点现状</a></div>
  </header>"""
    fmt_chips = ''.join(
        f'<a class="chip" href="/sub/download?fmt={f}" download>{icon("download", 13)}{_esc(n)}</a>'
        for f, n in (('singbox', 'Sing-Box JSON'), ('surge', 'Surge CONF'),
                     ('qx', 'Quantumult X'), ('uri', 'URI 列表')))
    stats = ''.join([
        _stat('本期用量', usage_value, icon='activity',
              note=usage_note + ' · <a href="/dashboard/usage">查看明细</a>', extra=usage_meter),
        _stat('到期时间', _esc(expire), icon='calendar', note=_esc(expire_note)),
        _stat('下次重置', _esc(next_reset), icon='refresh',
              note=f'周期起点 {_esc(cycle)} · 每月 {_esc(user.get("reset_day", 1))} 日'),
        _stat('分享节点', _counter(node_count, ' 个'), icon='globe',
              note=f'最后拉取 {_esc(_fmt_ts(int(last_used)))}'),
    ])
    if sub_kind == 'export':
        sub_note = ('<p class="faint">当前账号使用旧版令牌，此为账号签名 yml 链接（自生成起 30 天有效）。'
                    '点「重置订阅链接」可换成长期固定链接；重置后旧链接与旧导入地址立即失效。</p>')
    else:
        sub_note = '<p class="faint">长期有效，客户端会按此地址自动更新。泄露后点下方重置，旧链接与旧导入地址立即失效，新链接会显示在这里。</p>'
    sub_block = f"""<p class="muted">你的专属 yml 订阅链接，在客户端里添加即可；请勿外传。</p>
          <div class="copy-field">
            <label class="visually-hidden" for="sub-url">订阅链接</label>
            <input type="text" id="sub-url" readonly value="{_esc(sub_url)}" spellcheck="false">
            <button type="button" class="btn btn-primary" data-copy-target="sub-url" data-copy-toast="订阅链接已复制">{icon('copy', 15)}<span class="btn-label">复制</span></button>
          </div>
          {sub_note}
          {_qr_import_block(sub_url)}""" if sub_url else ''
    body = f"""
  {head}
  {banner}
  <div class="stats">{stats}</div>
  <div class="grid-2">
    <section class="panel" id="sub">
      <div class="panel-head"><h2>{icon('zap', 16)}订阅控制台</h2><span class="faint">与站长自用配置全量对齐</span></div>
      <div class="section">
        <div class="primary-action">
          <div><strong>一键下载配置文件</strong><p>登录态直接导出 yml，无需订阅链接。</p></div>
          <a class="btn btn-accent" href="/sub/download" download>{icon('download', 15)}下载 yml</a>
        </div>
      </div>
      <div class="section">
        <p class="section-title">{icon('external-link', 14)}一键导入</p>
        <p class="faint">选择你的客户端，点击即自动导入；客户端会以此地址长期自动更新。</p>
        {_client_tiles(sub_url or export_url)}
        <p class="faint" style="margin-top:10px">还没装客户端？到 <a href="/clients">客户端下载</a> 获取（本站镜像，国内直连；附 GitHub 官方链接）。</p>
      </div>
      <div class="section">
        <p class="section-title">{icon('code', 14)}其他格式下载</p>
        <div class="chip-row">{fmt_chips}</div>
      </div>
      <details class="disclosure">
        <summary><span>订阅链接如何生效</span>{icon('chevron-down', 15)}</summary>
        <div class="disclosure-body">
          <p>一键导入与扫码导入均使用你的专属订阅链接（长期有效）；旧版账号在未重置前会回退到 30 天签名导出链接。重置订阅链接会立即使旧地址失效，届时请重新导入。</p>
          <p>完整订阅链接可随时在右侧「订阅链接」卡片查看和复制（仅本人登录可见）；泄露后点「重置订阅链接」，旧链接随即失效。</p>
          <p>用量由计量节点侧上报累计（自建节点及经中转入口的外部节点）；未经过计量入口的直连流量不计入配额。</p>
        </div>
      </details>
    </section>
    <div class="stack">
      <section class="panel">
        <div class="panel-head"><h2>{icon('key', 16)}订阅链接</h2></div>
        <div class="panel-body">
          {sub_block}
          <form method="post" action="/dashboard/regen-token" class="form-actions" onsubmit="return confirm('重置后旧订阅链接立即失效，确认继续？')">
            <input type="hidden" name="csrf" value="{_esc(csrf)}">
            <button type="submit" class="btn btn-danger">{icon('refresh', 15)}重置订阅链接</button>
          </form>
        </div>
      </section>
      <section class="panel">
        <div class="panel-head"><h2>{icon('lock', 16)}修改密码</h2></div>
        <div class="panel-body">
          <form method="post" action="/dashboard/password">
            <input type="hidden" name="csrf" value="{_esc(csrf)}">
            <div class="field">
              <label class="label" for="p-old">当前密码</label>
              <input type="password" id="p-old" name="old_password" autocomplete="current-password" required>
            </div>
            <div class="field">
              <label class="label" for="p-new">新密码</label>
              <input type="password" id="p-new" name="new_password" autocomplete="new-password" required minlength="8">
              <span class="hint">至少 8 位</span>
            </div>
            <div class="form-actions"><button type="submit" class="btn btn-primary">更新密码</button></div>
          </form>
        </div>
      </section>
    </div>
  </div>"""
    return _shell(f'{VISIBLE_BRAND} · 用户中心', body,
                  app=True, active='dashboard',
                  role=str(user.get('role') or 'user'), logout_csrf=csrf)


def reveal_page(url: str, *, back: str = '/dashboard',
                title_note: str = '', role: str = 'user',
                logout_csrf: str = '') -> str:
    """Display of a freshly minted subscription URL."""
    note = f'<span class="pill pill-plain">{_esc(title_note)}</span>' if title_note else ''
    body = f"""
  {_page_head('订阅链接已生成', eyebrow='新链接', eyebrow_icon='eye',
              actions=f'<a class="btn" href="{_esc(back)}">{icon("arrow-right", 15)}返回</a>')}
  {_notice('warn', '新订阅链接已生成，旧链接已失效。请复制保存；之后也可登录用户中心，在「订阅链接」里随时查看。')}
  <section class="panel">
    <div class="panel-head"><h2>{icon('key', 16)}完整链接</h2>{note}</div>
    <div class="section">
      <div class="copy-field">
        <label class="visually-hidden" for="reveal-url">订阅链接</label>
        <input type="text" id="reveal-url" readonly value="{_esc(url)}" spellcheck="false">
        <button type="button" class="btn btn-primary" id="reveal-copy" data-copy-target="reveal-url" data-copy-toast="订阅链接已复制">{icon('copy', 15)}<span class="btn-label">复制链接</span></button>
      </div>
      {_qr_import_block(url)}
    </div>
    <div class="section">
      <p class="section-title">{icon('external-link', 14)}直接导入客户端</p>
      <p class="faint">导入按钮会唤起对应客户端；也可以手动复制链接，在客户端里手动添加。</p>
      {_client_tiles(url)}
    </div>
  </section>
  <script>
  (function(){{var i=document.getElementById('reveal-url');if(i)i.addEventListener('focus',function(){{i.select();}});}})();
  </script>"""
    return _shell(f'{VISIBLE_BRAND} · 订阅链接', body,
                  app=True, active='', role=str(role or 'user'),
                  logout_csrf=str(logout_csrf or ''))


_POOL_STATUS = {
    'alive': ('可用', 'pill-ok', '未测'),
    'suspect': ('存疑', 'pill-warn', '探测失败'),
    'dead': ('死亡', 'pill-off', '不可达'),
    'pending': ('检测中', 'pill-plain', '检测中'),
    'unmanaged': ('未纳管', 'pill-plain', '网关未加载'),
}


def _node_status(n: Dict[str, Any]) -> str:
    st = str(n.get('status') or ('alive' if n.get('alive') else 'dead'))
    return st if st in _POOL_STATUS else 'pending'


def _delay_cell(n: Dict[str, Any]) -> str:
    st = _node_status(n)
    delay = n.get('delay')
    if not isinstance(delay, (int, float)) or st in ('dead', 'pending', 'unmanaged'):
        text = _POOL_STATUS[st][2]
        if st == 'suspect' and n.get('fails'):
            text = f'连续失败 {int(n["fails"])} 次'
        return f'<span class="delay-dead">{_esc(text)}</span>'
    cls = 'delay-fast' if delay < 200 else ('delay-mid' if delay < 600 else 'delay-slow')
    return f'<span class="{cls}">{int(delay)} ms</span>'


def _node_card(n: Dict[str, Any]) -> str:
    st = _node_status(n)
    label, pill, _ = _POOL_STATUS[st]
    delay = n.get('delay')
    if st in ('alive', 'suspect') and isinstance(delay, (int, float)):
        tone = 'lat-fast' if delay < 200 else ('lat-mid' if delay < 600 else 'lat-slow')
        width = max(6.0, min(100.0, delay / 10))
        meter = f'<div class="meter {tone}"><span style="width:{width:.0f}%"></span></div>'
    else:
        meter = '<div class="meter"><span style="width:0"></span></div>'
    use = '· 已移出订阅' if st == 'dead' else '· 通过订阅使用'
    return (f'<article class="node-card{" is-dead" if st == "dead" else ""}" data-status="{st}" '
            f'data-name="{_esc(str(n.get("name") or "").lower())}">'
            f'<div class="node-top"><span class="node-name">{_esc(n.get("name"))}</span>'
            f'<span class="pill {pill}">{label}</span></div>'
            f'<div class="latency"><div class="latency-row"><span class="faint">延迟</span>'
            f'{_delay_cell(n)}</div>{meter}</div>'
            f'<div class="node-meta"><span class="type-badge">{_esc(n.get("type"))}</span>'
            f'<span>{"UDP" if n.get("udp") else "TCP"}</span><span>{use}</span></div>'
            f'</article>')


def nodes_page(nodes: List[Dict[str, Any]], error: str, *, active: str = 'nodes',
               role: str = 'user', logout_csrf: str = '',
               aligned: Any = None, aligned_at: str = '') -> str:
    by = {k: [n for n in nodes if _node_status(n) == k] for k in _POOL_STATUS}
    timed = [n for n in by['alive'] if isinstance(n.get('delay'), (int, float))]
    avg = (sum(n['delay'] for n in timed) // len(timed)) if timed else 0
    banner = _notice('warn', f'节点池暂时无法探测：{_esc(error)}（显示的是最近一次结果）') if error else ''
    if aligned is True:
        fmt_at = _fmt_iso_local(aligned_at)
        when = f'（更新于 {_esc(fmt_at)}）' if fmt_at else ''
        banner += _notice('ok', f'与 3x-ui 已对齐{when}')
    elif aligned is False:
        banner += _notice('warn', '与 3x-ui 未对齐——网关配置有更新尚未传导，'
                                  '等待 10 分钟对齐拉取或手动触发。')
    probed = len(by['alive']) + len(by['suspect']) + len(by['dead'])
    health = 'online' if probed and len(by['alive']) == probed else (
        'busy' if by['alive'] else 'offline')
    health_label = {'online': '全部可用', 'busy': '部分可用', 'offline': '暂无可用'}[health]
    stats = ''.join([
        _stat('可用', f'<span id="st-alive">{_counter(len(by["alive"]))}</span>', icon='check-circle',
              extra=f'<status-indicator id="st-health" status="{health}" label="{health_label}" style="display:block;margin-top:8px"></status-indicator>'),
        _stat('存疑', f'<span id="st-suspect">{_counter(len(by["suspect"]))}</span>', icon='alert-triangle',
              note='仍在订阅中，持续复测'),
        _stat('死亡', f'<span id="st-dead">{_counter(len(by["dead"]))}</span>', icon='circle-x',
              note='已移出订阅，每天复活检测'),
        _stat('平均延迟', f'<span id="st-avg">{(_counter(avg) + "<small>ms</small>") if avg else "—"}</span>',
              icon='clock', note=f'可用节点 · 共 <span id="st-total">{len(nodes)}</span> 个'),
    ])
    grid = ''.join(_node_card(n) for n in nodes)
    empty_hidden = ' hidden' if nodes else ''
    body = f"""
  {_page_head('节点现状', eyebrow='节点池', eyebrow_icon='activity',
              lede='站点自维护节点池：每个节点都经网关真实链路（含中继）探测。可用节点每 10 分钟测一次，连续失败 3 次转「存疑」；存疑节点每 30 分钟测一次，连续成功 2 次恢复可用、连续失败 10 次判「死亡」并移出订阅；死亡节点每天复测，测通即回到存疑。「未纳管」是网关未加载的节点（如纯 IPv6），不探测也不移除。本页不含服务器地址与凭据。',
              actions=f'<button type="button" class="btn" id="nodes-refresh">{icon("refresh", 15)}<span class="btn-label">刷新</span></button>')}
  {banner}
  <div class="stats">{stats}</div>
  <section class="panel">
    <div class="panel-head">
      <div class="toolbar" style="flex:1">
        <div class="input-icon">{icon('search', 15)}<input type="search" id="node-filter" placeholder="按名称筛选" aria-label="按名称筛选节点"></div>
        <div class="chip-row" style="margin:0" role="group" aria-label="节点状态筛选">
          <button type="button" class="chip is-active" data-filter="all" aria-pressed="true">全部</button>
          <button type="button" class="chip" data-filter="alive" aria-pressed="false">可用</button>
          <button type="button" class="chip" data-filter="suspect" aria-pressed="false">存疑</button>
          <button type="button" class="chip" data-filter="dead" aria-pressed="false">死亡</button>
          <button type="button" class="chip" data-filter="other" aria-pressed="false">未探测</button>
        </div>
      </div>
      <span class="faint" id="nodes-updated">已加载</span>
    </div>
    <div class="panel-body">
      <div class="node-grid" id="nodes-grid">{grid}</div>
      <div class="empty" id="nodes-empty"{empty_hidden}>{icon('layers', 32)}<strong>没有匹配的节点</strong><span>调整筛选条件，或稍后刷新。</span></div>
    </div>
  </section>"""
    js = """
  <script>
  (function(){
    var grid=document.getElementById('nodes-grid'),empty=document.getElementById('nodes-empty');
    var q=document.getElementById('node-filter'),upd=document.getElementById('nodes-updated');
    var mode='all';
    var ST={alive:['可用','pill-ok','未测'],suspect:['存疑','pill-warn','探测失败'],dead:['死亡','pill-off','不可达'],
      pending:['检测中','pill-plain','检测中'],unmanaged:['未纳管','pill-plain','网关未加载']};
    function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
    function status(n){var s=n.status||(n.alive?'alive':'dead');return ST[s]?s:'pending';}
    function timed(n){var s=status(n);return (s==='alive'||s==='suspect')&&typeof n.delay==='number';}
    function delayHtml(n){
      var s=status(n);
      if(!timed(n)){var t=(s==='suspect'&&n.fails)?('连续失败 '+n.fails+' 次'):ST[s][2];
        return '<span class="delay-dead">'+esc(t)+'</span>';}
      var c=n.delay<200?'delay-fast':(n.delay<600?'delay-mid':'delay-slow');
      return '<span class="'+c+'">'+n.delay+' ms</span>';
    }
    function meter(n){
      if(!timed(n))return '<div class="meter"><span style="width:0"></span></div>';
      var t=n.delay<200?'lat-fast':(n.delay<600?'lat-mid':'lat-slow');
      return '<div class="meter '+t+'"><span style="width:'+Math.max(6,Math.min(100,n.delay/10)).toFixed(0)+'%"></span></div>';
    }
    function card(n){
      var s=status(n);
      return '<article class="node-card'+(s==='dead'?' is-dead':'')+'" data-status="'+s+'" data-name="'+esc(String(n.name||'').toLowerCase())+'">'
        +'<div class="node-top"><span class="node-name">'+esc(n.name)+'</span>'
        +'<span class="pill '+ST[s][1]+'">'+ST[s][0]+'</span></div>'
        +'<div class="latency"><div class="latency-row"><span class="faint">延迟</span>'+delayHtml(n)+'</div>'+meter(n)+'</div>'
        +'<div class="node-meta"><span class="type-badge">'+esc(n.type)+'</span><span>'+(n.udp?'UDP':'TCP')+'</span><span>'
        +(s==='dead'?'· 已移出订阅':'· 通过订阅使用')+'</span></div></article>';
    }
    function match(st){
      if(mode==='all')return true;
      if(mode==='other')return st==='pending'||st==='unmanaged';
      return st===mode;
    }
    function applyFilter(){
      if(!grid)return;var term=(q&&q.value||'').trim().toLowerCase(),shown=0;
      grid.querySelectorAll('.node-card').forEach(function(el){
        var ok=match(el.dataset.status)&&(!term||el.dataset.name.indexOf(term)!==-1);
        el.hidden=!ok;if(ok)shown++;});
      if(empty)empty.hidden=shown>0;
    }
    function setNum(id,v,suf){var el=document.getElementById(id);if(!el)return;
      el.innerHTML=v?(String(v)+(suf?'<small>'+suf+'</small>':'')):'—';}
    function render(nodes){
      if(!grid)return;grid.innerHTML=nodes.map(card).join('');
      var c={alive:0,suspect:0,dead:0};nodes.forEach(function(n){var s=status(n);if(s in c)c[s]++;});
      var live=nodes.filter(function(n){return status(n)==='alive'&&typeof n.delay==='number';});
      var avg=live.length?Math.floor(live.reduce(function(a,n){return a+n.delay;},0)/live.length):0;
      setNum('st-alive',c.alive||'0');setNum('st-suspect',c.suspect||'0');setNum('st-dead',c.dead||'0');
      setNum('st-avg',avg,'ms');var tt=document.getElementById('st-total');if(tt)tt.textContent=nodes.length;
      var h=document.getElementById('st-health'),probed=c.alive+c.suspect+c.dead;
      if(h){var st=probed&&c.alive===probed?'online':(c.alive?'busy':'offline');
        h.setAttribute('label',st==='online'?'全部可用':(st==='busy'?'部分可用':'暂无可用'));h.setAttribute('status',st);}
      applyFilter();
    }
    function stamp(){var d=new Date();if(upd)upd.textContent='更新于 '+String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')+':'+String(d.getSeconds()).padStart(2,'0');}
    function refresh(manual){
      return fetch('/nodes/api',{credentials:'same-origin'})
        .then(function(r){return r.json();})
        .then(function(d){if(d&&d.ok){render(d.nodes||[]);stamp();if(manual)uiToast('节点状态已刷新','success');}
          else if(manual)uiToast('节点池暂时不可用','warning');})
        .catch(function(){if(manual)uiToast('刷新失败，请稍后重试','error');});
    }
    var b=document.getElementById('nodes-refresh');
    if(b)b.addEventListener('click',function(){b.disabled=true;refresh(true).then(function(){b.disabled=false;});});
    if(q)q.addEventListener('input',applyFilter);
    document.querySelectorAll('[data-filter]').forEach(function(c){c.addEventListener('click',function(){
      mode=c.getAttribute('data-filter');
      document.querySelectorAll('[data-filter]').forEach(function(x){
        var on=x===c;x.classList.toggle('is-active',on);x.setAttribute('aria-pressed',on?'true':'false');
      });
      applyFilter();});});
    setInterval(function(){if(!document.hidden)refresh(false);},15000);
  })();
  </script>"""
    return _shell(f'{VISIBLE_BRAND} · 节点现状', body,
                  app=True, active=active, role=role,
                  logout_csrf=logout_csrf, extra_js=js)


def usage_page(user: Dict[str, Any], csrf: str, target_name: str,
               detail: Dict[str, Any], *, status_reason: str = '',
               is_admin: bool = False, days: int = 14,
               msg: str = '', err: str = '', actor_role: str = '') -> str:
    """Self-service traffic breakdown: daily bar chart + per-node table."""
    _, usage_value, usage_note, usage_meter = usage_summary(user or {}, fmt_bytes)
    total = (detail or {}).get('total') or {}
    daily = (detail or {}).get('daily') or []
    by_node = (detail or {}).get('by_node') or []
    peak = max((int(d.get('up', 0)) + int(d.get('down', 0)) for d in daily), default=0) or 1

    bars = ''.join(
        f'<div class="usage-bar-col" title="{_esc(d.get("date", ""))} · '
        f'↑{_esc(fmt_bytes(int(d.get("up", 0))))} / ↓{_esc(fmt_bytes(int(d.get("down", 0))))}">'
        f'<div class="usage-bar-track">'
        f'<div class="usage-bar-up" style="height:{(int(d.get("up", 0)) / peak) * 100:.1f}%"></div>'
        + (f'<div class="usage-bar-down" style="height:{(int(d.get("down", 0)) / peak) * 100:.1f}%"></div>'
           if int(d.get('down', 0)) > 0 else '')
        + f'</div>'
        f'<span class="usage-bar-label">{_esc(d.get("date", "")[5:])}</span></div>'
        for d in daily)
    chart_rows = ''.join(
        f'<tr><th scope="row">{_esc(d.get("date", ""))}</th>'
        f'<td>{_esc(fmt_bytes(int(d.get("up", 0))))}</td>'
        f'<td>{_esc(fmt_bytes(int(d.get("down", 0))))}</td></tr>'
        for d in daily)

    node_rows = ''.join(
        f'<tr><td class="usage-node">{_esc(r.get("node", ""))}</td>'
        f'<td class="num">{_esc(fmt_bytes(int(r.get("up", 0))))}</td>'
        f'<td class="num">{_esc(fmt_bytes(int(r.get("down", 0))))}</td>'
        f'<td class="num strong">{_esc(fmt_bytes(int(r.get("up", 0)) + int(r.get("down", 0))))}</td></tr>'
        for r in by_node) or '<tr><td colspan="4" class="faint">近 ' + str(days) + ' 天暂无经过计量节点的流量记录</td></tr>'

    admin_switch = ''
    if is_admin:
        admin_switch = f"""
      <form method="get" action="/dashboard/usage" class="form-actions" style="margin:0;align-items:center">
        <label class="label" for="u">查看用户</label>
        <input type="text" id="u" name="u" value="{_esc(target_name)}" spellcheck="false" style="max-width:12rem">
        <input type="hidden" name="days" value="{int(days)}">
        <button type="submit" class="btn">切换</button>
      </form>"""
    day_links = ' '.join(
        f'<a class="chip{" usage-chip-active" if d == days else ""}" '
        f'href="/dashboard/usage?days={d}{"&u=" + quote(target_name) if is_admin and target_name else ""}"'
        + (' aria-current="true"' if d == days else '')
        + f'>{d} 天</a>'
        for d in (7, 14, 30, 90))

    err_display = _DASHBOARD_ERR_TEXT.get(err, err)
    banner = (_status_banner(status_reason) if status_reason else '') + _flash(msg, err_display)
    head = f"""
  <header class="page-head">
    <div class="identity">
      <div class="avatar" aria-hidden="true">{_esc(target_name[:1] or '?')}</div>
      <div>
        <p class="eyebrow">流量明细</p>
        <h1>{_esc(target_name)}</h1>
        <div class="meta-line">{admin_switch}</div>
      </div>
    </div>
    <div class="page-actions"><a class="btn" href="/dashboard">{icon('user', 15)}用户中心</a></div>
  </header>"""
    body = f"""
  {head}
  {banner}
  <div class="stats">
    {_stat('本期用量', usage_value, icon='activity', note=usage_note, extra=usage_meter)}
    {_stat('近 ' + str(days) + ' 天合计', f'{_esc(fmt_bytes(int(total.get("up", 0)) + int(total.get("down", 0))))}',
           icon='trending-up',
           note=f'↑{_esc(fmt_bytes(int(total.get("up", 0))))} · ↓{_esc(fmt_bytes(int(total.get("down", 0))))}')}
  </div>
  <section class="panel">
    <div class="panel-head"><h2>{icon('activity', 16)}每日趋势</h2>
      <span class="chip-row" style="margin:0">{day_links}</span></div>
    <div class="panel-body">
      <div class="usage-chart-scroll"><div class="usage-chart" aria-hidden="true">{bars}</div></div>
      <table class="visually-hidden">
        <caption>近 {int(days)} 天每日流量</caption>
        <thead><tr><th scope="col">日期</th><th scope="col">上行</th><th scope="col">下行</th></tr></thead>
        <tbody>{chart_rows}</tbody>
      </table>
      <p class="faint" style="margin-top:10px"><span class="usage-legend usage-legend-up"></span>上行
         <span class="usage-legend usage-legend-down" style="margin-left:12px"></span>下行
         · 每日数值见下方表格与节点明细，手机上可左右滑动图表</p>
    </div>
  </section>
  <section class="panel">
    <div class="panel-head"><h2>{icon('globe', 16)}按节点明细</h2>
      <span class="faint">近 {int(days)} 天 · 按用量排序</span></div>
    <div class="panel-body">
      <table class="usage-table">
        <thead><tr><th>节点</th><th class="num">上行</th><th class="num">下行</th><th class="num">合计</th></tr></thead>
        <tbody>{node_rows}</tbody>
      </table>
      <p class="faint" style="margin-top:10px">用量由计量节点侧上报：自建节点经 node-agent，外部节点经中转入口（启用后）；未经过计量入口的直连流量不在此列。</p>
    </div>
  </section>"""
    return _shell(f'{VISIBLE_BRAND} · 流量明细', body,
                  app=True, active='dashboard',
                  role=actor_role or str((user or {}).get('role') or 'user'),
                  logout_csrf=csrf)
