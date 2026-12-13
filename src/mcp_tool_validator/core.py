"""Strict tool-argument validation with structured recovery errors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import jsonschema


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    path: str
    message: str
    validator: str = ""
    hint: str = ""

    def to_dict(self):
        return {
            "path": self.path,
            "message": self.message,
            "validator": self.validator,
            "hint": self.hint,
            "recovery": self.hint,
        }


@dataclass(frozen=True, slots=True)
class ToolValidationResult:
    valid: bool
    errors: tuple[ValidationIssue, ...]
    value: Any = None

    def to_dict(self):
        return {
            "valid": self.valid,
            "errors": [e.to_dict() for e in self.errors],
            "value": self.value,
        }


def _hint_for(validator, schema):
    if validator == "required":
        return "Add the missing required property."
    if validator == "additionalProperties":
        return "Remove properties that are not declared in the tool schema."
    if validator == "type":
        expected = (
            schema.get("type", "the declared type")
            if isinstance(schema, dict)
            else "the declared type"
        )
        return f"Convert the value to {expected}."
    if validator == "enum":
        options = schema.get("enum", []) if isinstance(schema, dict) else []
        return f"Use one of: {', '.join(str(o) for o in options)}."
    if validator in {"minimum", "exclusiveMinimum"}:
        return f"Value must be at least {schema.get('minimum', schema.get('exclusiveMinimum'))}."
    if validator in {"maximum", "exclusiveMaximum"}:
        return f"Value must be at most {schema.get('maximum', schema.get('exclusiveMaximum'))}."
    if validator == "minLength":
        return f"Provide at least {schema.get('minLength')} characters."
    if validator == "maxLength":
        return f"Keep the value within {schema.get('maxLength')} characters."
    return "Fix the value to match the tool schema, then retry."


def _schema_at(root, path_parts):
    current = root
    for part in path_parts:
        if not isinstance(current, dict):
            return {}
        if part in (current.get("properties") or {}):
            current = current["properties"][part]
        elif current.get("type") == "array" and isinstance(part, int):
            current = current.get("items", {})
        else:
            return current
    return current if isinstance(current, dict) else {}


def validate_tool_args(schema, arguments):
    validator_cls = jsonschema.validators.validator_for(
        schema, default=jsonschema.Draft202012Validator
    )
    validator = validator_cls(schema)
    issues = []
    for error in validator.iter_errors(arguments):
        path = ".".join(str(p) for p in error.absolute_path) or "<root>"
        sub_schema = _schema_at(schema, list(error.absolute_path))
        issues.append(
            ValidationIssue(
                path,
                error.message,
                error.validator or "",
                _hint_for(error.validator or "", sub_schema),
            )
        )
    issues.sort(key=lambda i: (i.path, i.validator, i.message))
    return ToolValidationResult(
        valid=not issues, errors=tuple(issues), value=arguments if not issues else None
    )


def assert_valid_tool_args(schema, arguments):
    result = validate_tool_args(schema, arguments)
    if not result.valid:
        lines = ["tool arguments failed validation:"]
        for issue in result.errors:
            lines.append(f"- {issue.path}: {issue.message} ({issue.hint})")
        raise ValueError("\n".join(lines))
    return result.value


class ValidatedToolServer:
    """Tiny MCP-style dispatcher that validates arguments before calling handlers."""

    def __init__(self):
        self._tools = {}

    def register(self, name, schema, handler):
        self._tools[name] = (schema, handler)
        return handler

    def schemas(self):
        return {name: {"inputSchema": schema} for name, (schema, _) in self._tools.items()}

    def call(self, name, arguments):
        if name not in self._tools:
            return {
                "isError": True,
                "errors": [
                    {
                        "path": "<root>",
                        "message": f"unknown tool: {name}",
                        "hint": "Call tools/list to discover tool names.",
                    }
                ],
            }
        schema, handler = self._tools[name]
        result = validate_tool_args(schema, arguments or {})
        if not result.valid:
            return {"isError": True, "errors": [e.to_dict() for e in result.errors]}
        return {"isError": False, "result": handler(**(arguments or {}))}
