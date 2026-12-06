"""Authentication, password hashing, HMAC sessions/exports, and login guard."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from share_constants import state_dir
import store_io

SECRET_MODE = 0o600
SESSION_TTL = 7 * 24 * 3600
SESSION_COOKIE = 'mango_session'
CSRF_COOKIE = 'mango_csrf'
CSRF_TTL = 7 * 24 * 3600
SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_DK = 2**15, 8, 1, 32
_SCRYPT_SLOTS = 4
_SCRYPT_GATE = threading.BoundedSemaphore(_SCRYPT_SLOTS)
MIN_PASSWORD_LEN = 8
SESSION_VERSION = 1

# One @, no whitespace, sane length caps for local part / domain.
EMAIL_RE = re.compile(r'^[^@\s]{1,64}@[^@\s]{1,251}$')

# Login brute-force guard: process-local counters.
LOCK_THRESHOLD = 5
LOCK_SECONDS = 900
LOGIN_FAILS_MAX = 10_000
# key -> [lock_until, fail_count, last_fail_at]
_login_fails: Dict[str, List[int]] = {}
_login_lock = threading.Lock()

_SECRET_CACHE = store_io.MtimeCache()


class ScryptBusy(Exception):
    """Too many password derivations are already in flight; the caller
    should shed load (429) instead of multiplying memory."""


def secret_file(env: Optional[Dict[str, str]] = None) -> Path:
    env = env or os.environ
    return state_dir(env) / 'secret.key'


# ---------------------------------------------------------------- passwords

def _derive(password: str, salt: bytes, n: int, r: int, p: int, blocking: bool) -> bytes:
    """scrypt under the concurrency gate. `blocking` (admin/CLI paths) waits
    for a slot; the pre-auth login path must pass False so floods shed load
    immediately instead of piling 33MB allocations onto the box."""
    if not _SCRYPT_GATE.acquire(blocking=blocking, timeout=10 if blocking else None):
        raise ScryptBusy()
    try:
        return hashlib.scrypt(
            password.encode('utf-8'), salt=salt,
            n=n, r=r, p=p, dklen=SCRYPT_DK, maxmem=64 << 20)
    finally:
        _SCRYPT_GATE.release()


def hash_password(password: str) -> Dict[str, Any]:
    salt = secrets.token_bytes(16)
    h = _derive(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P, blocking=True)
    return {'scrypt': h.hex(), 'salt': salt.hex(),
            'n': SCRYPT_N, 'r': SCRYPT_R, 'p': SCRYPT_P}


def verify_password(rec: Dict[str, Any], password: str) -> bool:
    p = rec.get('password') or {}
    try:
        h = _derive(
            password, bytes.fromhex(str(p.get('salt', ''))),
            int(p.get('n', SCRYPT_N)), int(p.get('r', SCRYPT_R)),
            int(p.get('p', SCRYPT_P)), blocking=False)
    except (KeyError, ValueError, TypeError):
        return False
    return secrets.compare_digest(h.hex(), str(p.get('scrypt', '')))


def validate_password(password: str) -> Optional[str]:
    if len(password) < MIN_PASSWORD_LEN:
        return f'密码至少 {MIN_PASSWORD_LEN} 位'
    return None


def validate_email(email: str) -> Optional[str]:
    """Return an error message for invalid reminder emails; '' / None are
    valid (means 'no email on file'). Shared by the web face and the CLI."""
    email = (email or '').strip()
    if not email:
        return None
    if not EMAIL_RE.match(email):
        return '邮箱格式不正确'
    return None


# ---------------------------------------------------------------- sessions

def _parse_secret(path: Path) -> bytes:
    data = path.read_bytes().strip()
    try:
        raw = bytes.fromhex(data.decode('ascii'))
    except ValueError:
        raw = b''
    if len(raw) < 32:
        raise RuntimeError(f'{path} is damaged; restore it from a state snapshot')
    return raw


def load_secret(env: Optional[Dict[str, str]] = None) -> bytes:
    """Read secret.key, generating it (0600, ownership follows the state dir)
    on first use. Only minted when ABSENT: damaged files raise instead of
    silently rotating (which would log everyone out and break export links)."""
    path = secret_file(env)
    cached = _SECRET_CACHE.get_or_load(path, _parse_secret, default=None, lock_on_miss=False)
    if cached is not None:
        return cached
    with store_io.file_lock(path):
        try:
            raw = _parse_secret(path)
            _SECRET_CACHE.set(path, raw)
            return raw
        except FileNotFoundError:
            pass
        raw = secrets.token_bytes(48)
        store_io.atomic_write_bytes(
            path,
            raw.hex().encode('ascii'),
            mode=SECRET_MODE,
            preserve_owner=True,
            owner_from_parent=True,
            fsync=True,
            prefix='secret-',
        )
        _SECRET_CACHE.set(path, raw)
        return raw


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def issue_session(secret: bytes, uid: str, ttl: int = SESSION_TTL,
                  now: Optional[int] = None, epoch: int = 0) -> str:
    now = int(now or time.time())
    payload = {'uid': uid, 'exp': now + int(ttl), 'v': SESSION_VERSION,
               'e': int(epoch)}
    body = _b64e(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
    sig = hmac.new(secret, body.encode('ascii'), hashlib.sha256).hexdigest()
    return f'{body}.{sig}'


def read_session(secret: bytes, value: str, now: Optional[int] = None) -> Optional[Dict[str, Any]]:
    if not value or '.' not in value:
        return None
    body, sig = value.rsplit('.', 1)
    if not body.isascii() or not sig.isascii():
        return None
    expect = hmac.new(secret, body.encode('ascii'), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expect):
        return None
    try:
        payload = json.loads(_b64d(body))
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, dict) or payload.get('v') != SESSION_VERSION:
        return None
    exp = payload.get('exp')
    uid = payload.get('uid')
    if not isinstance(exp, int) or not isinstance(uid, str):
        return None
    if int(now or time.time()) >= exp:
        return None
    return payload


def session_needs_slide(payload: Dict[str, Any], now: Optional[int] = None) -> bool:
    """Re-issue when less than half the session TTL remains."""
    remaining = int(payload.get('exp', 0) or 0) - int(now or time.time())
    return 0 < remaining <= SESSION_TTL // 2


def new_csrf_token() -> str:
    return secrets.token_hex(16)


def sign_export(secret: bytes, uid: str, exp: int, generation: str = '') -> str:
    """HMAC signature for a long-lived export deep link binding (uid, exp, token_id)."""
    msg = f'export:{uid}:{exp}:{generation}'.encode('utf-8')
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def export_link_ok(secret: bytes, uid: str, exp: int, sig: str,
                   now: Optional[int] = None, generation: str = '',
                   current_generation: Optional[str] = None) -> bool:
    if int(exp or 0) < int(now or time.time()):
        return False
    if current_generation is not None and generation != str(current_generation):
        return False
    expect = sign_export(secret, uid, int(exp), str(generation))
    return secrets.compare_digest(expect, str(sig or ''))


# ---------------------------------------------------------------- login guard

def _fail_key(ip: str, username: str) -> str:
    return f'{ip}|{(username or "").strip().lower()}'


def login_lockout_remaining(ip: str, username: str, now: Optional[int] = None) -> int:
    """Seconds the (ip, username) pair is still locked out; 0 when free."""
    now = int(now or time.time())
    key = _fail_key(ip, username)
    with _login_lock:
        entry = _login_fails.get(key)
        if not entry:
            return 0
        lock_until = entry[0]
        if lock_until > now:
            return lock_until - now
        if lock_until:
            _login_fails.pop(key, None)
    return 0


def record_login_fail(ip: str, username: str, now: Optional[int] = None,
                      *, max_entries: Optional[int] = None) -> None:
    now = int(now or time.time())
    cap = LOGIN_FAILS_MAX if max_entries is None else max_entries
    key = _fail_key(ip, username)
    with _login_lock:
        if len(_login_fails) >= cap and key not in _login_fails:
            if not _make_room_locked(now, cap):
                return
        lock_until, count = _login_fails.get(key, (0, 0, 0))[:2]
        if lock_until and lock_until <= now:
            count = 0
        count += 1
        lock_until = now + LOCK_SECONDS if count >= LOCK_THRESHOLD else 0
        if lock_until:
            count = 0
        _login_fails[key] = [lock_until, count, now]


def _make_room_locked(now: int, cap: int = LOGIN_FAILS_MAX) -> bool:
    """Free one slot in the guard table (caller holds _login_lock)."""
    stale = [k for k, v in _login_fails.items()
             if v[0] <= now and (v[2] if len(v) > 2 else 0) <= now - LOCK_SECONDS]
    for k in stale:
        del _login_fails[k]
    if len(_login_fails) < cap:
        return True
    unlocked = [(v[2] if len(v) > 2 else 0, k)
                for k, v in _login_fails.items() if v[0] <= now]
    if not unlocked:
        return False
    del _login_fails[min(unlocked)[1]]
    return True


def clear_login_fails(ip: str, username: str) -> None:
    with _login_lock:
        _login_fails.pop(_fail_key(ip, username), None)


def reset_login_guard() -> None:
    """Forget all in-process lockout counters (ops/test hook)."""
    with _login_lock:
        _login_fails.clear()
