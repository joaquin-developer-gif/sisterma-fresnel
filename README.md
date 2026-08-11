# Wireless Link Planner AI

Aplicación profesional en Python + PySide6 para cálculo de Zona de Fresnel, diagnóstico de enlaces inalámbricos, simulación de escenarios y asistencia técnica mediante IA local con Ollama.

## Funciones principales

- Cálculo de Primera Zona de Fresnel.
- Cálculo de Zona de Fresnel al 60%.
- Diagnóstico visual de calidad del enlace.
- Recomendaciones automáticas.
- Simulador con distancia, frecuencia y altura de antenas.
- Chatbot local `Wireless AI Assistant` con Ollama.
- Exportación de reporte PDF profesional.
- Arquitectura MVC, preparada para evolucionar.

## Instalación

```bash
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # Linux/macOS

pip install -r requirements.txt
```

## Ollama

Instalar Ollama y descargar un modelo local:

```bash
ollama pull llama3
# o también:
ollama pull mistral
ollama pull qwen2.5
```

Verificar que Ollama esté activo:

```bash
ollama serve
```

Por defecto Ollama escucha en:

```text
http://localhost:11434
```

## Ejecutar

```bash
python main.py
```

## Tests

```bash
pytest
```

## Fórmula implementada

```text
F1 = 8.656 * sqrt(D / f)
```

Donde:

- `F1`: Primera Zona de Fresnel en metros.
- `D`: Distancia del enlace en kilómetros.
- `f`: Frecuencia en GHz.

## Precisión

Los resultados se truncan a 2 decimales. No se redondean.

Ejemplo:

```text
15.7896 -> 15.78
```
