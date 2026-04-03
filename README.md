<p align="center">
  <img src="assets/banner.svg" alt="MADRIX MCP" width="100%">
</p>

# MADRIX MCP

Operator-grade MCP server for MADRIX Remote HTTP control.

This repo is built around the official MADRIX Remote HTTP interface:
- official docs: https://help.madrix.com/m5/httpremote/HttpRemoteControl.html
- product docs: https://help.madrix.com/m5/html/madrix/hidd_remote_http.html

## Scope

This build now covers the core operator surface plus several generated command families:
- Remote HTTP `Get*` functions for state reads
- Remote HTTP `Set*` functions for targeted control
- timeline control
- group summaries and group value/preset control
- deck and storage-place controls
- generated layer control families for opacity, submaster, blind, solo, mixmode, and filter
- host allowlisting
- read-only and show-safe profiles
- explicit destructive confirmation

## Current tool surface

Current count: `91` tools

Main categories:
- transport and safety: `get_server_config`, `health_check`, raw `Get*`/`Set*` escape hatches
- identity and global state: product, version, host label, fade, master, blackout
- playback summaries: storage, audio, output, cue list, timelines, group summaries, global colors, storage-place details, preview info
- fade and master control
- storage and deck control
- cue list control
- audio and output control
- group control
- timelines control
- global color control
- deck-level storage-place control
- generated layer control families
- ticker and BPM control
- cue-list item editing and destructive cue-list maintenance

Generated families:
- `set_layer_opacity`, `set_current_layer_opacity`
- `set_layer_submaster`, `set_current_layer_submaster`
- `set_layer_blind`, `set_current_layer_blind`
- `set_layer_solo`, `set_current_layer_solo`
- `set_layer_mixmode`, `set_current_layer_mixmode`
- `set_layer_filter`, `set_current_layer_filter`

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

## Live validation

Validated against a real MADRIX instance on `192.168.20.179:80`:
- `health_check`
- `get_product`
- `get_cuelist_summary`
- `get_storage_state`
- `get_audio_state`
- `get_output_state`
- `get_timeline_summary`
- `get_group_summary`
- `get_storage_place_details`
- `set_master`
- `set_fade_value`
- generated group write path via `SetGroupValue`
- no-op cue-list write via `SetCuelistTimeCodeSource=0`

Observed live caveat:
- the documented global-color endpoints returned the MADRIX documentation page on this specific build instead of scalar values, so the global-color tools are implemented and tested against the official API, but not yet live-confirmed on your instance

## Development

```bash
uv sync
uv run python -m pytest -v
```

## License

[Apache 2.0](LICENSE)
