"""Tests del análisis integral."""

from __future__ import annotations

from calculators.link_budget import analyze_link
from models.link_data import LinkInput, SignalStatus


def test_analyze_link_returns_complete_result() -> None:
    result = analyze_link(LinkInput(distance_km=8, frequency_ghz=5.8, antenna_a_m=18, antenna_b_m=18))

    assert result.fresnel_m > 0
    assert result.fresnel_60_m > 0
    assert result.fspl_db > 0
    assert result.status in set(SignalStatus)
    assert result.recommendations
    assert "Primera Zona de Fresnel" in result.diagnostic
