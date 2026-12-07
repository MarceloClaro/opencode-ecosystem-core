"""R1444: sincronização documental verificável antes do commit/pull."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from scripts import reconcile_operational_docs as sync

ROOT = Path(__file__).resolve().parents[1]


def _checks() -> int:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    return int(re.search(r"\*\*(\d+) checks\*\*", text)[1])


def _copy_documents(target: Path) -> None:
    catalog = json.loads((ROOT / sync.FACTS).read_text(encoding="utf-8"))
    sources = {fact["fonte"] for fact in catalog.values()}
    for name in {*sync.DOCUMENTS, "opencode.json", sync.FACTS, *sources}:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)


def test_todos_os_guias_estao_sincronizados():
    assert sync.synchronize(ROOT, _checks()) == []


def test_correcao_de_fonte_e_isolada_e_idempotente(tmp_path):
    _copy_documents(tmp_path)
    sync.synchronize(tmp_path, _checks(), write=True)
    assert sync.synchronize(tmp_path, _checks()) == []
    source = tmp_path / "reports/r1047/asr-check.json"
    source.write_text('{"wer": 0.5}', encoding="utf-8")
    expected = [sync.FACTS, "README.md"]
    assert sync.synchronize(tmp_path, _checks()) == expected
    assert sync.synchronize(tmp_path, _checks(), write=True) == expected
    readme = (tmp_path / "README.md").read_text(encoding="utf-8")
    assert "-->50,00%<!-- /fato --> de WER lexical" in readme
    assert sync.synchronize(tmp_path, _checks()) == []


def test_sincronizacao_preserva_conteudo_editorial(tmp_path):
    _copy_documents(tmp_path)
    additions = {}
    for name in sync.DOCUMENTS:
        additions[name] = f"\n<!-- r1444-conteudo-editorial:{name} -->\nTexto autoral preservado.\n"
        path = tmp_path / name
        path.write_text(path.read_text(encoding="utf-8") + additions[name], encoding="utf-8")
    config_path = tmp_path / "opencode.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["mcp"]["r1444-fixture-disabled"] = {"enabled": False}
    config_path.write_text(json.dumps(config), encoding="utf-8")
    changed = set(sync.synchronize(tmp_path, _checks(), write=True))
    assert set(sync.DOCUMENTS) <= changed
    for name, addition in additions.items():
        assert (tmp_path / name).read_text(encoding="utf-8").endswith(addition)
    assert sync.synchronize(tmp_path, _checks()) == []
