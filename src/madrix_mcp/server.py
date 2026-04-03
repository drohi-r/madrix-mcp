from __future__ import annotations

import json
import os
from functools import wraps
from typing import Any

from mcp.server.fastmcp import FastMCP

from .client import MadrixClient
from .config import load_config


mcp = FastMCP(
    "MADRIX MCP",
    instructions=(
        "Control MADRIX using the official Remote HTTP interface. "
        "Prefer named tools. Use the raw HTTP function tools only when a named tool is missing."
    ),
)

_DESTRUCTIVE_SET_FUNCTIONS = frozenset({
    "SetBlackout",
    "SetMaster",
    "SetStorageDeckA",
    "SetStorageDeckB",
    "SetCuelistPlay",
})

_FADE_TYPES = frozenset({"XF", "WF", "BF", "WipeX", "WipeY", "WipeXC", "WipeYC", "SlideX", "SlideY", "SlideXC", "SlideYC", "WipeZ", "WipeZC", "SlideZ", "SlideZC"})


def _client() -> MadrixClient:
    return MadrixClient(load_config())


def _json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _error(message: str, **extra: Any) -> str:
    return _json({"ok": False, "error": message, **extra})


def _handle_errors(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except json.JSONDecodeError as exc:
            return _error(f"Invalid JSON input: {exc.msg}", blocked=True)
        except ValueError as exc:
            return _error(str(exc), blocked=True)
        except Exception as exc:
            return _error(f"Unexpected error: {type(exc).__name__}: {exc}", blocked=False)
    return wrapper


def _check_write() -> None:
    if load_config().read_only:
        raise ValueError("Server is in read-only mode (MADRIX_READ_ONLY=1). Write operations are disabled.")


def _check_destructive(function_name: str, confirm: bool) -> None:
    _check_write()
    config = load_config()
    if config.confirm_destructive and function_name in _DESTRUCTIVE_SET_FUNCTIONS and not confirm:
        raise ValueError(
            f"Destructive operation {function_name!r} requires confirm=true "
            f"(MADRIX_CONFIRM_DESTRUCTIVE is enabled)."
        )


def _validate_u8(value: int, name: str) -> None:
    if not (0 <= value <= 255):
        raise ValueError(f"{name} must be between 0 and 255, got {value}")


def _validate_non_negative_int(value: int, name: str) -> None:
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")


@mcp.tool()
@_handle_errors
def get_server_config() -> str:
    config = load_config()
    return _json({
        "host": config.host,
        "http_port": config.http_port,
        "remote_path": config.remote_path,
        "base_url": config.base_url,
        "allowed_hosts": sorted(config.allowed_hosts),
        "safety_profile": config.safety_profile,
        "read_only": config.read_only,
        "confirm_destructive": config.confirm_destructive,
    })


@mcp.tool()
@_handle_errors
def health_check() -> str:
    return _json(_client().health_check())


@mcp.tool()
@_handle_errors
def send_http_get_function(function_name: str, value: str = "") -> str:
    if not function_name.startswith("Get"):
        raise ValueError("function_name must start with 'Get'.")
    return _json(_client().get_function(function_name, value if value else None))


@mcp.tool()
@_handle_errors
def send_http_set_function(function_name: str, value: str, confirm: bool = False) -> str:
    if not function_name.startswith("Set"):
        raise ValueError("function_name must start with 'Set'.")
    _check_destructive(function_name, confirm)
    return _json(_client().set_function(function_name, value))


@mcp.tool()
@_handle_errors
def get_product() -> str:
    return _json(_client().get_function("GetProduct"))


@mcp.tool()
@_handle_errors
def get_version() -> str:
    return _json(_client().get_function("GetVersion"))


@mcp.tool()
@_handle_errors
def get_host_label() -> str:
    return _json(_client().get_function("GetHostLabel"))


@mcp.tool()
@_handle_errors
def get_fade_time() -> str:
    return _json(_client().get_function("GetFadeTime"))


@mcp.tool()
@_handle_errors
def get_master() -> str:
    return _json(_client().get_function("GetMaster"))


@mcp.tool()
@_handle_errors
def get_blackout() -> str:
    return _json(_client().get_function("GetBlackout"))


@mcp.tool()
@_handle_errors
def get_storage_state() -> str:
    client = _client()
    return _json({
        "storage": client.get_function("GetStorage"),
        "storage_deck_a": client.get_function("GetStorageDeckA"),
        "storage_deck_b": client.get_function("GetStorageDeckB"),
        "place": client.get_function("GetStoragePlace"),
        "place_deck_a": client.get_function("GetStoragePlaceDeckA"),
        "place_deck_b": client.get_function("GetStoragePlaceDeckB"),
    })


@mcp.tool()
@_handle_errors
def get_cuelist_summary() -> str:
    client = _client()
    return _json({
        "selected": client.get_function("GetCuelistSelected"),
        "playing": client.get_function("GetCuelistPlay"),
        "count": client.get_function("GetCuelistCount"),
        "current_cue": client.get_function("GetCuelistCueCurrent"),
        "timecode_source": client.get_function("GetCuelistTimeCodeSource"),
    })


@mcp.tool()
@_handle_errors
def set_fade_time(seconds: float) -> str:
    _check_write()
    if seconds < 0:
        raise ValueError(f"seconds must be >= 0, got {seconds}")
    return _json(_client().set_function("SetFadeTime", seconds))


@mcp.tool()
@_handle_errors
def set_fade_type(name: str) -> str:
    _check_write()
    if name not in _FADE_TYPES:
        raise ValueError(f"name must be one of {sorted(_FADE_TYPES)}, got {name!r}")
    return _json(_client().set_function("SetFadeType", name))


@mcp.tool()
@_handle_errors
def set_master(level: int, confirm: bool = False) -> str:
    _validate_u8(level, "level")
    _check_destructive("SetMaster", confirm)
    return _json(_client().set_function("SetMaster", level))


@mcp.tool()
@_handle_errors
def set_blackout(enabled: bool, confirm: bool = False) -> str:
    _check_destructive("SetBlackout", confirm)
    return _json(_client().set_function("SetBlackout", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def set_storage_deck_a(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorageDeckA", confirm)
    return _json(_client().set_function("SetStorageDeckA", index))


@mcp.tool()
@_handle_errors
def set_storage_deck_b(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorageDeckB", confirm)
    return _json(_client().set_function("SetStorageDeckB", index))


@mcp.tool()
@_handle_errors
def set_cuelist_play(playing: bool, confirm: bool = False) -> str:
    _check_destructive("SetCuelistPlay", confirm)
    return _json(_client().set_function("SetCuelistPlay", 1 if playing else 0))


@mcp.tool()
@_handle_errors
def set_audio_input_mute(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetAudioInputMute", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def set_audio_output_mute(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetAudioOutputMute", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def get_preview_info() -> str:
    client = _client()
    return _json({
        "deck_a_bitmap": client.get_function("GetPreviewDeckA.bmp"),
        "deck_b_bitmap": client.get_function("GetPreviewDeckB.bmp"),
        "output_bitmap": client.get_function("GetPreviewOutput.bmp"),
    })


def main() -> None:
    transport = os.getenv("MADRIX_TRANSPORT", "stdio").lower()
    if transport == "stdio":
        mcp.run()
        return
    if transport == "sse":
        mcp.run(transport="sse")
        return
    if transport == "streamable-http":
        mcp.run(transport="streamable-http")
        return
    raise ValueError("MADRIX_TRANSPORT must be one of: stdio, sse, streamable-http")
