#!/usr/bin/env python3
"""User accounts, quotas & traffic ingest for mango-share.

users.json: [{id, username, password:{scrypt,salt,n,r,p}, role, status,
              quota_bytes, reset_day, expire_ts, used_bytes, cycle_start,
              token_id, created, notes}]
- Auth/session/CSRF/lockout primitives live in auth.py and are re-exported here.
- CLI subcommands live in users_cli.py.
- Quota & ingest idempotency: callers may pass a non-empty `batch_id` with
  each delivery; dedupe state is persisted to traffic-batches.json BEFORE
  users.json under the same flock so a crash between writes never double-counts.
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import auth
from auth import (  # noqa: F401 - re-exported for callers/tests
    CSRF_COOKIE,
    CSRF_TTL,
    EMAIL_RE,
    LOCK_SECONDS,
    LOCK_THRESHOLD,
    MIN_PASSWORD_LEN,
    SCRYPT_DK,
    SCRYPT_N,
    SCRYPT_P,
    SCRYPT_R,
    SECRET_MODE,
    SESSION_COOKIE,
    SESSION_TTL,
    SESSION_VERSION,
    ScryptBusy,
    _login_fails,
    clear_login_fails,
    export_link_ok,
    hash_password,
    issue_session,
    load_secret,
    login_lockout_remaining,
    new_csrf_token,
    read_session,
    reset_login_guard,
    secret_file,
    session_needs_slide,
    sign_export,
    validate_email,
    validate_password,
    verify_dummy_password,
    verify_password,
)
from share_constants import state_dir
from state_backup import rotate_log_if_large, snapshot
import store_io

USER_MODE = 0o640
USERNAME_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{2,31}$')
_LOGIN_FAILS_MAX = auth.LOGIN_FAILS_MAX

_USERS_CACHE = store_io.MtimeCache()
_SNAPSHOT_GUARD = threading.local()


def record_login_fail(ip: str, username: str, now: Optional[int] = None) -> None:
    """Delegate to auth.record_login_fail while honoring overrides of users._LOGIN_FAILS_MAX."""
    auth.record_login_fail(ip, username, now=now, max_entries=_LOGIN_FAILS_MAX)


def users_file(env: Optional[Dict[str, str]] = None) -> Path:
    env = env or os.environ
    return state_dir(env) / 'users.json'


def ingest_file(env: Optional[Dict[str, str]] = None) -> Path:
    env = env or os.environ
    return state_dir(env) / 'traffic-ingest.log'


def daily_usage_file(base: Path) -> Path:
    """Durable per-day totals sibling of the stores in *base*."""
    return base.parent / 'usage-daily.json'


def cli_actor() -> str:
    try:
        return f'cli:{getpass.getuser()}'
    except OSError:
        return 'cli:unknown'


def audit_cli(action: str, target: str = '', **detail) -> None:
    try:
        append_audit({'actor': cli_actor(), 'action': f'cli.{action}',
                      'target': target, **detail})
    except OSError:
        pass


def audit_file(env: Optional[Dict[str, str]] = None) -> Path:
    env = env or os.environ
    return state_dir(env) / 'audit.log'


def append_audit(entry: Dict[str, Any], env: Optional[Dict[str, str]] = None) -> None:
    """Append one admin-action audit record (append-only, best-effort)."""
    record = {'at': int(time.time()), **entry}
    p = audit_file(env)
    store_io.append_jsonl_locked(
        p, [json.dumps(record, ensure_ascii=False)], rotate_fn=rotate_log_if_large)


locked = store_io.file_lock


def load(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise ValueError(f'{path}: expected a JSON list')
    return data


def load_cached(path: Path) -> List[Dict[str, Any]]:
    """Read-only fast path: thread-safe mtime-keyed cache."""
    return _USERS_CACHE.get_or_load(path, load, default=list, lock_on_miss=True)


def save(path: Path, records: List[Dict[str, Any]]) -> None:
    if not getattr(_SNAPSHOT_GUARD, 'skip', False):
        snapshot(path)
    store_io.atomic_write_text(
        path,
        json.dumps(records, ensure_ascii=False, indent=2) + '\n',
        mode=USER_MODE,
        preserve_owner=True,
        owner_from_parent=True,
        fsync=True,
        prefix='users-',
    )
    _USERS_CACHE.invalidate(path)


# ---------------------------------------------------------------- accounts

def find_by_username(records: List[Dict[str, Any]], username: str) -> Optional[Dict[str, Any]]:
    want = (username or '').strip().lower()
    for r in records:
        if str(r.get('username', '')).lower() == want:
            return r
    return None


def find_by_id(records: List[Dict[str, Any]], uid: str) -> Optional[Dict[str, Any]]:
    for r in records:
        if str(r.get('id', '')) == str(uid or ''):
            return r
    return None


def find_by_token_id(records: List[Dict[str, Any]], token_id: str) -> Optional[Dict[str, Any]]:
    for r in records:
        if str(r.get('token_id') or '') == str(token_id or ''):
            return r
    return None


def create_user(path: Path, username: str, password: str, *, role: str = 'user',
                quota_bytes: int = 0, reset_day: int = 1, expire_ts: int = 0,
                notes: str = '', token_id: str = '', email: str = '',
                now: Optional[int] = None) -> Dict[str, Any]:
    """Create one account; raises ValueError on any invalid input."""
    username = (username or '').strip().lower()
    if not USERNAME_RE.match(username):
        raise ValueError('用户名需为 3-32 位小写字母/数字/_/-，且以字母或数字开头')
    err = validate_password(password)
    if err:
        raise ValueError(err)
    quota_bytes = max(0, int(quota_bytes or 0))
    reset_day = min(28, max(1, int(reset_day or 1)))
    expire_ts = max(0, int(expire_ts or 0))
    role = role if role in ('user', 'admin') else 'user'
    err = validate_email(email)
    if err:
        raise ValueError(err)
    now = int(now or time.time())
    with locked(path):
        records = load(path)
        if find_by_username(records, username):
            raise ValueError(f'用户名已存在: {username}')
        ids = {str(r.get('id') or '') for r in records}
        uid = 'u-' + secrets.token_hex(8)
        while uid in ids:
            uid = 'u-' + secrets.token_hex(8)
        rec = {
            'id': uid,
            'username': username,
            'password': hash_password(password),
            'role': role,
            'status': 'active',
            'quota_bytes': quota_bytes,
            'reset_day': reset_day,
            'expire_ts': expire_ts,
            'used_bytes': 0,
            'cycle_start': now,
            'session_epoch': 0,
            'token_id': str(token_id or ''),
            'email': (email or '').strip().lower(),
            'credentials': {},
            'created': now,
            'notes': notes or '',
        }
        records.append(rec)
        save(path, records)
    return rec


def update_user(path: Path, uid: str, mutate) -> Dict[str, Any]:
    """Apply mutate(rec) under the store lock; returns the updated record."""
    with locked(path):
        records = load(path)
        rec = find_by_id(records, uid)
        if rec is None:
            raise KeyError(f'user not found: {uid}')
        mutate(rec)
        save(path, records)
        return rec


def _update_by_name(path: Path, username: str, mutate) -> Dict[str, Any]:
    with locked(path):
        records = load(path)
        rec = find_by_username(records, username)
        if rec is None:
            raise SystemExit(f'user not found: {username}')
        mutate(rec)
        save(path, records)
        return rec


def _password_mutation(new_password: str):
    """Bump session_epoch on password change so existing cookies die at once."""
    err = validate_password(new_password)
    if err:
        raise ValueError(err)
    h = hash_password(new_password)

    def _m(r: Dict[str, Any]) -> None:
        r['password'] = h
        r['session_epoch'] = int(r.get('session_epoch', 0) or 0) + 1

    return _m


def set_password(path: Path, uid: str, new_password: str) -> Dict[str, Any]:
    return update_user(path, uid, _password_mutation(new_password))


def set_password_by_name(path: Path, username: str, new_password: str) -> Dict[str, Any]:
    return _update_by_name(path, username, _password_mutation(new_password))


# ------------------------------------------------- per-node credentials

def _node_uuid(uid: str, node: str) -> str:
    """Deterministic per-(user,node) UUID."""
    raw = hashlib.sha256(f'mango-connect:{uid}:{node}'.encode('utf-8')).digest()
    b = bytearray(raw[:16])
    b[6] = (b[6] & 0x0F) | 0x50
    b[8] = (b[8] & 0x3F) | 0x80
    h = b.hex()
    return f'{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}'


def ensure_node_credentials(path: Path, node: str) -> List[Dict[str, Any]]:
    """Assign a stable per-user UUID for `node` to every active account."""
    node = (node or '').strip()
    if not node or '/' in node or not re.match(r'^[A-Za-z0-9_-]{1,64}$', node):
        raise ValueError('node name must be 1-64 chars of A-Za-z0-9_-')
    out: List[Dict[str, Any]] = []
    with locked(path):
        records = load(path)
        changed = False
        for r in records:
            if r.get('status') != 'active':
                continue
            creds = r.setdefault('credentials', {})
            if not isinstance(creds, dict):
                creds = {}
                r['credentials'] = creds
            if node not in creds:
                creds[node] = {'uuid': str(uuid.uuid4()),
                               'created': int(time.time())}
                changed = True
            out.append({
                'name': str(r.get('username')),
                'uuid': creds[node]['uuid'],
                'password': creds[node]['uuid'],
            })
        if changed:
            save(path, records)
    return out


def rotate_node_credential(path: Path, username: str, node: str) -> Dict[str, Any]:
    """Replace a user's stored uuid for one node with a fresh RFC 4122 UUIDv4."""
    node = (node or '').strip()

    def _m(r: Dict[str, Any]) -> None:
        creds = r.setdefault('credentials', {})
        if node not in creds:
            raise KeyError(f'no credential for node [{node}] (run gen-node-users first)')
        creds[node] = {'uuid': str(uuid.uuid4()), 'rotated': int(time.time())}

    return _update_by_name(path, username, _m)


# ---------------------------------------------------------------- cycles & quota

def _period_start(ts: int, reset_day: int) -> int:
    """Start of the billing period containing ts (local time, day 1-28)."""
    t = time.localtime(ts)
    y, m = t.tm_year, t.tm_mon
    if t.tm_mday < reset_day:
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return int(time.mktime((y, m, reset_day, 0, 0, 0, 0, 0, -1)))


def monthly_reset(rec: Dict[str, Any], now: Optional[int] = None) -> bool:
    """Lazy period rollover: zero used_bytes once period start passes cycle_start."""
    now = int(now or time.time())
    start = _period_start(now, int(rec.get('reset_day', 1) or 1))
    if start > int(rec.get('cycle_start', 0) or 0):
        rec['cycle_start'] = start
        rec['used_bytes'] = 0
        return True
    return False


def refresh_cycle(path: Path, rec: Dict[str, Any], now: Optional[int] = None) -> Dict[str, Any]:
    """Persist a lazy monthly reset for rec (matched by id) if one is due."""
    probe = dict(rec)
    if not monthly_reset(probe, now):
        return rec
    now = int(now or time.time())
    return update_user(path, rec['id'], lambda r: monthly_reset(r, now))


def check_service(rec: Dict[str, Any], now: Optional[int] = None) -> tuple:
    """Distribution-layer service gate: disabled / expired / over quota."""
    now = int(now or time.time())
    if rec.get('status') == 'disabled':
        return False, 'disabled'
    expire = int(rec.get('expire_ts') or 0)
    if expire and now >= expire:
        return False, 'expired'
    quota = int(rec.get('quota_bytes') or 0)
    if quota and int(rec.get('used_bytes', 0) or 0) >= quota:
        return False, 'quota_exceeded'
    return True, ''


def refresh_and_check(path: Path, rec: Dict[str, Any],
                      now: Optional[int] = None) -> tuple:
    """Roll the billing period if due (persisted), then run the service gate."""
    fresh = refresh_cycle(path, rec, now)
    ok, reason = check_service(fresh, now)
    return fresh, ok, reason


def set_status(path: Path, uid: str, status: str) -> Dict[str, Any]:
    """Enable/disable an account and bump session_epoch to revoke web sessions."""
    if status not in ('active', 'disabled'):
        raise ValueError(f'invalid status: {status}')

    def _m(r: Dict[str, Any]) -> None:
        r['status'] = status
        r['session_epoch'] = int(r.get('session_epoch', 0) or 0) + 1

    return update_user(path, uid, _m)


# ---------------------------------------------------------------- ingest

MAX_BYTE_COUNT = 10 ** 13          # 10 TB per single (user, direction) line
TRAFFIC_BATCH_TTL = 48 * 3600     # dedupe ids expire after two days
TRAFFIC_BATCH_BUDGET = 4 * 1024 * 1024  # bounded by serialized size (~130k ids)
DAILY_USAGE_KEEP_DAYS = 120       # >= usage_stats._MAX_WINDOW_DAYS (90d)


def _batch_key(batch_id: str) -> str:
    return hashlib.sha256(str(batch_id).encode('utf-8')).hexdigest()[:32]


def batches_file(path: Path) -> Path:
    raw = os.environ.get('SHARE_TRAFFIC_BATCH_FILE')
    return Path(raw) if raw else path.parent / 'traffic-batches.json'


def _load_batches(path: Path) -> Dict[str, int]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    raw = data.get('batches') if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, int] = {}
    for key, value in raw.items():
        try:
            out[str(key)] = int(value)
        except (TypeError, ValueError):
            continue
    return out


def _save_batches(path: Path, batches: Dict[str, int], now: int) -> None:
    """Persist the dedupe set atomically within TRAFFIC_BATCH_BUDGET."""
    cutoff = now - TRAFFIC_BATCH_TTL
    kept = {k: v for k, v in batches.items() if v >= cutoff}
    payload = json.dumps({'batches': kept}, separators=(',', ':')).encode('utf-8')
    if len(payload) > TRAFFIC_BATCH_BUDGET:
        newest_first = sorted(kept.items(), key=lambda kv: kv[1], reverse=True)
        keep_n = len(newest_first)
        while keep_n > 0:
            candidate = dict(newest_first[:keep_n])
            payload = json.dumps({'batches': candidate},
                                 separators=(',', ':')).encode('utf-8')
            if len(payload) <= TRAFFIC_BATCH_BUDGET:
                kept = candidate
                break
            keep_n -= max(1, keep_n // 10)
        else:
            payload = b'{"batches":{}}'
    store_io.atomic_write_bytes(
        path, payload, mode=SECRET_MODE, preserve_owner=False,
        fsync=True, prefix=path.name + '-')


def _byte_count(entry: Dict[str, Any], key: str) -> Optional[int]:
    if key not in entry:
        return 0
    value = entry[key]
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > MAX_BYTE_COUNT:
        return None
    return value


def add_usage(path: Path, updates: List[Any], node: str,
              now: Optional[int] = None, max_updates: int = 1000,
              batch_id: Optional[str] = None) -> Dict[str, Any]:
    """Accumulate per-user byte deltas reported by node agents / relay-meter."""
    if not isinstance(updates, list):
        raise ValueError('updates must be a list')
    now = int(now or time.time())
    accepted, skipped = 0, []
    lines: List[str] = []
    valid_updates: List[Dict[str, Any]] = []
    duplicate = False
    if batch_id:
        batch_id = str(batch_id)
        if len(updates) > max_updates:
            raise ValueError(f'updates exceeds {max_updates} for a batch_id; shard it')
    with locked(path):
        records = load(path)
        bpath = batches_file(path) if batch_id else None
        batches = _load_batches(bpath) if bpath is not None else {}
        bkey = _batch_key(batch_id) if batch_id else None
        if batch_id and (bkey in batches or batch_id in batches):
            duplicate = True
        if not duplicate:
            by_name = {str(r.get('username', '')).lower(): r for r in records}
            changed = False
            for u in updates[:max_updates]:
                if not isinstance(u, dict):
                    continue
                name = str(u.get('user', '')).strip().lower()
                up = _byte_count(u, 'up')
                down = _byte_count(u, 'down')
                if up is None or down is None:
                    skipped.append({'user': name, 'reason': 'invalid'})
                    continue
                valid_updates.append({'user': name, 'up': up, 'down': down})
                lines.append(json.dumps({'user': name, 'node': node, 'up': up,
                                         'down': down, 'at': now}, ensure_ascii=False))
                rec = by_name.get(name)
                if rec is None:
                    skipped.append({'user': name, 'reason': 'unknown'})
                    continue
                monthly_reset(rec, now)
                rec['used_bytes'] = int(rec.get('used_bytes', 0) or 0) + up + down
                accepted += 1
                changed = True
            if bpath is not None:
                batches[bkey] = now
                # Crash safety: persist batch id BEFORE user counters.
                _save_batches(bpath, batches, now)
            if changed:
                _SNAPSHOT_GUARD.skip = True
                try:
                    save(path, records)
                finally:
                    _SNAPSHOT_GUARD.skip = False
    if duplicate:
        return {'accepted': 0, 'skipped': [], 'duplicate': True}
    _append_ingest_log(path.parent / 'traffic-ingest.log', lines)
    if valid_updates:
        _record_daily_usage(path.parent / 'usage-daily.json', now, valid_updates)
    return {'accepted': accepted, 'skipped': skipped}


def _record_daily_usage(store_path: Path, now: int,
                        updates: List[Any]) -> None:
    """Fold one ingest batch into usage-daily.json ({day: {user: [up, down]}})."""
    try:
        per_user: Dict[str, List[int]] = {}
        for u in updates:
            if not isinstance(u, dict):
                continue
            name = str(u.get('user', '')).strip().lower()
            if not name:
                continue
            try:
                up = max(0, int(u.get('up', 0) or 0))
                down = max(0, int(u.get('down', 0) or 0))
            except (TypeError, ValueError):
                continue
            if not up and not down:
                continue
            bucket = per_user.setdefault(name, [0, 0])
            bucket[0] += up
            bucket[1] += down
        if not per_user:
            return
        with locked(store_path):
            try:
                store = json.loads(store_path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                store = {}
            if not isinstance(store, dict):
                store = {}
            day = time.strftime('%Y-%m-%d', time.localtime(now))
            day_bucket = store.setdefault(day, {})
            for name, (up, down) in per_user.items():
                cur = day_bucket.get(name)
                cur = [int(cur[0]), int(cur[1])] if isinstance(cur, list) and len(cur) == 2 else [0, 0]
                cur[0] += up
                cur[1] += down
                day_bucket[name] = cur
            cutoff = time.strftime('%Y-%m-%d', time.localtime(
                now - DAILY_USAGE_KEEP_DAYS * 86400))
            for old in [d for d in store if str(d) < cutoff]:
                del store[old]
            payload = json.dumps(store, ensure_ascii=False, separators=(',', ':'))
            store_io.atomic_write_text(
                store_path, payload, mode=USER_MODE, preserve_owner=True,
                fsync=False, prefix='usage-daily-')
    except OSError:
        pass


def _append_ingest_log(log_path: Path, lines: List[str]) -> None:
    try:
        store_io.append_jsonl_locked(log_path, lines, rotate_fn=rotate_log_if_large)
    except OSError as e:
        sys.stderr.write(f'mango-share WARN ingest log append failed: {e!r}\n')


# ---------------------------------------------------------------- formatting

def fmt_bytes(n: int) -> str:
    n = float(n or 0)
    if n < 1024:
        return f'{int(n)} B'
    for unit in ('KB', 'MB', 'GB', 'TB'):
        n /= 1024
        if n < 1024:
            return f'{n:.1f} {unit}'
    return f'{n:.1f} TB'


def usage_view(rec: Dict[str, Any]) -> str:
    quota = int(rec.get('quota_bytes') or 0)
    used = int(rec.get('used_bytes') or 0)
    if quota <= 0:
        return f'{fmt_bytes(used)} / 不限量'
    pct = min(100.0, used / quota * 100)
    return f'{fmt_bytes(used)} / {fmt_bytes(quota)} ({pct:.0f}%)'


def main() -> int:
    import users_cli
    return users_cli.main()


if __name__ == '__main__':
    sys.exit(main())
