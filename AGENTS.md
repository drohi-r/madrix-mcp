# AGENTS.md

## Project

- Product: `madrix-mcp`
- Domain: MADRIX Remote HTTP control
- Protocol: HTTP
- Main entrypoint:
- `uv run python -m madrix_mcp.server`

## Core Rules

- Preserve operator-safe behavior around writes and state-changing operations.
- Keep transport and tool logic inside `src/madrix_mcp/`.
- Prefer direct, minimal fixes over large refactors.
- Add tests when behavior changes.

## Key Commands

```bash
uv sync
uv run python -m pytest -v
uv run python -m madrix_mcp.server
```

## Key Paths

- `src/madrix_mcp/server.py`: MCP server
- `src/madrix_mcp/`: MADRIX control logic
- `tests/`: verification

## When Editing

- Keep README and safety posture aligned with the actual implementation.
- Do not broaden scope unless the task requires it.
