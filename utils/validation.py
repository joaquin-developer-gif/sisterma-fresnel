"""Validaciones de entrada para campos numéricos."""

from __future__ import annotations

import re

VALID_NUMBER_PATTERN = re.compile(r"^\d+(?:[\.,]\d+)?$")


class ValidationError(ValueError):
    """Error controlado para mostrar mensajes claros al usuario."""


def parse_positive_float(raw_value: str, field_name: str) -> float:
    """Convierte un texto numérico con coma o punto en float positivo.

    Acepta:
        10, 10.5, 10,5

    Rechaza:
        abc, 10a, $, -5, 0
    """
    value = raw_value.strip()

    if not value:
        raise ValidationError(f"El campo '{field_name}' es obligatorio.")

    if not VALID_NUMBER_PATTERN.fullmatch(value):
        raise ValidationError(
            f"El campo '{field_name}' solo acepta números positivos con coma o punto decimal."
        )

    normalized = value.replace(",", ".")

    try:
        parsed = float(normalized)
    except ValueError as exc:
        raise ValidationError(f"El campo '{field_name}' contiene un valor inválido.") from exc

    if parsed <= 0:
        raise ValidationError(f"El campo '{field_name}' debe ser mayor que cero.")

    return parsed
