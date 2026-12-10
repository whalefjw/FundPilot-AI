"""Shared input checks. Invalid data must fail before a result is written."""

import json
import math
from datetime import date
from pathlib import Path


class ValidationError(ValueError):
    """An input cannot support the requested calculation."""


def number(value, label, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{label}: expected a finite number")
    try:
        result = float(value)
    except (ValueError, OverflowError):
        raise ValidationError(f"{label}: expected a finite number") from None
    if not math.isfinite(result):
        raise ValidationError(f"{label}: expected a finite number")
    if minimum is not None and result < minimum:
        raise ValidationError(f"{label}: must be >= {minimum}")
    if maximum is not None and result > maximum:
        raise ValidationError(f"{label}: must be <= {maximum}")
    return result


def iso_date(value, label):
    if not isinstance(value, str):
        raise ValidationError(f"{label}: expected YYYY-MM-DD")
    try:
        result = date.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"{label}: expected YYYY-MM-DD") from None
    if result.isoformat() != value:
        raise ValidationError(f"{label}: expected YYYY-MM-DD")
    return result


def text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{label}: expected nonempty text")
    return value


def mapping(value, label):
    if not isinstance(value, dict):
        raise ValidationError(f"{label}: expected an object")
    return value


def required(obj, key):
    if key not in obj:
        raise ValidationError(f"Missing required field: {key}")
    return obj[key]


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValidationError(f"Non-finite JSON constant: {value}")


def load_json(path):
    try:
        with Path(path).open(encoding="utf-8-sig") as stream:
            result = json.load(stream, object_pairs_hook=_unique_pairs,
                               parse_constant=_invalid_constant)
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValidationError(f"Invalid JSON in {path}: {exc}") from exc
    return mapping(result, str(path))
