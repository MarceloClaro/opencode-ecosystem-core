"""Gate SDD/TDD da SPEC-935-R1303 — v8 com dados brutos, Solver e neurônio."""

import hashlib
import os
import re
import subprocess
import sys
import zipfile

import openpyxl
import pytest
from lxml import etree
from oletools.olevba import VBA_Parser

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "producao_cientifica", "auditoria")
V4 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm")
V5 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm")
V6 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_NOVO_v6.xlsm")
V7 = os.path.join(AUD, "Laboratorio_RNA_Neuronios_e_Rede_Neural_v7.xlsx")
V8 = os.path.join(AUD, "Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm")
GEN = os.path.join(AUD, "gerar_v8_r1303.py")
SPEC = os.path.join(HERE, "specs", "SPEC-935-R1303-v8-dados-brutos-solver-laboratorio-neuronio.md")
REL = os.path.join(AUD, "RELATORIO_R1303.md")
CYCLES = os.path.join(HERE, "evolution", "cycles.json")

HASHES = {
    V4: "cd3fea12a0dfb6ac2e801f66502b302c0f3d374faebbdc416d181709e0a06147",
    V5: "840ed689caaa2cc52cba7f85a53de51f15c47e0c071976ca8ea66b9bef475b9e",
    V6: "8bbf29f64e30e37e2f36507157efb851062c38c80a24a810433f45c428d9e778",
    V7: "6521c47c5c50035dc68ce41e238241648b09851d0ea7c891d4e37e1261b2cfbb",
}

MODIFICADOS = {
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
    "[Content_Types].xml",
    "xl/styles.xml",
    "docProps/app.xml",
}

LAB = [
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

DADOS_BRUTOS = [
    "Dados Brutos | Openface ",
    "Dados  brutos| VGG19",
    "Escolhidos Ganhos|Openfa ",
    "Escolhidos Interação|Openface",
    "Interação | Openface",
    "DADOS | CACHE 150",
]

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKGREL = "http://schemas.openxmlformats.org/package/2006/relationships"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for bloco in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def hashes_do_zip(path):
    resultado = {}
    with zipfile.ZipFile(path) as zf:
        for nome in zf.namelist():
            h = hashlib.sha256()
            with zf.open(nome) as fh:
                for bloco in iter(lambda: fh.read(1024 * 1024), b""):
                    h.update(bloco)
            resultado[nome] = h.hexdigest()
    return resultado


def mapa_de_abas(path):
    with zipfile.ZipFile(path) as zf:
        wb = etree.fromstring(zf.read("xl/workbook.xml"))
        rels = etree.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        alvo = {
            r.get("Id"): r.get("Target")
            for r in rels.findall("{%s}Relationship" % NS_PKGREL)
        }
        mapa = {}
        for sheet in wb.findall(".//{%s}sheet" % NS_MAIN):
            rid = sheet.get("{%s}id" % NS_REL)
            parte = alvo[rid]
            if not parte.startswith("xl/"):
                parte = "xl/" + parte.lstrip("/")
            mapa[sheet.get("name")] = parte.replace("xl/xl/", "xl/")
        return mapa


def tem_neuronio(texto):
    return bool(re.search(r"neur[ôo]nio|neur[ôo]nios", texto, re.I))


def tem_rede_neural(texto):
    return bool(re.search(r"rede neural|redes neurais", texto, re.I))


@pytest.fixture(scope="module")
def hv5():
    return hashes_do_zip(V5)


@pytest.fixture(scope="module")
def hv8():
    assert os.path.exists(V8), "v8 ainda não foi gerada (RED)"
    with zipfile.ZipFile(V8) as zf:
        assert zf.testzip() is None
    return hashes_do_zip(V8)


@pytest.fixture(scope="module")
def codigo_vba(hv8):
    assert hashlib.sha256(open(V8, "rb").read()).hexdigest()
    with zipfile.ZipFile(V8) as zf:
        dados = zf.read("xl/vbaProject.bin")
    caminho = os.path.join("/tmp/opencode", "r1303_vbaProject.bin")
    with open(caminho, "wb") as fh:
        fh.write(dados)
    parser = VBA_Parser(caminho)
    try:
        return "\n".join(item[-1] for item in parser.extract_macros())
    finally:
        parser.close()


def test_ac01_entradas_preservadas():
    for caminho, esperado in HASHES.items():
        assert sha256(caminho) == esperado, caminho


def test_ac02_v8_xlsm_com_vba_identico(hv5, hv8):
    assert V8.endswith(".xlsm")
    assert "xl/vbaProject.bin" in hv8
    assert hv8["xl/vbaProject.bin"] == hv5["xl/vbaProject.bin"]


def test_ac03_partes_originais_byte_a_byte(hv5, hv8):
    assert set(hv5).issubset(set(hv8))
    for parte, digesto in hv5.items():
        if parte in MODIFICADOS:
            continue
        assert hv8[parte] == digesto, parte


def test_ac04_dados_brutos_byte_a_byte(hv5, hv8):
    mv5, mv8 = mapa_de_abas(V5), mapa_de_abas(V8)
    for nome in DADOS_BRUTOS:
        assert nome in mv5 and nome in mv8, nome
        assert hv8[mv8[nome]] == hv5[mv5[nome]], nome


def test_ac05_midia_preservada_sem_novas_imagens(hv5, hv8):
    midia_v5 = {n for n in hv5 if n.startswith("xl/media/")}
    midia_v8 = {n for n in hv8 if n.startswith("xl/media/")}
    assert len(midia_v5) == 22, len(midia_v5)
    assert midia_v8 == midia_v5
    for parte in midia_v5:
        assert hv8[parte] == hv5[parte], parte


def test_ac06_solver_original_recuperavel(codigo_vba):
    assert "Sub SOLVER1()" in codigo_vba
    assert "Sub EXECUTAR_TUDO()" in codigo_vba
    assert 'SolverOk SetCell:="$R$16"' in codigo_vba
    assert "RandomSeed:=1" in codigo_vba
    assert "SolverSolve(UserFinish:=True)" in codigo_vba
    assert 'ThisWorkbook.Worksheets("EXPERIMENTOS | RESUMO")' in codigo_vba
    assert "SOLVER1" in codigo_vba


def test_ac07_dez_abas_do_neuronio_acrescentadas(hv5, hv8):
    mv5, mv8 = mapa_de_abas(V5), mapa_de_abas(V8)
    novas = [n for n in mv8 if n not in mv5]
    assert [n for n in mv8 if n in LAB] == LAB, mv8
    assert len(novas) == 10, novas
    for nome in LAB:
        assert len(nome) <= 31, (nome, len(nome))
        assert tem_neuronio(nome) or tem_rede_neural(nome), nome
    wb = openpyxl.load_workbook(V8, read_only=True, data_only=False, keep_vba=True)
    try:
        for nome in LAB:
            texto = "\n".join(
                str(c.value)
                for row in wb[nome].iter_rows()
                for c in row
                if c.value is not None
            )
            assert tem_neuronio(texto), nome
            if nome.startswith("REDE NEURAL"):
                assert tem_rede_neural(texto), nome
    finally:
        wb.close()


def test_ac08_apresentacao_e_formulas_do_laboratorio(hv5, hv8):
    novas = set(hv8) - set(hv5)
    charts = [n for n in novas if re.match(r"xl/charts/chart\d+\.xml$", n)]
    comments = [n for n in novas if re.match(r"xl/comments/comment\d+\.xml$", n)]
    vmls = [n for n in novas if re.match(r"xl/drawings/commentsDrawing\d+\.vml$", n)]
    drawings = [n for n in novas if re.match(r"xl/drawings/drawing\d+\.xml$", n)]
    sheets = [n for n in novas if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
    assert len(charts) == 4, charts
    assert len(comments) == 10, comments
    assert len(vmls) == 10, vmls
    assert len(drawings) == 4, drawings
    assert len(sheets) == 10, sheets
    total_comentarios = 0
    for parte in comments:
        with zipfile.ZipFile(V8) as zf:
            dados = zf.read(parte).decode("utf-8", "replace")
        blocos = re.findall(r"<comment[ >].*?</comment>", dados, re.S)
        assert blocos, parte
        for bloco in blocos:
            assert tem_neuronio(bloco) or tem_rede_neural(bloco), parte
            total_comentarios += 1
    assert total_comentarios >= 12, total_comentarios
    with zipfile.ZipFile(V8) as zf:
        xml = "\n".join(
            zf.read(parte).decode("utf-8", "replace") for parte in sheets
        )
        for parte in charts:
            dados = zf.read(parte).decode("utf-8", "replace")
            assert tem_neuronio(dados) or tem_rede_neural(dados), parte
    assert "<hyperlink" in xml and "location=" in xml
    assert "<conditionalFormatting" in xml
    assert "SUMPRODUCT(" in xml and "EXP(" in xml and "TANH(" in xml


def test_ac09_estilos_remapeados(hv5, hv8):
    def contagens(path):
        with zipfile.ZipFile(path) as zf:
            dados = zf.read("xl/styles.xml").decode("utf-8")
        out = {}
        for tag in ("fonts", "fills", "borders", "cellXfs"):
            m = re.search(r"<%s[^>]*count=\"(\d+)\"" % tag, dados)
            assert m, tag
            out[tag] = int(m.group(1))
        return out

    a, b = contagens(V5), contagens(V8)
    assert b["fonts"] == a["fonts"] + 9, (a, b)
    assert b["fills"] == a["fills"] + 7, (a, b)
    assert b["borders"] == a["borders"] + 2, (a, b)
    assert b["cellXfs"] == a["cellXfs"] + 20, (a, b)


def test_ac10_metadados_bem_formados(hv8):
    for parte in sorted(MODIFICADOS):
        with zipfile.ZipFile(V8) as zf:
            etree.fromstring(zf.read(parte))
        assert parte in hv8


def test_ac11_determinismo(tmp_path):
    hashes = []
    for sufixo in ("a", "b"):
        saida = tmp_path / ("v8_%s.xlsm" % sufixo)
        subprocess.run(
            [sys.executable, GEN, "--saida", str(saida)],
            check=True,
            capture_output=True,
            text=True,
        )
        hashes.append(sha256(str(saida)))
    assert hashes[0] == hashes[1], hashes


def test_ac12_relatorio_e_ciclo():
    relatorio = open(REL, encoding="utf-8").read()
    ciclos = open(CYCLES, encoding="utf-8").read()
    assert "R1303" in relatorio and "R1303" in ciclos
    assert tem_neuronio(relatorio)
    assert tem_rede_neural(relatorio)
    assert re.search(r"Solver n[ãa]o (foi )?executado", relatorio, re.I)
    assert "Excel" in relatorio
    assert "Qualis" in relatorio


def test_ac13_abertura_e_amostra_de_dados(hv8):
    wb = openpyxl.load_workbook(V8, read_only=True, data_only=False, keep_vba=True)
    try:
        assert len(wb.sheetnames) == 40, len(wb.sheetnames)
        ws = wb["Rede Neural |n120|n40|n116|n86"]
        assert abs(float(ws["W19"].value) - 0.21741002352380107) < 1e-12
        epocas = wb["REDE NEURAL | EPOCAS NEURONIO"]
        assert str(epocas["B5"].value).startswith("=")
        assert "SOMA E ATIVACAO" in str(epocas["B4"].value)
    finally:
        wb.close()
