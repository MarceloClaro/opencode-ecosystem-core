"""Gate SDD/TDD da SPEC-935-R1304 — v14 de auditoria técnica do neurônio."""

import hashlib
import os
import re
import subprocess
import sys
import zipfile

import openpyxl
import pytest
from lxml import etree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "producao_cientifica", "auditoria")
V13 = os.path.join(AUD, "Laboratorio_RNA_TEA_v13_Central_Automatico.xlsx")
V13_DOWNLOADS = "/mnt/c/Users/marce/Downloads/Laboratorio_RNA_TEA_v13_Central_Automatico.xlsx"
V14 = os.path.join(AUD, "Laboratorio_RNA_TEA_v14_Auditoria_Tecnica.xlsx")
V14_DOWNLOADS = "/mnt/c/Users/marce/Downloads/Laboratorio_RNA_TEA_v14_Auditoria_Tecnica.xlsx"
GEN = os.path.join(AUD, "gerar_v14_r1304.py")
SPEC = os.path.join(HERE, "specs", "SPEC-935-R1304-v14-auditoria-tecnica-v13.md")
REL = os.path.join(AUD, "RELATORIO_R1304.md")
CYCLES = os.path.join(HERE, "evolution", "cycles.json")

HASH_V13 = "00931b5ea3676ef2b0514df587b6357a440432f3a4812004733fee4e13182b80"
HASHES_ANTERIORES = {
    os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm"):
        "cd3fea12a0dfb6ac2e801f66502b302c0f3d374faebbdc416d181709e0a06147",
    os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm"):
        "840ed689caaa2cc52cba7f85a53de51f15c47e0c071976ca8ea66b9bef475b9e",
    os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_NOVO_v6.xlsm"):
        "8bbf29f64e30e37e2f36507157efb851062c38c80a24a810433f45c428d9e778",
    os.path.join(AUD, "Laboratorio_RNA_Neuronios_e_Rede_Neural_v7.xlsx"):
        "6521c47c5c50035dc68ce41e238241648b09851d0ea7c891d4e37e1261b2cfbb",
    os.path.join(AUD, "Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm"):
        "cbdcd4d1c712e024882eb64e2ff64c122167b597e8342e53a65f5d067cc94836",
}

MODIFICADAS = {
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
    "[Content_Types].xml",
}
NOVA_ABA = "11 Auditoria tecnica RNA"
NOVA_PARTE = "xl/worksheets/sheet23.xml"
NS_S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_P = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_CT = "http://schemas.openxmlformats.org/package/2006/content-types"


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
            resultado[nome] = hashlib.sha256(zf.read(nome)).hexdigest()
    return resultado


def tem_neuronio(texto):
    return bool(re.search(r"neur[ôo]nio", texto, re.I))


def tem_rede_neural(texto):
    return bool(re.search(r"rede neural|redes neurais", texto, re.I))


@pytest.fixture(scope="module")
def hv13():
    assert os.path.exists(V13), "cópia de proveniência da v13 ainda não criada (RED)"
    return hashes_do_zip(V13)


@pytest.fixture(scope="module")
def hv14():
    assert os.path.exists(V14), "v14 ainda não foi gerada (RED)"
    with zipfile.ZipFile(V14) as zf:
        assert zf.testzip() is None
    return hashes_do_zip(V14)


def test_ac01_fontes_preservadas(hv13):
    assert sha256(V13) == HASH_V13
    assert sha256(V13_DOWNLOADS) == HASH_V13
    assert len(hv13) == 102
    for caminho, esperado in HASHES_ANTERIORES.items():
        assert sha256(caminho) == esperado, caminho


def test_ac02_v14_xlsx_integro(hv14):
    assert V14.endswith(".xlsx")
    assert len(hv14) == 103, len(hv14)
    assert "xl/vbaProject.bin" not in hv14


def test_ac03_partes_originais_byte_a_byte(hv13, hv14):
    assert set(hv13).issubset(set(hv14))
    for parte, digesto in hv13.items():
        if parte in MODIFICADAS:
            continue
        assert hv14[parte] == digesto, parte
    assert set(hv14) - set(hv13) == {NOVA_PARTE}


def test_ac04_nova_aba_registrada_e_xml_bem_formado(hv14):
    assert NOVA_PARTE in hv14
    with zipfile.ZipFile(V14) as zf:
        for parte in sorted(MODIFICADAS | {NOVA_PARTE}):
            etree.fromstring(zf.read(parte))
        wb = etree.fromstring(zf.read("xl/workbook.xml"))
        rels = etree.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        ct = etree.fromstring(zf.read("[Content_Types].xml"))
    sheets = wb.findall(".//{%s}sheet" % NS_S)
    assert sheets[-1].get("name") == NOVA_ABA
    rid = sheets[-1].get("{%s}id" % NS_R)
    rel = [r for r in rels.findall("{%s}Relationship" % NS_P) if r.get("Id") == rid]
    assert len(rel) == 1
    assert rel[0].get("Target").endswith("sheet23.xml")
    overrides = [
        o.get("PartName") for o in ct.findall(".//{%s}Override" % NS_CT)
    ]
    assert "/xl/worksheets/sheet23.xml" in overrides, overrides[-5:]


def test_ac05_ordem_das_abas(hv14):
    wb = openpyxl.load_workbook(V14, read_only=True, data_only=False)
    try:
        assert len(wb.sheetnames) == 23, wb.sheetnames
        assert wb.sheetnames[-1] == NOVA_ABA
        assert wb.sheetnames[:-1] == [
            "00 Central RNA", "00 Guia autodidata", "01 Painel RNA",
            "02 Controles RNA", "03 Dados brutos", "04 Particao e balanceamento",
            "05 Padronizados", "06 PCA covariancia", "07 PCA autovetores",
            "08 PCA dados tratados", "09 Pesos originais", "10 Guia Solver",
            "RNA 01 Original", "RNA 02 Original", "RNA 03 Original",
            "RNA 04 Original", "RNA 05 Original", "RNA 06 PCA 4",
            "RNA 07 PCA 8", "RNA 08 PCA 16", "RNA 09 PCA 32", "RNA 10 PCA 64",
        ]
    finally:
        wb.close()


def test_ac06_calcpr_preservado(hv14):
    with zipfile.ZipFile(V14) as zf:
        xml = zf.read("xl/workbook.xml").decode("utf-8")
    assert '<calcPr calcId="0" calcMode="auto" fullCalcOnLoad="1" forceFullCalc="1"/>' in xml


def test_ac07_conteudo_da_auditoria(hv14):
    wb = openpyxl.load_workbook(V14, read_only=True, data_only=False)
    try:
        ws = wb[NOVA_ABA]
        texto = "\n".join(
            str(c.value) for row in ws.iter_rows() for c in row if c.value is not None
        )
        assert tem_neuronio(texto) and tem_rede_neural(texto)
        assert HASH_V13 in texto
        assert str(ws["B12"].value) == "674"
        assert str(ws["B13"].value) == "2"
        assert str(ws["B14"].value) == "269"
        assert str(ws["B15"].value) == "10"
        assert "fullCalcOnLoad=1" in str(ws["B18"].value)
        assert "!B8" in str(ws["B19"].value) and "!G4" in str(ws["B19"].value)
        assert "Qualis" in str(ws["B36"].value)
    finally:
        wb.close()


def test_ac08_formulas_validacoes_graficos_notas(hv14):
    wb = openpyxl.load_workbook(V14, read_only=False, data_only=False)
    try:
        total = sum(
            1 for ws in wb.worksheets[:-1]
            for row in ws.iter_rows()
            for c in row
            if isinstance(c.value, str) and c.value.startswith("=")
        )
        assert total == 674, total
        assert len(wb["00 Central RNA"].data_validations.dataValidation) == 8
        assert sum(len(ws._charts) for ws in wb.worksheets[:-1]) == 2
        notas = sum(
            1 for ws in wb.worksheets[:-1]
            for row in ws.iter_rows() for c in row if c.comment
        )
        assert notas == 269, notas
        assert str(wb["00 Central RNA"]["B8"].value).startswith("=IF(")
        b20 = wb["02 Controles RNA"]["B20"].value
        assert "LET" in getattr(b20, "text", str(b20))
    finally:
        wb.close()


def test_ac09_cache_pendente_documentado(hv14):
    wb = openpyxl.load_workbook(V14, read_only=True, data_only=False)
    try:
        texto = "\n".join(str(c.value) for row in wb[NOVA_ABA].iter_rows() for c in row if c.value)
        for celula in (
            "01 Painel RNA!G4", "00 Central RNA!B8",
            "00 Central RNA!B28", "02 Controles RNA!B20",
        ):
            assert celula in texto, celula
        assert "vazio não é zero" in texto or "vazio nao é zero" in texto
    finally:
        wb.close()


def test_ac10_determinismo(tmp_path):
    hashes = []
    for sufixo in ("a", "b"):
        saida = tmp_path / ("v14_%s.xlsx" % sufixo)
        subprocess.run(
            [sys.executable, GEN, "--saida", str(saida)],
            check=True, capture_output=True, text=True,
        )
        hashes.append(sha256(str(saida)))
    assert hashes[0] == hashes[1], hashes


def test_ac11_copia_em_downloads(hv14):
    assert os.path.exists(V14_DOWNLOADS), "cópia em Downloads ainda não foi feita (RED)"
    assert sha256(V14_DOWNLOADS) == sha256(V14)
    assert sha256(V13_DOWNLOADS) == HASH_V13


def test_ac12_relatorio_e_ciclo():
    relatorio = open(REL, encoding="utf-8").read()
    ciclos = open(CYCLES, encoding="utf-8").read()
    assert "R1304" in relatorio and "R1304" in ciclos
    assert tem_neuronio(relatorio) and tem_rede_neural(relatorio)
    assert re.search(r"n[ãa]o (foi )?executado", relatorio, re.I)
    assert "Excel" in relatorio and "Qualis" in relatorio
