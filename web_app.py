from __future__ import annotations

import asyncio
import math
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from calculators.link_budget import analyze_link
from chatbot.assistant import WirelessAIAssistant
from models.link_data import LinkInput, LinkResult, TerrainPoint
from reports.pdf_report import export_link_report
from utils.validation import ValidationError, parse_positive_float


BASE_DIR = Path(__file__).resolve().parent
REPORTS_DIR = BASE_DIR / "generated_reports"
REPORTS_DIR.mkdir(exist_ok=True)


app = FastAPI(title="Wireless Link Planner AI")

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

templates = Jinja2Templates(directory=BASE_DIR / "templates")

assistant = WirelessAIAssistant()
last_result: LinkResult | None = None


class TerrainPointRequest(BaseModel):
    """Punto del perfil del suelo recibido desde la interfaz."""

    distance_km: str
    elevation_m: str


class LinkRequest(BaseModel):
    """Datos enviados para analizar un radioenlace."""

    distance_km: str
    frequency_ghz: str
    antenna_a_m: str | None = None
    antenna_b_m: str | None = None

    terrain_profile: list[TerrainPointRequest] = Field(
        default_factory=list
    )


class ChatRequest(BaseModel):
    message: str
    model: str = "llama3"


def parse_optional_positive_float(
    raw_value: str | None,
    field_name: str,
) -> float | None:
    """Convierte un valor positivo opcional."""

    if raw_value is None or raw_value.strip() == "":
        return None

    return parse_positive_float(raw_value, field_name)


def parse_decimal(
    raw_value: str,
    field_name: str,
) -> float:
    """Convierte un número decimal permitiendo coma o punto.

    Esta función permite valores negativos porque una elevación
    puede estar por debajo del nivel del mar.
    """

    normalized_value = raw_value.strip().replace(",", ".")

    if normalized_value == "":
        raise ValidationError(
            f"El campo {field_name} no puede estar vacío."
        )

    try:
        value = float(normalized_value)
    except ValueError as exc:
        raise ValidationError(
            f"El campo {field_name} debe contener un número válido."
        ) from exc

    if not math.isfinite(value):
        raise ValidationError(
            f"El campo {field_name} debe contener un número finito."
        )

    return value


def parse_non_negative_float(
    raw_value: str,
    field_name: str,
) -> float:
    """Convierte un número que puede ser cero, pero no negativo."""

    value = parse_decimal(raw_value, field_name)

    if value < 0:
        raise ValidationError(
            f"El campo {field_name} no puede ser negativo."
        )

    return value


def parse_terrain_profile(
    raw_profile: list[TerrainPointRequest],
    total_distance_km: float,
) -> tuple[TerrainPoint, ...]:
    """Convierte y valida el perfil del suelo recibido."""

    if not raw_profile:
        return tuple()

    if len(raw_profile) < 2:
        raise ValidationError(
            "El perfil del suelo debe contener al menos dos puntos."
        )

    terrain_points: list[TerrainPoint] = []

    for index, raw_point in enumerate(raw_profile, start=1):
        point_distance_km = parse_non_negative_float(
            raw_point.distance_km,
            f"Distancia del punto {index}",
        )

        elevation_m = parse_decimal(
            raw_point.elevation_m,
            f"Elevación del punto {index}",
        )

        if point_distance_km > total_distance_km:
            raise ValidationError(
                f"El punto {index} está fuera de la distancia "
                "total del enlace."
            )

        terrain_points.append(
            TerrainPoint(
                distance_km=point_distance_km,
                elevation_m=elevation_m,
            )
        )

    terrain_points.sort(
        key=lambda point: point.distance_km
    )

    first_point = terrain_points[0]
    last_point = terrain_points[-1]

    tolerance = 0.001

    if abs(first_point.distance_km) > tolerance:
        raise ValidationError(
            "El primer punto del perfil debe ubicarse en 0 km, "
            "junto a la antena A."
        )

    if (
        abs(last_point.distance_km - total_distance_km)
        > tolerance
    ):
        raise ValidationError(
            "El último punto del perfil debe coincidir con la "
            "distancia total del enlace, junto a la antena B."
        )

    previous_distance: float | None = None

    for point in terrain_points:
        if (
            previous_distance is not None
            and point.distance_km == previous_distance
        ):
            raise ValidationError(
                "No puede haber dos puntos del perfil en la "
                f"misma distancia: {point.distance_km:.3f} km."
            )

        previous_distance = point.distance_km

    return tuple(terrain_points)


def optional_formatted_number(
    value: float | None,
    decimals: int = 2,
) -> str | None:
    """Formatea números opcionales para enviarlos al frontend."""

    if value is None:
        return None

    return f"{value:.{decimals}f}"


def result_to_dict(
    result: LinkResult,
) -> dict[str, Any]:
    """Convierte el resultado técnico en una respuesta JSON."""

    return {
        "distance_km": f"{result.distance_km:.2f}",
        "frequency_ghz": f"{result.frequency_ghz:.2f}",
        "fresnel_m": f"{result.fresnel_m:.2f}",
        "fresnel_60_m": f"{result.fresnel_60_m:.2f}",
        "fspl_db": f"{result.fspl_db:.2f}",
        "status": result.status.value,
        "status_key": result.status.name.lower(),
        "status_message": result.status_message,
        "diagnostic": result.diagnostic,
        "recommendations": result.recommendations,

        "antenna_a_m": optional_formatted_number(
            result.antenna_a_m
        ),
        "antenna_b_m": optional_formatted_number(
            result.antenna_b_m
        ),

        "estimated_clearance_percent": (
            optional_formatted_number(
                result.estimated_clearance_percent
            )
        ),

        "terrain_margin_m": optional_formatted_number(
            result.terrain_margin_m
        ),

        "critical_point_km": optional_formatted_number(
            result.critical_point_km,
            decimals=3,
        ),

        "critical_terrain_elevation_m": (
            optional_formatted_number(
                result.critical_terrain_elevation_m
            )
        ),

        "critical_line_of_sight_m": (
            optional_formatted_number(
                result.critical_line_of_sight_m
            )
        ),

        "critical_fresnel_radius_m": (
            optional_formatted_number(
                result.critical_fresnel_radius_m
            )
        ),

        "critical_fresnel_lower_limit_m": (
            optional_formatted_number(
                result.critical_fresnel_lower_limit_m
            )
        ),
    }


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={},
    )


@app.post("/api/calculate")
def calculate_link(payload: LinkRequest):
    global last_result

    try:
        distance_km = parse_positive_float(
            payload.distance_km,
            "Distancia",
        )

        frequency_ghz = parse_positive_float(
            payload.frequency_ghz,
            "Frecuencia",
        )

        antenna_a_m = parse_optional_positive_float(
            payload.antenna_a_m,
            "Altura antena A",
        )

        antenna_b_m = parse_optional_positive_float(
            payload.antenna_b_m,
            "Altura antena B",
        )

        terrain_profile = parse_terrain_profile(
            raw_profile=payload.terrain_profile,
            total_distance_km=distance_km,
        )

        # Si se carga un perfil, las dos alturas son obligatorias.
        if terrain_profile and (
            antenna_a_m is None
            or antenna_b_m is None
        ):
            raise ValidationError(
                "Para analizar el perfil del suelo debes ingresar "
                "la altura de ambas antenas."
            )

        link_input = LinkInput(
            distance_km=distance_km,
            frequency_ghz=frequency_ghz,
            antenna_a_m=antenna_a_m,
            antenna_b_m=antenna_b_m,
            terrain_profile=terrain_profile,
        )

        result = analyze_link(link_input)
        last_result = result

        return result_to_dict(result)

    except ValidationError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "No se pudo calcular el enlace: "
                f"{exc}"
            ),
        ) from exc


@app.post("/api/chat")
async def chat_with_assistant(payload: ChatRequest):
    if not payload.message.strip():
        raise HTTPException(
            status_code=400,
            detail="El mensaje no puede estar vacío.",
        )

    try:
        assistant.set_model(payload.model)

        response = await asyncio.to_thread(
            assistant.ask,
            payload.message,
            last_result,
        )

        return {"response": response}

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error consultando la IA: {exc}",
        ) from exc


@app.get("/api/report")
def download_report():
    if last_result is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Primero debes calcular o simular un enlace "
                "antes de exportar el PDF."
            ),
        )

    output_path = (
        REPORTS_DIR / "wireless_link_report.pdf"
    )

    export_link_report(
        last_result,
        output_path,
    )

    return FileResponse(
        path=output_path,
        filename="wireless_link_report.pdf",
        media_type="application/pdf",
    )