# llm-mcp-mini — Dockerfile
# Conteneriza el mini-agente tal como corre en local: Python 3.12 + Node/npx
# para el servidor MCP filesystem (@modelcontextprotocol/server-filesystem@2.0.1,
# fijado en app.py, limitado a ./datos-prueba).
#
# La clave NO va en la imagen: .dockerignore excluye .env y se pasa al correr
# con --env-file .env (ver abajo). Sin LLM_API_KEY, app.py falla con mensaje claro.
#
# Construir (en tu máquina, con Docker instalado):
#   docker build -t llm-mcp-mini .
# Correr la pregunta de prueba (nota.txt, contenido conocido):
#   docker run --rm --env-file .env llm-mcp-mini
# Correr otra pregunta:
#   docker run --rm --env-file .env llm-mcp-mini python app.py "Lee nota.txt y dime qué dice"
# Correr los 3 pytest dentro del contenedor:
#   docker run --rm llm-mcp-mini python -m pytest tests -q
#
# Nota: la primera corrida descarga el servidor MCP con npx, igual que en local;
# necesita red en ese momento. No verificado con `docker build` en este entorno
# (Docker no instalado aquí): corre el build en tu máquina antes de afirmar
# que la imagen funciona, y antes de poner Docker en el CV.
FROM python:3.12-slim

# Node 20 (LTS) para npx / servidor MCP; curl para instalarlo.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && apt-get purge -y curl gnupg \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY datos-prueba/ ./datos-prueba/
COPY tests/ ./tests/

ENV PYTHONUNBUFFERED=1
# LLM_BASE_URL y LLM_MODEL ya tienen default en app.py (Groq / openai/gpt-oss-120b);
# se pueden sobreescribir con -e al correr el contenedor. LLM_API_KEY solo vía --env-file.

CMD ["python", "app.py", "Lee nota.txt y dime qué dice"]
