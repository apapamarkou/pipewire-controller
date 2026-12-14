"""Static check: broad ``except Exception`` handlers must log or raise."""

from __future__ import annotations

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "pipewire_controller"

_LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log"}

# TODO(task 6): remove. The pw-record teardown handlers in controller.py are
# replaced by CaptureManager, after which this allowlist must be empty.
_ALLOWED_SILENT = {"controller.py": 6}


def _is_broad(handler: ast.ExceptHandler) -> bool:
    t = handler.type
    return t is None or (isinstance(t, ast.Name) and t.id in {"Exception", "BaseException"})


def _logs_or_raises(handler: ast.ExceptHandler) -> bool:
    for stmt in handler.body:
        for node in ast.walk(stmt):
            if isinstance(node, ast.Raise):
                return True
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in _LOG_METHODS
            ):
                return True
    return False


def _silent_handlers(path: Path) -> list[int]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return [
        n.lineno
        for n in ast.walk(tree)
        if isinstance(n, ast.ExceptHandler) and _is_broad(n) and not _logs_or_raises(n)
    ]


def test_no_silent_broad_handlers() -> None:
    problems = []
    for path in sorted(SRC.rglob("*.py")):
        lines = _silent_handlers(path)
        allowed = _ALLOWED_SILENT.get(path.name, 0) if path.parent == SRC else 0
        if len(lines) != allowed:
            problems.append(f"{path.relative_to(SRC)}: lines {lines} (allowed {allowed})")
    assert not problems, "Silent broad `except Exception` handlers:\n" + "\n".join(problems)
