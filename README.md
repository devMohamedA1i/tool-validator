# mcp-tool-validator

Strict JSON Schema and Pydantic-friendly argument validator returning structured recovery errors for MCP tool calls.
A Python package for agentic AI systems and MCP servers that runs locally, with a test suite designed to pass completely offline.

## Problem

Agents retry blindly when tool arguments are rejected by prose errors. This package returns machine-readable paths, validators, and concrete recovery hints before handlers run.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Validate arguments from files:

```bash
mcp-tool-validator --schema tool.schema.json --arguments call.json
```

3. Gate a handler:

```python
from mcp_tool_validator import ValidatedToolServer

server = ValidatedToolServer()
server.register("go", schema, handler)
result = server.call("go", arguments)
```

## Architecture

Validation uses JSON Schema draft detection. Each error is converted to a `ValidationIssue` with absolute path, validator keyword, message, and a recovery hint derived from the failing keyword (required, enum, bounds, length, type, additional properties).

## Usage

```python
from mcp_tool_validator import validate_tool_args

result = validate_tool_args(schema, {"count": 0})
print(result.valid, [e.to_dict() for e in result.errors])
```

CLI flags: `--schema PATH`, `--arguments PATH`, and `--version`.

## License

Apache-2.0. See [LICENSE](LICENSE).
