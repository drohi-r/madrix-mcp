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
    "SetStorage",
    "SetStorageWithoutFade",
    "SetStorageWithoutFadeDeckA",
    "SetStorageWithoutFadeDeckB",
    "SetCuelistPlay",
    "SetCuelistPlayStart",
    "SetCuelistPlayStop",
    "SetCuelistPlayToggle",
    "SetCuelistAddCue",
    "SetCuelistAddOccupiedStoragePlaces",
    "SetCuelistDeleteCue",
    "SetCuelistDeleteAll",
})

_FADE_TYPES = frozenset({"XF", "WF", "BF", "WipeX", "WipeY", "WipeXC", "WipeYC", "SlideX", "SlideY", "SlideXC", "SlideYC", "WipeZ", "WipeZC", "SlideZ", "SlideZC"})
_DECK_SUFFIXES = {"A": "DeckA", "B": "DeckB"}
_LAYER_RANGE_MAX = 8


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


def _validate_int_range(value: int, name: str, *, minimum: int, maximum: int) -> None:
    if not (minimum <= value <= maximum):
        raise ValueError(f"{name} must be between {minimum} and {maximum}, got {value}")


def _validate_string_non_empty(value: str, name: str) -> None:
    if not value.strip():
        raise ValueError(f"{name} must be a non-empty string.")


def _normalize_deck(deck: str) -> str:
    normalized = deck.strip().upper()
    if normalized not in _DECK_SUFFIXES:
        raise ValueError(f"deck must be one of {sorted(_DECK_SUFFIXES)}, got {deck!r}")
    return normalized


def _deck_suffix(deck: str) -> str:
    return _DECK_SUFFIXES[_normalize_deck(deck)]


def _validate_layer_index(layer: int) -> None:
    _validate_int_range(layer, "layer", minimum=1, maximum=_LAYER_RANGE_MAX)


def _underscore_pair(first: int, second: str | int | float) -> str:
    return f"{first}_{second}"


def _underscore_triple(first: int, second: str | int | float, third: str | int | float) -> str:
    return f"{first}_{second}_{third}"


def _set_no_value(function_name: str, *, confirm: bool = False) -> dict[str, Any]:
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, "")


def _set_bool(function_name: str, enabled: bool, *, confirm: bool = False) -> dict[str, Any]:
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, 1 if enabled else 0)


def _set_u8(function_name: str, value: int, field_name: str = "value", *, confirm: bool = False) -> dict[str, Any]:
    _validate_u8(value, field_name)
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, value)


def _set_non_negative(function_name: str, value: int, field_name: str = "value", *, confirm: bool = False) -> dict[str, Any]:
    _validate_non_negative_int(value, field_name)
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, value)


def _set_float_min(function_name: str, value: float, field_name: str, minimum: float, *, confirm: bool = False) -> dict[str, Any]:
    if value < minimum:
        raise ValueError(f"{field_name} must be >= {minimum}, got {value}")
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, value)


def _set_pair_int(function_name: str, first_name: str, first_value: int, second_name: str, second_value: int, *,
                  second_validator=None, first_validator=None, confirm: bool = False) -> dict[str, Any]:
    if first_validator:
        first_validator(first_value)
    else:
        _validate_non_negative_int(first_value, first_name)
    if second_validator:
        second_validator(second_value)
    else:
        _validate_non_negative_int(second_value, second_name)
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, _underscore_pair(first_value, second_value))


def _set_pair_string(function_name: str, first_name: str, first_value: int, second_name: str, second_value: str, *,
                     first_validator=None, confirm: bool = False) -> dict[str, Any]:
    if first_validator:
        first_validator(first_value)
    else:
        _validate_non_negative_int(first_value, first_name)
    _validate_string_non_empty(second_value, second_name)
    _check_destructive(function_name, confirm)
    return _client().set_function(function_name, _underscore_pair(first_value, second_value))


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
    result = client.get_functions(
        [
            ("GetStorage", None),
            ("GetStorageDeckA", None),
            ("GetStorageDeckB", None),
            ("GetStoragePlace", None),
            ("GetStoragePlaceDeckA", None),
            ("GetStoragePlaceDeckB", None),
        ]
    )
    lines = result["lines"]
    return _json({
        "storage": lines[0] if len(lines) > 0 else None,
        "storage_deck_a": lines[1] if len(lines) > 1 else None,
        "storage_deck_b": lines[2] if len(lines) > 2 else None,
        "place": lines[3] if len(lines) > 3 else None,
        "place_deck_a": lines[4] if len(lines) > 4 else None,
        "place_deck_b": lines[5] if len(lines) > 5 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_audio_state() -> str:
    client = _client()
    result = client.get_functions(
        [
            ("GetAudioInputMute", None),
            ("GetAudioOutputMute", None),
            ("GetAudioInputFader", None),
            ("GetAudioOutputFader", None),
            ("GetAutoGainControl", None),
            ("GetSoundLevel", "0"),
            ("GetSoundLevel", "1"),
        ]
    )
    lines = result["lines"]
    return _json({
        "input_mute": lines[0] if len(lines) > 0 else None,
        "output_mute": lines[1] if len(lines) > 1 else None,
        "input_fader": lines[2] if len(lines) > 2 else None,
        "output_fader": lines[3] if len(lines) > 3 else None,
        "auto_gain_input": lines[4] if len(lines) > 4 else None,
        "sound_level_left": lines[5] if len(lines) > 5 else None,
        "sound_level_right": lines[6] if len(lines) > 6 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_output_state() -> str:
    client = _client()
    result = client.get_functions(
        [
            ("GetOutputFreeze", None),
            ("GetOutputStrobe", None),
            ("GetOutputStrobeValue", None),
            ("GetOutputStrobeColorRed", None),
            ("GetOutputStrobeColorGreen", None),
            ("GetOutputStrobeColorBlue", None),
            ("GetOutputStrobeColorWhite", None),
            ("GetOutputFilter", None),
            ("GetOutputFilterRed", None),
            ("GetOutputFilterGreen", None),
            ("GetOutputFilterBlue", None),
            ("GetOutputFilterWhite", None),
        ]
    )
    lines = result["lines"]
    return _json({
        "freeze": lines[0] if len(lines) > 0 else None,
        "strobe": lines[1] if len(lines) > 1 else None,
        "strobe_value": lines[2] if len(lines) > 2 else None,
        "strobe_red": lines[3] if len(lines) > 3 else None,
        "strobe_green": lines[4] if len(lines) > 4 else None,
        "strobe_blue": lines[5] if len(lines) > 5 else None,
        "strobe_white": lines[6] if len(lines) > 6 else None,
        "filter": lines[7] if len(lines) > 7 else None,
        "filter_red": lines[8] if len(lines) > 8 else None,
        "filter_green": lines[9] if len(lines) > 9 else None,
        "filter_blue": lines[10] if len(lines) > 10 else None,
        "filter_white": lines[11] if len(lines) > 11 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_cuelist_summary() -> str:
    client = _client()
    result = client.get_functions(
        [
            ("GetCuelistSelected", None),
            ("GetCuelistPlay", None),
            ("GetCuelistCount", None),
            ("GetCuelistCueCurrent", None),
            ("GetCuelistTimeCodeSource", None),
        ]
    )
    lines = result["lines"]
    return _json({
        "selected": lines[0] if len(lines) > 0 else None,
        "playing": lines[1] if len(lines) > 1 else None,
        "count": lines[2] if len(lines) > 2 else None,
        "current_cue": lines[3] if len(lines) > 3 else None,
        "timecode_source": lines[4] if len(lines) > 4 else None,
        "raw": result,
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
def set_fade_value(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetFadeValue", value))


@mcp.tool()
@_handle_errors
def trigger_fade_auto() -> str:
    _check_write()
    return _json(_set_no_value("SetFadeAuto"))


@mcp.tool()
@_handle_errors
def trigger_fade_to_deck_a() -> str:
    _check_write()
    return _json(_set_no_value("SetFadeToDeckA"))


@mcp.tool()
@_handle_errors
def trigger_fade_to_deck_b() -> str:
    _check_write()
    return _json(_set_no_value("SetFadeToDeckB"))


@mcp.tool()
@_handle_errors
def trigger_fade_to_center() -> str:
    _check_write()
    return _json(_set_no_value("SetFadeToCenter"))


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
def toggle_blackout(confirm: bool = False) -> str:
    return _json(_set_no_value("SetBlackoutToggle", confirm=confirm))


@mcp.tool()
@_handle_errors
def set_storage(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorage", confirm)
    return _json(_client().set_function("SetStorage", index))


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
def set_storage_without_fade(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorageWithoutFade", confirm)
    return _json(_client().set_function("SetStorageWithoutFade", index))


@mcp.tool()
@_handle_errors
def set_storage_without_fade_deck_a(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorageWithoutFadeDeckA", confirm)
    return _json(_client().set_function("SetStorageWithoutFadeDeckA", index))


@mcp.tool()
@_handle_errors
def set_storage_without_fade_deck_b(index: int, confirm: bool = False) -> str:
    _validate_non_negative_int(index, "index")
    _check_destructive("SetStorageWithoutFadeDeckB", confirm)
    return _json(_client().set_function("SetStorageWithoutFadeDeckB", index))


@mcp.tool()
@_handle_errors
def set_storage_speed_deck_a(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetStorageSpeedDeckA", value))


@mcp.tool()
@_handle_errors
def set_storage_speed_deck_b(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetStorageSpeedDeckB", value))


@mcp.tool()
@_handle_errors
def toggle_storage_speed_pause_deck_a() -> str:
    _check_write()
    return _json(_set_no_value("SetStorageSpeedPauseToggleDeckA"))


@mcp.tool()
@_handle_errors
def toggle_storage_speed_pause_deck_b() -> str:
    _check_write()
    return _json(_set_no_value("SetStorageSpeedPauseToggleDeckB"))


@mcp.tool()
@_handle_errors
def set_cuelist_select(index: int) -> str:
    _check_write()
    _validate_non_negative_int(index, "index")
    return _json(_client().set_function("SetCuelistSelect", index))


@mcp.tool()
@_handle_errors
def start_cuelist(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistPlayStart", confirm=confirm))


@mcp.tool()
@_handle_errors
def stop_cuelist(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistPlayStop", confirm=confirm))


@mcp.tool()
@_handle_errors
def toggle_cuelist_play(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistPlayToggle", confirm=confirm))


@mcp.tool()
@_handle_errors
def cuelist_go() -> str:
    _check_write()
    return _json(_set_no_value("SetCuelistGo"))


@mcp.tool()
@_handle_errors
def cuelist_back() -> str:
    _check_write()
    return _json(_set_no_value("SetCuelistBack"))


@mcp.tool()
@_handle_errors
def set_audio_input_mute(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetAudioInputMute", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def toggle_audio_input_mute() -> str:
    _check_write()
    return _json(_set_no_value("SetAudioInputMuteToggle"))


@mcp.tool()
@_handle_errors
def set_audio_input_fader(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetAudioInputFader", value))


@mcp.tool()
@_handle_errors
def set_audio_output_mute(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetAudioOutputMute", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def toggle_audio_output_mute() -> str:
    _check_write()
    return _json(_set_no_value("SetAudioOutputMuteToggle"))


@mcp.tool()
@_handle_errors
def set_audio_output_fader(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetAudioOutputFader", value))


@mcp.tool()
@_handle_errors
def set_auto_gain_input(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetAutoGainInput", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def toggle_auto_gain_input() -> str:
    _check_write()
    return _json(_set_no_value("SetAutoGainInputToggle"))


@mcp.tool()
@_handle_errors
def set_output_freeze(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetOutputFreeze", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def toggle_output_freeze() -> str:
    _check_write()
    return _json(_set_no_value("SetOutputFreezeToggle"))


@mcp.tool()
@_handle_errors
def set_output_strobe(enabled: bool) -> str:
    _check_write()
    return _json(_client().set_function("SetOutputStrobe", 1 if enabled else 0))


@mcp.tool()
@_handle_errors
def toggle_output_strobe() -> str:
    _check_write()
    return _json(_set_no_value("SetOutputStrobeToggle"))


@mcp.tool()
@_handle_errors
def set_output_strobe_value(value: int) -> str:
    _check_write()
    _validate_u8(value, "value")
    return _json(_client().set_function("SetOutputStrobeValue", value))


@mcp.tool()
@_handle_errors
def set_output_strobe_color(red: int, green: int, blue: int, white: int = 0) -> str:
    _check_write()
    _validate_u8(red, "red")
    _validate_u8(green, "green")
    _validate_u8(blue, "blue")
    _validate_u8(white, "white")
    client = _client()
    return _json({
        "red": client.set_function("SetOutputStrobeColorRed", red),
        "green": client.set_function("SetOutputStrobeColorGreen", green),
        "blue": client.set_function("SetOutputStrobeColorBlue", blue),
        "white": client.set_function("SetOutputStrobeColorWhite", white),
    })


@mcp.tool()
@_handle_errors
def set_output_filter(level: int) -> str:
    _check_write()
    _validate_u8(level, "level")
    return _json(_client().set_function("SetOutputFilter", level))


@mcp.tool()
@_handle_errors
def set_output_filter_color(red: int, green: int, blue: int, white: int = 0) -> str:
    _check_write()
    _validate_u8(red, "red")
    _validate_u8(green, "green")
    _validate_u8(blue, "blue")
    _validate_u8(white, "white")
    client = _client()
    return _json({
        "red": client.set_function("SetOutputFilterRed", red),
        "green": client.set_function("SetOutputFilterGreen", green),
        "blue": client.set_function("SetOutputFilterBlue", blue),
        "white": client.set_function("SetOutputFilterWhite", white),
    })


@mcp.tool()
@_handle_errors
def set_text_ticker(text: str) -> str:
    _check_write()
    _validate_string_non_empty(text, "text")
    return _json(_client().set_function("SetTextTicker", text))


@mcp.tool()
@_handle_errors
def set_bpm(value: int) -> str:
    _check_write()
    _validate_non_negative_int(value, "value")
    return _json(_client().set_function("SetBpm", value))


@mcp.tool()
@_handle_errors
def get_preview_info() -> str:
    config = load_config()
    return _json({
        "deck_a_bitmap_url": f"{config.base_url}?GetPreviewDeckA.bmp",
        "deck_b_bitmap_url": f"{config.base_url}?GetPreviewDeckB.bmp",
        "output_bitmap_url": f"{config.base_url}?GetPreviewOutput.bmp",
        "note": "Preview bitmap URLs are exposed directly because they are binary assets, not scalar text values.",
    })


@mcp.tool()
@_handle_errors
def get_timeline_summary() -> str:
    client = _client()
    result = client.get_functions(
        [
            ("GetTimelinesSelected", None),
            ("GetTimelinesActive", None),
            ("GetTimelinesCount", None),
            ("GetTimelinesPlaybackState", None),
            ("GetTimelinesDuration", None),
        ]
    )
    lines = result["lines"]
    return _json({
        "selected": lines[0] if len(lines) > 0 else None,
        "active": lines[1] if len(lines) > 1 else None,
        "count": lines[2] if len(lines) > 2 else None,
        "playback_state": lines[3] if len(lines) > 3 else None,
        "duration": lines[4] if len(lines) > 4 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_group_summary(group_id: int) -> str:
    _validate_non_negative_int(group_id, "group_id")
    client = _client()
    result = client.get_functions(
        [
            ("GetGroupFadeTime", None),
            ("GetGroupCount", None),
            ("GetGroupDisplayName", str(group_id)),
            ("GetGroupDisplayColor", str(group_id)),
            ("GetGroupDefaultValue", str(group_id)),
            ("GetGroupFlashMode", str(group_id)),
            ("GetGroupValue", str(group_id)),
            ("GetGroupPresetDescription", str(group_id)),
            ("GetGroupPresetFullState", str(group_id)),
        ]
    )
    lines = result["lines"]
    return _json({
        "group_id": group_id,
        "fade_time": lines[0] if len(lines) > 0 else None,
        "count": lines[1] if len(lines) > 1 else None,
        "display_name": lines[2] if len(lines) > 2 else None,
        "display_color": lines[3] if len(lines) > 3 else None,
        "default_value": lines[4] if len(lines) > 4 else None,
        "flash_mode": lines[5] if len(lines) > 5 else None,
        "value": lines[6] if len(lines) > 6 else None,
        "preset_description": lines[7] if len(lines) > 7 else None,
        "preset_full_state": lines[8] if len(lines) > 8 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_global_color(color_id: int) -> str:
    _validate_non_negative_int(color_id, "color_id")
    client = _client()
    result = client.get_functions(
        [
            ("GetGlobalColorAvailable", str(color_id)),
            ("GetGlobalColorDescription", str(color_id)),
            ("GetGlobalColorRed", str(color_id)),
            ("GetGlobalColorGreen", str(color_id)),
            ("GetGlobalColorBlue", str(color_id)),
            ("GetGlobalColorWhite", str(color_id)),
            ("GetGlobalColorAlpha", str(color_id)),
            ("GetGlobalColorRGB", str(color_id)),
        ]
    )
    lines = result["lines"]
    return _json({
        "color_id": color_id,
        "available": lines[0] if len(lines) > 0 else None,
        "description": lines[1] if len(lines) > 1 else None,
        "red": lines[2] if len(lines) > 2 else None,
        "green": lines[3] if len(lines) > 3 else None,
        "blue": lines[4] if len(lines) > 4 else None,
        "white": lines[5] if len(lines) > 5 else None,
        "alpha": lines[6] if len(lines) > 6 else None,
        "rgb_hex": lines[7] if len(lines) > 7 else None,
        "raw": result,
    })


@mcp.tool()
@_handle_errors
def get_storage_place_details(storage: int, place: int) -> str:
    _validate_non_negative_int(storage, "storage")
    _validate_non_negative_int(place, "place")
    ref = f"S{storage}P{place}"
    client = _client()
    result = client.get_functions(
        [
            ("GetStoragePlaceDescription", ref),
            ("GetStoragePlaceFullState", ref),
            ("GetStoragePlaceThumbTimeStamp", ref),
        ]
    )
    lines = result["lines"]
    config = load_config()
    return _json({
        "storage": storage,
        "place": place,
        "reference": ref,
        "description": lines[0] if len(lines) > 0 else None,
        "full_state": lines[1] if len(lines) > 1 else None,
        "thumb_timestamp": lines[2] if len(lines) > 2 else None,
        "thumb_url": f"{config.base_url}?GetStoragePlaceThumb.png={ref}",
        "raw": result,
    })


def _create_deck_level_value_tool(*, tool_name: str, function_template: str, field_name: str, minimum: int, maximum: int):
    @_handle_errors
    def tool(deck: str, value: int) -> str:
        _validate_int_range(value, field_name, minimum=minimum, maximum=maximum)
        function_name = function_template.format(deck=_deck_suffix(deck))
        return _json(_client().set_function(function_name, value))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_deck_level_float_tool(*, tool_name: str, function_template: str, field_name: str, minimum: float):
    @_handle_errors
    def tool(deck: str, value: float) -> str:
        if value < minimum:
            raise ValueError(f"{field_name} must be >= {minimum}, got {value}")
        function_name = function_template.format(deck=_deck_suffix(deck))
        return _json(_client().set_function(function_name, value))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_layer_property_tool(*, tool_name: str, function_template: str, field_name: str, minimum: int, maximum: int):
    @_handle_errors
    def tool(deck: str, layer: int, value: int) -> str:
        _validate_layer_index(layer)
        _validate_int_range(value, field_name, minimum=minimum, maximum=maximum)
        function_name = function_template.format(deck=_deck_suffix(deck))
        return _json(_client().set_function(function_name, _underscore_pair(layer, value)))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} for a specific layer on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_current_layer_property_tool(*, tool_name: str, function_template: str, field_name: str, minimum: int, maximum: int):
    @_handle_errors
    def tool(deck: str, value: int) -> str:
        _validate_int_range(value, field_name, minimum=minimum, maximum=maximum)
        function_name = function_template.format(deck=_deck_suffix(deck))
        return _json(_client().set_function(function_name, value))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} for the current layer on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_exact_layer_property_tool(*, tool_name: str, function_template: str, field_name: str, minimum: int, maximum: int):
    @_handle_errors
    def tool(deck: str, layer: int, value: int) -> str:
        _validate_layer_index(layer)
        _validate_int_range(value, field_name, minimum=minimum, maximum=maximum)
        function_name = function_template.format(deck=_deck_suffix(deck), layer=f"{layer:02d}")
        return _json(_client().set_function(function_name, value))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} for a specific layer on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_layer_toggle_tool(*, tool_name: str, function_template: str, field_name: str):
    @_handle_errors
    def tool(deck: str, layer: int, enabled: bool) -> str:
        _validate_layer_index(layer)
        function_name = function_template.format(deck=_deck_suffix(deck), layer=f"{layer:02d}")
        return _json(_client().set_function(function_name, 1 if enabled else 0))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} for a specific layer on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


def _create_current_layer_toggle_tool(*, tool_name: str, function_template: str, field_name: str):
    @_handle_errors
    def tool(deck: str, enabled: bool) -> str:
        function_name = function_template.format(deck=_deck_suffix(deck))
        return _json(_client().set_function(function_name, 1 if enabled else 0))

    tool.__name__ = tool_name
    tool.__doc__ = f"Set {field_name} for the current layer on deck A or B."
    globals()[tool_name] = mcp.tool()(tool)


@mcp.tool()
@_handle_errors
def set_timelines_select(index: int) -> str:
    return _json(_set_non_negative("SetTimelinesSelect", index, field_name="index"))


@mcp.tool()
@_handle_errors
def set_timelines_playback_state(state: int) -> str:
    _validate_int_range(state, "state", minimum=0, maximum=2)
    return _json(_client().set_function("SetTimelinesPlaybackState", state))


@mcp.tool()
@_handle_errors
def cuelist_go_to(index: int) -> str:
    return _json(_set_non_negative("SetCuelistGoTo", index, field_name="index"))


@mcp.tool()
@_handle_errors
def add_cuelist_cue(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistAddCue", confirm=confirm))


@mcp.tool()
@_handle_errors
def add_all_occupied_storage_places_to_cuelist(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistAddOccupiedStoragePlaces", confirm=confirm))


@mcp.tool()
@_handle_errors
def delete_cuelist_cue(index: int, confirm: bool = False) -> str:
    return _json(_set_non_negative("SetCuelistDeleteCue", index, field_name="index", confirm=confirm))


@mcp.tool()
@_handle_errors
def delete_all_cuelist_cues(confirm: bool = False) -> str:
    return _json(_set_no_value("SetCuelistDeleteAll", confirm=confirm))


@mcp.tool()
@_handle_errors
def set_cuelist_timecode_source(source: int) -> str:
    _validate_int_range(source, "source", minimum=0, maximum=4)
    _check_write()
    return _json(_client().set_function("SetCuelistTimeCodeSource", source))


@mcp.tool()
@_handle_errors
def set_cuelist_playback_mode(mode: int) -> str:
    _validate_int_range(mode, "mode", minimum=0, maximum=1)
    _check_write()
    return _json(_client().set_function("SetCuelistPlaybackMode", mode))


@mcp.tool()
@_handle_errors
def set_cuelist_follow_cue(cue_index: int, follow_cue: int) -> str:
    return _json(_set_pair_int("SetCuelistFollowCue", "cue_index", cue_index, "follow_cue", follow_cue))


@mcp.tool()
@_handle_errors
def set_cuelist_storage(cue_index: int, storage: int) -> str:
    return _json(_set_pair_int("SetCuelistStorage", "cue_index", cue_index, "storage", storage))


@mcp.tool()
@_handle_errors
def set_cuelist_storage_place(cue_index: int, place: int) -> str:
    return _json(_set_pair_int("SetCuelistStoragePlace", "cue_index", cue_index, "place", place))


@mcp.tool()
@_handle_errors
def set_cuelist_fade_type(cue_index: int, fade_type: str) -> str:
    if fade_type not in _FADE_TYPES and fade_type not in {str(i) for i in range(15)}:
        raise ValueError(f"fade_type must be one of {sorted(_FADE_TYPES)} or the string numbers 0-14, got {fade_type!r}")
    return _json(_set_pair_string("SetCuelistFadeType", "cue_index", cue_index, "fade_type", fade_type))


@mcp.tool()
@_handle_errors
def set_cuelist_fade_time(cue_index: int, seconds: float) -> str:
    if seconds < 0:
        raise ValueError(f"seconds must be >= 0, got {seconds}")
    _validate_non_negative_int(cue_index, "cue_index")
    _check_write()
    return _json(_client().set_function("SetCuelistFadeTime", _underscore_pair(cue_index, seconds)))


@mcp.tool()
@_handle_errors
def set_cuelist_duration(cue_index: int, duration: str) -> str:
    return _json(_set_pair_string("SetCuelistDuration", "cue_index", cue_index, "duration", duration))


@mcp.tool()
@_handle_errors
def set_cuelist_timecode(cue_index: int, timecode: str) -> str:
    return _json(_set_pair_string("SetCuelistTimeCode", "cue_index", cue_index, "timecode", timecode))


@mcp.tool()
@_handle_errors
def set_cuelist_date(cue_index: int, date_value: str) -> str:
    return _json(_set_pair_string("SetCuelistDate", "cue_index", cue_index, "date_value", date_value))


@mcp.tool()
@_handle_errors
def set_cuelist_group_preset(cue_index: int, preset: int) -> str:
    return _json(_set_pair_int("SetCuelistGroupPreset", "cue_index", cue_index, "preset", preset))


@mcp.tool()
@_handle_errors
def set_global_color_channel(color_id: int, channel: str, value: int) -> str:
    _validate_non_negative_int(color_id, "color_id")
    _validate_u8(value, "value")
    normalized = channel.strip().lower()
    mapping = {
        "red": "SetGlobalColorRed",
        "green": "SetGlobalColorGreen",
        "blue": "SetGlobalColorBlue",
        "white": "SetGlobalColorWhite",
        "alpha": "SetGlobalColorAlpha",
    }
    if normalized not in mapping:
        raise ValueError(f"channel must be one of {sorted(mapping)}, got {channel!r}")
    _check_write()
    return _json(_client().set_function(mapping[normalized], _underscore_pair(color_id, value)))


@mcp.tool()
@_handle_errors
def set_global_color(color_id: int, component_spec: str) -> str:
    _validate_non_negative_int(color_id, "color_id")
    _validate_string_non_empty(component_spec, "component_spec")
    _check_write()
    return _json(_client().set_function("SetGlobalColor", _underscore_pair(color_id, component_spec)))


@mcp.tool()
@_handle_errors
def set_group_fade_time(seconds: float) -> str:
    return _json(_set_float_min("SetGroupFadeTime", seconds, "seconds", 0.0))


@mcp.tool()
@_handle_errors
def set_group_preset(index: int) -> str:
    return _json(_set_non_negative("SetGroupPreset", index, field_name="index"))


@mcp.tool()
@_handle_errors
def set_group_preset_with_fade(index: int) -> str:
    return _json(_set_non_negative("SetGroupPresetWithFade", index, field_name="index"))


@mcp.tool()
@_handle_errors
def set_group_value(group_id: int, value: int) -> str:
    return _json(
        _set_pair_int(
            "SetGroupValue",
            "group_id",
            group_id,
            "value",
            value,
            second_validator=lambda v: _validate_u8(v, "value"),
        )
    )


@mcp.tool()
@_handle_errors
def set_group_flash_mode(group_id: int, enabled: bool) -> str:
    _validate_non_negative_int(group_id, "group_id")
    _check_write()
    return _json(_client().set_function("SetGroupFlashMode", _underscore_pair(group_id, 1 if enabled else 0)))


@mcp.tool()
@_handle_errors
def reset_group_values_to_defaults(confirm: bool = False) -> str:
    return _json(_set_no_value("SetGroupValuesDefaults", confirm=confirm))


@mcp.tool()
@_handle_errors
def select_layer(deck: str, layer: int) -> str:
    _validate_layer_index(layer)
    function_name = f"SetLayer{_deck_suffix(deck)}"
    return _json(_client().set_function(function_name, layer))


@mcp.tool()
@_handle_errors
def set_text_ticker_layer(deck: str, layer: int, text: str) -> str:
    _validate_layer_index(layer)
    _validate_string_non_empty(text, "text")
    function_name = f"SetTextTickerLayer{_deck_suffix(deck)}"
    return _json(_client().set_function(function_name, _underscore_pair(layer, text)))


_create_deck_level_value_tool(
    tool_name="set_deck_filter",
    function_template="SetFilter{deck}",
    field_name="value",
    minimum=0,
    maximum=102,
)
_create_deck_level_value_tool(
    tool_name="set_deck_submaster",
    function_template="SetSubmaster{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_deck_level_value_tool(
    tool_name="set_storage_place_submaster",
    function_template="SetStoragePlaceSubmaster{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_deck_level_value_tool(
    tool_name="set_storage_place_filter",
    function_template="SetStoragePlaceFilter{deck}",
    field_name="value",
    minimum=0,
    maximum=102,
)
_create_deck_level_float_tool(
    tool_name="set_storage_place_pitch",
    function_template="SetStoragePlacePitch{deck}",
    field_name="value",
    minimum=-10.0,
)
_create_layer_property_tool(
    tool_name="set_layer_opacity",
    function_template="SetLayerOpacity{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_current_layer_property_tool(
    tool_name="set_current_layer_opacity",
    function_template="SetLayerOpacityCurrent{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_layer_property_tool(
    tool_name="set_layer_submaster",
    function_template="SetLayerSubmaster{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_current_layer_property_tool(
    tool_name="set_current_layer_submaster",
    function_template="SetLayerSubmasterCurrent{deck}",
    field_name="value",
    minimum=0,
    maximum=255,
)
_create_layer_toggle_tool(
    tool_name="set_layer_blind",
    function_template="SetLayerBlind{layer}{deck}",
    field_name="blind",
)
_create_current_layer_toggle_tool(
    tool_name="set_current_layer_blind",
    function_template="SetLayerBlindCurrent{deck}",
    field_name="blind",
)
_create_layer_toggle_tool(
    tool_name="set_layer_solo",
    function_template="SetLayerSolo{layer}{deck}",
    field_name="solo",
)
_create_current_layer_toggle_tool(
    tool_name="set_current_layer_solo",
    function_template="SetLayerSoloCurrent{deck}",
    field_name="solo",
)
_create_exact_layer_property_tool(
    tool_name="set_layer_mixmode",
    function_template="SetLayerMixmode{layer}{deck}",
    field_name="value",
    minimum=0,
    maximum=21,
)
_create_current_layer_property_tool(
    tool_name="set_current_layer_mixmode",
    function_template="SetLayerMixmodeCurrent{deck}",
    field_name="value",
    minimum=0,
    maximum=21,
)
_create_exact_layer_property_tool(
    tool_name="set_layer_filter",
    function_template="SetLayerFilter{layer}{deck}",
    field_name="value",
    minimum=0,
    maximum=102,
)
_create_current_layer_property_tool(
    tool_name="set_current_layer_filter",
    function_template="SetLayerFilterCurrent{deck}",
    field_name="value",
    minimum=0,
    maximum=102,
)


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
