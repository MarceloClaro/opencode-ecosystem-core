"""Gate SDD/TDD da SPEC-935-R1305 — v15 com embeddings brutos completos."""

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
V14 = os.path.join(AUD, "Laboratorio_RNA_TEA_v14_Auditoria_Tecnica.xlsx")
V8 = os.path.join(AUD, "Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm")
V5 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm")
V15 = os.path.join(AUD, "Laboratorio_RNA_TEA_v15_Embeddings_Completos.xlsx")
V15_DOWNLOADS = "/mnt/c/Users/marce/Downloads/Laboratorio_RNA_TEA_v15_Embeddings_Completos.xlsx"
GEN = os.path.join(AUD, "gerar_v15_r1305.py")
REL = os.path.join(AUD, "RELATORIO_R1305.md")
CYCLES = os.path.join(HERE, "evolution", "cycles.json")

HASHES = {
    V13: "00931b5ea3676ef2b0514df587b6357a440432f3a4812004733fee4e13182b80",
    V14: "5fc3688fa1ef1a7b18725f76d918656e648534338ee2d56501d3ae4a24ae2f2c",
    V8: "cbdcd4d1c712e024882eb64e2ff64c122167b597e8342e53a65f5d067cc94836",
    V5: "840ed689caaa2cc52cba7f85a53de51f15c47e0c071976ca8ea66b9bef475b9e",
}
MODIFICADAS = {
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
    "[Content_Types].xml",
    "xl/styles.xml",
}
RAW = [
    ("Dados Brutos | Openface ", "xl/worksheets/sheet24.xml"),
    ("Dados  brutos| VGG19", "xl/worksheets/sheet25.xml"),
    ("Escolhidos Ganhos|Openfa ", "xl/worksheets/sheet21.xml"),
    ("Escolhidos Interação|Openface", "xl/worksheets/sheet22.xml"),
    ("Interação | Openface", "xl/worksheets/sheet23.xml"),
    ("DADOS | CACHE 150", "xl/worksheets/sheet28.xml"),
]
NOVA_ABA = "12 Auditoria embeddings RNA"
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
    out = {}
    with zipfile.ZipFile(path) as zf:
        for nome in zf.namelist():
            out[nome] = hashlib.sha256(zf.read(nome)).hexdigest()
    return out


def sem_estilo(dados):
    return re.sub(rb'\s+s="\d+"', b"", dados)


def tem_neuronio(texto):
    return bool(re.search(r"neur[ôo]nio", texto, re.I))


def tem_rede_neural(texto):
    return bool(re.search(r"rede neural|redes neurais", texto, re.I))


@pytest.fixture(scope="module")
def hv14():
    return hashes_do_zip(V14)


@pytest.fixture(scope="module")
def hv8():
    return hashes_do_zip(V8)


@pytest.fixture(scope="module")
def hv15():
    assert os.path.exists(V15), "v15 ainda não foi gerada (RED)"
    with zipfile.ZipFile(V15) as zf:
        assert zf.testzip() is None
    return hashes_do_zip(V15)


def test_ac01_fontes_preservadas():
    for caminho, esperado in HASHES.items():
        assert sha256(caminho) == esperado, caminho


def test_ac02_v15_xlsx_sem_vba(hv15):
    assert V15.endswith(".xlsx")
    assert "xl/vbaProject.bin" not in hv15
    assert len(hv15) == 168, len(hv15)


def test_ac03_partes_da_v14_preservadas(hv14, hv15):
    assert set(hv14).issubset(set(hv15))
    for parte, digesto in hv14.items():
        if parte in MODIFICADAS:
            continue
        assert hv15[parte] == digesto, parte


def test_ac04_abas_e_ordem(hv15):
    wb = openpyxl.load_workbook(V15, read_only=True, data_only=False)
    try:
        assert len(wb.sheetnames) == 30, wb.sheetnames
        assert wb.sheetnames[:23][-1] == "11 Auditoria tecnica RNA"
        assert wb.sheetnames[23:29] == [n for n, _ in RAW]
        assert wb.sheetnames[29] == NOVA_ABA
    finally:
        wb.close()


def test_ac05_dados_e_dependencias_importados(hv8, hv15):
    with zipfile.ZipFile(V8) as z8, zipfile.ZipFile(V15) as z15:
        for i, (_, origem) in enumerate(RAW):
            destino = "xl/worksheets/sheet%d.xml" % (201 + i)
            assert sem_estilo(z15.read(destino)) == sem_estilo(z8.read(origem)), origem
        assert z15.read("xl/sharedStrings.xml") == z8.read("xl/sharedStrings.xml")
        novas_midias = [n for n in z15.namelist() if n.startswith("xl/media/emb_")]
        originais_midia = [n for n in z8.namelist() if n.startswith("xl/media/")]
        assert len(novas_midias) == len(originais_midia) == 22
        for nova in novas_midias:
            sufixo = nova.split("emb_", 1)[1]
            original = [n for n in originais_midia if n.endswith(sufixo)]
            assert len(original) == 1, (nova, sufixo)
            assert z15.read(nova) == z8.read(original[0])
        tabelas = [n for n in z15.namelist() if n.startswith("xl/tables/tableEmb")]
        assert len(tabelas) == 19, tabelas
        for tabela in tabelas:
            numero = int(re.search(r"tableEmb(\d+)", tabela).group(1))
            original = "xl/tables/table%d.xml" % (numero - 15)
            assert z15.read(tabela) == z8.read(original), original
        printer = [n for n in z15.namelist() if "printerSettingsEmb" in n]
        assert len(printer) == 1
        assert z15.read(printer[0]) == z8.read("xl/printerSettings/printerSettings21.bin")


def test_ac06_estilos_fundidos(hv15):
    with zipfile.ZipFile(V15) as zf:
        dados = zf.read("xl/styles.xml").decode("utf-8")
    obtidos = {}
    for tag in ("numFmts", "fonts", "fills", "borders", "cellXfs", "dxfs"):
        m = re.search(r'<%s[^>]*count="(\d+)"' % tag, dados)
        assert m, tag
        obtidos[tag] = int(m.group(1))
    assert obtidos == {
        "numFmts": 8, "fonts": 66, "fills": 47,
        "borders": 58, "cellXfs": 316, "dxfs": 625,
    }, obtidos


def test_ac07_relacionamentos_e_content_types(hv15):
    with zipfile.ZipFile(V15) as zf:
        rels = etree.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        ct = zf.read("[Content_Types].xml").decode("utf-8")
        wb = etree.fromstring(zf.read("xl/workbook.xml"))
    tipos = [r.get("Type").split("/")[-1] for r in rels]
    assert "sharedStrings" in tipos
    assert len([s for s in wb.findall(".//{%s}sheet" % NS_S)]) == 30
    assert "sharedStrings+xml" in ct
    assert "spreadsheetml.table+xml" in ct
    assert "drawingml.chart+xml" in ct
    for ext in ("svg", "wdp", "emf", "bin"):
        assert 'Extension="%s"' % ext in ct, ext


def test_ac08_drawingrels_sem_colisao(hv15):
    with zipfile.ZipFile(V15) as zf:
        rels = [
            zf.read(n) for n in zf.namelist()
            if re.match(r"xl/worksheets/_rels/sheet20\d\.xml\.rels$", n)
            or re.match(r"xl/drawings/_rels/drawingEmb\d+\.xml\.rels$", n)
        ]
    assert rels
    for dados in rels:
        texto = dados.decode("utf-8")
        if "image" in texto:
            assert "../media/emb_" in texto, texto[:300]
            assert "../media/image7.png" not in texto
            assert "../media/image10.svg" not in texto


def test_ac09_auditoria(hv15):
    wb = openpyxl.load_workbook(V15, read_only=True, data_only=False)
    try:
        ws = wb[NOVA_ABA]
        texto = "\n".join(
            str(c.value) for row in ws.iter_rows() for c in row if c.value is not None
        )
        assert tem_neuronio(texto) and tem_rede_neural(texto)
        for h in HASHES.values():
            assert h in texto
        for nome, _ in RAW:
            assert nome in texto
        for numero in ("22", "19", "6", "168"):
            assert numero in texto
        assert "Solver" in texto and "Qualis" in texto
    finally:
        wb.close()


def test_ac10_determinismo(tmp_path):
    hashes = []
    for sufixo in ("a", "b"):
        saida = tmp_path / ("v15_%s.xlsx" % sufixo)
        subprocess.run(
            [sys.executable, GEN, "--saida", str(saida)],
            check=True, capture_output=True, text=True,
        )
        hashes.append(sha256(str(saida)))
    assert hashes[0] == hashes[1], hashes


def test_ac11_copia_em_downloads(hv15):
    assert os.path.exists(V15_DOWNLOADS), "cópia em Downloads ainda não foi feita (RED)"
    assert sha256(V15_DOWNLOADS) == sha256(V15)
    assert sha256(V14) == HASHES[V14]


def test_ac12_relatorio_e_ciclo():
    relatorio = open(REL, encoding="utf-8").read()
    ciclos = open(CYCLES, encoding="utf-8").read()
    assert "R1305" in relatorio and "R1305" in ciclos
    assert tem_neuronio(relatorio) and tem_rede_neural(relatorio)
    assert re.search(r"n[ãa]o (foi )?executado", relatorio, re.I)
    assert "Excel" in relatorio and "Qualis" in relatorio
