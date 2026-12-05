
# LLM MCP Mini Agent

A lightweight Python agent that connects Large Language Models (LLMs) with Model Context Protocol (MCP) tools to interact with local files through controlled tool execution.

The project integrates **OpenRouter** as the LLM provider and an MCP filesystem server to read and analyze files from a restricted directory.

## Features

- **LLM integration:** Connects to OpenRouter through an OpenAI-compatible API.
- **MCP integration:** Uses the Model Context Protocol to communicate with a filesystem server.
- **Controlled tool execution:** Automatically executes approved read-only operations.
- **Permission control:** Blocks write operations, deletions, external actions, and unknown tools.
- **Restricted filesystem access:** Limits the MCP server to `datos-prueba/`.
- **Automated testing:** Includes pytest tests that run without an API key or live LLM requests.

## Architecture

The agent follows this workflow:

```text
User Question
     |
     v
OpenRouter LLM
     |
     v
MCP Tool Selection
     |
     v
Permission Check (decide)
     |
     +----------------------+
     |                      |
     v                      v
Read-only Tool         Restricted Tool
     |                      |
     v                      v
Execute via MCP         Pending Human Review
     |
     v
Tool Result
     |
     v
LLM Response
```

## Technologies

- Python
- OpenRouter API
- Model Context Protocol (MCP)
- Node.js and npx
- Requests
- Pytest
- Git and GitHub Actions
- Docker (optional, not yet validated)

## Requirements

- Python 3.12 or later (locally tested with Python 3.15.2).
- Node.js and npm/npx.
- An OpenRouter API key.
- Git (for version control).

## Installation (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/YOUR_USERNAME/llm-mcp-mini-agent.git
cd llm-mcp-mini-agent
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Configure OpenRouter

```powershell
Copy-Item .env.example .env
```

Edit `.env` and configure:

```env
LLM_API_KEY=your_openrouter_api_key
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_MODEL=openrouter/free
```

**Security:** Never commit or publish `.env`. It is excluded through `.gitignore`.

## Usage

Run the agent:

```powershell
python app.py "Read nota.txt and tell me what it says"
```

The agent sends the question to OpenRouter. If the model requests an MCP tool, the application checks its permissions before execution.

The filesystem server is restricted to:

```text
datos-prueba/
```

The first execution may download the MCP filesystem server through `npx`.

## Tool Permissions

### Automatically allowed

Read-only operations:

- `read_file`
- `read_text_file`
- `read_media_file`
- `read_multiple_files`
- `list_directory`
- `list_directory_with_sizes`
- `directory_tree`
- `search_files`
- `get_file_info`
- `list_allowed_directories`

`list_dir` is retained as a compatibility alias.

### Restricted operations

The following operations are not executed automatically:

- `write_file`
- `edit_file`
- `create_directory`
- `move_file`
- `delete_file`
- `send_message`
- Any unknown tool.

Restricted operations are flagged as `pending_human` and are not executed. The current implementation does not provide an interactive approval interface.

## Running Tests

Execute:

```powershell
python -m pytest tests -q
```

The tests verify:

- API key validation.
- Read-only tool permissions.
- Restricted and unknown tool permissions.

The automated tests use mocks and do not require an OpenRouter API key or a live MCP server.

## Docker (Optional)

A Dockerfile is included with Python 3.12 and Node.js 20.

Build the image:

```powershell
docker build -t llm-mcp-mini-agent .
```

Run the container:

```powershell
docker run --rm --env-file .env llm-mcp-mini-agent
```

**Note:** Docker build and runtime have not yet been validated.

The API key must be supplied at runtime and must never be included in the Docker image.

## Project Structure

```text
llm-mcp-mini-agent/
├── .github/
│   └── workflows/
│       └── ci.yml
├── datos-prueba/
│   └── nota.txt
├── tests/
│   └── test_app.py
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── LICENSE
├── README.md
├── app.py
└── requirements.txt
```

## Security Considerations

- API credentials are stored in environment variables.
- `.env` is excluded from Git.
- The MCP filesystem server is restricted to a dedicated sample-data directory.
- Write, delete, external-action, and unknown tools are not automatically executed.
- Docker build contexts exclude local secrets through `.dockerignore`.

This is a learning and demonstration project, not a production-ready autonomous agent.

## Future Improvements

- Interactive human approval for restricted tool execution.
- Improved logging and execution monitoring.
- Request timeouts and retry strategies.
- Additional automated tests.
- Docker build and runtime validation.
- Support for additional MCP servers and tools.

## License

See the [LICENSE](LICENSE) file.
