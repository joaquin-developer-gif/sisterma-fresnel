"""Controlador principal MVC."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal, Slot

from calculators.link_budget import analyze_link
from chatbot.assistant import WirelessAIAssistant
from models.link_data import LinkInput, LinkResult
from reports.pdf_report import PDFReportError, export_link_report
from utils.validation import ValidationError, parse_positive_float
from views.main_window import MainWindow


class ChatWorker(QObject):
    """Worker para consultar Ollama sin bloquear la interfaz gráfica."""

    finished = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        assistant: WirelessAIAssistant,
        message: str,
        model: str,
        current_result: LinkResult | None,
    ) -> None:
        super().__init__()
        self.assistant = assistant
        self.message = message
        self.model = model
        self.current_result = current_result

    @Slot()
    def run(self) -> None:
        """Ejecuta la consulta IA en segundo plano."""
        try:
            self.assistant.set_model(self.model)
            reply = self.assistant.ask(self.message, self.current_result)
            self.finished.emit(reply)
        except Exception as exc:  # noqa: BLE001 - error controlado para UI.
            self.failed.emit(f"Error consultando la IA local: {exc}")


class MainController(QObject):
    """Orquesta la interacción entre vista, cálculos, reportes e IA."""

    def __init__(self, window: MainWindow) -> None:
        super().__init__()
        self.window = window
        self.assistant = WirelessAIAssistant()
        self.last_result: LinkResult | None = None
        self._chat_thread: QThread | None = None
        self._chat_worker: ChatWorker | None = None

        self.window.calculate_requested.connect(self.calculate)
        self.window.clear_requested.connect(self.clear)
        self.window.simulate_requested.connect(self.simulate)
        self.window.export_pdf_requested.connect(self.export_pdf)
        self.window.chat_requested.connect(self.ask_assistant)

    @Slot()
    def calculate(self) -> None:
        """Calcula el enlace con distancia y frecuencia básicas."""
        try:
            distance_raw, frequency_raw = self.window.get_planner_values()
            link_input = LinkInput(
                distance_km=parse_positive_float(distance_raw, "Distancia"),
                frequency_ghz=parse_positive_float(frequency_raw, "Frecuencia"),
            )
            result = analyze_link(link_input)
            self.last_result = result
            self.window.display_result(result)
        except ValidationError as exc:
            self.window.show_error(str(exc))
        except Exception as exc:  # noqa: BLE001 - evita caída de la app.
            self.window.show_error(f"No se pudo calcular el enlace: {exc}")

    @Slot()
    def simulate(self) -> None:
        """Ejecuta simulación con distancia, frecuencia y alturas."""
        try:
            distance_raw, frequency_raw, antenna_a_raw, antenna_b_raw = self.window.get_simulator_values()

            link_input = LinkInput(
                distance_km=parse_positive_float(distance_raw, "Distancia de simulación"),
                frequency_ghz=parse_positive_float(frequency_raw, "Frecuencia de simulación"),
                antenna_a_m=parse_positive_float(antenna_a_raw, "Altura antena A"),
                antenna_b_m=parse_positive_float(antenna_b_raw, "Altura antena B"),
            )
            result = analyze_link(link_input)
            self.last_result = result
            self.window.display_result(result)
        except ValidationError as exc:
            self.window.show_error(str(exc))
        except Exception as exc:  # noqa: BLE001
            self.window.show_error(f"No se pudo simular el escenario: {exc}")

    @Slot()
    def clear(self) -> None:
        """Limpia vista y estado del controlador."""
        self.last_result = None
        self.window.clear_all()

    @Slot(str)
    def export_pdf(self, path: str) -> None:
        """Exporta el último resultado a PDF."""
        if self.last_result is None:
            self.window.show_error("Primero debes calcular o simular un enlace antes de exportar el PDF.")
            return

        try:
            saved_path = export_link_report(self.last_result, path)
            self.window.show_info(f"Reporte PDF generado correctamente:\n{saved_path}")
        except PDFReportError as exc:
            self.window.show_error(str(exc))

    @Slot(str)
    def ask_assistant(self, message: str) -> None:
        """Consulta al Wireless AI Assistant en un QThread."""
        if self._chat_thread is not None and self._chat_thread.isRunning():
            self.window.append_chat_message(
                "Wireless AI Assistant",
                "Estoy procesando la consulta anterior. Espera la respuesta antes de enviar otra.",
            )
            return

        self.window.append_chat_message("Wireless AI Assistant", "Analizando tu consulta técnica...")

        self._chat_thread = QThread()
        self._chat_worker = ChatWorker(
            assistant=self.assistant,
            message=message,
            model=self.window.get_selected_model(),
            current_result=self.last_result,
        )
        self._chat_worker.moveToThread(self._chat_thread)

        self._chat_thread.started.connect(self._chat_worker.run)
        self._chat_worker.finished.connect(self._on_chat_finished)
        self._chat_worker.failed.connect(self._on_chat_failed)
        self._chat_worker.finished.connect(self._chat_thread.quit)
        self._chat_worker.failed.connect(self._chat_thread.quit)
        self._chat_thread.finished.connect(self._chat_worker.deleteLater)
        self._chat_thread.finished.connect(self._chat_thread.deleteLater)
        self._chat_thread.finished.connect(self._reset_chat_worker)

        self._chat_thread.start()

    @Slot(str)
    def _on_chat_finished(self, reply: str) -> None:
        self.window.append_chat_message("Wireless AI Assistant", reply)

    @Slot(str)
    def _on_chat_failed(self, error: str) -> None:
        self.window.append_chat_message("Wireless AI Assistant", error)

    @Slot()
    def _reset_chat_worker(self) -> None:
        self._chat_thread = None
        self._chat_worker = None
