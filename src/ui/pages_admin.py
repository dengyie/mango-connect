"""Admin SSR pages: user/quota console and append-only audit log."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Iterable, Optional

from users import fmt_bytes
from ui.icons import icon
from ui.shell import (
    VISIBLE_BRAND,
    _counter,
    _esc,
    _flash,
    _fmt_date,
    _fmt_ts,
    _notice,
    _page_head,
    _shell,
    _stat,
    usage_summary,
)


def _user_row(u: Dict[str, Any], token_info: Optional[Dict[str, Any]], csrf: str) -> str:
    quota = int(u.get('quota_bytes') or 0)
    used = int(u.get('used_bytes') or 0)
    usage, _, _, bar = usage_summary(u, fmt_bytes)
    if u.get('status') == 'disabled':
        st = '<span class="pill pill-off">停用</span>'
    elif int(u.get('expire_ts') or 0) and time.time() >= int(u['expire_ts']):
        st = '<span class="pill pill-warn">已到期</span>'
    elif quota and used >= quota:
        st = '<span class="pill pill-warn">超限</span>'
    else:
        st = '<span class="pill pill-ok">正常</span>'
    role = ' <span class="pill pill-plain">admin</span>' if u.get('role') == 'admin' else ''
    subs = [f'<span class="user-sub mono">{_esc(u.get("id"))}</span>']
    if u.get('email'):
        subs.append(f'<span class="user-sub">{_esc(u.get("email"))}</span>')
    if u.get('notes'):
        subs.append(f'<span class="user-sub">{_esc(u.get("notes"))}</span>')
    last_used = _fmt_ts(int(token_info.get('last_used') or 0)) if token_info else '—'
    expire = _fmt_date(int(u.get('expire_ts') or 0)) if u.get('expire_ts') else '不限'
    uname = str(u['username'])
    actions = f"""<form method="post" action="/admin/users/{_esc(u['id'])}/action"
      onsubmit="return confirm('确认对该账号执行所选操作？')">
      <input type="hidden" name="csrf" value="{_esc(csrf)}">
      <div class="row-actions">
        <label class="visually-hidden" for="act-{_esc(u['id'])}">操作</label>
        <select name="action" id="act-{_esc(u['id'])}">
          <option value="set-quota">设配额(GB)</option>
          <option value="set-expire">设到期(天数)</option>
          <option value="set-email">设提醒邮箱</option>
          <option value="reset-password">重置密码</option>
          <option value="regen-token">重发订阅</option>
          <option value="disable">停用</option>
          <option value="enable">启用</option>
        </select>
        <input type="text" name="value" placeholder="值" aria-label="操作参数">
        <button type="submit" class="btn btn-sm">执行</button>
      </div>
    </form>"""
    return (f'<tr><td><div class="user-cell"><div class="avatar avatar-sm" aria-hidden="true">'
            f'{_esc(uname[:1])}</div><div><strong>{_esc(uname)}</strong>{role}'
            + ''.join(subs) + '</div></div></td>'
            f'<td>{st}</td><td class="tabular" style="min-width:150px">{_esc(usage)}{bar}</td>'
            f'<td class="tabular">{_esc(expire)}<span class="user-sub">每月 {_esc(u.get("reset_day", 1))} 日重置</span></td>'
            f'<td class="tabular">{_esc(last_used)}</td><td>{actions}</td></tr>')


def audit_page(entries: Iterable[Dict[str, Any]], q: str,
               logout_csrf: str = '') -> str:
    rows = []
    for e in entries:
        detail = {k: v for k, v in e.items()
                  if k not in ('at', 'actor', 'action', 'target', 'ip')}
        detail_text = _esc(json.dumps(detail, ensure_ascii=False)) if detail else ''
        rows.append(
            f'<tr><td class="tabular" style="white-space:nowrap">{_esc(_fmt_ts(int(e.get("at") or 0)))}</td>'
            f'<td>{_esc(e.get("actor", ""))}</td>'
            f'<td><code>{_esc(e.get("action", ""))}</code></td>'
            f'<td>{_esc(e.get("target", ""))}</td>'
            f'<td class="mono">{_esc(e.get("ip", ""))}</td>'
            f'<td class="detail-cell">{detail_text}</td></tr>')
    tbody = ''.join(rows) or (
        f'<tr><td colspan="6"><div class="empty">{icon("history", 30)}'
        f'<strong>暂无记录</strong><span>{"没有匹配的审计条目" if q else "还没有任何管理操作"}</span></div></td></tr>')
    body = f"""
  {_page_head('审计流水', eyebrow='管理', eyebrow_icon='shield',
              lede='管理员与账号安全操作记录（append-only），最近 500 条；不含任何口令或 token 明文。',
              actions=f'<a class="btn" href="/admin">{icon("users", 15)}用户管理</a><a class="btn" href="/admin/audit/export">{icon("download", 15)}导出 CSV</a>')}
  <section class="panel">
    <div class="panel-head">
      <form method="get" action="/admin/audit" class="toolbar" style="flex:1">
        <div class="input-icon">{icon('search', 15)}<input type="search" name="q" value="{_esc(q)}" placeholder="按用户名/动作/IP 过滤" aria-label="过滤审计流水"></div>
        <button type="submit" class="btn">过滤</button>
      </form>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>时间</th><th>操作者</th><th>动作</th><th>对象</th><th>来源 IP</th><th>明细</th></tr></thead>
        <tbody>{tbody}</tbody>
      </table>
    </div>
  </section>"""
    return _shell(f'{VISIBLE_BRAND} · 审计', body,
                  app=True, active='audit', role='admin',
                  logout_csrf=str(logout_csrf or ''))


def admin_page(users: Iterable[Dict[str, Any]], tokens_by_id: Dict[str, Dict[str, Any]],
               csrf: str, *, msg: str = '', err: str = '', q: str = '',
               expiring: Optional[Iterable[Dict[str, Any]]] = None,
               near_quota: Optional[Iterable[Dict[str, Any]]] = None) -> str:
    user_list = list(users)
    expiring_list = list(expiring or [])
    near_quota_list = list(near_quota or [])
    banner = ''
    if expiring_list:
        names = '、'.join(_esc(u['username']) for u in expiring_list)
        banner += _notice('warn', f'<b>7 天内到期</b>：{names}（续期请用「设到期」操作）', 'clock')
    if near_quota_list:
        names = '、'.join(_esc(u['username']) for u in near_quota_list)
        banner += _notice('warn', f'<b>流量已达 85%</b>：{names}（超额即停发订阅）', 'activity')
    banner += _flash(msg, err)
    active_n = sum(1 for u in user_list if u.get('status') != 'disabled')
    rows = ''.join(_user_row(u, tokens_by_id.get(str(u.get('token_id') or '')), csrf)
                   for u in user_list)
    if not rows:
        rows = (f'<tr><td colspan="6"><div class="empty">{icon("users", 30)}'
                f'<strong>{"没有匹配的用户" if q else "还没有用户"}</strong>'
                f'<span>{"换个关键词试试" if q else "在下方新建第一个用户"}</span></div></td></tr>')
    stats = ''.join([
        _stat('用户', _counter(len(user_list)), icon='users', note='当前列表' if q else '全部账号'),
        _stat('启用中', _counter(active_n), icon='check-circle'),
        _stat('7 天内到期', _counter(len(expiring_list)), icon='clock'),
        _stat('流量 ≥85%', _counter(len(near_quota_list)), icon='activity'),
    ])
    body = f"""
  {_page_head('用户与配额管理', eyebrow='管理', eyebrow_icon='shield',
              actions=f'<a class="btn" href="/admin/audit">{icon("history", 15)}审计流水</a><a class="btn btn-primary" href="#new-user">{icon("plus", 15)}新建用户</a>')}
  {banner}
  <div class="stats">{stats}</div>
  <section class="panel">
    <div class="panel-head">
      <form method="get" action="/admin" class="toolbar" style="flex:1">
        <div class="input-icon">{icon('search', 15)}<input type="search" name="q" value="{_esc(q)}" placeholder="搜索用户名/邮箱/备注" aria-label="搜索用户"></div>
        <button type="submit" class="btn">搜索</button>
      </form>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>用户</th><th>状态</th><th>本期用量</th><th>到期</th><th>最后拉取</th><th>操作</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <details class="disclosure">
      <summary><span>配额与吊销说明</span>{icon('chevron-down', 15)}</summary>
      <div class="disclosure-body"><p>用量仅统计自建节点上报字节；配额超限/到期/停用都会让订阅返回 401（客户端更新失败）。真踢人仍需节点侧轮换凭据（二期 per-user uuid）。审计流水见 <a href="/admin/audit">审计页</a>（可导出 CSV）。</p></div>
    </details>
  </section>
  <section class="panel" id="new-user">
    <div class="panel-head"><h2>{icon('plus', 16)}新建用户</h2><span class="faint">创建后展示一次订阅链接</span></div>
    <div class="panel-body">
      <form method="post" action="/admin/users">
        <input type="hidden" name="csrf" value="{_esc(csrf)}">
        <div class="form-grid">
          <div class="field"><label class="label" for="n-user">用户名</label>
            <input type="text" id="n-user" name="username" required pattern="[a-z0-9][a-z0-9_-]{{2,31}}" autocapitalize="none" spellcheck="false">
            <span class="hint">小写字母/数字/_-，3–32 位</span></div>
          <div class="field"><label class="label" for="n-pass">初始密码</label>
            <input type="password" id="n-pass" name="password" required minlength="8" autocomplete="new-password">
            <span class="hint">至少 8 位</span></div>
          <div class="field"><label class="label" for="n-email">提醒邮箱（可空）</label>
            <input type="text" id="n-email" name="email" placeholder="user@example.com" inputmode="email"></div>
          <div class="field"><label class="label" for="n-notes">备注</label>
            <input type="text" id="n-notes" name="notes"></div>
          <div class="field"><label class="label" for="n-quota">月配额 GB</label>
            <input type="number" id="n-quota" name="quota_gb" value="100" min="0" step="1">
            <span class="hint">0 为不限</span></div>
          <div class="field"><label class="label" for="n-expire">有效期天数</label>
            <input type="number" id="n-expire" name="expire_days" value="0" min="0" step="1">
            <span class="hint">0 为不限</span></div>
          <div class="field"><label class="label" for="n-reset">重置日</label>
            <input type="number" id="n-reset" name="reset_day" value="1" min="1" max="28">
            <span class="hint">每月 1–28 日</span></div>
        </div>
        <div class="form-actions"><button type="submit" class="btn btn-primary">{icon('plus', 15)}创建用户</button></div>
      </form>
    </div>
  </section>"""
    return _shell(f'{VISIBLE_BRAND} · 管理', body,
                  app=True, active='admin', role='admin', logout_csrf=csrf)
