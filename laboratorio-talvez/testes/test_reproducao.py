"""Testes da SPEC-1072 que rodam os cadernos de verdade, no simulador do GJQ."""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("gjq_client")
pytest.importorskip("qiskit_aer")
nbformat = pytest.importorskip("nbformat")
pytest.importorskip("nbclient")
from jupyter_client import AsyncKernelManager  # noqa: E402
from nbclient import NotebookClient  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
GUIADOS = [f"ep{n:02d}" for n in (1, 2, 3, 4, 5)]
TODOS = GUIADOS + ["oficina-40-experimentos"]


def abre(nome):
    return nbformat.read(RAIZ / f"{nome}.ipynb", 4)


def troca(nb, antes, depois):
    """Muda uma linha do caderno como o aluno faria. A linha precisa existir."""
    n = sum(antes in c.source for c in nb.cells if c.cell_type == "code")
    assert n == 1, f"{antes!r} apareceu em {n} células"
    for c in nb.cells:
        if c.cell_type == "code":
            c.source = c.source.replace(antes, depois)
    return nb


def executa(nb):
    """Cada caderno fala por um arquivo so seu. Por porta de rede, testes em paralelo se atropelavam."""
    with tempfile.TemporaryDirectory(prefix="lt") as pasta:
        km = AsyncKernelManager(kernel_name="python3", transport="tcp" if os.name == "nt" else "ipc",
                                connection_file=os.path.join(pasta, "k.json"))
        NotebookClient(nb, km=km, timeout=180).execute()


def roda(nb):
    """Executa em um processo novo e devolve os textos impressos."""
    nb = copy.deepcopy(nb)
    executa(nb)
    return ["".join(o.get("text", "") for o in c.outputs)
            for c in nb.cells if c.cell_type == "code"]


@pytest.mark.parametrize("nome", TODOS)
def test_r5_mesmo_resultado_com_1_ou_4_processadores(nome, monkeypatch):
    esperado = json.loads((RAIZ / "resultados-esperados.json").read_text(encoding="utf-8"))[nome]
    for cpus in ("1", "4"):
        monkeypatch.setenv("OMP_NUM_THREADS", cpus)
        assert roda(abre(nome)) == esperado, f"mudou com {cpus} processador(es)"


@pytest.mark.parametrize("nome", TODOS)
def test_r5_desenha_os_graficos(nome):
    nb = abre(nome)
    executa(nb)
    saidas = [o for c in nb.cells if c.cell_type == "code" for o in c.outputs]
    assert not [o for o in saidas if o.output_type == "error" or o.get("name") == "stderr"]
    if nome in GUIADOS:
        assert any("image/png" in o.get("data", {}) for o in saidas)


# Episodios que o proprio caderno manda rodar depois de outro
PRECISA = {25: [24]}


def test_r6_cada_experimento_sozinho_da_o_mesmo_que_em_sequencia(tmp_path):
    nb = abre("oficina-40-experimentos")
    cod = [c.source for c in nb.cells if c.cell_type == "code"]
    base, exps = cod[1], cod[2:]
    assert len(exps) == 40
    juntos = roda(nb)[2:]
    (tmp_path / "d.json").write_text(json.dumps([base, exps, {str(k): v for k, v in PRECISA.items()}]), encoding="utf-8")
    script = tmp_path / "s.py"
    script.write_text(
        "import json,io,contextlib,pathlib\n"
        "b,x,p=json.loads((pathlib.Path(__file__).parent/'d.json').read_text('utf-8'))\n"
        "r=[]\n"
        "for n,c in enumerate(x,1):\n"
        "    g={}; exec(b,g)\n"
        "    with contextlib.redirect_stdout(io.StringIO()):\n"
        "        for k in p.get(str(n),[]): exec(x[k-1],g)\n"
        "    f=io.StringIO()\n"
        "    try:\n"
        "        with contextlib.redirect_stdout(f): exec(c,g)\n"
        "    except Exception as e: f.write('ERRO '+repr(e))\n"
        "    r.append(f.getvalue())\n"
        "print(json.dumps(r))\n", encoding="utf-8")
    s = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=300, env=os.environ)
    assert s.returncode == 0, s.stderr[-800:]
    sozinhos = json.loads(s.stdout.splitlines()[-1])
    assert [n for n, (a, b) in enumerate(zip(sozinhos, juntos), 1) if a != b] == []


# Cada linha: caderno, o que o aluno troca, pelo que troca, o que precisa aparecer
MEXIDAS = [
    ("ep01", "medir(teste, 1000, semente=1)", "medir(teste, 10, semente=1)", r"\{'0': \d, '1': \d\}"),
    ("ep01", "r = medir(moeda, 1000)", "r = medir(moeda, 10)", r"\{'0': \d, '1': \d\}"),   # tarefa do video 1
    ("ep01", "teste.h(0)                      # mexa aqui", "pass", r"\{'0': 1000\}"),
    ("ep01", "teste.h(0)                      # mexa aqui", "teste.x(0); teste.h(0)", r"\{'0': \d+, '1': \d+\}"),
    ("ep02", "for aperto in range(3):", "for aperto in range(7):", r"\{'1': 1000\}"),
    ("ep02", "for aperto in range(3):", "for aperto in range(8):", r"\{'0': 1000\}"),
    ("ep02", "cinco.x([0, 2])", "cinco.x([1, 2])", r"\{'110': 1000\}\nNúmero guardado: 6"),
    ("ep03", "for vez in range(3):", "for vez in range(4):", r"três H: \{'0': 1000\}|\{'0': 1000\}"),
    ("ep04", "n = 400", "n = 1600", r"1600 medidas: erro médio de \d+\.\d+ pontos"),
    ("ep05", "sorteio = QuantumCircuit(3); sorteio.h([0, 1, 2])", "sorteio = QuantumCircuit(3); sorteio.h([0, 1])", r"Saiu: (Ana|Beto|Caio|Duda)\b"),
]


@pytest.mark.parametrize("i", range(len(MEXIDAS)))
def test_r7_as_mudancas_sugeridas_funcionam(i):
    nome, antes, depois, espera = MEXIDAS[i]
    nb = abre(nome)
    onde = next(k for k, c in enumerate([c for c in nb.cells if c.cell_type == "code"]) if antes in c.source)
    saida = roda(troca(nb, antes, depois))[onde]
    assert re.search(espera, saida), saida


@pytest.mark.parametrize("nome", GUIADOS)
def test_r8_palpite_e_quiz_aceitam_qualquer_resposta(nome):
    certas = 0
    for palpite, resposta in (("min", 1), ("max", 2), ("max", 3)):
        nb = abre(nome)
        c = next(c for c in nb.cells if c.cell_type == "code" and c.source.startswith("palpite = "))
        faixa = dict(re.findall(r"(min|max):(\d+)", c.source))
        c.source = re.sub(r"^palpite = \d+", f"palpite = {faixa[palpite]}", c.source)
        saida = roda(troca(nb, "minha_resposta = 0", f"minha_resposta = {resposta}"))
        certas += any(s.startswith("Isso!") for s in saida)
    assert certas == 1, "o quiz precisa ter exatamente uma resposta certa"
