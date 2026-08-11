"""Generación de reportes PDF profesionales."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from models.link_data import LinkResult


class PDFReportError(RuntimeError):
    """Error controlado de generación PDF."""


def export_link_report(result: LinkResult, output_path: str | Path) -> Path:
    """Genera un informe PDF con los resultados del enlace."""
    path = Path(output_path)
    if path.suffix.lower() != ".pdf":
        path = path.with_suffix(".pdf")

    try:
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(
            str(path),
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        now = datetime.now()
        elements: list[object] = []

        elements.append(Paragraph("Wireless Link Planner AI", styles["Title"]))
        elements.append(Paragraph("Informe técnico de radioenlace", styles["Heading2"]))
        elements.append(Spacer(1, 0.4 * cm))
        elements.append(Paragraph(f"Fecha: {now.strftime('%d/%m/%Y')}", styles["Normal"]))
        elements.append(Paragraph(f"Hora: {now.strftime('%H:%M:%S')}", styles["Normal"]))
        elements.append(Spacer(1, 0.5 * cm))

        data = [
            ["Parámetro", "Valor"],
            ["Distancia", f"{result.distance_km:.2f} km"],
            ["Frecuencia", f"{result.frequency_ghz:.2f} GHz"],
            ["Primera Zona de Fresnel", f"{result.fresnel_m:.2f} m"],
            ["Zona de Fresnel al 60%", f"{result.fresnel_60_m:.2f} m"],
            ["FSPL estimado", f"{result.fspl_db:.2f} dB"],
            ["Estado de señal", result.status.value],
        ]

        if result.antenna_a_m is not None:
            data.append(["Altura antena A", f"{result.antenna_a_m:.2f} m"])
        if result.antenna_b_m is not None:
            data.append(["Altura antena B", f"{result.antenna_b_m:.2f} m"])
        if result.estimated_clearance_percent is not None:
            data.append(["Despeje estimado", f"{result.estimated_clearance_percent:.2f}%"])

        table = Table(data, colWidths=[7 * cm, 8 * cm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 0.6 * cm))

        elements.append(Paragraph("Diagnóstico", styles["Heading2"]))
        elements.append(Paragraph(result.diagnostic, styles["BodyText"]))
        elements.append(Spacer(1, 0.4 * cm))

        elements.append(Paragraph("Recomendaciones", styles["Heading2"]))
        for recommendation in result.recommendations:
            elements.append(Paragraph(f"• {recommendation}", styles["BodyText"]))

        doc.build(elements)
        return path
    except Exception as exc:  # noqa: BLE001 - se encapsula para UI.
        raise PDFReportError(f"No se pudo generar el reporte PDF: {exc}") from exc
