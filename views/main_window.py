"""Vista principal PySide6."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from calculators.quality import STATUS_COLORS
from models.link_data import LinkResult
from utils.number_utils import format_truncated
from utils.validation import VALID_NUMBER_PATTERN

if TYPE_CHECKING:
    from controllers.main_controller import MainController


class MainWindow(QMainWindow):
    """Ventana principal de Wireless Link Planner AI."""

    calculate_requested = Signal()
    clear_requested = Signal()
    simulate_requested = Signal()
    export_pdf_requested = Signal(str)
    chat_requested = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._controller: MainController | None = None

        self.setWindowTitle("Wireless Link Planner AI")
        self.resize(1220, 820)

        self.distance_input = QLineEdit()
        self.frequency_input = QLineEdit()

        self.fresnel_value = QLabel("--")
        self.fresnel_60_value = QLabel("--")
        self.fspl_value = QLabel("--")
        self.diagnostic_value = QTextBrowser()
        self.recommendations_value = QTextBrowser()

        self.quality_panel = QFrame()
        self.quality_title = QLabel("SIN CÁLCULO")
        self.quality_message = QLabel("Ingrese distancia y frecuencia para analizar el enlace.")

        self.sim_distance_input = QLineEdit()
        self.sim_frequency_input = QLineEdit()
        self.sim_antenna_a_input = QLineEdit()
        self.sim_antenna_b_input = QLineEdit()

        self.chat_history = QTextBrowser()
        self.chat_input = QLineEdit()
        self.model_combo = QComboBox()

        self._build_ui()
        self._connect_view_events()

    def set_controller(self, controller: MainController) -> None:
        """Guarda la referencia al controlador."""
        self._controller = controller

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(16)

        title = QLabel("Wireless Link Planner AI")
        title.setObjectName("titleLabel")
        subtitle = QLabel("Planificador inteligente de enlaces inalámbricos, Fresnel, simulación y asistencia IA local.")
        subtitle.setObjectName("subtitleLabel")

        root.addWidget(title)
        root.addWidget(subtitle)

        tabs = QTabWidget()
        tabs.addTab(self._build_planner_tab(), "Planner")
        tabs.addTab(self._build_simulator_tab(), "Simulador")
        tabs.addTab(self._build_chatbot_tab(), "Wireless AI Assistant")
        root.addWidget(tabs)

        self.setCentralWidget(central)

    def _build_planner_tab(self) -> QWidget:
        tab = QWidget()
        layout = QGridLayout(tab)
        layout.setColumnStretch(0, 1)
        layout.setColumnStretch(1, 1)
        layout.setSpacing(16)

        input_group = QGroupBox("Datos del enlace")
        form = QFormLayout(input_group)
        self.distance_input.setPlaceholderText("Ej: 10,5")
        self.frequency_input.setPlaceholderText("Ej: 5.8")
        form.addRow("Distancia (km)", self.distance_input)
        form.addRow("Frecuencia (GHz)", self.frequency_input)

        button_row = QHBoxLayout()
        calculate_button = QPushButton("Calcular")
        clear_button = QPushButton("Limpiar")
        clear_button.setObjectName("secondaryButton")
        simulate_button = QPushButton("Simular")
        export_button = QPushButton("Exportar PDF")

        calculate_button.clicked.connect(self.calculate_requested.emit)
        clear_button.clicked.connect(self.clear_requested.emit)
        simulate_button.clicked.connect(self.simulate_requested.emit)
        export_button.clicked.connect(self._select_pdf_path)

        button_row.addWidget(calculate_button)
        button_row.addWidget(clear_button)
        button_row.addWidget(simulate_button)
        button_row.addWidget(export_button)
        form.addRow(button_row)

        result_group = QGroupBox("Resultados")
        result_layout = QFormLayout(result_group)
        result_layout.addRow("Zona de Fresnel", self.fresnel_value)
        result_layout.addRow("Zona de Fresnel al 60%", self.fresnel_60_value)
        result_layout.addRow("FSPL estimado", self.fspl_value)
        self.diagnostic_value.setMinimumHeight(100)
        self.recommendations_value.setMinimumHeight(160)
        result_layout.addRow("Diagnóstico", self.diagnostic_value)
        result_layout.addRow("Recomendaciones", self.recommendations_value)

        quality_group = QGroupBox("Indicador Visual de Calidad")
        quality_layout = QVBoxLayout(quality_group)
        self.quality_panel.setMinimumHeight(135)
        self.quality_panel.setStyleSheet("background-color: #334155; border-radius: 14px;")
        panel_layout = QVBoxLayout(self.quality_panel)
        panel_layout.setAlignment(Qt.AlignCenter)
        self.quality_title.setObjectName("qualityTitle")
        self.quality_message.setObjectName("qualityMessage")
        self.quality_message.setAlignment(Qt.AlignCenter)
        self.quality_message.setWordWrap(True)
        panel_layout.addWidget(self.quality_title, alignment=Qt.AlignCenter)
        panel_layout.addWidget(self.quality_message, alignment=Qt.AlignCenter)
        quality_layout.addWidget(self.quality_panel)

        layout.addWidget(input_group, 0, 0)
        layout.addWidget(quality_group, 1, 0)
        layout.addWidget(result_group, 0, 1, 2, 1)

        return tab

    def _build_simulator_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(16)

        simulator_group = QGroupBox("Simulador de optimización")
        form = QFormLayout(simulator_group)
        self.sim_distance_input.setPlaceholderText("Ej: 8")
        self.sim_frequency_input.setPlaceholderText("Ej: 5,8")
        self.sim_antenna_a_input.setPlaceholderText("Ej: 18")
        self.sim_antenna_b_input.setPlaceholderText("Ej: 20")

        form.addRow("Distancia (km)", self.sim_distance_input)
        form.addRow("Frecuencia (GHz)", self.sim_frequency_input)
        form.addRow("Altura antena A (m)", self.sim_antenna_a_input)
        form.addRow("Altura antena B (m)", self.sim_antenna_b_input)

        simulate_button = QPushButton("Recalcular simulación")
        simulate_button.clicked.connect(self.simulate_requested.emit)
        form.addRow(simulate_button)

        help_text = QLabel(
            "Modifique distancia, frecuencia y alturas para analizar cómo cambia el despeje de Fresnel "
            "y la calidad esperada del enlace."
        )
        help_text.setWordWrap(True)
        help_text.setObjectName("subtitleLabel")

        layout.addWidget(simulator_group)
        layout.addWidget(help_text)
        layout.addStretch()
        return tab

    def _build_chatbot_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        model_row = QHBoxLayout()
        model_label = QLabel("Modelo Ollama")
        self.model_combo.addItems(["llama3", "llama3.1", "qwen2.5", "mistral"])
        model_row.addWidget(model_label)
        model_row.addWidget(self.model_combo)
        model_row.addStretch()

        self.chat_history.setMinimumHeight(480)
        self.chat_history.setOpenExternalLinks(True)
        self.chat_history.setHtml(
            "<b>Wireless AI Assistant:</b><br>Hola, soy tu asistente técnico. "
            "Puedo ayudarte con Fresnel, altura de torres, frecuencias, antenas, MikroTik, Ubiquiti "
            "y diagnóstico de pérdidas."
        )

        input_row = QHBoxLayout()
        self.chat_input.setPlaceholderText("Ej: Quiero conectar dos edificios separados por 8 km")
        send_button = QPushButton("Enviar")
        send_button.clicked.connect(self._emit_chat_message)
        self.chat_input.returnPressed.connect(self._emit_chat_message)
        input_row.addWidget(self.chat_input)
        input_row.addWidget(send_button)

        layout.addLayout(model_row)
        layout.addWidget(self.chat_history)
        layout.addLayout(input_row)
        return tab

    def _connect_view_events(self) -> None:
        for field in (
            self.sim_distance_input,
            self.sim_frequency_input,
            self.sim_antenna_a_input,
            self.sim_antenna_b_input,
        ):
            field.textChanged.connect(self._auto_simulate_when_ready)

    def _auto_simulate_when_ready(self) -> None:
        fields = [
            self.sim_distance_input.text().strip(),
            self.sim_frequency_input.text().strip(),
            self.sim_antenna_a_input.text().strip(),
            self.sim_antenna_b_input.text().strip(),
        ]
        if all(fields) and all(VALID_NUMBER_PATTERN.fullmatch(field) for field in fields):
            if all(float(field.replace(",", ".")) > 0 for field in fields):
                self.simulate_requested.emit()

    def _emit_chat_message(self) -> None:
        message = self.chat_input.text().strip()
        if not message:
            return
        self.append_chat_message("Usuario", message)
        self.chat_input.clear()
        self.chat_requested.emit(message)

    def _select_pdf_path(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar reporte PDF",
            "wireless-link-report.pdf",
            "PDF (*.pdf)",
        )
        if path:
            self.export_pdf_requested.emit(path)

    def get_planner_values(self) -> tuple[str, str]:
        """Obtiene distancia y frecuencia del planner."""
        return self.distance_input.text(), self.frequency_input.text()

    def get_simulator_values(self) -> tuple[str, str, str, str]:
        """Obtiene valores del simulador."""
        return (
            self.sim_distance_input.text(),
            self.sim_frequency_input.text(),
            self.sim_antenna_a_input.text(),
            self.sim_antenna_b_input.text(),
        )

    def get_selected_model(self) -> str:
        """Devuelve el modelo Ollama seleccionado."""
        return self.model_combo.currentText()

    def display_result(self, result: LinkResult) -> None:
        """Muestra resultados calculados en la UI."""
        self.fresnel_value.setText(f"{format_truncated(result.fresnel_m)} m")
        self.fresnel_60_value.setText(f"{format_truncated(result.fresnel_60_m)} m")
        self.fspl_value.setText(f"{format_truncated(result.fspl_db)} dB")
        self.diagnostic_value.setText(result.diagnostic)
        self.recommendations_value.setText("\n".join(f"• {item}" for item in result.recommendations))
        self.set_quality_panel(result)

    def set_quality_panel(self, result: LinkResult) -> None:
        """Actualiza el panel visual de calidad."""
        color = STATUS_COLORS[result.status]
        self.quality_panel.setStyleSheet(f"background-color: {color}; border-radius: 14px;")
        self.quality_title.setText(result.status.value)
        self.quality_message.setText(result.status_message)

    def clear_all(self) -> None:
        """Limpia entradas y resultados."""
        for field in (
            self.distance_input,
            self.frequency_input,
            self.sim_distance_input,
            self.sim_frequency_input,
            self.sim_antenna_a_input,
            self.sim_antenna_b_input,
        ):
            field.clear()

        self.fresnel_value.setText("--")
        self.fresnel_60_value.setText("--")
        self.fspl_value.setText("--")
        self.diagnostic_value.clear()
        self.recommendations_value.clear()
        self.quality_panel.setStyleSheet("background-color: #334155; border-radius: 14px;")
        self.quality_title.setText("SIN CÁLCULO")
        self.quality_message.setText("Ingrese distancia y frecuencia para analizar el enlace.")

    def append_chat_message(self, sender: str, message: str) -> None:
        """Agrega mensajes al historial del chatbot."""
        safe_message = message.replace("\n", "<br>")
        self.chat_history.append(f"<p><b>{sender}:</b><br>{safe_message}</p>")

    def show_error(self, message: str) -> None:
        """Muestra un error claro al usuario."""
        QMessageBox.warning(self, "Wireless Link Planner AI", message)

    def show_info(self, message: str) -> None:
        """Muestra información al usuario."""
        QMessageBox.information(self, "Wireless Link Planner AI", message)
