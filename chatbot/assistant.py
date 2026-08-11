"""Capa de abstracción para IA local mediante Ollama.

Este módulo conecta Wireless Link Planner AI con Ollama usando /api/chat.
La IA queda limitada al dominio técnico de radioenlaces, Zona de Fresnel,
línea de vista, obstáculos, antenas, frecuencias y optimización inalámbrica.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Protocol

import requests

from chatbot.prompts import SYSTEM_PROMPT
from models.link_data import LinkResult


@dataclass
class ChatMessage:
    """Mensaje conversacional compatible con Ollama."""

    role: str
    content: str


class AIProvider(Protocol):
    """Contrato para permitir cambiar el motor IA sin tocar la UI."""

    def chat(self, messages: list[ChatMessage]) -> str:
        """Envía mensajes al proveedor y retorna la respuesta."""
        ...


class OllamaProvider:
    """Proveedor de IA local basado en Ollama."""

    def __init__(
        self,
        model: str = "llama3:latest",
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: int = 90,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def set_model(self, model: str) -> None:
        """Permite cambiar entre Llama 3, Qwen, Mistral u otros modelos."""
        self.model = model

    def chat(self, messages: list[ChatMessage]) -> str:
        """Consulta `/api/chat` de Ollama en modo no streaming."""

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [asdict(message) for message in messages],
            "stream": False,
            "options": {
                # Valores bajos para respuestas concretas y menos inventadas.
                "temperature": 0.15,
                "top_p": 0.65,
                "num_predict": 80,
            },
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()

            data = response.json()
            content = data.get("message", {}).get("content", "")

            return content.strip() or "No se recibió respuesta del modelo local."

        except requests.RequestException as exc:
            return (
                "No pude conectarme con Ollama.\n\n"
                "Verificá estos puntos:\n"
                "1. Que Ollama esté abierto o ejecutándose.\n"
                "2. Que responda en http://127.0.0.1:11434.\n"
                "3. Que el modelo exista. Ejemplo: ollama pull llama3.\n"
                "4. Que en la web esté seleccionado el mismo modelo instalado.\n\n"
                f"Detalle técnico: {exc}"
            )


class WirelessAIAssistant:
    """Asistente técnico que conversa usando un proveedor IA intercambiable."""

    def __init__(self, provider: OllamaProvider | None = None) -> None:
        self.provider = provider or OllamaProvider()
        self.history: list[ChatMessage] = []

    def set_model(self, model: str) -> None:
        """Cambia el modelo IA activo."""
        if hasattr(self.provider, "set_model"):
            self.provider.set_model(model)

    def clear_history(self) -> None:
        """Limpia el historial conversacional."""
        self.history.clear()

    def ask(self, user_message: str, current_result: LinkResult | None = None) -> str:
        """Envía una consulta del usuario enriquecida con contexto de cálculo."""

        clean_message = user_message.strip()

        if not clean_message:
            return "Escribí una consulta sobre el enlace inalámbrico o la Zona de Fresnel."

        context = self._build_context(current_result)

        messages: list[ChatMessage] = [
            ChatMessage(role="system", content=SYSTEM_PROMPT),
            ChatMessage(role="system", content=self._domain_guardrails()),
            ChatMessage(role="system", content=context),
        ]

        # Mantiene poco historial para evitar respuestas largas o desviadas.
        messages.extend(self.history[-4:])
        messages.append(ChatMessage(role="user", content=clean_message))

        reply = self.provider.chat(messages)

        self.history.append(ChatMessage(role="user", content=clean_message))
        self.history.append(ChatMessage(role="assistant", content=reply))

        # Evita que el historial crezca indefinidamente.
        self.history = self.history[-8:]

        return reply

    @staticmethod
    def _domain_guardrails() -> str:
        """Reglas estrictas para que el modelo no se vaya de tema."""

        return """
REGLAS ESTRICTAS DEL ASISTENTE:

Tu nombre es Wireless AI Assistant.

Debes enfocarte ÚNICAMENTE en:
- Zona de Fresnel.
- Radioenlaces punto a punto.
- Enlaces WiFi de larga distancia.
- Línea de vista.
- Obstáculos.
- Altura de antenas.
- Frecuencias.
- Antenas direccionales.
- Calidad esperada del enlace.
- Recomendaciones técnicas para mejorar señal.

No respondas temas fuera de telecomunicaciones inalámbricas.

Si el usuario pregunta algo fuera del tema, responde exactamente:
"Solo puedo ayudarte con diseño de radioenlaces, Zona de Fresnel y optimización inalámbrica."

No inventes:
- Pérdidas en dB.
- Porcentajes de despeje.
- Resultados Fresnel.
- Diagnósticos.
- Alturas recomendadas exactas.

Usa cálculos solo si aparecen en el contexto generado por el software.

Si no hay resultados calculados:
- Pide los datos faltantes.
- Pide solo un dato por vez.
- No des diagnóstico final.

Orden correcto para pedir datos:
1. Distancia del enlace.
2. Frecuencia.
3. Altura antena A.
4. Altura antena B.
5. Obstáculos en el trayecto.

Responde breve.
Máximo 5 líneas salvo que el usuario pida una explicación más larga.
No uses respuestas comerciales.
No repitas "excelente" constantemente.
Actúa como técnico de campo.
"""

    @staticmethod
    def _build_context(result: LinkResult | None) -> str:
        """Convierte el último resultado del software en contexto seguro para la IA."""

        if result is None:
            return """
ESTADO ACTUAL DEL SOFTWARE:
Todavía no hay cálculo generado.

INSTRUCCIÓN:
No inventes valores.
No inventes diagnóstico.
No menciones pérdida en dB.
No menciones Fresnel calculado.

Debes guiar al usuario pidiendo el próximo dato faltante.
Ejemplo:
Si el usuario dice "quiero conectar dos edificios a 8 km", responde:
"Perfecto. ¿Qué frecuencia vas a utilizar?"
"""

        recommendations = "\n".join(
            f"- {item}" for item in result.recommendations
        )

        fresnel_80_m = WirelessAIAssistant._truncate_2(result.fresnel_m * 0.8)

        antenna_a = getattr(result, "antenna_a_m", None)
        antenna_b = getattr(result, "antenna_b_m", None)
        clearance = getattr(result, "estimated_clearance_percent", None)

        antenna_a_text = (
            f"{antenna_a:.2f} m" if antenna_a is not None else "no informada"
        )
        antenna_b_text = (
            f"{antenna_b:.2f} m" if antenna_b is not None else "no informada"
        )
        clearance_text = (
            f"{clearance:.2f}%"
            if clearance is not None
            else "no calculado"
        )

        return f"""
RESULTADOS GENERADOS POR EL SOFTWARE:

Distancia: {result.distance_km:.2f} km
Frecuencia: {result.frequency_ghz:.2f} GHz
Primera Zona de Fresnel F1: {result.fresnel_m:.2f} m
Zona libre recomendada al 80% de F1: {fresnel_80_m:.2f} m
FSPL estimado: {result.fspl_db:.2f} dB
Altura antena A: {antenna_a_text}
Altura antena B: {antenna_b_text}
Despeje relativo estimado: {clearance_text}
Estado: {result.status.value}
Diagnóstico: {result.diagnostic}

Recomendaciones automáticas:
{recommendations}

INSTRUCCIÓN:
Usa únicamente estos datos.
No inventes otros cálculos.
No cambies los valores.
No digas 60%. La regla configurada para este proyecto es 80%.
Explica el resultado de forma concreta y técnica.
"""

    @staticmethod
    def _truncate_2(value: float) -> float:
        """Trunca un número a 2 decimales sin redondear."""
        return int(value * 100) / 100