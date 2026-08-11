"""Cálculos de Zona de Fresnel y despeje sobre el terreno."""

from __future__ import annotations

import math

from utils.number_utils import truncate_decimal


def calculate_first_fresnel_zone(
    distance_km: float,
    frequency_ghz: float,
) -> float:
    """Calcula el radio máximo de la Primera Zona de Fresnel.

    El radio máximo ocurre aproximadamente en el punto medio del enlace.

    Fórmula:
        F1 = 8.656 * sqrt(D / f)

    Args:
        distance_km: Distancia total del enlace en km.
        frequency_ghz: Frecuencia en GHz.

    Returns:
        Radio máximo de Fresnel en metros, truncado a dos decimales.
    """
    if distance_km <= 0 or frequency_ghz <= 0:
        raise ValueError(
            "La distancia y la frecuencia deben ser mayores que cero."
        )

    fresnel = 8.656 * math.sqrt(distance_km / frequency_ghz)
    return truncate_decimal(fresnel, 2)


def calculate_fresnel_60(
    distance_km: float,
    frequency_ghz: float,
) -> float:
    """Calcula el 60 % del radio máximo de Fresnel."""
    fresnel = calculate_first_fresnel_zone(
        distance_km,
        frequency_ghz,
    )
    return truncate_decimal(fresnel * 0.60, 2)


def calculate_fresnel_at_point(
    distance_from_a_km: float,
    total_distance_km: float,
    frequency_ghz: float,
) -> float:
    """Calcula el radio de la primera zona de Fresnel en un punto.

    Args:
        distance_from_a_km:
            Distancia desde la antena A hasta el punto evaluado.
        total_distance_km:
            Distancia total entre ambas antenas.
        frequency_ghz:
            Frecuencia del enlace en GHz.

    Returns:
        Radio de Fresnel en metros, truncado a dos decimales.
    """
    if total_distance_km <= 0:
        raise ValueError(
            "La distancia total debe ser mayor que cero."
        )

    if frequency_ghz <= 0:
        raise ValueError(
            "La frecuencia debe ser mayor que cero."
        )

    if (
        distance_from_a_km < 0
        or distance_from_a_km > total_distance_km
    ):
        raise ValueError(
            "El punto debe estar dentro de la distancia del enlace."
        )

    distance_to_b_km = (
        total_distance_km - distance_from_a_km
    )

    # En los extremos de las antenas el radio de Fresnel es cero.
    if distance_from_a_km == 0 or distance_to_b_km == 0:
        return 0.0

    fresnel = 17.32 * math.sqrt(
        (
            distance_from_a_km
            * distance_to_b_km
        )
        / (
            frequency_ghz
            * total_distance_km
        )
    )

    return truncate_decimal(fresnel, 2)


def calculate_fresnel_60_at_point(
    distance_from_a_km: float,
    total_distance_km: float,
    frequency_ghz: float,
) -> float:
    """Calcula el 60 % de Fresnel en un punto del enlace."""
    fresnel = calculate_fresnel_at_point(
        distance_from_a_km=distance_from_a_km,
        total_distance_km=total_distance_km,
        frequency_ghz=frequency_ghz,
    )

    return truncate_decimal(fresnel * 0.60, 2)


def calculate_line_of_sight_height(
    distance_from_a_km: float,
    total_distance_km: float,
    terrain_elevation_a_m: float,
    terrain_elevation_b_m: float,
    antenna_height_a_m: float,
    antenna_height_b_m: float,
) -> float:
    """Calcula la altura de la línea de vista en un punto.

    La línea se traza entre la punta de la antena A y la punta
    de la antena B.

    Las elevaciones del terreno deben expresarse en metros sobre
    el mismo nivel de referencia.
    """
    if total_distance_km <= 0:
        raise ValueError(
            "La distancia total debe ser mayor que cero."
        )

    if (
        distance_from_a_km < 0
        or distance_from_a_km > total_distance_km
    ):
        raise ValueError(
            "El punto debe estar dentro de la distancia del enlace."
        )

    if antenna_height_a_m < 0 or antenna_height_b_m < 0:
        raise ValueError(
            "Las alturas de las antenas no pueden ser negativas."
        )

    antenna_top_a_m = (
        terrain_elevation_a_m + antenna_height_a_m
    )
    antenna_top_b_m = (
        terrain_elevation_b_m + antenna_height_b_m
    )

    proportion = distance_from_a_km / total_distance_km

    line_of_sight_height = antenna_top_a_m + (
        antenna_top_b_m - antenna_top_a_m
    ) * proportion

    return truncate_decimal(line_of_sight_height, 2)


def calculate_terrain_clearance(
    distance_from_a_km: float,
    total_distance_km: float,
    frequency_ghz: float,
    terrain_elevation_at_point_m: float,
    terrain_elevation_a_m: float,
    terrain_elevation_b_m: float,
    antenna_height_a_m: float,
    antenna_height_b_m: float,
    clearance_percentage: float = 0.60,
) -> dict:
    """Evalúa el despeje de Fresnel respecto del suelo en un punto.

    Un margen positivo significa que el terreno queda por debajo
    del despeje requerido.

    Un margen negativo significa que el terreno invade la zona
    de Fresnel requerida.
    """
    if not 0 < clearance_percentage <= 1:
        raise ValueError(
            "El porcentaje de despeje debe estar entre 0 y 1."
        )

    line_of_sight_height_m = calculate_line_of_sight_height(
        distance_from_a_km=distance_from_a_km,
        total_distance_km=total_distance_km,
        terrain_elevation_a_m=terrain_elevation_a_m,
        terrain_elevation_b_m=terrain_elevation_b_m,
        antenna_height_a_m=antenna_height_a_m,
        antenna_height_b_m=antenna_height_b_m,
    )

    fresnel_radius_m = calculate_fresnel_at_point(
        distance_from_a_km=distance_from_a_km,
        total_distance_km=total_distance_km,
        frequency_ghz=frequency_ghz,
    )

    required_clearance_m = (
        fresnel_radius_m * clearance_percentage
    )

    lower_fresnel_limit_m = (
        line_of_sight_height_m - required_clearance_m
    )

    terrain_margin_m = (
        lower_fresnel_limit_m
        - terrain_elevation_at_point_m
    )

    return {
        "distance_from_a_km": truncate_decimal(
            distance_from_a_km,
            3,
        ),
        "terrain_elevation_m": truncate_decimal(
            terrain_elevation_at_point_m,
            2,
        ),
        "line_of_sight_height_m": truncate_decimal(
            line_of_sight_height_m,
            2,
        ),
        "fresnel_radius_m": truncate_decimal(
            fresnel_radius_m,
            2,
        ),
        "required_clearance_m": truncate_decimal(
            required_clearance_m,
            2,
        ),
        "lower_fresnel_limit_m": truncate_decimal(
            lower_fresnel_limit_m,
            2,
        ),
        "terrain_margin_m": truncate_decimal(
            terrain_margin_m,
            2,
        ),
        "is_clear": terrain_margin_m >= 0,
    }