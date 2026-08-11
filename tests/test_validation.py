"""Tests de validación de entradas."""

from __future__ import annotations

import pytest

from utils.validation import ValidationError, parse_positive_float


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("10", 10.0),
        ("10.5", 10.5),
        ("10,5", 10.5),
    ],
)
def test_parse_positive_float_accepts_valid_numbers(raw: str, expected: float) -> None:
    assert parse_positive_float(raw, "Campo") == expected


@pytest.mark.parametrize("raw", ["abc", "10a", "$", "-5", "0", "0,0", "10..5"])
def test_parse_positive_float_rejects_invalid_numbers(raw: str) -> None:
    with pytest.raises(ValidationError):
        parse_positive_float(raw, "Campo")
