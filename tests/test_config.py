import os
from unittest.mock import patch

import pytest

from madrix_mcp.config import _parse_allowed_hosts, load_config


def test_parse_allowed_hosts():
    assert _parse_allowed_hosts("127.0.0.1, localhost ,10.0.0.5") == frozenset({"127.0.0.1", "localhost", "10.0.0.5"})


def test_parse_allowed_hosts_rejects_empty():
    with pytest.raises(ValueError, match="MADRIX_ALLOWED_HOSTS"):
        _parse_allowed_hosts(" , ")


def test_default_profile():
    with patch.dict(os.environ, {}, clear=True):
        config = load_config()
    assert config.safety_profile == "lab"
    assert config.remote_path == "/RemoteCommands/"
    assert config.read_only is False
    assert config.confirm_destructive is False


def test_show_safe_profile():
    with patch.dict(os.environ, {"MADRIX_SAFETY_PROFILE": "show-safe"}, clear=True):
        config = load_config()
    assert config.confirm_destructive is True
    assert config.read_only is False


def test_host_allowlist_rejects_disallowed_target():
    with patch.dict(os.environ, {"MADRIX_HOST": "10.0.0.1", "MADRIX_ALLOWED_HOSTS": "127.0.0.1"}, clear=True):
        with pytest.raises(ValueError, match="MADRIX_ALLOWED_HOSTS"):
            load_config()
