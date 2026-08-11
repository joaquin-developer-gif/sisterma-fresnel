"""Tests del cálculo Fresnel y truncamiento."""

from __future__ import annotations

from calculators.fresnel import calculate_first_fresnel_zone, calculate_fresnel_60
from utils.number_utils import truncate_decimal


def test_truncate_decimal_never_rounds() -> None:
    assert truncate_decimal(15.7896, 2) == 15.78


def test_first_fresnel_zone_known_case() -> None:
    # F1 = 8.656 * sqrt(10 / 5.8) = 11.36 truncado
    assert calculate_first_fresnel_zone(10, 5.8) == 11.36


def test_fresnel_60_known_case() -> None:
    assert calculate_fresnel_60(10, 5.8) == 6.81
