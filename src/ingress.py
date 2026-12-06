"""Backbone ingress manifest: fetch, validate, cache, and build sing-box proxies.

Security boundary: this module only ever handles PUBLIC backbone parameters. Secrets
(private_key, hysteria2 password material, etc.) stay on the entry host and are never
stored here or committed to the repo. Per-(user, entry) UUIDs are derived locally via
``users._node_uuid`` so no new node credentials need to be added to ``users.json``.
"""

import base64
import binascii
import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:  # imported as package (src.ingress) during tests
    from .users import _node_uuid
except ImportError:  # imported top-level with src/ on sys.path
    from users import _node_uuid

ENTRY_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
VALID_PROTOCOLS = {"vless_reality", "hysteria2"}
PUBLIC_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{43}$")  # shape pre-check (see _canonical_base64url)
SHORT_ID_RE = re.compile(r"^[0-9a-fA-F]{0,16}$")
# Bare host: only DNS-label characters or dotted IPv4; no scheme/port/path/query
# fragment or IPv6 brackets (per manifest spec).
HOST_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?$")


@dataclass
class BackboneConfig:
    """Resolved ingress configuration (all from env, all optional)."""

    share_backbone_ingress: bool = False
    share_backbone_api_base: str = "http://127.0.0.1:9100"
    share_backbone_token: str = ""
    share_backbone_pilot_users: List[str] = field(default_factory=list)
    share_backbone_state_dir: Path = Path("/var/lib/mango-sub-share")
    share_backbone_ttl: int = 300
    share_backbone_timeout: float = 5.0


def _env_number(env: Dict[str, str], key: str, default, cast, low, high):
    """Parse a numeric env var defensively: a typo must not 500 every /sub.

    ``ingress_pilot`` runs on the hot path of every subscription request, so
    config parsing has to degrade to the default instead of raising. Out of
    range values are clamped rather than trusted.
    """
    raw = env.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = cast(str(raw).strip())
    except (TypeError, ValueError):
        return default
    if isinstance(value, float) and value != value:  # NaN compares false both ways
        return default
    if value < low:
        return low
    if value > high:
        return high
    return value


def load_config(env: Optional[Dict[str, str]] = None) -> BackboneConfig:
    """Read config from ``env`` (defaults to os.environ). Only exact '1' enables."""
    if env is None:
        env = os.environ

    pilots = [
        u.strip().lower()
        for u in env.get("SHARE_BACKBONE_PILOT_USERS", "").split(",")
        if u.strip()
    ]

    return BackboneConfig(
        share_backbone_ingress=env.get("SHARE_BACKBONE_INGRESS") == "1",
        share_backbone_api_base=env.get(
            "SHARE_BACKBONE_API_BASE", "http://127.0.0.1:9100"),
        share_backbone_token=env.get("SHARE_BACKBONE_TOKEN", ""),
        share_backbone_pilot_users=pilots,
        share_backbone_state_dir=Path(
            env.get("SHARE_BACKBONE_STATE_DIR", "/var/lib/mango-sub-share")),
        share_backbone_ttl=_env_number(
            env, "SHARE_BACKBONE_TTL", 300, int, 30, 86400),
        share_backbone_timeout=_env_number(
            env, "SHARE_BACKBONE_TIMEOUT", 5.0, float, 0.5, 30.0),
    )


def manifest_digest(entries: List[Dict[str, Any]]) -> str:
    """Canonical (sort_keys) sha256 over the entries, for cache identity/fingerprint."""
    canonical = json.dumps(entries, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _canonical_base64url(value: str) -> bool:
    """True for a 32-byte value encoded as canonical 43-char base64url."""
    if not isinstance(value, str) or len(value) != 43:
        return False
    try:
        raw = base64.urlsafe_b64decode(value + "=")
    except (binascii.Error, ValueError):
        return False
    return (len(raw) == 32
            and base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") == value)


def _validate_entry(entry: Any) -> bool:
    """Strictly validate one manifest entry; return False to discard it."""
    if not isinstance(entry, dict):
        return False

    entry_id = entry.get("entry_id")
    protocol = entry.get("protocol")
    port = entry.get("port")
    server = entry.get("server")
    sni = entry.get("sni")
    public_key = entry.get("public_key")
    short_id = entry.get("short_id")

    if not isinstance(entry_id, str) or not ENTRY_ID_RE.match(entry_id):
        return False
    if protocol not in VALID_PROTOCOLS:
        return False
    # True int, not bool, within port range.
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        return False
    if not isinstance(server, str):
        return False
    server = server.strip()
    if not HOST_RE.match(server):
        return False
    if not isinstance(sni, str) or not sni:
        return False

    if protocol == "vless_reality":
        if not _canonical_base64url(public_key):
            return False
    # short_id: optional, but if present must be even-length hex <= 16.
    if short_id is not None:
        if not isinstance(short_id, str):
            return False
        if len(short_id) > 16 or len(short_id) % 2 != 0:
            return False
        if not SHORT_ID_RE.match(short_id):
            return False

    return True


def _read_cache(state_path: Path) -> Optional[Tuple[List[Dict[str, Any]], float]]:
    """Return (entries, fetched_at_epoch) from a valid cache file, else None."""
    try:
        with open(state_path, "r") as f:
            data = json.load(f)
        fetched_at = data.get("fetched_at")
        entries = data.get("entries")
        if not isinstance(entries, list) or not fetched_at:
            return None
        dt = datetime.fromisoformat(str(fetched_at).replace("Z", "+00:00"))
        return entries, dt.timestamp()
    except Exception:
        return None


def _write_cache(state_path: Path, entries: List[Dict[str, Any]], now_epoch: float) -> None:
    """Atomically write the cache with a UTC ISO timestamp and digest."""
    payload = {
        "fetched_at": datetime.fromtimestamp(
            now_epoch, timezone.utc).isoformat().replace("+00:00", "Z"),
        "entries": entries,
        "digest": manifest_digest(entries),
    }
    tmp_path = state_path.with_suffix(".tmp")
    with open(tmp_path, "w") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp_path, state_path)


def fetch_manifest(
    cfg: BackboneConfig,
    now: Optional[float] = None,
    urlopen=None,
    json_loads=json.loads,
) -> Tuple[List[Dict[str, Any]], str, str]:
    """Load the public manifest, with TTL cache and stale fallback.

    Returns ``(entries, status, reason)`` where status is one of ``fresh``,
    ``stale`` or ``unavailable``. Never raises; network/parse errors become
    ``([], "unavailable", reason)``.
    """
    if not cfg.share_backbone_ingress:
        return [], "unavailable", "feature_disabled"

    current = time.time() if now is None else now
    state_path = cfg.share_backbone_state_dir / "backbone-ingress.json"

    try:
        cfg.share_backbone_state_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    cache = _read_cache(state_path)
    if cache is not None and current - cache[1] < cfg.share_backbone_ttl:
        return cache[0], "fresh", "cache_hit"

    # Over TTL (or no cache): try to refresh.
    url = (f"{cfg.share_backbone_api_base}/v1/backbone/entries"
           "?service=backbone&limit=100")
    headers = {
        "Authorization": f"Bearer {cfg.share_backbone_token}",
        "Accept": "application/json",
    }

    try:
        if urlopen is None:
            import urllib.request

            request = urllib.request.Request(url, headers=headers)
            response = urllib.request.urlopen(request, timeout=cfg.share_backbone_timeout)
        else:
            response = urlopen(url, headers=headers, timeout=cfg.share_backbone_timeout)

        raw = response.read()
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        parsed = json_loads(raw)
        if not isinstance(parsed, list):
            raise ValueError("manifest is not a list")

        valid: List[Dict[str, Any]] = [e for e in parsed if _validate_entry(e)]

        try:
            _write_cache(state_path, valid, current)
        except Exception:
            pass  # cache write failure must not lose a successful fetch

        return valid, "fresh", "fetched"
    except Exception as exc:  # noqa: BLE001 - never propagate
        if cache is not None and current - cache[1] < 2 * cfg.share_backbone_ttl:
            return cache[0], "stale", "refresh_failed_using_stale_cache"
        return [], "unavailable", f"error:{type(exc).__name__}"


def is_pilot(user: Dict[str, Any], cfg: BackboneConfig) -> bool:
    """True if the user (case-insensitive username) is in the pilot allowlist."""
    if not cfg.share_backbone_pilot_users:
        return False
    return str(user.get("username", "")).lower() in cfg.share_backbone_pilot_users


def build_proxies(
    entries: List[Dict[str, Any]],
    user: Dict[str, Any],
    uuid_fn=None,
) -> Dict[str, Dict[str, Any]]:
    """Build one proxy per entry, keyed by display name ``[入口] {region}-{entry_id}``."""
    proxies: Dict[str, Dict[str, Any]] = {}
    user_id = str(user["id"])

    for entry in entries:
        entry_id = entry["entry_id"]
        region = entry.get("region") or entry_id
        protocol = entry["protocol"]
        server = entry["server"]
        port = entry["port"]
        sni = entry["sni"]

        uuid = uuid_fn(user_id, entry_id) if uuid_fn else _node_uuid(user_id, entry_id)
        name = f"[入口] {region}-{entry_id}"

        if protocol == "vless_reality":
            # Mihomo dialect: ``reality-opts`` + ``client-fingerprint`` (the
            # same shape as every other vless-reality node in the pool render;
            # ``reality:`` is the sing-box export spelling and is rejected by
            # mihomo). Flow is left to server negotiation: the manifest carries
            # no flow field, and a client-side xtls-rprx-vision hint breaks
            # entry inbounds that do not expect it.
            reality_opts: Dict[str, str] = {"public-key": entry["public_key"]}
            short_id = entry.get("short_id")
            if short_id:
                reality_opts["short-id"] = short_id
            proxies[name] = {
                "name": name,
                "type": "vless",
                "server": server,
                "port": port,
                "uuid": uuid,
                "tls": True,
                "servername": sni,
                "reality-opts": reality_opts,
                "client-fingerprint": "chrome",
                "network": "tcp",
                "udp": True,
            }
        elif protocol == "hysteria2":
            proxies[name] = {
                "name": name,
                "type": "hysteria2",
                "server": server,
                "port": port,
                "password": uuid,
                "sni": sni,
                "skip-cert-verify": False,
            }

    return proxies


def build_group(entry_names: List[str]) -> Optional[Dict[str, Any]]:
    """Build the ``mango-ingress`` url-test group, or None when empty."""
    if not entry_names:
        return None
    return {
        "name": "mango-ingress",
        "type": "url-test",
        "proxies": list(entry_names),
        "url": "https://www.gstatic.com/generate_204",
        "interval": 300,
        "tolerance": 50,
    }
