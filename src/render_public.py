#!/usr/bin/env python3
"""Render a sanitized public Clash subscription from the private merged pool.

Pipeline: read gateway airports/mango-clash.yaml -> filter/prune/rewrite ->
atomic write public/mango-share.yaml (+ meta JSON).

Pure selection/pruning/relay/region helpers live in render_rules.py and are
re-exported here so existing callers and tests stay intact.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ingress as _ingress
import render_rules as _rules
import share_constants as _sh
import store_io

from render_rules import (  # noqa: F401 - re-exported for callers/tests
    DEFAULT_EXCLUDE_FILTER,
    FAKE_NODE_RE,
    LOOP_GUARD_PREFIXES,
    NODE_PREFIX,
    PUBLIC_GROUPS,
    PUBLIC_RULES,
    REGION_FLAGS,
    SUBSCRIBER_RELAY_CRED_KEY,
    SUBSCRIBER_RELAY_GROUP,
    SUBSCRIBER_RELAY_MESH_GROUP,
    SUBSCRIBER_RELAY_MESH_NAME,
    SUBSCRIBER_RELAY_MESH_SERVER,
    _match_target,
    _server_direct_rule,
    _unreachable_for_subscribers,
    apply_subscriber_relay,
    node_regions,
    plan_drop,
    prune_groups,
    prune_subscriber_groups,
    relay_mesh_node_for,
    relay_node_for,
    relay_pool_group_for,
    sanitize_node,
    select_nodes,
    select_nodes_full,
    with_server_direct_rules,
)

RENDER_REV = _sh.RENDER_REV
PROFILE_TITLE = _sh.PROFILE_TITLE

SUBSCRIBER_RELAY = os.environ.get('SHARE_SUBSCRIBER_RELAY', '') == '1'
OWNER_ONLY_PREFIXES = tuple(
    x.strip() for x in os.environ.get(
        'SHARE_OWNER_ONLY_PREFIXES', '[hutao],[pokemon]').split(',') if x.strip())


def owner_only_names(proxies: List[Any], prefixes: tuple = None) -> List[str]:
    """Source proxy names reserved for the owner (prefix match)."""
    return _rules.owner_only_names(
        proxies, OWNER_ONLY_PREFIXES if prefixes is None else prefixes)


def assert_no_owner_only(proxies: List[Any], include_owner_only: bool) -> None:
    """Fail-closed leak gate: non-owner output must not carry owner-only nodes."""
    _rules.assert_no_owner_only(proxies, include_owner_only, OWNER_ONLY_PREFIXES)


def share_scope(env: Optional[Dict[str, str]] = None) -> str:
    env = env or os.environ
    return 'full' if str(env.get('SHARE_SCOPE', '')).lower() == 'full' else 'whitelist'


def default_paths(env: Optional[Dict[str, str]] = None) -> Dict[str, Path]:
    env = env or os.environ
    clash_dir = _sh.clash_dir(env)
    share_dir = _sh.state_dir(env)
    return {
        'state': share_dir,
        'source': clash_dir / 'airports/mango-clash.yaml',
        'share_nodes': share_dir / 'share-nodes.json',
        'exclude': share_dir / 'exclude.json',
        'pool': share_dir / 'node-pool.json',
        'pool_dead': share_dir / 'pool-dead.json',
        'out': share_dir / 'public/mango-share.yaml',
        'meta': share_dir / 'public/mango-share.meta.json',
    }


def load_json_list(path: Path) -> List[str]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(data, dict):
        data = data.get('nodes') or data.get('names') or []
    if not isinstance(data, list):
        raise ValueError(f'{path}: expected a JSON list of node names')
    return [str(x) for x in data]


def _write_meta(meta_path: Optional[Path], meta: Dict[str, Any]) -> None:
    if meta_path is None:
        return
    store_io.atomic_write_text(
        meta_path,
        json.dumps(meta, ensure_ascii=False, indent=2) + '\n',
        mode=0o640,
        preserve_owner=False,
        fsync=False,
        prefix='mango-share-meta-',
    )


def render(source_path: Path, share_nodes_path: Path, exclude_path: Path,
           out_path: Path, meta_path: Path,
           pool_dead_path: Optional[Path] = None) -> Dict[str, Any]:
    return _render(source_path, share_nodes_path, exclude_path, out_path, meta_path,
                   pool_dead_path=pool_dead_path, scope=share_scope())


def render_user(source_path: Path, share_nodes_path: Path, exclude_path: Path,
                out_path: Path, meta_path: Optional[Path] = None, *,
                user: Dict[str, Any], cred_map: List[Dict[str, Any]],
                other_secrets: List[str],
                pool_dead_path: Optional[Path] = None,
                ingress_entries: Optional[List[Dict[str, Any]]] = None
                ) -> Dict[str, Any]:
    """Per-user render: substitute user credentials and enforce per-user leak gate."""
    return _render(source_path, share_nodes_path, exclude_path, out_path,
                   meta_path,
                   user_credentials=user.get('credentials') or {},
                   cred_map=cred_map,
                   other_secrets=other_secrets,
                   pool_dead_path=pool_dead_path,
                   user_name=str(user.get('username') or ''),
                   user_id=str(user.get('id') or ''),
                   include_owner_only=(user.get('role') == 'admin'),
                   scope=share_scope(),
                   ingress_entries=ingress_entries)


def _render_full_mirror(source_path: Path, out_path: Path,
                        meta_path: Optional[Path],
                        exclude: Optional[List[str]] = None,
                        pool_dead: Optional[List[str]] = None,
                        include_owner_only: bool = False) -> Dict[str, Any]:
    """Full scope = mirror of the gateway's own client export."""
    import yaml as _yaml

    source_bytes = source_path.read_bytes()
    source_sha = hashlib.sha256(source_bytes).hexdigest()
    doc = None
    node_count = 0
    try:
        doc = _sh.yaml_load(source_bytes)
        node_count = len((doc or {}).get('proxies') or [])
    except Exception:
        pass
    pool_dropped: List[str] = []
    floor_hit = False
    out_bytes = source_bytes
    source_count = node_count
    exclude = list(exclude or [])
    if not include_owner_only and OWNER_ONLY_PREFIXES:
        if not isinstance(doc, dict):
            raise ValueError(f'{source_path}: unparseable; refusing a verbatim '
                             'mirror that may carry owner-only nodes')
        exclude += owner_only_names(doc.get('proxies') or [])
    if isinstance(doc, dict) and (exclude or pool_dead):
        proxies = doc.get('proxies') or []
        drop, pool_dropped, floor_hit = plan_drop(
            proxies, doc.get('rules') or [], exclude, pool_dead or [])
        assert_no_owner_only(
            [p for p in proxies if isinstance(p, dict) and p.get('name') not in drop],
            include_owner_only)
        if drop:
            pruned = dict(doc)
            pruned['proxies'] = [p for p in proxies
                                 if not (isinstance(p, dict) and p.get('name') in drop)]
            pruned['proxy-groups'] = prune_groups(doc.get('proxy-groups') or [], drop)
            out_bytes = _yaml.safe_dump(pruned, allow_unicode=True, sort_keys=False,
                                        default_flow_style=False).encode('utf-8')
            node_count = len(pruned['proxies'])
    sha = hashlib.sha256(out_bytes).hexdigest()
    store_io.atomic_write_bytes(
        out_path, out_bytes, mode=0o640, preserve_owner=False,
        fsync=False, prefix='mango-share-')
    aligned = None
    try:
        gm = json.loads((source_path.parent / 'mango-clash.meta.json').read_text(encoding='utf-8'))
        aligned = (gm.get('sha256') == source_sha)
    except Exception:
        pass
    meta = {
        'render_rev': RENDER_REV,
        'scope': 'full',
        'sha256': sha,
        'node_count': node_count,
        'aligned': aligned,
        'source_sha256': source_sha,
        'source_node_count': source_count,
        'pool_dropped': pool_dropped,
        'pool_floor_hit': floor_hit,
        'whitelist_count': None,
        'generated_at': __json_ts__(),
    }
    _write_meta(meta_path, meta)
    return meta


def _render(source_path: Path, share_nodes_path: Path, exclude_path: Path,
            out_path: Path, meta_path: Optional[Path], *,
            user_credentials: Optional[Dict[str, Any]] = None,
            cred_map: Optional[List[Dict[str, Any]]] = None,
            other_secrets: Optional[List[str]] = None,
            pool_dead_path: Optional[Path] = None,
            user_name: str = '',
            user_id: str = '',
            include_owner_only: bool = False,
            scope: str = 'whitelist',
            ingress_entries: Optional[List[Dict[str, Any]]] = None
            ) -> Dict[str, Any]:
    import yaml

    exclude = load_json_list(exclude_path)
    pool_dead = load_json_list(pool_dead_path) if pool_dead_path else []
    if scope == 'full' and user_credentials is None:
        return _render_full_mirror(source_path, out_path, meta_path,
                                   exclude=exclude, pool_dead=pool_dead,
                                   include_owner_only=include_owner_only)

    source_bytes = source_path.read_bytes()
    doc = _sh.yaml_load(source_bytes)
    if not isinstance(doc, dict):
        raise ValueError(f'{source_path}: not a mapping')
    proxies = doc.get('proxies') or []
    whitelist = load_json_list(share_nodes_path)
    if not include_owner_only:
        exclude = exclude + owner_only_names(proxies)

    if scope == 'full':
        public_rules = list(doc.get('rules') or [])
        drop, _, _ = plan_drop(proxies, public_rules, exclude, pool_dead)
        picked = select_nodes_full(proxies, sorted(drop))
        kept_names = {p['name'] for p in picked}
        source_names = {str(p['name']) for p in proxies if isinstance(p, dict) and p.get('name')}
        public_groups = prune_groups(
            doc.get('proxy-groups') or [], drop | (source_names - kept_names))
    else:
        picked = select_nodes(proxies, whitelist, exclude + pool_dead)
        public_groups, public_rules = None, None
    assert_no_owner_only(picked, include_owner_only)
    names = [p['name'] for p in picked]
    if not names:
        raise ValueError('render produced zero nodes; refusing to publish an empty subscription')

    if user_credentials is not None:
        _rules.substitute_credentials(picked, user_credentials, cred_map or [])

    final_groups = public_groups
    final_rules = public_rules
    relay_dropped = 0
    relay_added = False
    if SUBSCRIBER_RELAY and user_credentials is not None:
        relay_cred = (user_credentials.get(SUBSCRIBER_RELAY_CRED_KEY) or {}).get('uuid')
        if relay_cred:
            picked.append(relay_node_for(user_name, str(relay_cred)))
            picked.append(relay_mesh_node_for(user_name, str(relay_cred)))
            relay_added = True
        pre_relay_names = {p['name'] for p in picked}
        relay_dropped = apply_subscriber_relay(picked, relay=relay_added)
        names = [p['name'] for p in picked]
        if not names:
            raise ValueError('render produced zero nodes; refusing to publish an empty subscription')
        if relay_dropped:
            dropped_by_relay = pre_relay_names - set(names)
            final_groups = prune_subscriber_groups(
                public_groups or [], dropped_by_relay, final_rules or [])

    ingress_group: Optional[Dict[str, Any]] = None
    if user_credentials is not None and ingress_entries:
        ingress_proxies = _ingress.build_proxies(ingress_entries, {'id': user_id})
        existing = {p.get('name') for p in picked if isinstance(p, dict)}
        ingress_proxies = {n: p for n, p in ingress_proxies.items() if n not in existing}
        ingress_names = list(ingress_proxies.keys())
        picked.extend(ingress_proxies.values())
        names = [p['name'] for p in picked]
        ingress_group = _ingress.build_group(ingress_names)

    if scope != 'full':
        relay_hops = {SUBSCRIBER_RELAY_GROUP, SUBSCRIBER_RELAY_MESH_NAME}
        auto = dict(PUBLIC_GROUPS[1])
        auto['proxies'] = [n for n in names if n not in relay_hops]
        proxy_grp = dict(PUBLIC_GROUPS[0])
        proxy_grp['proxies'] = ['AUTO', 'DIRECT']
        final_groups = [proxy_grp, auto]
        final_rules = list(PUBLIC_RULES)

    if relay_added:
        if not any(isinstance(g, dict) and g.get('name') == SUBSCRIBER_RELAY_MESH_GROUP
                   for g in (final_groups or [])):
            final_groups = (final_groups or []) + [relay_pool_group_for()]
        match_target = _match_target(final_rules or [])
        for g in final_groups or []:
            if (isinstance(g, dict) and isinstance(g.get('proxies'), list)
                    and g.get('name') == match_target
                    and SUBSCRIBER_RELAY_MESH_GROUP not in g['proxies']):
                g['proxies'].append(SUBSCRIBER_RELAY_MESH_GROUP)

    if ingress_group is not None:
        if not any(isinstance(g, dict) and g.get('name') == ingress_group['name']
                   for g in (final_groups or [])):
            final_groups = (final_groups or []) + [ingress_group]
        match_target = _match_target(final_rules or [])
        for g in final_groups or []:
            if (isinstance(g, dict) and isinstance(g.get('proxies'), list)
                    and g.get('name') == match_target
                    and ingress_group['name'] not in g['proxies']):
                g['proxies'].append(ingress_group['name'])

    if user_credentials is not None:
        final_rules = with_server_direct_rules(final_rules or [], picked)

    public = {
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
        'proxies': picked,
        'proxy-groups': final_groups,
        'rules': final_rules,
    }

    body = yaml.safe_dump(
        public, allow_unicode=True, sort_keys=False, default_flow_style=False
    )

    if other_secrets:
        leaked = [s for s in other_secrets if len(s) >= 8 and s in body]
        if leaked:
            raise ValueError(
                'per-user leak gate: output contains other users\' credentials')

    sha = hashlib.sha256(body.encode('utf-8')).hexdigest()
    store_io.atomic_write_text(
        out_path, body, mode=0o640, preserve_owner=False,
        fsync=False, prefix='mango-share-')

    meta = {
        'render_rev': RENDER_REV,
        'scope': scope,
        'sha256': sha,
        'node_count': len(picked),
        'source_sha256': hashlib.sha256(source_bytes).hexdigest(),
        'source_node_count': len(proxies),
        'whitelist_count': len(whitelist),
        'relay_dropped': relay_dropped if (SUBSCRIBER_RELAY and user_credentials is not None) else 0,
        'relay_added': relay_added,
        'generated_at': __json_ts__(),
    }
    _write_meta(meta_path, meta)
    return meta


def check_leaks(out_text: str, whitelist: List[str], proxies: List[Dict[str, Any]],
                scope: str = 'whitelist') -> List[str]:
    """Fail if non-shareable material appears in the public output."""
    bad: List[str] = []
    if scope == 'full':
        for name in (p.get('name') or '' for p in proxies):
            if any(name.startswith(pre) for pre in LOOP_GUARD_PREFIXES) and name in out_text:
                bad.append(f'loop-guard:{name}')
        return sorted(set(bad))
    wl = set(whitelist)
    secret_keys = ('uuid', 'password', 'public-key', 'private-key')
    for p in proxies:
        name = str(p.get('name') or '')
        if not name or name in wl:
            continue
        if name in out_text:
            bad.append(f'name:{name}')
        for k in secret_keys:
            v = p.get(k)
            if isinstance(v, str) and len(v) >= 8 and v in out_text:
                bad.append(f'secret:{k}:{name}')
        srv = str(p.get('server') or '')
        if srv.startswith('10.144.144.') and srv in out_text:
            bad.append(f'mesh-server:{name}')
    for pat in ('🏠home-win', '🏠家宽'):
        if pat in out_text:
            bad.append(f'home-broadband:{pat}')
    return sorted(set(bad))


def __json_ts__() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check-leaks', action='store_true',
                    help='fail if the output contains self-built/home nodes or their secrets')
    args = ap.parse_args()

    paths = default_paths()
    meta = render(paths['source'], paths['share_nodes'], paths['exclude'], paths['out'], paths['meta'],
                  pool_dead_path=paths['pool_dead'])
    print(json.dumps(meta, ensure_ascii=False))

    if args.check_leaks:
        src_doc = _sh.yaml_load(paths['source'].read_bytes())
        wl = load_json_list(paths['share_nodes'])
        out_text = paths['out'].read_text(encoding='utf-8')
        bad = check_leaks(out_text, wl, src_doc.get('proxies') or [],
                          scope=share_scope())
        if bad:
            print('LEAK DETECTED:\n  ' + '\n  '.join(bad), file=sys.stderr)
            return 2
        print('leak check: clean')
    return 0


if __name__ == '__main__':
    sys.exit(main())
