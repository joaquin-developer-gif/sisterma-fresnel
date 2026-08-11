"""Utilidades numéricas de precisión controlada."""

from __future__ import annotations

from decimal import Decimal, ROUND_DOWN


def truncate_decimal(value: float, decimals: int = 2) -> float:
    """Trunca un número a `decimals` decimales sin redondear.

    Ejemplo:
        15.7896 -> 15.78

    Args:
        value: Número de entrada.
        decimals: Cantidad de decimales deseados.

    Returns:
        Número truncado.
    """
    if decimals < 0:
        raise ValueError("La cantidad de decimales no puede ser negativa.")

    quantizer = Decimal("1").scaleb(-decimals)
    return float(Decimal(str(value)).quantize(quantizer, rounding=ROUND_DOWN))


def format_truncated(value: float, decimals: int = 2) -> str:
    """Devuelve un número truncado como texto con decimales fijos."""
    truncated = truncate_decimal(value, decimals)
    return f"{truncated:.{decimals}f}"
