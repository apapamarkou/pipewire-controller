"""Requirements 9.1-9.3: README structure block matches the source tree."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "pipewire_controller"
README = (ROOT / "README.md").read_text()


def _structure_block() -> str:
    m = re.search(r"### Project structure\s+```\n(.*?)```", README, re.S)
    assert m, "README has no project structure block"
    return m.group(1)


def test_structure_lists_every_top_level_module_and_package():
    block = _structure_block()
    names = [
        p.name
        for p in SRC.iterdir()
        if (p.suffix == ".py" or (p.is_dir() and (p / "__init__.py").exists()))
    ]
    missing = [n for n in names if n not in block and f"{n}/" not in block]
    assert not missing, missing
    assert "capture/" in block and "dialogs/" in block


def test_readme_links_docs_and_documents_packaging_scripts():
    assert "docs/CONTRIBUTING.md" in README
    assert "docs/PipewireSetupGuide.md" in README
    for script in (ROOT / "packaging" / "scripts").glob("*.sh"):
        assert script.name in README, script.name
