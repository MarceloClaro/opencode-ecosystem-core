# -*- coding: utf-8 -*-
"""
conftest.py raiz da suíte — isola o estado persistido do MCI (MetaBus/SQLite)
de qualquer execução real, antes que qualquer módulo de teste seja
importado.

Causa raiz do bug corrigido aqui: `mci/metabus.py::MetacognitiveMemory`
usa um banco SQLite sob `MCI_STATE_DIR` (e importa, sem reescrever, os
arquivos JSON/JSONL legados) — o mesmo estado usado pelo CLI/orquestrador
em uso real (`marceloclaro/cli.py`). Como o módulo só é importado uma vez por processo Python, apenas o
*primeiro* import define `STATE_DIR` permanentemente. Vários arquivos
de teste tentavam isolar isso individualmente
(`os.environ["MCI_STATE_DIR"] = tempfile.mkdtemp(...)` antes de seus
próprios imports), mas essa tentativa só tem efeito se aquele arquivo
específico for, por acaso, o primeiro a ser coletado pelo pytest em
toda a sessão — o que não é garantido numa suíte com 100+ arquivos, e
na prática quase nunca acontecia.

Consequência histórica: antes deste isolamento, toda rodada completa da suíte corrompia
permanentemente o `confidence_ledger` de produção. Como a fórmula EMA
de falha (`mci/reflexion.py`: `score=0.2` em falhas) tem ponto fixo
matemático em 0.2 (`novo = antigo*0.7 + 0.2*0.3` ⇒ estável quando
`antigo == 0.2`), a confiança de agentes específicos foi convergindo,
ao longo de centenas de execuções históricas da suíte, para perto
desse piso — e uma vez ali, uma nova falha deixa de reduzir a
confiança (por design da fórmula). Isso fazia
`tests/test_ecosystem.py::test_failed_task_lowers_confidence` falhar
de forma intermitente sempre que o agente designado já partia de
confiança ≤ 0.2.

`conftest.py` é sempre importado pelo pytest antes de qualquer módulo
de teste do mesmo diretório/subdiretórios — por isso, e só aqui, a
variável de ambiente tem efeito garantido sobre `mci.metabus`.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

os.environ["MCI_STATE_DIR"] = tempfile.mkdtemp(prefix="mci_test_state_")


@pytest.fixture(autouse=True)
def isolate_harness_health_state(tmp_path, monkeypatch):
    """Uma observação simulada nunca deve contaminar estado de produção."""
    monkeypatch.setenv("HARNESS_HEALTH_PATH", str(tmp_path / "harness_health.sqlite3"))


@pytest.fixture
def versioned_text():
    """Lê artefato versionado ausente por sparse-checkout (SPEC-935-R1426).

    Recebidos históricos sob ``outputs/`` ficam fora da árvore de trabalho em
    repositórios com sparse-checkout cone (git marca skip-worktree). Nesse caso
    o conteúdo íntegro está em HEAD. Se o arquivo não existir em nenhum dos dois
    lugares, a ausência é falha, nunca skip.
    """
    root = Path(__file__).resolve().parents[1]

    def read(relative: str) -> str:
        path = root / relative
        if path.is_file():
            return path.read_text(encoding="utf-8")
        try:
            listing = subprocess.run(["git", "-C", str(root), "ls-files", "-v", "--", relative],
                                     capture_output=True, text=True, timeout=30, check=True).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise AssertionError(f"git indisponível para ler {relative}: {exc}") from exc
        if any(line.startswith("S ") and line.strip().split()[1] == relative
               for line in listing.splitlines()):
            try:
                blob = subprocess.run(["git", "-C", str(root), "show", f"HEAD:{relative}"],
                                      capture_output=True, timeout=30, check=True).stdout
            except (OSError, subprocess.SubprocessError) as exc:
                raise AssertionError(f"blob de HEAD indisponível para {relative}: {exc}") from exc
            return blob.decode("utf-8")
        raise AssertionError(f"{relative} não existe na árvore de trabalho nem como blob de HEAD")

    return read

# O Mutmut executa pytest dentro de ``mutants/``, mas o processo que iniciou
# a ferramenta também mantém o checkout original em ``sys.path``. Sem esta
# precedência explícita, os testes podem passar contra o código não mutado.
if os.environ.get("MUTANT_UNDER_TEST"):
    root = Path(__file__).resolve().parent.parent
    try:
        sys.path.remove(str(root))
    except ValueError:
        pass
    sys.path.insert(0, str(root))
