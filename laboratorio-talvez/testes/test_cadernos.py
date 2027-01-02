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


@pytest.mark.parametrize("n", EPS)
def test_r11_maquina_real_desligada(n):
    codigo = "\n".join(textos(ep(n), "code"))
    assert "QUERO_MAQUINA_REAL = False" in codigo
    assert 'userdata.get("GJQ_API_KEY")' in codigo


def test_r11_nenhuma_chave_nos_arquivos():
    for p in RAIZ.rglob("*"):
        if p.suffix in {".ipynb", ".md", ".py", ".json", ".txt"} and p.name != Path(__file__).name:
            t = IMG.sub("", p.read_text(encoding="utf-8"))
            assert not re.search(r"(api_key|token|senha)\s*=\s*[\"'][A-Za-z0-9_\-]{16,}", t, re.I), p
