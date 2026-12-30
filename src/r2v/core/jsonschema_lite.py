"""A small JSON Schema validator.

Why not ``jsonschema`` from PyPI: the framework's promise is that its tests and
its validation run with nothing installed but Python. The subset implemented
here is exactly the subset the artifact schemas use, and the test suite checks
that the validator rejects what it should, because a validator that only ever
says yes is not a validator.

Supported keywords: type, required, properties, additionalProperties, items,
enum, const, minimum, maximum, minLength, maxLength, pattern, minItems,
maxItems, uniqueItems, anyOf, oneOf, allOf, not, description/title (ignored).
"""
from __future__ import annotations

import re
from typing import Any

_TYPES = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
    "integer": int,
    "boolean": bool,
    "null": type(None),
}


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "integer":
        # bool is an int subclass in Python; a schema saying integer does not mean True.
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    py = _TYPES.get(expected)
    return py is not None and isinstance(value, py)


def validate(instance: Any, schema: dict, path: str = "$") -> list[str]:
    """Return a list of human-readable problems. Empty means valid."""
    problems: list[str] = []
    if not isinstance(schema, dict):
        return [f"{path}: schema is not an object"]

    if "type" in schema:
        wanted = schema["type"]
        options = wanted if isinstance(wanted, list) else [wanted]
        if not any(_type_ok(instance, opt) for opt in options):
            problems.append(f"{path}: expected {'/'.join(options)}, got {type(instance).__name__}")
            return problems  # further checks would be noise on a wrong type

    if "const" in schema and instance != schema["const"]:
        problems.append(f"{path}: must equal {schema['const']!r}")

    if "enum" in schema and instance not in schema["enum"]:
        problems.append(f"{path}: {instance!r} is not one of {schema['enum']}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            problems.append(f"{path}: {instance} is below the minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            problems.append(f"{path}: {instance} is above the maximum {schema['maximum']}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            problems.append(f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            problems.append(f"{path}: longer than {schema['maxLength']} characters")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            problems.append(f"{path}: {instance!r} does not match {schema['pattern']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            problems.append(f"{path}: needs at least {schema['minItems']} item(s)")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            problems.append(f"{path}: allows at most {schema['maxItems']} item(s)")
        if schema.get("uniqueItems"):
            seen, dupes = set(), set()
            for item in instance:
                key = repr(item)
                if key in seen:
                    dupes.add(key)
                seen.add(key)
            if dupes:
                problems.append(f"{path}: items must be unique (duplicates: {sorted(dupes)})")
        if "items" in schema:
            for i, item in enumerate(instance):
                problems.extend(validate(item, schema["items"], f"{path}[{i}]"))

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                problems.append(f"{path}: missing required property {key!r}")
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                problems.extend(validate(value, props[key], f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                problems.append(f"{path}: unexpected property {key!r}")
            elif isinstance(schema.get("additionalProperties"), dict):
                problems.extend(validate(value, schema["additionalProperties"], f"{path}.{key}"))

    if "allOf" in schema:
        for i, sub in enumerate(schema["allOf"]):
            problems.extend(validate(instance, sub, path))

    if "anyOf" in schema:
        results = [validate(instance, sub, path) for sub in schema["anyOf"]]
        if all(r for r in results):
            problems.append(f"{path}: matches none of the allowed shapes")

    if "oneOf" in schema:
        passed = [sub for sub in schema["oneOf"] if not validate(instance, sub, path)]
        if len(passed) != 1:
            problems.append(f"{path}: must match exactly one shape, matched {len(passed)}")

    if "not" in schema and not validate(instance, schema["not"], path):
        problems.append(f"{path}: matches a shape it must not match")

    return problems
