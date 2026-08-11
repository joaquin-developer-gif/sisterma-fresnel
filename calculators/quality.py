"""Diagnóstico y recomendaciones de calidad de enlace."""

from __future__ import annotations

from models.link_data import LinkInput, LinkResult, SignalStatus
from utils.number_utils import truncate_decimal


STATUS_MESSAGES: dict[SignalStatus, str] = {
    SignalStatus.EXCELLENT: (
        "Las condiciones del enlace son óptimas."
    ),
    SignalStatus.GOOD: (
        "El enlace debería funcionar correctamente."
    ),
    SignalStatus.REGULAR: (
        "Se recomienda optimizar algunos parámetros."
    ),
    SignalStatus.BAD: (
        "Existe riesgo de pérdidas, interferencias "
        "o baja calidad."
    ),
}


STATUS_COLORS: dict[SignalStatus, str] = {
    SignalStatus.EXCELLENT: "#16a34a",
    SignalStatus.GOOD: "#0284c7",
    SignalStatus.REGULAR: "#ca8a04",
    SignalStatus.BAD: "#dc2626",
}


def classify_link_quality(
    link_input: LinkInput,
    fresnel_60_m: float,
    fspl_db: float,
    terrain_margin_m: float | None = None,
) -> tuple[SignalStatus, float | None]:
    """Clasifica la calidad esperada del enlace.

    Considera:

    - Pérdida por espacio libre.
    - Distancia del enlace.
    - Frecuencia.
    - Tamaño de la zona de Fresnel.
    - Peor margen entre el perfil del suelo y el límite inferior
      del 60 % de la primera zona de Fresnel.

    Args:
        link_input:
            Datos ingresados para el enlace.

        fresnel_60_m:
            Radio correspondiente al 60 % de Fresnel en el
            punto medio.

        fspl_db:
            Pérdida estimada por espacio libre.

        terrain_margin_m:
            Peor margen encontrado sobre el perfil del suelo.

            Un valor positivo significa que el terreno queda
            por debajo del despeje requerido.

            Un valor negativo significa que el terreno invade
            el 60 % de la zona de Fresnel.

    Returns:
        Tupla con:

        - Estado del enlace.
        - Porcentaje estimado de despeje del terreno.
    """
    score = 100.0
    clearance_percent: float | None = None

    # Pérdida por espacio libre.
    if fspl_db > 115:
        score -= min(
            40.0,
            (fspl_db - 115) * 1.5,
        )

    # Una zona de Fresnel grande necesita mayor espacio físico.
    if fresnel_60_m > 10:
        score -= min(
            20.0,
            (fresnel_60_m - 10) * 1.0,
        )

    # Enlaces largos requieren mayor precisión y margen.
    if link_input.distance_km > 15:
        score -= min(
            15.0,
            (link_input.distance_km - 15) * 0.8,
        )

    # Penalización adicional para enlaces largos en bandas altas.
    if (
        link_input.frequency_ghz >= 5
        and link_input.distance_km > 15
    ):
        score -= 10.0

    # El perfil del suelo tiene prioridad en la evaluación.
    if terrain_margin_m is not None:
        if fresnel_60_m > 0:
            total_available_m = (
                fresnel_60_m + terrain_margin_m
            )

            clearance_ratio = (
                total_available_m / fresnel_60_m
            )

            clearance_percent = truncate_decimal(
                max(0.0, clearance_ratio * 100),
                2,
            )

        # El suelo invade directamente el 60 % de Fresnel.
        if terrain_margin_m < 0:
            penetration_m = abs(terrain_margin_m)

            score -= min(
                70.0,
                40.0 + penetration_m * 4.0,
            )

        # Cumple, pero con un margen muy reducido.
        elif terrain_margin_m < 1:
            score -= 25.0

        elif terrain_margin_m < 3:
            score -= 12.0

        # Buen margen físico sobre el terreno.
        elif terrain_margin_m >= 5:
            score += 3.0

    # Si todavía no existe un perfil de terreno, no debemos
    # afirmar que las alturas garantizan despeje.
    elif (
        link_input.antenna_a_m is not None
        and link_input.antenna_b_m is not None
    ):
        min_height = min(
            link_input.antenna_a_m,
            link_input.antenna_b_m,
        )

        # Esta comparación es solo una advertencia preliminar.
        # No reemplaza la evaluación del perfil del suelo.
        if min_height < fresnel_60_m:
            score -= 15.0

    score = max(0.0, min(100.0, score))

    # Una invasión del terreno nunca debe clasificarse
    # como enlace bueno o excelente.
    if terrain_margin_m is not None and terrain_margin_m < 0:
        if score >= 50:
            return SignalStatus.REGULAR, clearance_percent

        return SignalStatus.BAD, clearance_percent

    if score >= 85:
        return SignalStatus.EXCELLENT, clearance_percent

    if score >= 70:
        return SignalStatus.GOOD, clearance_percent

    if score >= 50:
        return SignalStatus.REGULAR, clearance_percent

    return SignalStatus.BAD, clearance_percent


def build_diagnostic(result: LinkResult) -> str:
    """Construye un diagnóstico explicativo para el usuario."""
    base = (
        f"Para un enlace de {result.distance_km:.2f} km "
        f"en {result.frequency_ghz:.2f} GHz, "
        f"la Primera Zona de Fresnel calculada es "
        f"{result.fresnel_m:.2f} m y el despeje recomendado "
        f"del 60% es {result.fresnel_60_m:.2f} m. "
        f"La pérdida estimada por espacio libre es "
        f"{result.fspl_db:.2f} dB."
    )

    if result.estimated_clearance_percent is not None:
        base += (
            " El despeje mínimo estimado respecto del perfil "
            f"del terreno es "
            f"{result.estimated_clearance_percent:.2f}%."
        )

    return f"{base} {result.status_message}"


def generate_recommendations(
    link_input: LinkInput,
    fresnel_60_m: float,
    fspl_db: float,
    terrain_margin_m: float | None = None,
) -> list[str]:
    """Genera recomendaciones automáticas de ingeniería."""
    recommendations: list[str] = [
        (
            "Mantener despejado al menos el 60% de la "
            "Primera Zona de Fresnel."
        ),
        (
            "Verificar la línea de vista y el perfil real "
            "del terreno."
        ),
        (
            "Alinear las antenas con precisión y revisar "
            "la polarización."
        ),
    ]

    if link_input.distance_km >= 5:
        recommendations.append(
            "Utilizar antenas direccionales de ganancia "
            "adecuada para enlaces punto a punto."
        )

    if link_input.distance_km >= 15:
        recommendations.append(
            "Evaluar torres más altas, un repetidor intermedio "
            "o una reducción de distancia por salto."
        )

    if fresnel_60_m >= 10:
        recommendations.append(
            "Verificar que la altura de montaje permita "
            "superar el perfil del terreno y el despeje "
            "requerido de Fresnel."
        )

    if fspl_db >= 125:
        recommendations.append(
            "Revisar el presupuesto del enlace: potencia TX, "
            "ganancia de antenas, sensibilidad RX y margen "
            "de desvanecimiento."
        )

    if (
        link_input.frequency_ghz >= 5
        and link_input.distance_km >= 10
    ):
        recommendations.append(
            "Analizar interferencias en 5 GHz/5.8 GHz "
            "y seleccionar canales limpios."
        )

    if link_input.frequency_ghz <= 2.5:
        recommendations.append(
            "Considerar la congestión en 2.4 GHz; utilizar "
            "canales no solapados o bandas menos saturadas."
        )

    if terrain_margin_m is not None:
        if terrain_margin_m < 0:
            recommendations.append(
                "El terreno invade el despeje requerido de "
                "Fresnel. Elevar una o ambas antenas, cambiar "
                "la ubicación o instalar un repetidor."
            )

        elif terrain_margin_m < 1:
            recommendations.append(
                "El perfil del suelo apenas cumple el despeje. "
                "Se recomienda aumentar la altura de montaje."
            )

        elif terrain_margin_m < 3:
            recommendations.append(
                "El enlace tiene poco margen sobre el terreno. "
                "Conviene aumentar la altura de las antenas."
            )

        else:
            recommendations.append(
                "El perfil del suelo mantiene un margen "
                "adecuado respecto del 60% de Fresnel."
            )

    elif (
        link_input.antenna_a_m is not None
        and link_input.antenna_b_m is not None
    ):
        recommendations.append(
            "Las alturas de las antenas fueron registradas, "
            "pero todavía se necesita el perfil del suelo "
            "para confirmar el despeje real."
        )

    return recommendations