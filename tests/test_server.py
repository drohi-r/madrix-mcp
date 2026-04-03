import json
import os
from unittest.mock import MagicMock, patch

from madrix_mcp.server import (
    get_server_config,
    health_check,
    send_http_get_function,
    send_http_set_function,
    get_product,
    get_cuelist_summary,
    get_audio_state,
    get_output_state,
    get_timeline_summary,
    get_group_summary,
    set_fade_value,
    trigger_fade_auto,
    trigger_fade_to_deck_a,
    set_storage,
    set_storage_without_fade,
    set_storage_speed_deck_a,
    toggle_storage_speed_pause_deck_a,
    set_cuelist_select,
    start_cuelist,
    stop_cuelist,
    cuelist_go,
    set_blackout,
    toggle_blackout,
    set_master,
    set_storage_deck_a,
    set_fade_type,
    set_audio_input_fader,
    toggle_audio_output_mute,
    set_output_freeze,
    set_output_strobe_value,
    set_output_filter_color,
    set_text_ticker,
    set_text_ticker_layer,
    set_bpm,
    set_timelines_select,
    set_timelines_playback_state,
    set_group_value,
    set_group_flash_mode,
    select_layer,
    set_deck_filter,
    set_storage_place_pitch,
    set_layer_opacity,
    set_current_layer_blind,
    set_layer_mixmode,
)


def _fake_client():
    fake = MagicMock()
    fake.health_check.return_value = {"reachable": True, "host": "127.0.0.1", "port": 80, "remote_path": "/RemoteCommands/", "status_code": 200}
    fake.get_function.return_value = {"function": "GetProduct", "status_code": 200, "text": "MADRIX 5", "lines": ["MADRIX 5"], "url": "http://127.0.0.1/RemoteCommands/"}
    fake.get_functions.return_value = {"status_code": 200, "lines": ["1", "0", "16", "2", "0"], "url": "http://127.0.0.1/RemoteCommands/"}
    fake.set_function.return_value = {"function": "SetMaster", "value": 128, "status_code": 200, "text": "ok", "url": "http://127.0.0.1"}
    return fake


def test_get_server_config_contains_profile():
    payload = json.loads(get_server_config())
    assert payload["host"] == "127.0.0.1"
    assert payload["safety_profile"] == "lab"


@patch("madrix_mcp.server._client")
def test_health_check(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(health_check())
    assert payload["reachable"] is True


@patch("madrix_mcp.server._client")
def test_send_http_get_function(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(send_http_get_function("GetProduct"))
    assert payload["function"] == "GetProduct"


@patch("madrix_mcp.server._client")
def test_get_product(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(get_product())
    assert payload["function"] == "GetProduct"


@patch("madrix_mcp.server._client")
def test_get_cuelist_summary(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(get_cuelist_summary())
    assert "selected" in payload
    assert "current_cue" in payload


@patch("madrix_mcp.server._client")
def test_get_audio_state(mock_client):
    fake = _fake_client()
    fake.get_functions.return_value = {"status_code": 200, "lines": ["0", "1", "128", "255", "1", "0.2", "0.3"], "url": "http://127.0.0.1/RemoteCommands/"}
    mock_client.return_value = fake
    payload = json.loads(get_audio_state())
    assert payload["input_fader"] == "128"
    assert payload["sound_level_right"] == "0.3"


@patch("madrix_mcp.server._client")
def test_get_output_state(mock_client):
    fake = _fake_client()
    fake.get_functions.return_value = {"status_code": 200, "lines": ["0", "1", "150", "255", "0", "0", "0", "200", "255", "255", "255", "0"], "url": "http://127.0.0.1/RemoteCommands/"}
    mock_client.return_value = fake
    payload = json.loads(get_output_state())
    assert payload["strobe_value"] == "150"
    assert payload["filter"] == "200"


@patch("madrix_mcp.server._client")
def test_get_timeline_summary(mock_client):
    fake = _fake_client()
    fake.get_functions.return_value = {"status_code": 200, "lines": ["0", "0", "2", "1", "00:12"], "url": "http://127.0.0.1/RemoteCommands/"}
    mock_client.return_value = fake
    payload = json.loads(get_timeline_summary())
    assert payload["selected"] == "0"
    assert payload["duration"] == "00:12"


@patch("madrix_mcp.server._client")
def test_get_group_summary(mock_client):
    fake = _fake_client()
    fake.get_functions.return_value = {
        "status_code": 200,
        "lines": ["1.2", "4", "Front Wash", "#ffffff", "255", "0", "200", "Preset 2", "1"],
        "url": "http://127.0.0.1/RemoteCommands/",
    }
    mock_client.return_value = fake
    payload = json.loads(get_group_summary(2))
    assert payload["group_id"] == 2
    assert payload["display_name"] == "Front Wash"


@patch("madrix_mcp.server._client")
def test_set_master(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_master(128))
    assert payload["value"] == 128


def test_set_master_rejects_out_of_range():
    payload = json.loads(set_master(300))
    assert payload["ok"] is False


@patch("madrix_mcp.server._client")
def test_set_fade_value(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_fade_value(120))
    assert payload["value"] == 128 or payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_trigger_fade_auto(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(trigger_fade_auto())
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_trigger_fade_to_deck_a(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(trigger_fade_to_deck_a())
    assert payload["status_code"] == 200


def test_set_fade_type_rejects_unknown():
    payload = json.loads(set_fade_type("Nope"))
    assert payload["ok"] is False


@patch("madrix_mcp.server._client")
def test_set_storage(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_storage(2))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_storage_without_fade(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_storage_without_fade(2))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_timelines_select(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_timelines_select(1))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetTimelinesSelect", 1)


def test_set_timelines_playback_state_rejects_out_of_range():
    payload = json.loads(set_timelines_playback_state(3))
    assert payload["ok"] is False


@patch("madrix_mcp.server._client")
def test_set_group_value(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_group_value(2, 200))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetGroupValue", "2_200")


@patch("madrix_mcp.server._client")
def test_set_group_flash_mode(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_group_flash_mode(3, True))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetGroupFlashMode", "3_1")


@patch("madrix_mcp.server._client")
def test_set_storage_speed_deck_a(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_storage_speed_deck_a(180))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_toggle_storage_speed_pause_deck_a(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(toggle_storage_speed_pause_deck_a())
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_select_layer(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(select_layer("b", 3))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetLayerDeckB", 3)


@patch("madrix_mcp.server._client")
def test_set_deck_filter(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_deck_filter("A", 12))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetFilterDeckA", 12)


@patch("madrix_mcp.server._client")
def test_set_storage_place_pitch(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_storage_place_pitch("B", 1.5))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetStoragePlacePitchDeckB", 1.5)


@patch("madrix_mcp.server._client")
def test_set_layer_opacity(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_layer_opacity("A", 4, 220))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetLayerOpacityDeckA", "4_220")


def test_set_layer_opacity_rejects_bad_layer():
    payload = json.loads(set_layer_opacity("A", 9, 220))
    assert payload["ok"] is False


@patch("madrix_mcp.server._client")
def test_set_current_layer_blind(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_current_layer_blind("B", True))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetLayerBlindCurrentDeckB", 1)


@patch("madrix_mcp.server._client")
def test_set_layer_mixmode(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_layer_mixmode("A", 2, 10))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetLayerMixmode02DeckA", 10)


@patch("madrix_mcp.server._client")
def test_set_text_ticker_layer(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_text_ticker_layer("A", 2, "Hello"))
    assert payload["status_code"] == 200
    fake.set_function.assert_called_with("SetTextTickerLayerDeckA", "2_Hello")


@patch("madrix_mcp.server._client")
def test_set_cuelist_select(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_cuelist_select(0))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_start_stop_and_go_cuelist(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    assert json.loads(start_cuelist())["status_code"] == 200
    assert json.loads(stop_cuelist())["status_code"] == 200
    assert json.loads(cuelist_go())["status_code"] == 200


def test_send_http_set_function_requires_set_prefix():
    payload = json.loads(send_http_set_function("GetProduct", "1"))
    assert payload["ok"] is False


def test_blackout_requires_confirm_when_profile_enabled():
    os.environ["MADRIX_CONFIRM_DESTRUCTIVE"] = "1"
    try:
        payload = json.loads(set_blackout(True))
        assert payload["ok"] is False
        assert "confirm=true" in payload["error"]
    finally:
        os.environ.pop("MADRIX_CONFIRM_DESTRUCTIVE", None)


@patch("madrix_mcp.server._client")
def test_blackout_with_confirm(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    os.environ["MADRIX_CONFIRM_DESTRUCTIVE"] = "1"
    try:
        payload = json.loads(set_blackout(True, confirm=True))
        assert payload["function"] == "SetMaster" or payload["status_code"] == 200
    finally:
        os.environ.pop("MADRIX_CONFIRM_DESTRUCTIVE", None)


@patch("madrix_mcp.server._client")
def test_toggle_blackout(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(toggle_blackout())
    assert payload["status_code"] == 200


def test_storage_deck_rejects_negative():
    payload = json.loads(set_storage_deck_a(-1))
    assert payload["ok"] is False


@patch("madrix_mcp.server._client")
def test_set_audio_input_fader(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_audio_input_fader(200))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_toggle_audio_output_mute(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(toggle_audio_output_mute())
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_output_freeze(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_output_freeze(True))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_output_strobe_value(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_output_strobe_value(150))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_output_filter_color(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_output_filter_color(255, 128, 64, 0))
    assert "red" in payload
    assert "white" in payload


@patch("madrix_mcp.server._client")
def test_set_text_ticker(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_text_ticker("Hello"))
    assert payload["status_code"] == 200


@patch("madrix_mcp.server._client")
def test_set_bpm(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_bpm(120))
    assert payload["status_code"] == 200
