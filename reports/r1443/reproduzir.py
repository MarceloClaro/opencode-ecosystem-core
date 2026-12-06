"""Reexecuta 13 contraprovas da auditoria e três controles, sem alterar o checkout.

Reconstrói a versão pré-correção a partir de um commit fixo e de pre-auditoria.patch.
Compara-a à árvore atual. Isto não emite nem substitui o recibo formal de TDDHistory.

    .venv/bin/python reports/r1443/reproduzir.py /tmp/opencode/r1443/replay
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "f9a310763c52a159d4f5e1ec140d5b734d998e6f"
PATCH = ROOT / "reports/r1443/pre-auditoria.patch"
TEST = "tests/test_r1443_blind_protocol.py"
SELECT = ("adulteracao_so or introduzidos or recibo_com or recibo_antigo or resolve_os_especialistas "
          "or resumo_de or gate_aprova_cegamento_com_papeis or gate_marca_separacao_ausente "
          "or veredito_sem_papeis_fica_identico")
CHANGED = ("scientific_lab/blind_guardian.py", "scientific_lab/blind_protocol.py",
           "marceloclaro/adoption_gates.py", "marceloclaro/orchestrator.py")
SUPPORT = ("pytest.ini", "tests/conftest.py", TEST, "scientific_lab/__init__.py",
           "scientific_lab/native/__init__.py", "scientific_lab/native/common.py",
           "marceloclaro/__init__.py", "scanners/cli.py", "scanners/noological_scanner.py",
           "agents/catalog/scientist-falsification.md", "agents/catalog/scientist-feynman.md")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def before_tree(target: Path) -> None:
    for name in SUPPORT:
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, path)
    for name in CHANGED:
        if name == "scientific_lab/blind_protocol.py":
            continue  # arquivo novo, introduzido pelo patch
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(subprocess.run(["git", "show", f"{BASE}:{name}"], cwd=ROOT,
                                        check=True, capture_output=True).stdout)
    subprocess.run(["git", "apply", str(PATCH)], cwd=target, check=True, capture_output=True)


def run(tree: Path, out: Path, phase: str) -> dict:
    xml = out / f"{phase}.xml"
    env = dict(os.environ, PYTHONPATH=str(tree))
    done = subprocess.run([sys.executable, "-m", "pytest", TEST, "-q", "-k", SELECT,
                          "--tb=short", f"--junitxml={xml}"], cwd=tree, env=env,
                          capture_output=True, text=True, timeout=180, check=False)
    (out / f"{phase}.log").write_text(done.stdout + done.stderr, encoding="utf-8")
    cases = {}
    for case in ET.parse(xml).iter("testcase"):
        status = "passed"
        if case.find("failure") is not None:
            status = "failed"
        if case.find("error") is not None or case.find("skipped") is not None:
            status = "inconclusive"
        cases[case.attrib["name"]] = status
    return {"returncode": done.returncode, "cases": cases,
            "sources_sha256": {name: digest(tree / name) for name in CHANGED}}


def main() -> int:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/opencode/r1443/replay").absolute()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="r1443-before-", dir="/tmp/opencode") as tmp:
        tree = Path(tmp)
        before_tree(tree)
        before = run(tree, out, "red")
    after = run(ROOT, out, "green")
    red = [name for name, state in before["cases"].items() if state == "failed"]
    controls = [name for name, state in before["cases"].items() if state == "passed"]
    passed = (before["returncode"] == 1 and after["returncode"] == 0 and len(red) == 13
              and len(controls) == 3 and before["cases"].keys() == after["cases"].keys()
              and all(state == "passed" for state in after["cases"].values()))
    receipt = {"schema": "r1443-audit-replay-v1", "base": BASE, "passed": passed,
               "test_sha256": digest(ROOT / TEST), "patch_sha256": digest(PATCH),
               "before": before, "after": after, "red_cases": red, "controls": controls,
               "external_validation": False, "formal_tdd_history": False}
    (out / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(red)} RED; {len(controls)} controles; {len(after['cases'])} GREEN; passed={passed}")
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
