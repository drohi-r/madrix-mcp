<p align="center">
  <img src="assets/banner.svg" alt="MADRIX MCP" width="100%">
</p>

# MADRIX MCP

Operator-grade MCP server for MADRIX Remote HTTP control.

This repo is built around the official MADRIX Remote HTTP interface:
- official docs: https://help.madrix.com/m5/httpremote/HttpRemoteControl.html
- product docs: https://help.madrix.com/m5/html/madrix/hidd_remote_http.html

## Scope

First release focuses on the safest official surface:
- Remote HTTP `Get*` functions for state reads
- Remote HTTP `Set*` functions for targeted control
- host allowlisting
- read-only and show-safe profiles
- explicit destructive confirmation

## Current tool surface

- `get_server_config`
- `health_check`
- `send_http_get_function`
- `send_http_set_function`
- `get_product`
- `get_version`
- `get_host_label`
- `get_fade_time`
- `get_master`
- `get_blackout`
- `get_storage_state`
- `get_cuelist_summary`
- `get_preview_info`
- `set_fade_time`
- `set_fade_type`
- `set_master`
- `set_blackout`
- `set_storage_deck_a`
- `set_storage_deck_b`
- `set_cuelist_play`
- `set_audio_input_mute`
- `set_audio_output_mute`

## Quick start

```bash
git clone https://github.com/drohi-r/madrix-mcp && cd madrix-mcp
uv sync
uv run python -m madrix_mcp
```

Make sure MADRIX Remote HTTP is enabled and reachable on the configured HTTP port.

For remote control:
- use LAN or WireGuard, not the public internet
- set `MADRIX_HOST` to the MADRIX machine
- include that host in `MADRIX_ALLOWED_HOSTS`

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MADRIX_HOST` | `127.0.0.1` | MADRIX instance IP |
| `MADRIX_HTTP_PORT` | `80` | MADRIX Remote HTTP port |
| `MADRIX_REMOTE_PATH` | `/RemoteCommands/` | MADRIX Remote HTTP command path |
| `MADRIX_ALLOWED_HOSTS` | `127.0.0.1,localhost,::1` | Comma-separated allowlist for target hosts. Set `*` to allow any. |
| `MADRIX_SAFETY_PROFILE` | `lab` | Safety preset: `lab`, `show-safe`, or `read-only` |
| `MADRIX_READ_ONLY` | `0` | Set to `1` for read-only mode |
| `MADRIX_CONFIRM_DESTRUCTIVE` | `0` | Set to `1` to require `confirm=true` on destructive actions |
| `MADRIX_TIMEOUT_SECONDS` | `5.0` | HTTP timeout |
| `MADRIX_TRANSPORT` | `stdio` | MCP transport (`stdio`, `sse`, `streamable-http`) |

## Safety profiles

- `lab`
  - read/write enabled
  - no extra destructive confirmation
- `show-safe`
  - read/write enabled
  - destructive operations require `confirm=true`
- `read-only`
  - blocks all write operations
  - leaves health/config/read tools available

## Claude Desktop

```json
{
  "mcpServers": {
    "madrix": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/madrix-mcp", "python", "-m", "madrix_mcp"],
      "env": {
        "MADRIX_HOST": "127.0.0.1",
        "MADRIX_HTTP_PORT": "80",
        "MADRIX_SAFETY_PROFILE": "show-safe"
      }
    }
  }
}
```

## Production safety

- host allowlisting is enforced by default
- read-only mode blocks all writes
- destructive confirmation protects `SetBlackout`, `SetMaster`, storage deck switches, and cue-list play changes
- raw HTTP function tools are available, but they are still gated by the same safety model

## Development

```bash
uv sync
uv run python -m pytest -v
```

## License

[Apache 2.0](LICENSE)
