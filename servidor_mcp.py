"""Arranca el servidor MCP de Estudio de Widgets (para Claude Desktop, Claude Code u otro cliente MCP).

    .venv\\Scripts\\python.exe servidor_mcp.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from estudio.servidor_mcp import main  # noqa: E402

if __name__ == "__main__":
    main()
