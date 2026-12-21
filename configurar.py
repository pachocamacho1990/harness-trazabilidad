#!/usr/bin/env python3
"""Ejecutar una vez por computador, antes de abrir Claude Code: python configurar.py

Detecta cómo se llama Python aquí, activa los hooks y los permisos con ese nombre y comprueba que respondan.
"""
import json, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8")


def ajustes(py):
    def hook(archivo, *extra):
        return {"type": "command", "command": py, "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/" + archivo, *extra], "timeout": 60}
    motor = f"{py} .claude/harness/arnes.py"
    seguros = ["nuevo", "preparar", "siguiente", "validar", "linea-base", "informe", "evaluar", "casos", "mirar", "agregar", "tablero"]
    return {
        "permissions": {
            "allow": [f"{t}({motor} {c} *)" for t in ("Bash", "PowerShell") for c in seguros]
                     + [f"{t}({motor} casos)" for t in ("Bash", "PowerShell")] + ["Edit(/casos/*/trabajo/**)"],
            "ask": [f"{t}({motor} aprobar *)" for t in ("Bash", "PowerShell")],
            "deny": ["WebFetch", "WebSearch", "mcp__*", "Bash(curl *)", "Bash(wget *)", "PowerShell(Invoke-WebRequest *)", "PowerShell(Invoke-RestMethod *)", "Edit(/casos/*/entrada/**)"],
        },
        "hooks": {
            "SessionStart": [{"hooks": [hook("sesion.py", py)]}],
            "PreToolUse": [{"matcher": "Read|Grep|Glob|Write|Edit|NotebookEdit|Bash|PowerShell", "hooks": [hook("proteger.py")]}],
            "PostToolUse": [{"matcher": "Write|Edit", "hooks": [hook("validar.py")]}],
            "Stop": [{"hooks": [hook("puerta.py")]}],
        },
    }


def sirve(cmd):
    try:
        r = subprocess.run([cmd, "-c", "import sys;print(sys.version_info>=(3,9))"], capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and "True" in r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    py = next((c for c in ("python3", "python", "py") if sirve(c)), None)
    if not py:
        sys.exit("No encontré Python 3.9 o superior con los nombres python3, python o py. Instálalo y agrégalo al PATH.")
    (RAIZ / ".claude" / "settings.json").write_text(json.dumps(ajustes(py), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Python: {py}. Hooks y permisos configurados.")

    prueba = json.dumps({"session_id": "prueba", "cwd": str(RAIZ), "hook_event_name": "PreToolUse", "tool_name": "Read",
                         "agent_type": "extractor-requisitos", "tool_input": {"file_path": "casos/demo/trabajo/texto/funcional.txt"}})
    r = subprocess.run([py, str(RAIZ / ".claude/hooks/proteger.py")], input=prueba.encode(), capture_output=True)
    print("Hook de aislamiento: " + ("responde bien." if b'"deny"' in r.stdout else "FALLA. " + r.stderr.decode("utf-8", "replace")))
    try:
        import pypdf  # noqa: F401
        print("Lectura de PDF: disponible.")
    except ImportError:
        print("Lectura de PDF: no disponible (opcional, pip install pypdf). Word, Excel, VTT y texto sí funcionan.")
    print("\nListo. Si Claude Code ya está abierto, los cambios se aplican solos. Si no, ábrelo aquí y escribe: /empezar")


if __name__ == "__main__":
    main()
