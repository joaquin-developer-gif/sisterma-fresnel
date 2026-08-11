"""Cálculo de pérdida de espacio libre FSPL."""

from __future__ import annotations

import math

from utils.number_utils import truncate_decimal


def calculate_fspl(distance_km: float, frequency_ghz: float) -> float:
    """Calcula FSPL en dB.

    Fórmula estándar para distancia en km y frecuencia en GHz:
        FSPL(dB) = 92.45 + 20 log10(D_km) + 20 log10(f_GHz)
    """
    if distance_km <= 0 or frequency_ghz <= 0:
        raise ValueError("La distancia y la frecuencia deben ser mayores que cero.")

    fspl = 92.45 + 20 * math.log10(distance_km) + 20 * math.log10(frequency_ghz)
    return truncate_decimal(fspl, 2)
