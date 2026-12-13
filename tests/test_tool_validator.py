import json

import pytest

from mcp_tool_validator import ValidatedToolServer, assert_valid_tool_args, validate_tool_args
from mcp_tool_validator.cli import main

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "name": {"type": "string", "minLength": 2},
        "count": {"type": "integer", "minimum": 1},
        "mode": {"type": "string", "enum": ["fast", "safe"]},
    },
    "required": ["name", "count"],
}


def test_valid_and_invalid():
    assert validate_tool_args(SCHEMA, {"name": "Ada", "count": 2}).valid
    result = validate_tool_args(SCHEMA, {"name": "A", "count": 0, "mode": "slow", "extra": 1})
    paths = {e.path for e in result.errors}
    assert {"name", "count", "mode", "<root>"} <= paths
    assert all(e.hint for e in result.errors)


def test_assert_raises_with_hints():
    with pytest.raises(ValueError) as exc:
        assert_valid_tool_args(SCHEMA, {"count": "x"})
    assert "name" in str(exc.value)


def test_server_blocks_handler_on_invalid():
    calls = []
    server = ValidatedToolServer()
    server.register("go", SCHEMA, lambda **kw: calls.append(kw) or "ok")
    assert server.call("go", {"name": "Ada", "count": 1})["isError"] is False
    assert server.call("go", {"name": "A"})["isError"] is True
    assert len(calls) == 1


def test_cli(tmp_path, capsys):
    schema = tmp_path / "schema.json"
    args_file = tmp_path / "args.json"
    schema.write_text(json.dumps(SCHEMA))
    args_file.write_text(json.dumps({"name": "Ada", "count": 1}))
    assert main(["--schema", str(schema), "--arguments", str(args_file)]) == 0
    assert '"valid": true' in capsys.readouterr().out
