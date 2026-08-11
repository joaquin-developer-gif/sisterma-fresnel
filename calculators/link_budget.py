"""Servicio de cálculo integral del enlace."""

from __future__ import annotations

from dataclasses import replace

from calculators.fresnel import (
    calculate_first_fresnel_zone,
    calculate_fresnel_60,
    calculate_terrain_clearance,
)
from calculators.fspl import calculate_fspl
from calculators.quality import (
    STATUS_MESSAGES,
    build_diagnostic,
    classify_link_quality,
    generate_recommendations,
)
from models.link_data import LinkInput, LinkResult


def analyze_terrain_profile(
    link_input: LinkInput,
) -> dict[str, float] | None:
    """Analiza el despeje respecto del suelo.

    Si existe un perfil de terreno cargado, utiliza sus elevaciones.

    Si no existe un perfil cargado, pero se ingresaron las alturas
    de ambas antenas, supone un terreno plano con elevación 0 m.

    La línea de vista se calcula entre las puntas de las antenas y
    se compara contra el límite inferior del 60 % de la primera
    zona de Fresnel.

    Returns:
        Diccionario con los datos del punto más crítico.

        Devuelve None solamente cuando no están disponibles las
        alturas de ambas antenas.
    """
    if (
        link_input.antenna_a_m is None
        or link_input.antenna_b_m is None
    ):
        return None

    if link_input.terrain_profile:
        terrain_profile = sorted(
            link_input.terrain_profile,
            key=lambda point: point.distance_km,
        )

        if len(terrain_profile) < 2:
            return None

        terrain_a_elevation_m = (
            terrain_profile[0].elevation_m
        )
        terrain_b_elevation_m = (
            terrain_profile[-1].elevation_m
        )

        points_to_analyze = [
            (
                terrain_point.distance_km,
                terrain_point.elevation_m,
            )
            for terrain_point in terrain_profile
        ]

    else:
        # Cuando no existe un perfil real, se utiliza una
        # aproximación de terreno plano con elevación 0 m.
        terrain_a_elevation_m = 0.0
        terrain_b_elevation_m = 0.0

        samples = 100

        points_to_analyze = [
            (
                link_input.distance_km * index / samples,
                0.0,
            )
            for index in range(samples + 1)
        ]

    worst_point: dict[str, float] | None = None

    for (
        distance_from_a_km,
        terrain_elevation_m,
    ) in points_to_analyze:
        point_result = calculate_terrain_clearance(
            distance_from_a_km=distance_from_a_km,
            total_distance_km=link_input.distance_km,
            frequency_ghz=link_input.frequency_ghz,
            terrain_elevation_at_point_m=(
                terrain_elevation_m
            ),
            terrain_elevation_a_m=(
                terrain_a_elevation_m
            ),
            terrain_elevation_b_m=(
                terrain_b_elevation_m
            ),
            antenna_height_a_m=link_input.antenna_a_m,
            antenna_height_b_m=link_input.antenna_b_m,
            clearance_percentage=0.60,
        )

        if (
            worst_point is None
            or point_result["terrain_margin_m"]
            < worst_point["terrain_margin_m"]
        ):
            worst_point = point_result

    return worst_point


def analyze_link(
    link_input: LinkInput,
) -> LinkResult:
    """Ejecuta todos los cálculos del enlace.

    El análisis considera:

    - Primera zona de Fresnel.
    - Despeje recomendado del 60 %.
    - Pérdida por espacio libre.
    - Altura de ambas antenas.
    - Perfil real del terreno, cuando está disponible.
    - Terreno plano supuesto, cuando no hay perfil cargado.
    - Punto más crítico del trayecto.
    """
    fresnel = calculate_first_fresnel_zone(
        link_input.distance_km,
        link_input.frequency_ghz,
    )

    fresnel_60 = calculate_fresnel_60(
        link_input.distance_km,
        link_input.frequency_ghz,
    )

    fspl = calculate_fspl(
        link_input.distance_km,
        link_input.frequency_ghz,
    )

    terrain_analysis = analyze_terrain_profile(
        link_input
    )

    terrain_margin_m: float | None = None
    critical_point_km: float | None = None
    critical_terrain_elevation_m: float | None = None
    critical_line_of_sight_m: float | None = None
    critical_fresnel_radius_m: float | None = None
    critical_fresnel_lower_limit_m: float | None = None

    if terrain_analysis is not None:
        terrain_margin_m = terrain_analysis[
            "terrain_margin_m"
        ]

        critical_point_km = terrain_analysis[
            "distance_from_a_km"
        ]

        critical_terrain_elevation_m = terrain_analysis[
            "terrain_elevation_m"
        ]

        critical_line_of_sight_m = terrain_analysis[
            "line_of_sight_height_m"
        ]

        critical_fresnel_radius_m = terrain_analysis[
            "fresnel_radius_m"
        ]

        critical_fresnel_lower_limit_m = terrain_analysis[
            "lower_fresnel_limit_m"
        ]

    status, clearance_percent = classify_link_quality(
        link_input=link_input,
        fresnel_60_m=fresnel_60,
        fspl_db=fspl,
        terrain_margin_m=terrain_margin_m,
    )

    recommendations = generate_recommendations(
        link_input=link_input,
        fresnel_60_m=fresnel_60,
        fspl_db=fspl,
        terrain_margin_m=terrain_margin_m,
    )

    partial_result = LinkResult(
        distance_km=link_input.distance_km,
        frequency_ghz=link_input.frequency_ghz,
        fresnel_m=fresnel,
        fresnel_60_m=fresnel_60,
        fspl_db=fspl,
        status=status,
        status_message=STATUS_MESSAGES[status],
        diagnostic="",
        recommendations=recommendations,
        antenna_a_m=link_input.antenna_a_m,
        antenna_b_m=link_input.antenna_b_m,
        estimated_clearance_percent=clearance_percent,
        terrain_margin_m=terrain_margin_m,
        critical_point_km=critical_point_km,
        critical_terrain_elevation_m=(
            critical_terrain_elevation_m
        ),
        critical_line_of_sight_m=(
            critical_line_of_sight_m
        ),
        critical_fresnel_radius_m=(
            critical_fresnel_radius_m
        ),
        critical_fresnel_lower_limit_m=(
            critical_fresnel_lower_limit_m
        ),
    )

    return replace(
        partial_result,
        diagnostic=build_diagnostic(partial_result),
    )