"""Testes da SPEC-1072 que so leem arquivos (rapidos)."""
import base64
import json
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
EPS = [1, 2, 3, 4, 5]
BASE_URL = ("https://colab.research.google.com/github/MarceloClaro/"
            "opencode-ecosystem-core/blob/main/laboratorio-talvez/")
IMG = re.compile(r"!\[([^\]]*)\]\(data:image/png;base64,([^)]+)\)")


def caderno(nome):
    return json.loads((RAIZ / nome).read_text(encoding="utf-8"))


def ep(n):
    return caderno(f"ep{n:02d}.ipynb")


def textos(nb, tipo):
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == tipo]


def sem_imagem(nb):
    return IMG.sub("", "\n".join(textos(nb, "markdown")))


@pytest.mark.parametrize("n", EPS)
def test_r1_caderno_valido_e_sem_resposta_gravada(n):
    nbformat = pytest.importorskip("nbformat")
    nb = ep(n)
    nbformat.validate(nbformat.from_dict(nb))
    assert all(not c["outputs"] for c in nb["cells"] if c["cell_type"] == "code")


@pytest.mark.parametrize("n", EPS)
def test_r1_palpite_vem_antes_do_experimento(n):
    t = sem_imagem(ep(n))
    assert t.index("Dê o seu palpite") < t.index("Rode o experimento")


@pytest.mark.parametrize("n", EPS)
def test_r2_quatro_imagens_legiveis_com_descricao(n):
    cv2 = pytest.importorskip("cv2")
    import numpy as np
    achadas = IMG.findall("\n".join(textos(ep(n), "markdown")))
    assert len(achadas) >= 4
    for descricao, dado in achadas:
        assert len(descricao) >= 40, f"descrição curta: {descricao}"
        im = cv2.imdecode(np.frombuffer(base64.b64decode(dado), np.uint8), cv2.IMREAD_COLOR)
        assert im is not None and im.shape[1] >= 1000


@pytest.mark.parametrize("n", EPS)
@pytest.mark.parametrize("parte", ["Lendo o código em português", "Você deve ver", "Se algo der errado"])
def test_r3_explicacao_passo_a_passo(n, parte):
    assert parte in sem_imagem(ep(n))


@pytest.mark.parametrize("nome", [f"ep{n:02d}.ipynb" for n in EPS] + ["oficina-40-experimentos.ipynb"])
def test_r4_versoes_fixas(nome):
    codigo = "\n".join(textos(caderno(nome), "code"))
    for lib in ["gjq-client==0.2.4", "qiskit==2.3.0", "qiskit-aer==0.17.2"]:
        assert lib in codigo, f"falta fixar {lib}"


def roteiros():
    return sorted((RAIZ / "videos").glob("ep*-roteiro.md"))


@pytest.mark.parametrize("n", EPS)
def test_r12_finalidade_vem_antes_de_tudo_e_liga_os_episodios(n):
    t = sem_imagem(ep(n))
    assert t.index("Para que serve este episódio?") < t.index("Prepare a bancada")
    assert "**Hoje:**" in t and "**No próximo episódio:**" in t
    assert ("**No episódio anterior:**" in t) == (n > 1)


def test_r12_episodio_1_explica_por_que_medir():
    t = sem_imagem(ep(1))
    assert t.index("Por que medir?") < t.index("Por que medir mil vezes?") < t.index("Dê o seu palpite")
    assert "Medir é ler a resposta" in t


@pytest.mark.parametrize("n", [1, 2])
def test_r13_caderno_mostra_o_caminho_do_video(n):
    """Quem chega pelo QR sabe qual parte do caderno continua cada cena."""
    t = sem_imagem(ep(n))
    assert t.index("Para que serve este episódio?") < t.index("Vindo do vídeo? Siga por aqui") < t.index("Prepare a bancada")
    trecho = t.split("Vindo do vídeo? Siga por aqui")[1].split("## 1. Prepare")[0]
    assert len(re.findall(r"^\| \d:\d\d ", trecho, re.M)) >= 5
    assert "Crateús Agora" in trecho


def test_r13_episodio_2_explica_o_que_o_video_explica():
    t = sem_imagem(ep(2))
    for frase in ["A peça", "Porta é um comando que muda o qubit", "não cria talvez", "número 5"]:
        assert frase in t, frase
    assert "cinco.x([0, 2])" in "\n".join(textos(ep(2), "code"))


def test_r13_o_teste_final_nao_repete_a_pergunta_respondida_no_video():
    t = sem_imagem(ep(2)).split("Você pegou?")[1]
    assert "250 vezes" in t


@pytest.mark.parametrize("n", EPS)
def test_r14_alfabetizacao_e_passo_do_projeto_final(n):
    """Ler, escrever e julgar em todo caderno, com o limite do projeto dito na hora."""
    parte = sem_imagem(ep(n)).split("## 9. Alfabetização quântica")[1].split("## 10. Diário")[0]
    for pedaco in ["Palavras de hoje", "Leia em português", "Escreva em código", "Julgue a frase",
                   "Um passo do projeto final", "não dá diagnóstico"]:
        assert pedaco in parte, pedaco


def test_r9_existe_roteiro_do_episodio_1():
    assert [p.name for p in roteiros()][:1] == ["ep01-roteiro.md"]


def test_r9_codigo_do_video_igual_ao_do_caderno():
    assert roteiros()
    for p in roteiros():
        n = int(p.name[2:4])
        tela = re.search(r"```python\n(.*?)```", p.read_text(encoding="utf-8"), re.S).group(1)
        limpa = lambda s: [l.split("#")[0].strip() for l in s.splitlines() if l.split("#")[0].strip()]
        todo = [x for c in textos(ep(n), "code") for x in limpa(c)]
        falta = [l for l in limpa(tela) if l not in todo]
        assert not falta, f"{p.name}: linhas que não estão no caderno: {falta}"


def test_r9_numeros_do_video_iguais_ao_resultado_esperado():
    esperado = json.loads((RAIZ / "resultados-esperados.json").read_text(encoding="utf-8"))
    roteiro = (RAIZ / "videos/ep01-roteiro.md").read_text(encoding="utf-8")
    saida = "\n".join(esperado["ep01"])
    zeros, uns = re.search(r"\{'0': (\d+), '1': (\d+)\}", saida).groups()
    assert f"{{'0': {zeros}, '1': {uns}}}" in roteiro
    assert uns == "486" and "Quatrocentos e oitenta e seis" in roteiro


def seg(t):
    m, s = t.split(":")
    return int(m) * 60 + int(s)


def test_r10_todo_roteiro_mostra_o_qr_na_pratica_e_no_fim():
    assert roteiros()
    for p in roteiros():
        t = p.read_text(encoding="utf-8")
        cenas = [(seg(a), seg(b)) for a, b in re.findall(r"^### Cena \d+ \((\d+:\d+) a (\d+:\d+)\)", t, re.M)]
        assert cenas and cenas[0][0] == 0
        assert all(x[1] == y[0] for x, y in zip(cenas, cenas[1:])), "cenas com buraco no tempo"
        qr = [(nome, seg(a), seg(b)) for nome, a, b in
              re.findall(r"\*\*QR na tela \((prática|final)\):\*\* (\d+:\d+) a (\d+:\d+)", t)]
        dur = {nome: b - a for nome, a, b in qr}
        assert dur.get("prática", 0) >= 10 and dur.get("final", 0) >= 8
        assert max(b for _, _, b in qr) == cenas[-1][1], "o QR deve ficar até o fim"
        assert BASE_URL + p.name[:4] + ".ipynb" in t


@pytest.mark.parametrize("n", EPS)
@pytest.mark.parametrize("tipo", ["qr", "cartao-16x9", "cartao-9x16"])
def test_r10_qr_lido_abre_o_caderno_certo(n, tipo):
    cv2 = pytest.importorskip("cv2")
    im = cv2.imread(str(RAIZ / f"videos/qr/ep{n:02d}-{tipo}.png"))
    assert im is not None, "imagem do QR não existe"
    lidos = {cv2.QRCodeDetector().detectAndDecode(im)[0]}
    if tipo == "cartao-16x9":   # celular lendo a TV: video reduzido e comprimido
        menor = cv2.resize(im, (854, 480), interpolation=cv2.INTER_AREA)
        ruim = cv2.imdecode(cv2.imencode(".jpg", menor, [cv2.IMWRITE_JPEG_QUALITY, 50])[1], 1)
        lidos.add(cv2.QRCodeDetector().detectAndDecode(ruim)[0])
    assert lidos == {BASE_URL + f"ep{n:02d}.ipynb"}
    assert (RAIZ / f"ep{n:02d}.ipynb").exists()


def painel():
    return (RAIZ / "maquina_real.py").read_text(encoding="utf-8")


def celula_da_chave(n):
    achadas = [c for c in ep(n)["cells"] if c["cell_type"] == "code" and "abrir_painel" in "".join(c["source"])]
    assert len(achadas) == 1
    return achadas[0], "".join(achadas[0]["source"])


def test_r11_maquina_real_so_com_pedido():
    """O campo já aparece aberto, mas nada sai sem a pessoa colar a chave e tocar em enviar."""
    assert "É opcional" in painel() and "Agora não" in painel()


def test_r11_nenhuma_chave_nos_arquivos():
    for p in RAIZ.rglob("*"):
        if p.suffix in {".ipynb", ".md", ".py", ".json", ".txt"} and p.name != Path(__file__).name:
            t = IMG.sub("", p.read_text(encoding="utf-8"))
            assert not re.search(r"(api_key|token|senha)\s*=\s*[\"'][A-Za-z0-9_\-]{16,}", t, re.I), p


@pytest.mark.parametrize("n", EPS)
def test_r15_passo_a_passo_da_chave(n):
    texto = sem_imagem(ep(n))
    bonus = texto[texto.index("## Bônus: a máquina de verdade"):]
    for frase in ("https://www.tiangongqs.com/application/login", "https://www.tiangongqs.com/cloud/circuit",
                  "https://tiangongqs.com/docs/en/framework/installation.html",
                  "Register", "Email", "Composer", "API key", "botão azul de copiar", "pessoa adulta", "não há cobrança", "limite de uso por semana", "Reset"):
        assert frase in bonus, frase
    inteiro = "\n".join(textos(ep(n), "markdown"))
    figuras = IMG.findall(inteiro[inteiro.index("## Bônus: a máquina de verdade"):])
    assert len(figuras) == 3, "entrada, cadastro e onde fica a chave"


@pytest.mark.parametrize("n", EPS)
def test_r15_aluno_nao_ve_codigo_do_painel(n):
    """Pedido do dono em 02/01/2027: no celular o código aparecia inteiro no lugar de colar a chave."""
    celula, codigo = celula_da_chave(n)
    assert celula["metadata"].get("cellView") == "form"
    assert codigo.startswith("#@title ") and len(codigo.splitlines()) <= 4
    assert "#@param" not in codigo, "campo de formulário do Colab grava a chave no caderno"
    assert ep(n)["cells"][-1]["id"] == celula["id"], "o painel é o último bloco: fácil de achar"


def test_r15_campo_de_colar_aparece_aberto():
    campo = re.search(r'<input id="chave"[^>]*>', painel()).group(0)
    assert 'type="password"' in campo and "display:none" not in campo
    assert "Cole a chave aqui" in painel()


@pytest.mark.parametrize("n", EPS)
def test_r15_caderno_baixa_versao_fixa_igual_a_daqui(n):
    import subprocess
    versao = re.search(r"opencode-ecosystem-core/([0-9a-f]{40})/laboratorio-talvez/maquina_real\.py", celula_da_chave(n)[1]).group(1)
    s = subprocess.run(["git", "show", f"{versao}:laboratorio-talvez/maquina_real.py"], cwd=RAIZ, capture_output=True)
    if s.returncode:
        pytest.skip("cópia do repositório sem o histórico")
    assert s.stdout == (RAIZ / "maquina_real.py").read_bytes(), "suba o painel e atualize VERSAO_PAINEL"


def _bonus(tmp_path, monkeypatch, maquinas, digitada=None, erro=None, escolhida="", colab=True, n=1, missao=True):
    """Roda a célula de verdade com uma imitação do GJQ e do Colab. Devolve o que o aluno vê e o que foi enviado."""
    import contextlib
    import io
    import sys
    import types
    feito, graficos = {}, []
    guardada = tmp_path / ".gjq_client" / "gjq_client_account.json"

    class Servico:
        def __init__(self, api_key):
            feito["chave"] = api_key
            guardada.parent.mkdir(exist_ok=True)
            guardada.write_text(json.dumps({"api_key": api_key}), encoding="utf-8")
            if erro:
                raise erro(f"recusada: {api_key}")

        def list_backends(self):
            return maquinas

        def backend(self, nome):
            feito["maquina"] = nome
            return nome

    class Trabalho:
        def result(self, timeout):
            return {"counts": {"1": 90, "0": 110}}

    class Amostrador:
        def __init__(self, backend):
            pass

        def run(self, circuito, shots):
            feito["vezes"] = shots
            return Trabalho()

    class Circuito:
        num_qubits = 1

        def copy(self):
            return self

        def measure_all(self):
            pass

        def depth(self):
            return 2

        def num_nonlocal_gates(self):
            return 0

    modulo = types.ModuleType("google.colab")
    respostas = list(digitada) if isinstance(digitada, list) else [digitada]
    feito["paineis"] = paineis = []
    modulo.output = types.SimpleNamespace(eval_js=lambda js: (paineis.append(js), respostas.pop(0))[1])
    gjq = types.ModuleType("gjq_client")
    gjq.GJQRuntimeService = Servico
    gjq.Sampler = Amostrador
    gjq.generate_preset_pass_manager = lambda backend, optimization_level: types.SimpleNamespace(run=lambda c: c)
    monkeypatch.setitem(sys.modules, "google", types.ModuleType("google"))
    monkeypatch.setitem(sys.modules, "google.colab", modulo if colab else None)
    monkeypatch.setitem(sys.modules, "gjq_client", gjq)
    info = types.ModuleType("qiskit.quantum_info")
    info.Statevector = lambda c: types.SimpleNamespace(probabilities_dict=lambda: {"0": .5, "1": .5})
    tela = types.ModuleType("IPython.display")
    tela.HTML, tela.display = str, graficos.append
    for nome, m in {"qiskit": types.ModuleType("qiskit"), "qiskit.quantum_info": info,
                    "IPython": types.ModuleType("IPython"), "IPython.display": tela}.items():
        monkeypatch.setitem(sys.modules, nome, m)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr("urllib.request.urlopen", lambda url: (RAIZ / "maquina_real.py").open("rb"))
    codigo = celula_da_chave(n)[1].replace("episodio=", f'maquina="{escolhida}", episodio=')
    g = {"missao": Circuito()} if missao else {}
    saida = io.StringIO()
    with contextlib.redirect_stdout(saida):
        exec(codigo, g)
    feito.pop("paineis")
    return saida.getvalue(), feito, graficos, guardada, {**g, "_paineis": paineis}


FILA = [{"name": "FAS-CPU", "type": "CPU Simulator", "available_qubits": 20, "num_of_pending_tasks": 0},
        {"name": "Guoji08", "type": "Superconducting", "available_qubits": 20, "num_of_pending_tasks": 152},
        {"name": "Baihua", "type": "Superconducting", "available_qubits": 154, "num_of_pending_tasks": 3}]


def test_r15_escolhe_maquina_real_com_menor_fila_e_apaga_a_chave(tmp_path, monkeypatch):
    saida, feito, graficos, guardada, g = _bonus(tmp_path, monkeypatch, FILA, digitada="  chave-de-mentira ")
    assert feito == {"chave": "chave-de-mentira", "maquina": "Baihua", "vezes": 200}
    assert len(graficos) == 1 and "190 de 200" in graficos[0] and "Baihua" in graficos[0]
    assert "{'0': 110, '1': 90}" in saida, "a contagem bruta fica salva em texto"
    assert not guardada.exists()
    assert "chave-de-mentira" not in saida
    assert "chave-de-mentira" not in [v for v in g.values() if isinstance(v, str)]


def test_r15_aceita_a_maquina_pedida(tmp_path, monkeypatch):
    _, feito, _, _, _ = _bonus(tmp_path, monkeypatch, FILA, digitada="chave-de-mentira", escolhida="Guoji08")
    assert feito["maquina"] == "Guoji08"


@pytest.mark.parametrize("colab", [True, False])
def test_r15_agora_nao_ou_fora_do_colab_nada_e_enviado(tmp_path, monkeypatch, colab):
    saida, feito, _, _, _ = _bonus(tmp_path, monkeypatch, FILA, colab=colab)
    assert feito == {} and "Nada foi enviado" in saida


def test_r15_so_simulador_no_ar_nao_finge_maquina_real(tmp_path, monkeypatch):
    saida, feito, graficos, guardada, _ = _bonus(tmp_path, monkeypatch, FILA[:1], digitada="chave-de-mentira")
    assert "maquina" not in feito and not graficos and not guardada.exists()
    assert "Nenhuma máquina real" in saida


def test_r15_erro_nao_mostra_a_chave(tmp_path, monkeypatch):
    saida, _, _, guardada, _ = _bonus(tmp_path, monkeypatch, FILA, digitada="chave-de-mentira", erro=RuntimeError)
    assert "Não deu certo" in saida and "chave-de-mentira" not in saida
    assert not guardada.exists()


def test_r15_chave_recusada_abre_o_painel_de_novo_com_aviso(tmp_path, monkeypatch):
    recusa = type("AuthenticationError", (Exception,), {})   # nome usado pelo gjq-client 0.2.4
    saida, _, _, guardada, g = _bonus(tmp_path, monkeypatch, FILA, digitada=["chave-de-mentira", None], erro=recusa)
    assert len(g["_paineis"]) == 2 and "const recado = \"\";" in g["_paineis"][0]
    assert json.dumps("O GJQ não aceitou a chave. Copie de novo no site e cole aqui.") in g["_paineis"][1]
    assert "O GJQ não aceitou a chave" in saida and "chave-de-mentira" not in saida
    assert not guardada.exists()


@pytest.mark.parametrize("n", EPS)
def test_r17_painel_abre_sem_rodar_a_aula_antes(n, tmp_path, monkeypatch):
    """Erro visto pelo dono no Colab em 02/01/2027: NameError, 'missao' não existe."""
    pytest.importorskip("qiskit")
    import types
    g = {}
    exec((RAIZ / "maquina_real.py").read_text(encoding="utf-8"), g)
    vistos = []
    g.update(pede_chave=lambda recado="": "chave-de-mentira", instala=lambda: vistos.append("instala"),
             envia=lambda chave, missao, maquina, vezes: vistos.append(missao))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("urllib.request.urlopen", lambda url: types.SimpleNamespace(read=lambda: ""))
    exec(celula_da_chave(n)[1], g)
    assert vistos[0] == "instala", "sem a aula, o programa do GJQ ainda não está instalado"

    aula = {}
    import contextlib
    import io
    monkeypatch.setattr("matplotlib.pyplot.show", lambda *a, **k: None)
    codigos = ["".join(c["source"]) for c in ep(n)["cells"] if c["cell_type"] == "code"]
    with contextlib.redirect_stdout(io.StringIO()):
        for codigo in codigos[1:]:
            exec(codigo, aula)
            if "missao" in aula:
                break
    assert vistos[1] == aula["missao"], "tem de enviar o mesmo experimento da aula"


def test_r17_experimento_do_aluno_tem_preferencia(tmp_path, monkeypatch):
    g = {}
    exec((RAIZ / "maquina_real.py").read_text(encoding="utf-8"), g)
    vistos = []
    g.update(pede_chave=lambda recado="": "chave-de-mentira", instala=lambda: vistos.append("instala"),
             envia=lambda chave, missao, maquina, vezes: vistos.append(missao))
    monkeypatch.setenv("HOME", str(tmp_path))
    g["abrir_painel"]("circuito do aluno", episodio=1)
    assert vistos == ["circuito do aluno"]


def test_r17_instalacao_que_falha_avisa_sem_abrir_o_painel(capsys):
    g = {}
    exec((RAIZ / "maquina_real.py").read_text(encoding="utf-8"), g)

    def falha():
        raise OSError("sem internet")
    g.update(instala=falha, pede_chave=lambda recado="": pytest.fail("abriu o painel"))
    g["abrir_painel"](None, episodio=1)
    assert "toque no ▶ de novo" in capsys.readouterr().out


def test_r17_mesmas_versoes_da_aula():
    g = {}
    exec((RAIZ / "maquina_real.py").read_text(encoding="utf-8"), g)
    aula = "".join("".join(c["source"]) for c in ep(1)["cells"] if c["cell_type"] == "code")
    for p in g["PACOTES"]:
        assert f'"{p}"' in aula
    assert len(g["PACOTES"]) == 3
