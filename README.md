# llm-mcp-mini

Mini-agente en Python que responde preguntas leyendo archivos con un LLM y
un servidor MCP, con control de permisos: solo lectura automática, todo lo
demás con revisión humana.

## Cómo correrlo
Requisitos: Python 3.12 y Node.js con `npx` (para el servidor MCP).
Opcional: Docker para correrlo contenerizado (ver `Dockerfile`).
1. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. `cp .env.example .env` y pon tu clave en `.env` (nunca la subas a git; `.env` ya está en `.gitignore`). Por defecto usa Groq sin tarjeta: `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=openai/gpt-oss-120b`. Cambia esas dos líneas si usas Gemini u OpenRouter.
3. `.venv/bin/python app.py "Lee nota.txt y dime qué dice"` — pregunta, LLM, tool MCP de solo lectura sobre `./datos-prueba/`, respuesta.
4. `.venv/bin/python -m pytest tests -q` — las 3 pruebas usan mock, sin gastar API real.

Requiere Node/npx para el servidor MCP (`@modelcontextprotocol/server-filesystem@2.0.1`, fijado en `app.py`, limitado a `./datos-prueba`). Sin clave, `app.py` falla con mensaje claro.

## Permisos y criterio de autonomía
- El agente actúa solo en: lecturas y listados de solo lectura (`read_file`, `read_text_file`, `list_directory`, `list_directory_with_sizes`, `directory_tree`, `search_files`, `get_file_info`, `list_allowed_directories`; `list_dir` se conserva como alias).
- Requiere revisión humana en: escrituras, borrados y envíos (`write_file`, `edit_file`, `create_directory`, `move_file`, `delete_file`, `send_message`), y cualquier tool desconocida — por defecto se desconfía.
- Por qué: las tools de solo lectura son reversibles y de bajo impacto; las de efecto externo no lo son.
- Implementado en `app.py: decide()` (verificado por `tests/test_app.py`), aplicado a cada tool que pide el modelo antes de ejecutarla vía MCP. El servidor además está limitado por argumento a `./datos-prueba`.

## Evaluación de respuestas
- Comprobación: comparar la respuesta del agente contra el contenido real de `datos-prueba/nota.txt` (respuesta conocida).
- Caso en que el modelo se equivoca y cómo detectarlo: pedir un archivo que no existe. El modelo puede inventar contenido en vez de reportar el error; se detecta porque la tool MCP devuelve error y la respuesta no coincide con ningún archivo real — el agente debe decir que no existe, no fabricar. Corre este caso con tu clave y anota aquí qué respondió el modelo.

## Estado verificado
- `pytest`: 3 passed (sin gastar API real).
- Servidor MCP filesystem `@2.0.1`: verificado en vivo listando tools y leyendo `nota.txt` vía stdio.
- Pendiente: crear la clave de Groq (o el proveedor que elijas), ponerla en `.env`, correr el paso 3 con una pregunta real y completar arriba el caso del modelo que se equivoca con lo que realmente responda.

## Docker (opcional)
`Dockerfile` conteneriza el agente (Python 3.12 + Node 20 para `npx`).
La clave no va en la imagen: se pasa al correr con `--env-file .env`.
```bash
docker build -t llm-mcp-mini .
docker run --rm --env-file .env llm-mcp-mini
docker run --rm llm-mcp-mini python -m pytest tests -q
```
Nota: el build con Docker no está verificado en el entorno donde se
escribió (Docker no instalado ahí): corre el build en tu máquina antes de
afirmar que la imagen funciona, y antes de poner Docker en el CV.

## Qué haría en producción
- Logging de cada tool llamada y su decisión, límites de rondas/tools por petición, timeouts y reintentos con backoff, y revisión humana obligatoria antes de cualquier efecto externo.
