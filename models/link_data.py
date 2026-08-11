"""Modelos de datos del dominio de radioenlaces."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SignalStatus(str, Enum):
    """Estados posibles de calidad esperada del enlace."""

    EXCELLENT = "SEÑAL EXCELENTE"
    GOOD = "SEÑAL BUENA"
    REGULAR = "SEÑAL REGULAR"
    BAD = "SEÑAL MALA"


@dataclass(frozen=True)
class TerrainPoint:
    """Punto individual del perfil del terreno.

    Attributes:
        distance_km:
            Distancia desde la antena A hasta este punto.

        elevation_m:
            Elevación del suelo en metros respecto de un mismo
            nivel de referencia.
    """

    distance_km: float
    elevation_m: float


@dataclass(frozen=True)
class LinkInput:
    """Datos técnicos ingresados para un enlace inalámbrico."""

    distance_km: float
    frequency_ghz: float

    # Altura de cada antena medida desde el suelo local.
    antenna_a_m: float | None = None
    antenna_b_m: float | None = None

    # Perfil del terreno desde la antena A hasta la antena B.
    terrain_profile: tuple[TerrainPoint, ...] = field(
        default_factory=tuple
    )


@dataclass(frozen=True)
class LinkResult:
    """Resultado completo del análisis del enlace."""

    distance_km: float
    frequency_ghz: float
    fresnel_m: float
    fresnel_60_m: float
    fspl_db: float

    status: SignalStatus
    status_message: str
    diagnostic: str

    recommendations: list[str] = field(default_factory=list)

    antenna_a_m: float | None = None
    antenna_b_m: float | None = None

    # Porcentaje estimado de despeje respecto del 60 % de Fresnel.
    estimated_clearance_percent: float | None = None

    # Peor margen entre el límite inferior de Fresnel y el suelo.
    #
    # Positivo:
    #     El terreno queda por debajo del despeje requerido.
    #
    # Cero:
    #     El terreno toca el límite requerido.
    #
    # Negativo:
    #     El terreno invade el despeje requerido.
    terrain_margin_m: float | None = None

    # Distancia desde la antena A donde aparece el peor margen.
    critical_point_km: float | None = None

    # Elevación del terreno en el punto crítico.
    critical_terrain_elevation_m: float | None = None

    # Altura de la línea de vista en el punto crítico.
    critical_line_of_sight_m: float | None = None

    # Radio de Fresnel completo en el punto crítico.
    critical_fresnel_radius_m: float | None = None

    # Límite inferior del 60 % de Fresnel en el punto crítico.
    critical_fresnel_lower_limit_m: float | None = None