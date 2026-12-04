import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import decide, require_api_key

def test_no_apikey_fails_clearly(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    try:
        require_api_key()
        assert False, "debio fallar sin clave"
    except SystemExit as e:
        assert "LLM_API_KEY" in str(e)

def test_read_tool_runs():
    assert decide("read_file") == "run"
    assert decide("list_dir") == "run"

def test_write_tool_requires_human():
    assert decide("write_file") == "pending_human"
    assert decide("delete_file") == "pending_human"
    assert decide("tool_desconocida") == "pending_human"
