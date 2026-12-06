"""Pure selection, pruning, region aggregation, relay-tier, and credential rules."""

from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import math
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import share_constants as _sh

NODE_PREFIX = _sh.NODE_PREFIX
LOOP_GUARD_PREFIXES = _sh.LOOP_GUARD_PREFIXES

DEFAULT_EXCLUDE_FILTER = (
    r'(剩余流量|更新日期|官网|套餐|重置|到期|过期|公告|流量|时间|群|客服'
    r'|traffic|expire|reset|website|notice)'
)
FAKE_NODE_RE = re.compile(DEFAULT_EXCLUDE_FILTER, re.IGNORECASE)

PUBLIC_GROUPS: List[Dict[str, Any]] = [
    {'name': 'PROXY', 'type': 'select', 'proxies': ['AUTO', 'DIRECT']},
    {'name': 'AUTO', 'type': 'url-test', 'proxies': [],
     'url': 'https://www.gstatic.com/generate_204', 'interval': 300, 'tolerance': 50},
]
PUBLIC_RULES: List[str] = [
    'GEOIP,LAN,DIRECT,no-resolve',
    'GEOIP,CN,DIRECT',
    'MATCH,PROXY',
]


def owner_only_names(proxies: List[Any], prefixes: tuple = ()) -> List[str]:
    """Source proxy names reserved for the owner (prefix match)."""
    if not prefixes:
        return []
    return [str(p['name']) for p in proxies
            if isinstance(p, dict) and p.get('name')
            and str(p['name']).startswith(prefixes)]


def assert_no_owner_only(proxies: List[Any], include_owner_only: bool,
                         prefixes: tuple = ()) -> None:
    """Fail-closed leak gate: a non-owner output must not carry owner-only nodes."""
    if include_owner_only:
        return
    leaked = owner_only_names(proxies, prefixes)
    if leaked:
        raise ValueError(f'owner-only nodes survived the render ({len(leaked)}); '
                         'a kept node or rule still references them - refusing to publish')


def select_nodes_full(
    proxies: List[Dict[str, Any]],
    exclude: List[str],
) -> List[Dict[str, Any]]:
    """Full-scope picking: everything passes except hard filters."""
    exclude_set = set(exclude)
    picked: List[Dict[str, Any]] = []
    for p in proxies:
        if not isinstance(p, dict):
            continue
        name = str(p.get('name') or '')
        if not name:
            continue
        if any(name.startswith(pre) for pre in LOOP_GUARD_PREFIXES):
            continue
        if FAKE_NODE_RE.search(name):
            continue
        if name in exclude_set:
            continue
        picked.append(dict(p))
    return picked


REGION_FLAGS = [
    ('US', '美国'), ('JP', '日本'), ('HK', '香港'), ('TW', '台湾'),
    ('SG', '新加坡'), ('GB', '英国'), ('UK', '英国'), ('KR', '韩国'),
    ('AU', '澳大利亚'), ('CA', '加拿大'), ('DE', '德国'), ('IN', '印度'),
    ('NL', '荷兰'), ('CN', '中国'),
]
_REGION_FLAG_RE = re.compile('[\U0001F1E6-\U0001F1FF]{2}')
_FLAG_NAMES = {''.join(chr(0x1F1E6 + ord(ch) - 65) for ch in code): rname
               for code, rname in REGION_FLAGS}


def node_regions(names: List[str]) -> List[Dict[str, Any]]:
    """Aggregate node names into public region badges (region, flag, count)."""
    counts: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    for name in names:
        text = str(name or '')
        m = _REGION_FLAG_RE.search(text)
        region, flag = None, ''
        if m:
            pair = m.group(0)
            info = _FLAG_NAMES.get(pair)
            if info:
                flag, region = pair, info
        if region is None:
            for _code, rname in REGION_FLAGS:
                if rname in text:
                    region, flag = rname, ''
                    break
        if region is None:
            if any(k in text for k in ('家宽', 'EasyTier', 'Tebi', 'Pxed', '内网', '专线')):
                region, flag = '专用线路', ''
            else:
                region, flag = '其他', ''
        if region not in counts:
            counts[region] = {'region': region, 'flag': flag, 'count': 0}
            order.append(region)
        counts[region]['count'] += 1
    return [counts[r] for r in sorted(order, key=lambda x: -counts[x]['count'])]


def plan_drop(proxies: List[Dict[str, Any]], rules: List[Any],
              exclude: List[str], pool_dead: List[str]) -> tuple:
    """Names to remove from a full-scope render: exclude.json + pool_dead."""
    by_name: Dict[str, Dict[str, Any]] = {}
    for p in proxies:
        if isinstance(p, dict) and p.get('name'):
            by_name[str(p['name'])] = p
    total = len(by_name)
    excl = set(exclude) & set(by_name)
    dead = (set(pool_dead) & set(by_name)) - excl
    floor_hit = False
    if dead and total - len(excl | dead) < max(5, math.ceil(total * 0.25)):
        dead, floor_hit = set(), True
    drop = excl | dead
    rule_targets = set()
    for r in rules or []:
        parts = [x.strip() for x in str(r).split(',')]
        rule_targets.update(parts[1:])
    while drop:
        kept = set(by_name) - drop
        needed = {str(by_name[n].get('dialer-proxy')) for n in kept
                  if by_name[n].get('dialer-proxy')} | rule_targets
        keep_back = drop & needed
        if not keep_back:
            break
        drop -= keep_back
    return drop, sorted(dead & drop), floor_hit


def prune_groups(groups: List[Any], drop: set) -> List[Any]:
    """Remove dropped node names from every group's member list."""
    out: List[Any] = []
    for g in groups or []:
        if not isinstance(g, dict) or not isinstance(g.get('proxies'), list):
            out.append(g)
            continue
        members = [m for m in g['proxies'] if m not in drop]
        if not members and not g.get('use'):
            members = ['DIRECT']
        out.append(dict(g, proxies=members))
    return out


_AUTO_GROUP_TYPES = ('fallback', 'url-test', 'load-balance')


def prune_subscriber_groups(groups: List[Any], drop: set, rules: List[Any]) -> List[Any]:
    """Subscriber-tier pruning: collapse empty auto groups and dangling refs."""
    rule_targets = set()
    for r in rules or []:
        parts = [x.strip() for x in str(r).split(',')]
        rule_targets.update(parts[1:])
    removed = set(drop)
    current = list(groups or [])
    while True:
        current = prune_groups(current, removed)
        dead = {str(g.get('name')) for g in current
                if isinstance(g, dict)
                and g.get('type') in _AUTO_GROUP_TYPES
                and not g.get('use')
                and [str(m) for m in (g.get('proxies') or [])] == ['DIRECT']
                and str(g.get('name')) not in rule_targets}
        dead -= removed
        if not dead:
            return current
        removed |= dead
        current = [g for g in current
                   if not (isinstance(g, dict) and str(g.get('name')) in dead)]


def sanitize_node(p: Dict[str, Any]) -> Dict[str, Any]:
    """Strip private-topology fields a public client cannot resolve."""
    q = dict(p)
    q.pop('dialer-proxy', None)
    return q


def select_nodes(
    proxies: List[Dict[str, Any]],
    whitelist: List[str],
    exclude: List[str],
) -> List[Dict[str, Any]]:
    """Pick public nodes under whitelist scope."""
    wl_set = set(whitelist)
    exclude_set = set(exclude)
    picked: List[Dict[str, Any]] = []
    for p in proxies:
        if not isinstance(p, dict):
            continue
        name = str(p.get('name') or '')
        if not name:
            continue
        if any(name.startswith(pre) for pre in LOOP_GUARD_PREFIXES):
            continue
        if FAKE_NODE_RE.search(name):
            continue
        if name in exclude_set or name not in wl_set:
            continue
        q = sanitize_node(p)
        q['name'] = NODE_PREFIX + name
        picked.append(q)
    return picked


# ------------------------------------------------- subscriber relay tier

SUBSCRIBER_RELAY_GROUP = 'mango-relay'
SUBSCRIBER_RELAY_CRED_KEY = 'MANGO-RELAY'
SUBSCRIBER_RELAY_MESH_GROUP = 'mango-relay-pool'
SUBSCRIBER_RELAY_MESH_NAME = 'mango-relay-mesh'
SUBSCRIBER_RELAY_MESH_SERVER = '10.144.144.32'


def _is_private_server(server: str) -> bool:
    host = str(server or '').strip().strip('[]')
    if not host:
        return False
    if host.lower() == 'localhost':
        return True
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return False


def _strip_prefix(name: str) -> str:
    return name[len(NODE_PREFIX):] if name.startswith(NODE_PREFIX) else name


def _unreachable_for_subscribers(proxies: List[Dict[str, Any]]) -> set:
    """Nodes a remote subscriber cannot reach (private server or dialer chain
    ending in one)."""
    by_name = {str(p.get('name')): p for p in proxies if isinstance(p, dict)}
    relay_hops = {SUBSCRIBER_RELAY_GROUP, SUBSCRIBER_RELAY_MESH_NAME}
    bad: set = set()
    for name, p in by_name.items():
        if name in relay_hops:
            continue
        if _is_private_server(str(p.get('server') or '')):
            bad.add(name)
            continue
        seen: set = set()
        cur = p
        while cur is not None:
            d = str(cur.get('dialer-proxy') or '')
            if not d or d in seen:
                break
            seen.add(d)
            nxt = by_name.get(d)
            if nxt is None:
                break
            if _is_private_server(str(nxt.get('server') or '')):
                bad.add(name)
                break
            cur = nxt
    return bad


def apply_subscriber_relay(picked: List[Dict[str, Any]], *, relay: bool = True) -> int:
    """Rewrite picked nodes in place for the subscriber tier."""
    unreachable = _unreachable_for_subscribers(picked)
    dropped = 0
    keep: List[Dict[str, Any]] = []
    for p in picked:
        name = str(p.get('name') or '')
        if name in (SUBSCRIBER_RELAY_GROUP, SUBSCRIBER_RELAY_MESH_NAME):
            keep.append(p)
            continue
        if name in unreachable:
            dropped += 1
            continue
        if _strip_prefix(name).startswith('[自建]'):
            p.pop('dialer-proxy', None)
        elif relay:
            p['dialer-proxy'] = SUBSCRIBER_RELAY_MESH_GROUP
        elif str(p.get('dialer-proxy') or '') in unreachable:
            p.pop('dialer-proxy', None)
        keep.append(p)
    picked[:] = keep
    return dropped


def relay_node_for(
    username: str,
    uuid: str,
    *,
    config: Optional['RenderConfig'] = None,
) -> Dict[str, Any]:
    host = config.relay_host if config is not None else os.environ.get('SHARE_RELAY_HOST', '')
    port = config.relay_port if config is not None else int(os.environ.get('SHARE_RELAY_PORT', '20540'))
    return {
        'name': SUBSCRIBER_RELAY_GROUP,
        'type': 'socks5',
        'server': host,
        'port': port,
        'username': username,
        'password': uuid,
        'udp': True,
    }


def relay_mesh_node_for(
    username: str,
    uuid: str,
    *,
    config: Optional['RenderConfig'] = None,
) -> Dict[str, Any]:
    host = (
        config.relay_mesh_host
        if config is not None
        else os.environ.get('SHARE_RELAY_MESH_HOST', SUBSCRIBER_RELAY_MESH_SERVER)
    )
    port = config.relay_port if config is not None else int(os.environ.get('SHARE_RELAY_PORT', '20540'))
    return {
        'name': SUBSCRIBER_RELAY_MESH_NAME,
        'type': 'socks5',
        'server': host,
        'port': port,
        'username': username,
        'password': uuid,
        'udp': True,
    }


@dataclass(frozen=True)
class RenderConfig:
    """Explicit immutable configuration for subscription renders."""

    scope: str = 'whitelist'
    subscriber_relay: bool = False
    owner_only_prefixes: Tuple[str, ...] = ('[hutao]', '[pokemon]')
    relay_host: str = ''
    relay_mesh_host: str = SUBSCRIBER_RELAY_MESH_SERVER
    relay_port: int = 20540
    render_rev: str = _sh.RENDER_REV
    profile_title: str = _sh.PROFILE_TITLE

    @classmethod
    def from_env(
        cls,
        env: Optional[Dict[str, str]] = None,
        *,
        scope: Optional[str] = None,
        subscriber_relay: Optional[bool] = None,
        owner_only_prefixes: Optional[Tuple[str, ...]] = None,
    ) -> 'RenderConfig':
        src = env if env is not None else os.environ
        eff_scope = scope if scope is not None else (
            'full' if str(src.get('SHARE_SCOPE', '')).lower() == 'full' else 'whitelist'
        )
        eff_relay = (
            bool(subscriber_relay)
            if subscriber_relay is not None
            else (src.get('SHARE_SUBSCRIBER_RELAY', '') == '1')
        )
        if owner_only_prefixes is not None:
            eff_prefixes = tuple(owner_only_prefixes)
        else:
            raw_pre = src.get('SHARE_OWNER_ONLY_PREFIXES', '[hutao],[pokemon]')
            eff_prefixes = tuple(x.strip() for x in raw_pre.split(',') if x.strip())
        try:
            eff_port = int(src.get('SHARE_RELAY_PORT', '20540'))
        except ValueError:
            eff_port = 20540
        return cls(
            scope=eff_scope,
            subscriber_relay=eff_relay,
            owner_only_prefixes=eff_prefixes,
            relay_host=src.get('SHARE_RELAY_HOST', ''),
            relay_mesh_host=src.get('SHARE_RELAY_MESH_HOST', SUBSCRIBER_RELAY_MESH_SERVER),
            relay_port=eff_port,
        )


def build_clash_document(
    proxies: List[Dict[str, Any]],
    groups: Optional[List[Any]],
    rules: Optional[List[Any]],
) -> Dict[str, Any]:
    """Assemble a sanitized standalone Clash/Mihomo root document."""
    return {
        'mixed-port': 7890,
        'allow-lan': False,
        'mode': 'rule',
        'log-level': 'info',
        'unified-delay': True,
        'ipv6': True,
        'dns': {
            'enable': True,
            'ipv6': True,
            'enhanced-mode': 'fake-ip',
            'fake-ip-range': '198.18.0.1/16',
            'default-nameserver': ['223.5.5.5', '119.29.29.29'],
            'nameserver': ['https://doh.pub/dns-query', 'https://dns.alidns.com/dns-query'],
        },
        'proxies': proxies,
        'proxy-groups': groups,
        'rules': rules,
    }


def _match_target(rules: List[Any]) -> str:
    for r in reversed(rules):
        parts = [x.strip() for x in str(r).split(',')]
        if len(parts) >= 2 and parts[0].upper() == 'MATCH':
            return parts[1]
    return 'PROXY'


def _server_direct_rule(server: str) -> Optional[str]:
    host = str(server or '').strip().strip('[]')
    if not host:
        return None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return f'DOMAIN,{host.lower()},DIRECT'
    if not ip.is_global:
        return None
    if ip.version == 4:
        return f'IP-CIDR,{ip}/32,DIRECT,no-resolve'
    return f'IP-CIDR6,{ip}/128,DIRECT,no-resolve'


def with_server_direct_rules(rules: List[Any], picked: List[Dict[str, Any]]) -> List[Any]:
    """Prepend DIRECT rules for every node the client dials directly."""
    existing = {str(r).strip() for r in rules}
    head: List[str] = []
    for p in picked:
        name = str(p.get('name') or '')
        base = _strip_prefix(name)
        direct_hop = (
            name in (SUBSCRIBER_RELAY_GROUP, SUBSCRIBER_RELAY_MESH_NAME)
            or (base.startswith('[自建]') and not p.get('dialer-proxy'))
            or base.startswith('[入口]')
        )
        if not direct_hop:
            continue
        rule = _server_direct_rule(str(p.get('server') or ''))
        if rule and rule not in existing:
            existing.add(rule)
            head.append(rule)
    return head + list(rules)


def relay_pool_group_for() -> Dict[str, Any]:
    return {
        'name': SUBSCRIBER_RELAY_MESH_GROUP,
        'type': 'fallback',
        'hidden': True,
        'url': 'http://www.gstatic.com/generate_204',
        'interval': 120,
        'lazy': False,
        'proxies': [SUBSCRIBER_RELAY_GROUP, SUBSCRIBER_RELAY_MESH_NAME],
    }


def substitute_credentials(picked: List[Dict[str, Any]],
                           user_credentials: Dict[str, Any],
                           cred_map: List[Dict[str, Any]]) -> None:
    """Rewrite mapped nodes' credentials in place with the user's own values."""
    by_orig = {m.get('node'): m for m in cred_map if isinstance(m, dict)}
    for p in picked:
        orig = str(p.get('name') or '')
        if orig.startswith(NODE_PREFIX):
            orig = orig[len(NODE_PREFIX):]
        m = by_orig.get(orig)
        if not m:
            continue
        cred = user_credentials.get(str(m.get('key'))) or {}
        uuid = cred.get('uuid')
        if not uuid:
            continue
        ctype = str(m.get('type') or 'vless')
        if ctype == 'vless':
            p['uuid'] = uuid
        elif ctype == 'tuic':
            p['uuid'] = uuid
            p['password'] = uuid
        elif ctype == 'anytls':
            p['password'] = uuid
