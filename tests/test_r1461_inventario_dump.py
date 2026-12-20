from __future__ import annotations

import hashlib
import os
from pathlib import Path

DEFAULT_DUMP = Path(os.environ.get("INVENTARIO_DUMP", "/tmp/opencode/inventario.txt"))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_default_dump_path_is_documented() -> None:
    assert DEFAULT_DUMP.name == "inventario.txt"
    assert str(DEFAULT_DUMP.parent) == "/tmp/opencode"


def test_inventory_dump_exists_is_nonempty_and_hashable() -> None:
    assert DEFAULT_DUMP.exists(), (
        "Salve o dump bruto em /tmp/opencode/inventario.txt "
        "ou defina INVENTARIO_DUMP com outro caminho."
    )
    raw = DEFAULT_DUMP.read_bytes()
    assert len(raw) > 0
    assert len(_sha256(DEFAULT_DUMP)) == 64
    assert len(raw.decode("utf-8", errors="replace")) > 0
