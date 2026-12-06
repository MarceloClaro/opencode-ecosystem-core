"""R1441: RED/GREEN das correções feitas nos módulos do R1439 depois da auditoria cruzada.

Monta uma árvore mínima com as versões do HEAD dos quatro módulos corrigidos (e do registro e da spec
do R1439), roda ``tests/test_r1441_auditoria.py`` nela (RED) e na árvore de trabalho (GREEN) e grava o
resultado de cada teste. Os testes que passam nas duas versões são os controles: mostram que a
árvore antiga funciona e que a falha dos outros vem do defeito, não do ambiente.

    .venv/bin/python reports/r1441/auditoria/red_green.py reports/r1441/auditoria/red-green.json

Não altera nada no repositório; a árvore antiga fica em um diretório temporário.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEST = "tests/test_r1441_auditoria.py"
PACKAGES = ("scripts", "evolution", "mci", "sdd", "scientific_lab", "marceloclaro", "trust")
OLD_MODULES = ("scientific_lab/blind_guardian.py", "scripts/reconcile_operational_docs.py",
               "scripts/gate_mutation.py", "evolution/interventions.py")
OLD_TEXTS = ("docs/ADOCOES_M1_R1439.md", "specs/SPEC-935-R1439-adocoes-m1.md")
DATA = ("pytest.ini", "opencode.json", "CITATION.cff", ".gitattributes", "README.md", "MANUAL.md", "ARCHITECTURE.md",
        "CLAUDE.md", "PROGRESS.md", "installer/README.md", "installer/windows/README.md", "docs/fatos.json",
        "docs/verification-local-r889.json", "reports/r1047/asr-check.json", "reports/r1050/macro-network.json",
        "reports/r1053/example-result.json", "reports/r1054/final-regression.txt",
        "reports/r1054/real-meta-benchmark.json", "tests/conftest.py", TEST)


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def build_old_tree(target: Path) -> dict[str, str]:
    for package in PACKAGES:
        shutil.copytree(ROOT / package, target / package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in DATA:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, target / name)
    blobs = {}
    for name in (*OLD_MODULES, *OLD_TEXTS):
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_bytes(git("show", f"HEAD:{name}"))
        blobs[name] = git("rev-parse", f"HEAD:{name}").decode().strip()
    return blobs


def run(tree: Path) -> dict[str, str]:
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", TEST,
                           "-rA", "--tb=no"], cwd=tree, capture_output=True, text=True, check=False, timeout=900)
    outcomes = {}
    for line in done.stdout.splitlines():
        found = re.match(r"(PASSED|FAILED|ERROR) (?:\S+?)::(\S.*?)(?: - .*)?$", line)
        if found:
            outcomes[found[2]] = found[1]
    if not outcomes:
        raise SystemExit(done.stdout + done.stderr)
    return outcomes


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    with tempfile.TemporaryDirectory(prefix="r1441-red-") as tmp:
        blobs = build_old_tree(Path(tmp))
        old = run(Path(tmp))
    new = run(ROOT)
    rows = [{"teste": name, "codigo_antigo": old.get(name, "AUSENTE"), "codigo_corrigido": new[name]} for name in new]
    red = [row["teste"] for row in rows if row["codigo_antigo"] != "PASSED"]
    controls = [row["teste"] for row in rows if row["codigo_antigo"] == "PASSED"]
    receipt = {
        "schema": "red-green-v1", "spec": "SPEC-935-R1441", "teste": TEST,
        "registrado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256_do_teste": hashlib.sha256((ROOT / TEST).read_bytes()).hexdigest(),
        "versoes_antigas_do_head": blobs,
        "resumo": {"testes": len(rows), "falham_no_codigo_antigo": len(red), "controles_que_passam_nos_dois": len(controls),
                   "falham_no_codigo_corrigido": sum(row["codigo_corrigido"] != "PASSED" for row in rows)},
        "controles": controls, "linhas": rows,
        "nota": "RED = os testes falham nas versões do HEAD; GREEN = passam na árvore de trabalho. Os controles "
                "passam nas duas e provam que o ambiente da árvore antiga funciona.",
    }
    Path(argv[1]).write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(receipt["resumo"])
    return int(receipt["resumo"]["falham_no_codigo_corrigido"] > 0)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
