from unittest.mock import MagicMock, patch

from madrix_mcp.client import MadrixClient
from madrix_mcp.config import MadrixConfig


def _response(url: str = "http://127.0.0.1:80/?GetProduct="):
    response = MagicMock()
    response.status_code = 200
    response.text = "MADRIX 5"
    response.request.url = url
    return response


@patch("madrix_mcp.client.httpx.Client")
def test_get_function_uses_query_params(mock_client_cls):
    client = MagicMock()
    client.__enter__.return_value = client
    client.__exit__.return_value = False
    client.get.return_value = _response()
    mock_client_cls.return_value = client
    result = MadrixClient(MadrixConfig()).get_function("GetProduct")
    assert result["function"] == "GetProduct"
    assert result["lines"] == ["MADRIX 5"]
    client.get.assert_called_once()


@patch("madrix_mcp.client.httpx.Client")
def test_set_function_uses_query_params(mock_client_cls):
    client = MagicMock()
    client.__enter__.return_value = client
    client.__exit__.return_value = False
    client.get.return_value = _response("http://127.0.0.1:80/?SetMaster=128")
    mock_client_cls.return_value = client
    result = MadrixClient(MadrixConfig()).set_function("SetMaster", 128)
    assert result["value"] == 128
    client.get.assert_called_once()


@patch("madrix_mcp.client.httpx.Client")
def test_get_functions_returns_multiline(mock_client_cls):
    client = MagicMock()
    client.__enter__.return_value = client
    client.__exit__.return_value = False
    response = _response("http://127.0.0.1:80/RemoteCommands/?GetStorage&GetStoragePlace")
    response.text = "1\n2"
    client.get.return_value = response
    mock_client_cls.return_value = client
    result = MadrixClient(MadrixConfig()).get_functions([("GetStorage", None), ("GetStoragePlace", None)])
    assert result["lines"] == ["1", "2"]


@patch("madrix_mcp.client.httpx.Client")
def test_get_functions_preserves_duplicate_query_keys(mock_client_cls):
    client = MagicMock()
    client.__enter__.return_value = client
    client.__exit__.return_value = False
    response = _response("http://127.0.0.1:80/RemoteCommands/?GetSoundLevel=0&GetSoundLevel=1")
    response.text = "0.1\n0.2"
    client.get.return_value = response
    mock_client_cls.return_value = client
    result = MadrixClient(MadrixConfig()).get_functions([("GetSoundLevel", "0"), ("GetSoundLevel", "1")])
    assert result["lines"] == ["0.1", "0.2"]
    args, kwargs = client.get.call_args
    assert kwargs["params"] == [("GetSoundLevel", "0"), ("GetSoundLevel", "1")]
