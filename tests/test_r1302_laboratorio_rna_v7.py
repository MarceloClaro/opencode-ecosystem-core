"""Gate SDD/TDD da SPEC-935-R1302 (laboratório didático de neurônios e rede neural)."""

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

import openpyxl
import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "producao_cientifica", "auditoria")
V7 = os.path.join(AUD, "Laboratorio_RNA_Neuronios_e_Rede_Neural_v7.xlsx")
GEN = os.path.join(AUD, "gerar_v7_r1302.py")
SPEC = os.path.join(HERE, "specs", "SPEC-935-R1302-laboratorio-rna-didatico-v7.md")
REL = os.path.join(AUD, "RELATORIO_R1302.md")
V4 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm")
V5 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm")
V6 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_NOVO_v6.xlsm")

HASH_V4 = "cd3fea12a0dfb6ac2e801f66502b302c0f3d374faebbdc416d181709e0a06147"
HASH_V5 = "840ed689caaa2cc52cba7f85a53de51f15c47e0c071976ca8ea66b9bef475b9e"
HASH_V6 = "8bbf29f64e30e37e2f36507157efb851062c38c80a24a810433f45c428d9e778"

ABAS = [
    "NEURONIO | ABERTURA",
    "NEURONIO | GLOSSARIO E NOTAS",
    "NEURONIO | SOMA E ATIVACAO",
    "NEURONIO | DIAGRAMA DA REDE",
    "REDE NEURAL | FORWARD PASS",
    "REDE NEURAL | PERDA E GRADIENTE",
    "REDE NEURAL | BACKPROPAGATION",
    "REDE NEURAL | EPOCAS NEURONIO",
    "REDE NEURAL | FRONTEIRA",
    "REDE NEURAL | RESUMO",
]

TERMOS_GLOSSARIO = [
    "neurônio",
    "rede neural",
    "peso",
    "bias",
    "função de ativação",
    "sigmoid",
    "tanh",
    "relu",
    "derivada",
    "forward pass",
    "perda",
    "mse",
    "entropia cruzada",
    "gradiente descendente",
    "learning rate",
    "chain rule",
    "backpropagation",
    "fronteira de decisão",
]

AVANCADO = [
    "xavier",
    "glorot",
    "he",
    "l1",
    "l2",
    "momentum",
    "adam",
    "correção de bias",
    "correcao de bias",
]


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


@pytest.fixture(scope="module")
def v7zip():
    assert os.path.exists(V7), "v7 ainda não foi gerada (RED)"
    with zipfile.ZipFile(V7) as zf:
        assert zf.testzip() is None
        return {name: zf.read(name) for name in zf.namelist()}


@pytest.fixture(scope="module")
def wb(v7zip):
    return openpyxl.load_workbook(V7, data_only=False)


def texto_aba(ws):
    return "\n".join(
        str(cell.value)
        for row in ws.iter_rows()
        for cell in row
        if cell.value is not None
    )


def tem_neuronio(texto):
    return bool(re.search(r"neur[ôo]nio|neur[ôo]nios", texto, re.I))


def tem_rede_neural(texto):
    return bool(re.search(r"rede neural|redes neurais", texto, re.I))


def test_ac01_entradas_preservadas():
    assert sha256(V4) == HASH_V4
    assert sha256(V5) == HASH_V5
    assert sha256(V6) == HASH_V6


def test_ac02_workbook_v7_isolado(v7zip, wb):
    assert wb.sheetnames == ABAS
    assert "xl/vbaProject.bin" not in v7zip
    assert V7.endswith(".xlsx")
    assert "xl/calcChain.xml" not in v7zip


def test_ac003_toda_aba_fala_de_neuronio_e_rede(wb):
    for aba in ABAS:
        texto = texto_aba(wb[aba])
        assert tem_neuronio(texto), "aba sem alusão ao neurônio: %s" % aba
        if aba.startswith("REDE NEURAL"):
            assert tem_rede_neural(texto), "aba sem alusão à rede neural: %s" % aba


def test_ac004_formulas_vivas_do_neuronio(v7zip):
    xml = "\n".join(
        v7zip[n].decode("utf-8", "replace")
        for n in v7zip
        if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
    )
    for token in ("SUMPRODUCT", "EXP(", "TANH(", "MAX(0", "LN(", "SQRT(", "SIGN("):
        assert token in xml, token
    assert "DERIVADA" in xml
    assert "CHAIN RULE" in xml
    assert "DELTA" in xml


def test_ac005_conteudo_avancado_presente(wb):
    texto = "\n".join(texto_aba(wb[aba]) for aba in ABAS)
    for termo in AVANCADO[:5]:
        assert termo.lower() in texto.lower(), termo
    assert "momentum" in texto.lower()
    assert "adam" in texto.lower()
    assert re.search(r"corre[çc][aã]o de bias", texto, re.I)


def test_ac006_graficos_com_alusao(v7zip):
    charts = [n for n in v7zip if re.match(r"xl/charts/chart\d+\.xml$", n)]
    assert len(charts) >= 4, charts
    aludidos = 0
    for nome in charts:
        dados = v7zip[nome].decode("utf-8", "replace")
        if tem_neuronio(dados) or tem_rede_neural(dados):
            aludidos += 1
    assert aludidos >= 4, aludidos


def test_ac007_notas_em_celulas_aludidas(v7zip):
    # O openpyxl 3.1.5 grava xl/comments/comment1.xml; versões antigas gravam
    # xl/comments1.xml. Aceitar os dois caminhos reais não afrouxa o critério:
    # continuam exigidos >=12 comentários e alusão ao neurônio/à rede neural.
    comments = [
        n for n in v7zip
        if re.match(r"xl/comments\d+\.xml$", n)
        or re.match(r"xl/comments/comment\d+\.xml$", n)
    ]
    assert comments, "nenhuma nota de explicação encontrada"
    total = 0
    for nome in comments:
        dados = v7zip[nome].decode("utf-8", "replace")
        blocos = re.findall(r"<comment[ >].*?</comment>", dados, re.S)
        assert blocos
        for bloco in blocos:
            assert tem_neuronio(bloco) or tem_rede_neural(bloco), nome
            total += 1
    assert total >= 12, total


def test_ac008_formatacao_condicional(v7zip):
    xml = "\n".join(
        v7zip[n].decode("utf-8", "replace")
        for n in v7zip
        if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
    )
    assert "<conditionalFormatting" in xml


def test_ac009_glossario_completo(wb):
    ws = wb["NEURONIO | GLOSSARIO E NOTAS"]
    termos = {
        str(row[0].value).strip().lower()
        for row in ws.iter_rows()
        if row and row[0].value is not None
    }
    for termo in TERMOS_GLOSSARIO:
        assert termo.lower() in termos, termo
    for row in ws.iter_rows(min_row=2):
        if row and row[0].value is not None:
            texto = " ".join(str(c.value or "") for c in row)
            assert tem_neuronio(texto) or tem_rede_neural(texto), row[0].value


def test_ac010_hiperlinks_internos(v7zip, wb):
    xml = "\n".join(
        v7zip[n].decode("utf-8", "replace")
        for n in v7zip
        if re.match(r"xl/worksheets/sheet\d+\.xml$", n)
    )
    assert "<hyperlink" in xml
    assert "location=" in xml
    abertura = wb["NEURONIO | ABERTURA"]
    links = [c for row in abertura.iter_rows() for c in row if c.hyperlink]
    assert len(links) >= 5


def test_ac011_sem_vba_solver_ou_imagens(v7zip):
    assert not [n for n in v7zip if n.startswith("xl/media/")]
    for nome, dados in v7zip.items():
        if not nome.endswith(".xml") and not nome.endswith(".rels"):
            continue
        texto = dados.decode("utf-8", "replace")
        assert "vbaProject" not in texto, nome
        assert "Solver" not in texto, nome
        assert "macro=" not in texto, nome


def test_ac012_determinismo(tmp_path):
    hashes = []
    for suffix in ("a", "b"):
        out = tmp_path / ("v7_%s.xlsx" % suffix)
        subprocess.run(
            [sys.executable, GEN, "--saida", str(out)],
            check=True,
            capture_output=True,
            text=True,
        )
        hashes.append(sha256(str(out)))
    assert hashes[0] == hashes[1]


def test_ac013_artefatos_e_limites():
    assert os.path.exists(SPEC)
    assert os.path.exists(REL)
    relatorio = open(REL, encoding="utf-8").read()
    ciclos = open(os.path.join(HERE, "evolution", "cycles.json"), encoding="utf-8").read()
    assert "R1302" in relatorio and "R1302" in ciclos
    assert "neurônio" in relatorio.lower() or "neuronio" in relatorio.lower()
    assert "rede neural" in relatorio.lower()
    assert "não executado" in relatorio.lower() or "nao executado" in relatorio.lower()
    assert "Excel" in relatorio
    assert "Qualis" in relatorio


def test_ac014_epocas_sao_formulas_vivas(wb):
    ws = wb["REDE NEURAL | EPOCAS NEURONIO"]
    formulas = 0
    for r in range(4, 35):
        for col in "BCDEFGHIJKLMN":
            valor = ws["%s%d" % (col, r)].value
            if isinstance(valor, str) and valor.startswith("="):
                formulas += 1
    assert formulas >= 300, formulas

    # A época 0 do neurônio herda os pesos da aba do neurônio; a cadeia
    # treinável começa na época 1 (linha 5), não na linha 4.
    assert isinstance(ws["B4"].value, str) and "SOMA E ATIVACAO" in ws["B4"].value
    for r in range(5, 35):
        anterior = r - 1
        b = ws["B%d" % r].value
        c = ws["C%d" % r].value
        d = ws["D%d" % r].value
        assert isinstance(b, str) and "B%d" % anterior in b and "M%d" % r in b, (r, b)
        assert isinstance(c, str) and "C%d" % anterior in c and "N%d" % r in c, (r, c)
        assert isinstance(d, str) and "D%d" % anterior in d and "J%d" % anterior in d, (r, d)
        m = ws["M%d" % r].value
        assert isinstance(m, str) and "M%d" % anterior in m and "K%d" % anterior in m, (r, m)

    # Defeito corrigido nesta rodada: os parâmetros do neurônio estavam
    # espalhados nas linhas 2-3 e a fórmula de épocas lia rótulos como números.
    esperados = {"B37": 0.8, "B38": -0.4, "B39": 1, "B40": 0.1, "B41": 0.01, "B42": 0.9}
    for coord, valor in esperados.items():
        assert abs(float(ws[coord].value) - valor) < 1e-12, (coord, ws[coord].value)
    assert "$B$37" in ws["E4"].value and "$B$38" in ws["E4"].value
    assert "$B$39" in ws["G4"].value
    assert "$B$41" in ws["K4"].value and "$B$41" in ws["L4"].value
    assert "$B$40" in ws["B5"].value and "$B$42" in ws["M5"].value
