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
    set_blackout,
    set_master,
    set_storage_deck_a,
    set_fade_type,
)


def _fake_client():
    fake = MagicMock()
    fake.health_check.return_value = {"reachable": True, "host": "127.0.0.1", "port": 80, "remote_path": "/", "status_code": 200}
    fake.get_function.return_value = {"function": "GetProduct", "status_code": 200, "text": "MADRIX 5", "url": "http://127.0.0.1"}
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
def test_set_master(mock_client):
    fake = _fake_client()
    mock_client.return_value = fake
    payload = json.loads(set_master(128))
    assert payload["value"] == 128


def test_set_master_rejects_out_of_range():
    payload = json.loads(set_master(300))
    assert payload["ok"] is False


def test_set_fade_type_rejects_unknown():
    payload = json.loads(set_fade_type("Nope"))
    assert payload["ok"] is False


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


def test_storage_deck_rejects_negative():
    payload = json.loads(set_storage_deck_a(-1))
    assert payload["ok"] is False
