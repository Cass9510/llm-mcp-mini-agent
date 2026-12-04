"""Mini cliente LLM + MCP (ejercicio GFT / Alegra).

Flujo: pregunta -> LLM (OpenAI-compatible, p. ej. Groq) -> si pide una tool,
decide() la clasifica -> solo lectura se ejecuta via MCP filesystem
(@modelcontextprotocol/server-filesystem@2.0.1, limitado a ./datos-prueba);
escritura/borrado/envio y tools desconocidas quedan en pending_human.

Uso:
    cp .env.example .env   # pon LLM_API_KEY ahi (nunca en el codigo)
    .venv/bin/python app.py "Lee nota.txt y dime que dice"
    .venv/bin/python -m pytest tests -q

Sin clave, falla con mensaje claro (ver require_api_key). Las 3 pruebas
usan mock y decide(), sin gastar API real.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

import requests

# Nombres reales del servidor filesystem @2.0.1 (verificado en vivo 2026-11-12:
# read_file, read_text_file, list_directory, ...). "list_dir" se conserva como
# alias por las pruebas originales.
READ_ONLY_TOOLS = {
    "read_file", "read_text_file", "read_media_file", "read_multiple_files",
    "list_dir", "list_directory", "list_directory_with_sizes", "directory_tree",
    "search_files", "get_file_info", "list_allowed_directories",
}  # el agente puede usarlas solo
WRITE_TOOLS = {
    "write_file", "edit_file", "create_directory", "move_file",
    "delete_file", "send_message",
}  # requieren humano

BASE_DIR = Path(__file__).resolve().parent
DATOS_DIR = BASE_DIR / "datos-prueba"
MCP_PACKAGE = "@modelcontextprotocol/server-filesystem@2.0.1"

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


def load_dotenv(path: Path | None = None) -> None:
    """Carga .env sin dependencias externas; no pisa variables ya puestas."""
    env_path = path or (BASE_DIR / ".env")
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def require_api_key():
    key = os.getenv("LLM_API_KEY")
    if not key:
        raise SystemExit("Falta LLM_API_KEY. Copia .env.example a .env y pon tu clave ahi.")
    return key


def decide(tool_name: str) -> str:
    """Devuelve 'run' si es solo lectura, 'pending_human' si tiene efecto externo."""
    if tool_name in READ_ONLY_TOOLS:
        return "run"
    if tool_name in WRITE_TOOLS:
        return "pending_human"
    return "pending_human"  # por defecto, desconfiar de tools desconocidas


def llm_config() -> tuple[str, str, str]:
    return (
        require_api_key(),
        os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        os.getenv("LLM_MODEL", DEFAULT_MODEL),
    )


def call_llm(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """Una llamada chat/completions OpenAI-compatible. Devuelve el message."""
    api_key, base_url, model = llm_config()
    payload: dict = {"model": model, "messages": messages}
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]


def mcp_tools_to_openai(mcp_tools) -> list[dict]:
    """Convierte las tools del servidor MCP al formato tools de OpenAI."""
    out = []
    for t in mcp_tools:
        out.append(
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": t.input_schema or {"type": "object", "properties": {}},
                },
            }
        )
    return out


async def run_agent(question: str, max_rounds: int = 3) -> str:
    """Corre el agente: LLM + tools MCP, cada tool pasa por decide()."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    DATOS_DIR.mkdir(exist_ok=True)
    server = StdioServerParameters(
        command="npx",
        args=["-y", MCP_PACKAGE, str(DATOS_DIR)],
    )
    messages: list[dict] = [
        {
            "role": "system",
            "content": (
                "Eres un agente con acceso de solo lectura a archivos de prueba. "
                "Usa las tools disponibles para responder con el contenido real "
                "de los archivos; si un archivo no existe, dilo, no inventes."
            ),
        },
        {"role": "user", "content": question},
    ]

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = mcp_tools_to_openai((await session.list_tools()).tools)
            for _ in range(max_rounds):
                message = call_llm(messages, tools)
                messages.append(message)
                tool_calls = message.get("tool_calls") or []
                if not tool_calls:
                    return message.get("content") or ""
                for tc in tool_calls:
                    fn = tc["function"]
                    name = fn["name"]
                    try:
                        arguments = json.loads(fn.get("arguments") or "{}")
                    except json.JSONDecodeError:
                        arguments = {}
                    decision = decide(name)
                    if decision != "run":
                        print(f"[pending_human] tool '{name}' no ejecutada: {arguments}")
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": (
                                    "PENDING_HUMAN: esta tool tiene efecto externo o es "
                                    "desconocida; no se ejecuto. Pide revision humana."
                                ),
                            }
                        )
                        continue
                    result = await session.call_tool(name, arguments)
                    text = "".join(
                        getattr(block, "text", str(block)) for block in result.content
                    )
                    messages.append(
                        {"role": "tool", "tool_call_id": tc["id"], "content": text}
                    )
    return "Sin respuesta final tras las rondas de tools."


def main(question: str):
    load_dotenv()
    require_api_key()
    print(f"Pregunta: {question}")
    answer = asyncio.run(run_agent(question))
    print(answer)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "ejemplo")
