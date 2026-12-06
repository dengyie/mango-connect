"""Regression tests for P1/P2 review fixes and refactored module boundaries."""

from __future__ import annotations

import importlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
AGENT_DIR = ROOT / 'scripts' / 'node-agent'


def _ensure_paths() -> None:
    for p in (str(SRC), str(AGENT_DIR)):
        if p not in sys.path:
            sys.path.insert(0, p)


class _HttpHarness(unittest.TestCase):
    def setUp(self) -> None:
        _ensure_paths()
        import yaml
        import server as srv_mod

        self._old_env = {k: os.environ.get(k)
                         for k in ('SHARE_STATE_DIR', 'SHARE_CLASH_DIR',
                                   'SHARE_PUBLIC_HOST', 'SHARE_PER_USER_YAML')}
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        os.environ['SHARE_STATE_DIR'] = str(self.root)
        clash = self.root / 'airports'
        clash.mkdir(parents=True)
        pool = {
            'proxies': [
                {'name': '[自建] demo-reality', 'type': 'vless', 'server': '1.2.3.4',
                 'port': 443, 'uuid': 'DEMO-UUID-1234', 'tls': True,
                 'flow': 'xtls-rprx-vision', 'servername': 'apple.com',
                 'reality-opts': {'public-key': 'PKDEMO0123456789abcdef', 'short-id': '01'},
                 'client-fingerprint': 'chrome'},
            ],
            'proxy-groups': [],
            'rules': [],
        }
        (clash / 'mango-clash.yaml').write_text(yaml.safe_dump(pool), encoding='utf-8')
        (self.root / 'share-nodes.json').write_text(
            json.dumps(['[自建] demo-reality']), encoding='utf-8')
        (self.root / 'exclude.json').write_text('[]', encoding='utf-8')
        os.environ['SHARE_CLASH_DIR'] = str(self.root)
        os.environ['SHARE_PUBLIC_HOST'] = 'http://127.0.0.1.local'
        importlib.reload(srv_mod)
        srv_mod.constant_delay = lambda: None
        self.srv_mod = srv_mod
        self.httpd = ThreadingHTTPServer(('127.0.0.1', 0), srv_mod.Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        for k, v in self._old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        importlib.reload(self.srv_mod)
        self.tmp.cleanup()

    def _req(self, path: str, *, headers: dict | None = None,
             data: bytes | None = None):
        class _NoRedir(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                return None

        opener = urllib.request.build_opener(_NoRedir())
        req = urllib.request.Request(
            f'http://127.0.0.1:{self.port}{path}',
            data=data, headers=headers or {},
            method='POST' if data is not None else 'GET',
        )
        try:
            with opener.open(req, timeout=5) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()


class ReviewHardeningHttpTests(_HttpHarness):
    def test_sliding_session_does_not_swallow_csrf_cookie(self):
        import users
        admin = users.create_user(users.users_file(), 'admin1', 'adminpass123', role='admin')
        secret = users.load_secret()
        # Issue a cookie with short TTL (< SESSION_TTL/2) so session_needs_slide() triggers.
        tok = users.issue_session(secret, admin['id'], ttl=60, epoch=0)
        status, headers, _ = self._req(
            '/dashboard',
            headers={'Cookie': f'{users.SESSION_COOKIE}={tok}'},
        )
        self.assertEqual(status, 200)
        set_cookies = headers.get_all('Set-Cookie') or []
        names = [c.split('=', 1)[0] for c in set_cookies]
        self.assertIn(users.SESSION_COOKIE, names)
        self.assertIn(users.CSRF_COOKIE, names)

        # Same guarantee for /dashboard/usage
        status2, headers2, _ = self._req(
            '/dashboard/usage',
            headers={'Cookie': f'{users.SESSION_COOKIE}={tok}'},
        )
        self.assertEqual(status2, 200)
        names2 = [c.split('=', 1)[0] for c in (headers2.get_all('Set-Cookie') or [])]
        self.assertIn(users.SESSION_COOKIE, names2)
        self.assertIn(users.CSRF_COOKIE, names2)

    def test_sub_export_resets_stale_monthly_usage_in_userinfo(self):
        import tokens
        import users
        u = users.create_user(users.users_file(), 'alice', 'alicepass123', quota_bytes=10 << 30)
        trec, _ = tokens.create_token(tokens.token_file(), 'alice', owner=u['id'],
                                      secret=users.load_secret())
        # Cycle from 2020 should roll over and clear used_bytes before userinfo header.
        old_cycle = 1577836800
        users.update_user(users.users_file(), u['id'],
                          lambda r: r.update(token_id=trec['id'], used_bytes=555555,
                                             cycle_start=old_cycle))
        secret = users.load_secret()
        exp = int(time.time()) + 3600
        sig = users.sign_export(secret, u['id'], exp, trec['id'])
        status, headers, _ = self._req(
            f'/sub/export?u={u["id"]}&e={exp}&k={trec["id"]}&s={sig}')
        self.assertEqual(status, 200)
        self.assertIn('download=0', headers.get('subscription-userinfo') or '')

    def test_admin_merges_last_used_map(self):
        import tokens
        import users
        admin = users.create_user(users.users_file(), 'admin1', 'adminpass123', role='admin')
        u = users.create_user(users.users_file(), 'bob', 'bobpass12345')
        trec, raw_tok = tokens.create_token(tokens.token_file(), 'bob', owner=u['id'],
                                            secret=users.load_secret())
        users.update_user(users.users_file(), u['id'], lambda r: r.update(token_id=trec['id']))
        # Poll /sub/<tok> so last_used cache updates without mutating tokens.json.
        st_sub, _, _ = self._req(f'/sub/{raw_tok}')
        self.assertEqual(st_sub, 200)
        self.assertGreater(tokens.last_used_map(tokens.token_file()).get(trec['id'], 0), 0)

        secret = users.load_secret()
        sess = users.issue_session(secret, admin['id'], epoch=0)
        with mock.patch.object(self.srv_mod.pages, 'admin_page', return_value='ok') as m_admin:
            st, _, _ = self._req('/admin', headers={'Cookie': f'{users.SESSION_COOKIE}={sess}'})
        self.assertEqual(st, 200)
        tokens_by_id = m_admin.call_args[0][1]
        self.assertGreater(tokens_by_id[trec['id']]['last_used'], 0)

    def test_convert_failure_falls_back_to_yaml_content_type(self):
        import tokens
        _, raw_tok = tokens.create_token(tokens.token_file(), 'alice')
        (self.root / 'public-clash.yaml').write_text('not: a: valid: [mapping\n', encoding='utf-8')
        with mock.patch.object(self.srv_mod.STATE, 'resolve_user_render',
                               return_value=(self.root / 'public-clash.yaml', False)):
            st, headers, body = self._req(f'/sub/{raw_tok}?fmt=singbox')
        self.assertEqual(st, 200)
        self.assertIn('text/yaml', headers.get('Content-Type') or '')
        self.assertEqual(body, b'not: a: valid: [mapping\n')

    def test_per_user_sub_preserves_format_suffix(self):
        import tokens
        import users
        u = users.create_user(users.users_file(), 'demo1', 'demopass1234')
        trec, raw_tok = tokens.create_token(tokens.token_file(), 'demo1', owner=u['id'],
                                            secret=users.load_secret())
        users.update_user(users.users_file(), u['id'], lambda r: r.update(token_id=trec['id']))
        per_user_path = self.root / 'demo1.yaml'
        per_user_path.write_text((self.root / 'airports' / 'mango-clash.yaml').read_text(encoding='utf-8'),
                                 encoding='utf-8')
        with mock.patch.object(self.srv_mod.STATE, 'resolve_user_render',
                               return_value=(per_user_path, False)):
            st, headers, _ = self._req(f'/sub/{raw_tok}?fmt=singbox')
        self.assertEqual(st, 200)
        self.assertEqual(headers.get('profile-title'), 'mango-connect-demo1-singbox')
        self.assertIn('filename=mango-connect-demo1-singbox',
                      headers.get('Content-Disposition') or '')

    def test_log_request_redacts_token_with_prefix_only(self):
        fake = object.__new__(self.srv_mod.Handler)
        fake.path = '/sub/secretToken987654321?fmt=clash'
        fake.command = 'GET'
        buf = io.StringIO()
        with mock.patch.object(sys, 'stderr', buf):
            fake.log_request(200)
        out = buf.getvalue()
        self.assertIn('/sub/secr…', out)
        self.assertNotIn('secretToken987654321', out)


class ReviewHardeningUnitTests(unittest.TestCase):
    def setUp(self) -> None:
        _ensure_paths()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_tokens_multi_store_cache_isolation_and_touch_debounce(self):
        import tokens
        tpath = self.root / 'tokens.json'
        npath = self.root / 'nodes.json'
        t1, _ = tokens.create_token(tpath, 'sub-user')
        n1, _ = tokens.create_token(npath, 'node-box')
        self.assertEqual([r['name'] for r in tokens.load_cached(tpath)], ['sub-user'])
        self.assertEqual([r['name'] for r in tokens.load_cached(npath)], ['node-box'])

        # Touching two tokens in rapid succession must track both separately.
        tokens.touch(t1, tpath)
        tokens.touch(n1, npath)
        self.assertIn(t1['id'], tokens.last_used_map(tpath))
        self.assertIn(n1['id'], tokens.last_used_map(npath))

    def test_clients_safe_asset_url_rejects_traversal_and_query(self):
        import clients
        prefix = 'https://dl.example.com/'
        self.assertTrue(clients._safe_asset_url('https://dl.example.com/a/b.apk', prefix))
        for bad in (
            'https://dl.example.com/a/../secret',
            'https://dl.example.com/a/b.apk?token=1',
            'https://dl.example.com/a/b.apk#frag',
            'https://dl.example.com/a/b c.apk',
            'https://dl.example.com/a/b\nc.apk',
            'javascript:alert(1)',
        ):
            self.assertFalse(clients._safe_asset_url(bad, prefix))

    def test_relay_usage_keeps_in_memory_state_when_disk_full(self):
        import relay_usage
        sec = self.root / 'sec'
        tok = self.root / 'tok'
        sec.write_text('s', encoding='utf-8')
        tok.write_text('t', encoding='utf-8')
        cfg = {
            'api': 'http://127.0.0.1:9090',
            'secret_file': str(sec),
            'token_file': str(tok),
            'ingest_url': 'http://127.0.0.1:2054/ingest/traffic',
            'node': 'relay-test',
            'inbound_name': 'MANGO-RELAY',
            'timeout': 5,
            'stale_after': 60,
            'state_file': str(self.root / 'relay-state.json'),
        }
        posted = []

        def fake_post(url, node, t, updates, timeout=20, batch_id=''):
            posted.append((updates, batch_id))
            return {'ok': True}

        conns_t1 = [{'id': 'c1', 'upload': 100, 'download': 200,
                     'metadata': {'inboundName': 'MANGO-RELAY', 'inboundUser': 'alice'}}]
        conns_t2 = [{'id': 'c1', 'upload': 250, 'download': 500,
                     'metadata': {'inboundName': 'MANGO-RELAY', 'inboundUser': 'alice'}}]
        with mock.patch.object(relay_usage, 'controller_connections',
                               side_effect=[conns_t1, conns_t2, conns_t2]), \
             mock.patch.object(relay_usage, 'post_ingest', side_effect=fake_post):
            # Tick 1 establishes connection watermark
            active, state = relay_usage.run_tick(cfg, {})
            self.assertTrue(active)
            self.assertEqual(len(posted), 0)
            # Tick 2 sees growth -> posts delta once with idempotent batch_id
            active2, state = relay_usage.run_tick(cfg, state)
            self.assertTrue(active2)
            self.assertEqual(len(posted), 1)
            self.assertEqual(posted[0][0]['alice'], {'up': 150, 'down': 300})
            self.assertTrue(posted[0][1])
            # Tick 3 unchanged counters -> watermark stays in memory even without disk save
            active3, state = relay_usage.run_tick(cfg, state)
            self.assertTrue(active3)
            self.assertEqual(len(posted), 1)

    def test_render_rules_ipv6_private_and_qx_escaping(self):
        import format_converters
        import render_rules
        self.assertTrue(render_rules._is_private_server('fd00::1'))
        self.assertTrue(render_rules._is_private_server('fe80::1'))
        self.assertFalse(render_rules._is_private_server('2606:4700:4700::1111'))

        bad_clash = {
            'proxies': [
                {'name': 'bad,name', 'type': 'trojan', 'server': '1.2.3.4',
                 'port': 443, 'password': 'pw'},
                {'name': 'good-node', 'type': 'trojan', 'server': '1.2.3.4',
                 'port': 443, 'password': 'pw'},
            ],
            'proxy-groups': [
                {'name': 'evil=group', 'type': 'select', 'proxies': ['good-node']},
                {'name': 'wrap-group', 'type': 'select', 'proxies': ['evil=group', 'good-node']},
            ],
            'rules': ['MATCH,good-node'],
        }
        qx_text, skipped = format_converters.to_qx(bad_clash)
        self.assertTrue(any(name == 'bad,name' for name, _ in skipped))
        self.assertNotIn('evil=group', qx_text)
        self.assertIn('wrap-group', qx_text)

    def test_usage_stats_log_family_sort_order(self):
        import usage_stats
        live = self.root / 'traffic-ingest.log'
        rot1 = self.root / 'traffic-ingest.log.20260101-120000'
        live.write_text('{"ts": 2}\n', encoding='utf-8')
        rot1.write_text('{"ts": 1}\n', encoding='utf-8')
        fam = usage_stats._log_family(live)
        self.assertEqual(fam, [rot1, live])

    def test_agent_varint_pattern_and_unknown_wire_types(self):
        import agent
        long_pat = 'user>>>' + 'a' * 140 + '>>>traffic>>>uplink'
        pkt = agent.pack_query_stats(long_pat, reset=True)
        # Field 1 tag 0x0a followed by 2-byte varint length (166 -> > 127)
        self.assertEqual(pkt[0], 0x0A)
        ln, pos = agent._read_varint(pkt, 1)
        self.assertEqual(ln, len(long_pat.encode('utf-8')))
        self.assertEqual(pkt[pos:pos + ln].decode('utf-8'), long_pat)

        # Unknown wire=5 (fixed32) and wire=0 field=9 must not clobber field=2 value.
        stat_buf = (
            b'\x0a\x03foo'          # field 1 = "foo"
            b'\x10\x96\x01'         # field 2 = 150
            b'\x25\x01\x02\x03\x04' # field 4, wire 5 (fixed32)
            b'\x48\x07'             # field 9, wire 0 = 7
        )
        name, val = agent._parse_stat(stat_buf)
        self.assertEqual((name, val), ('foo', 150))

    def test_ui_backdrop_shaders_usage_banner_and_icons(self):
        _ensure_paths()
        import pages
        from ui.icons import icon
        html = pages.usage_page(
            {'username': 'alice', 'used_bytes': 1024, 'quota_bytes': 2048,
             'status': 'disabled', 'expire_ts': 0, 'cycle_start': 0, 'reset_day': 1},
            'csrf-tok', 'alice',
            {'daily': [], 'by_node': [], 'total': {'up': 0, 'down': 0}},
            status_reason='disabled',
        )
        self.assertIn('账号已被停用', html)
        self.assertNotIn('tebi', html.lower())
        self.assertIn('const VERT = `', html)
        self.assertIn('const FRAG = `', html)
        self.assertIn('<svg', icon('eye'))
        self.assertIn('<svg', icon('trending-up'))

        scripts = re.findall(r'<script>(.*?)</script>', html, re.S)
        self.assertTrue(scripts)
        for sc in scripts:
            with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
                f.write(sc)
                path = f.name
            try:
                res = subprocess.run(['node', '--check', path], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, f'inline JS invalid: {res.stderr[:200]}')
            finally:
                os.unlink(path)


if __name__ == '__main__':
    unittest.main(verbosity=2)
