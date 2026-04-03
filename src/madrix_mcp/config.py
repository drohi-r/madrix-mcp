from __future__ import annotations

import os
from dataclasses import dataclass, field

_DEFAULT_ALLOWED_HOSTS = "127.0.0.1,localhost,::1"
_SAFETY_PROFILES = frozenset({"lab", "show-safe", "read-only"})


def _parse_port(env_name: str, default: str) -> int:
    raw = os.getenv(env_name, default)
    try:
        port = int(raw)
    except ValueError:
        raise ValueError(f"{env_name}={raw!r} is not a valid integer") from None
    if not (1 <= port <= 65535):
        raise ValueError(f"{env_name}={port} is outside valid port range 1-65535")
    return port


def _parse_bool(raw: str) -> bool:
    return raw.strip().lower() in ("1", "true", "yes")


def _parse_allowed_hosts(raw: str) -> frozenset[str]:
    hosts = frozenset(h.strip() for h in raw.split(",") if h.strip())
    if not hosts:
        raise ValueError("MADRIX_ALLOWED_HOSTS must contain at least one host")
    return hosts


def _normalize_remote_path(raw: str) -> str:
    path = (raw or "/RemoteCommands/").strip()
    if not path.startswith("/"):
        path = "/" + path
    if not path.endswith("/"):
        path += "/"
    return path


@dataclass(frozen=True)
class MadrixConfig:
    host: str = "127.0.0.1"
    http_port: int = 80
    remote_path: str = "/RemoteCommands/"
    allowed_hosts: frozenset[str] = field(default_factory=lambda: frozenset({"127.0.0.1", "localhost", "::1"}))
    safety_profile: str = "lab"
    read_only: bool = False
    confirm_destructive: bool = False
    timeout_seconds: float = 5.0

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.http_port}{self.remote_path}"

    def check_host_allowed(self) -> None:
        if "*" in self.allowed_hosts:
            return
        if self.host not in self.allowed_hosts:
            raise ValueError(
                f"Host {self.host!r} is not in MADRIX_ALLOWED_HOSTS. "
                f"Allowed: {', '.join(sorted(self.allowed_hosts))}. "
                f"Set MADRIX_ALLOWED_HOSTS=* to allow any host."
            )


def _load_safety_profile() -> tuple[str, bool, bool]:
    profile = os.getenv("MADRIX_SAFETY_PROFILE", "lab").strip().lower() or "lab"
    if profile not in _SAFETY_PROFILES:
        raise ValueError(
            f"MADRIX_SAFETY_PROFILE={profile!r} is invalid. "
            f"Choose one of: {', '.join(sorted(_SAFETY_PROFILES))}."
        )
    defaults = {
        "lab": {"read_only": False, "confirm_destructive": False},
        "show-safe": {"read_only": False, "confirm_destructive": True},
        "read-only": {"read_only": True, "confirm_destructive": True},
    }[profile]
    read_only = _parse_bool(os.getenv("MADRIX_READ_ONLY", "1" if defaults["read_only"] else "0"))
    confirm_destructive = _parse_bool(
        os.getenv("MADRIX_CONFIRM_DESTRUCTIVE", "1" if defaults["confirm_destructive"] else "0")
    )
    return profile, read_only, confirm_destructive


def load_config() -> MadrixConfig:
    profile, read_only, confirm_destructive = _load_safety_profile()
    config = MadrixConfig(
        host=os.getenv("MADRIX_HOST", "127.0.0.1"),
        http_port=_parse_port("MADRIX_HTTP_PORT", "80"),
        remote_path=_normalize_remote_path(os.getenv("MADRIX_REMOTE_PATH", "/RemoteCommands/")),
        allowed_hosts=_parse_allowed_hosts(os.getenv("MADRIX_ALLOWED_HOSTS", _DEFAULT_ALLOWED_HOSTS)),
        safety_profile=profile,
        read_only=read_only,
        confirm_destructive=confirm_destructive,
        timeout_seconds=float(os.getenv("MADRIX_TIMEOUT_SECONDS", "5.0")),
    )
    config.check_host_allowed()
    return config
