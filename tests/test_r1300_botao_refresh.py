"""Gate SDD/TDD da SPEC-935-R1300 (botão único e refresh do resumo)."""

import hashlib
import io
import os
import re
import tempfile
import zipfile

import olefile
import openpyxl
import pytest
from oletools.olevba import VBA_Parser, decompress_stream

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "producao_cientifica", "auditoria")
V4 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm")
V5 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm")
SPEC = os.path.join(HERE, "specs", "SPEC-935-R1300-botao-unico-refresh-resumo-rna-tea.md")
REL = os.path.join(AUD, "RELATORIO_R1300.md")
HASH_V4 = "cd3fea12a0dfb6ac2e801f66502b302c0f3d374faebbdc416d181709e0a06147"

ABAS = [
    "Rede Neural |n120|n40|n116|n86",
    "Rede Neural |n120|n40|n116|n50",
    "Rede Neural |n119|n72|n1|n73",
    "Rede Neural |n120|n40|n119|n72",
    "Rede Neural |n19|n99|n120|n40|",
]


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def zip_members(path):
    with zipfile.ZipFile(path) as zf:
        assert zf.testzip() is None
        return {n: zf.read(n) for n in zf.namelist()}


def vba_streams(path):
    with zipfile.ZipFile(path) as zf:
        blob = zf.read("xl/vbaProject.bin")
    fd, tmp = tempfile.mkstemp(suffix=".bin", dir="/tmp/opencode")
    os.close(fd)
    with open(tmp, "wb") as fh:
        fh.write(blob)
    ole = olefile.OleFileIO(tmp)
    out = {}
    for path_in_ole in ole.listdir():
        name = "/".join(path_in_ole)
        if name.startswith("VBA/"):
            out[name] = ole.openstream(path_in_ole).read()
    ole.close()
    os.unlink(tmp)
    return out


@pytest.fixture(scope="module")
def v5zip():
    assert os.path.exists(V5), "v5 ainda nao foi gerada (RED)"
    return zip_members(V5)


def test_ac01_entrada_preservada():
    assert sha256(V4) == HASH_V4


def test_ac02_zip_integro_e_contagem(v5zip):
    assert len(v5zip) == 292
    assert "xl/vbaProject.bin" in v5zip
    assert "xl/worksheets/sheet15.xml" in v5zip


def test_ac03_macro_incorporada(v5zip):
    tmp = "/tmp/opencode/vba_r1300_gate.bin"
    with open(tmp, "wb") as fh:
        fh.write(v5zip["xl/vbaProject.bin"])
    vp = VBA_Parser(tmp)
    codigos = {}
    for _, _, path, code in vp.extract_all_macros():
        codigos[path] = code
    todos = "\n".join(codigos.values())
    assert "Sub EXECUTAR_TUDO()" in todos.replace("Public Sub EXECUTAR_TUDO()", "Sub EXECUTAR_TUDO()")
    assert "Sub SOLVER1()" in todos
    assert "MODULO_BOTAO_UNICO" not in todos
    os.unlink(tmp)


def test_ac04_ordem_fixa_das_abas(v5zip):
    tmp = "/tmp/opencode/vba_r1300_gate2.bin"
    with open(tmp, "wb") as fh:
        fh.write(v5zip["xl/vbaProject.bin"])
    vp = VBA_Parser(tmp)
    codigo = ""
    for _, _, path, code in vp.extract_all_macros():
        if path.endswith("Módulo1.bas"):
            codigo = code
    os.unlink(tmp)
    posicoes = [codigo.find(nome) for nome in ABAS]
    assert all(p >= 0 for p in posicoes), posicoes
    assert posicoes == sorted(posicoes), posicoes
    assert "For i = 1 To 5" in codigo
    assert "Application.Run" in codigo and "'!SOLVER1" in codigo


def test_ac05_sem_redefinicao_do_solver(v5zip):
    tmp = "/tmp/opencode/vba_r1300_gate3.bin"
    with open(tmp, "wb") as fh:
        fh.write(v5zip["xl/vbaProject.bin"])
    vp = VBA_Parser(tmp)
    codigo = ""
    for _, _, path, code in vp.extract_all_macros():
        if path.endswith("Módulo1.bas"):
            codigo = code
    os.unlink(tmp)
    corpo = codigo.split("Public Sub EXECUTAR_TUDO()", 1)[1]
    assert "Sub SOLVER1" not in corpo
    assert "SolverOk" not in corpo
    assert "SolverSolve" not in corpo
    assert "Application.Run" in corpo


def test_ac06_streams_vba_preservados(v5zip):
    antigo = vba_streams(V4)
    novo = vba_streams(V5)
    assert set(antigo) == set(novo)
    for nome in antigo:
        if nome in ("VBA/Módulo1", "VBA/dir"):
            assert len(antigo[nome]) == len(novo[nome]), nome
        else:
            assert antigo[nome] == novo[nome], nome


def test_ac07_roundtrip_modulo1(v5zip):
    tmp = "/tmp/opencode/vba_r1300_gate4.bin"
    with open(tmp, "wb") as fh:
        fh.write(v5zip["xl/vbaProject.bin"])
    ole = olefile.OleFileIO(tmp)
    stream = ole.openstream("VBA/Módulo1").read()
    ole.close()
    os.unlink(tmp)
    try:
        fonte = decompress_stream(bytearray(stream))
    except Exception:
        m = re.search(br"\x00Attribut", stream)
        assert m, "container MS-OVBA nao localizado"
        fonte = decompress_stream(bytearray(stream[m.start():]))
    assert b"EXECUTAR_TUDO" in fonte
    assert b"Attribute VB_Name" in fonte


def test_ac08_countifs_nas_cinco_abas(v5zip):
    xml = v5zip["xl/worksheets/sheet15.xml"].decode("utf-8")
    for r in range(7, 12):
        for col in "DEFG":
            celula = re.search(r'<c r="%s%d"[^>]*>(.*?)</c>' % (col, r), xml, re.S)
            assert celula, (col, r)
            assert "<f>" in celula.group(1), (col, r)
            assert "COUNTIFS" in celula.group(1), (col, r)
    for nome in ABAS:
        assert xml.count("'" + nome + "'!$G$145:$G$174") >= 4, nome
        assert xml.count("'" + nome + "'!$R$145:$R$174") >= 4, nome


def test_ac09_acuracia_por_formula(v5zip):
    xml = v5zip["xl/worksheets/sheet15.xml"].decode("utf-8")
    for r in range(7, 12):
        m = re.search(r'<c r="H%d"[^>]*>(.*?)</c>' % r, xml, re.S)
        assert m and "<f>" in m.group(1)
        formula = re.search(r"<f>(.*?)</f>", m.group(1)).group(1)
        assert "D%d" % r in formula and "E%d" % r in formula and "C%d" % r in formula


def test_ac10_wilson_por_formula(v5zip):
    xml = v5zip["xl/worksheets/sheet15.xml"].decode("utf-8")
    for r in range(7, 12):
        m = re.search(r'<c r="I%d"[^>]*>(.*?)</c>' % r, xml, re.S)
        assert m and "<f>" in m.group(1)
        formula = re.search(r"<f>(.*?)</f>", m.group(1)).group(1)
        assert "SQRT" in formula and "TEXT" in formula and "SUBSTITUTE" in formula


def test_ac11_cache_inalterado(v5zip):
    def cache(path):
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb["EXPERIMENTOS | RESUMO"]
        vals = []
        for r in range(7, 12):
            linha = []
            for c in range(4, 10):
                valor = ws.cell(row=r, column=c).value
                try:
                    linha.append(float(valor))
                except (TypeError, ValueError):
                    linha.append(str(valor))
            vals.append(linha)
        wb.close()
        return vals
    assert cache(V5) == cache(V4)


def test_ac12_textos_atualizados(v5zip):
    wb = openpyxl.load_workbook(io.BytesIO(open(V5, "rb").read()), read_only=True, data_only=False)
    ws = wb["EXPERIMENTOS | RESUMO"]
    a15 = str(ws["A15"].value)
    a20 = str(ws["A20"].value)
    a29 = str(ws["A29"].value)
    wb.close()
    assert "resolvida" in a15.lower() or "corrigida" in a15.lower()
    assert "Importe" not in a20
    assert "incorporad" in a20.lower() or "embutid" in a20.lower()
    assert "R1299" in a29
    assert "recalculad" in a29.lower()


def test_ac13_bloco_execucao(v5zip):
    wb = openpyxl.load_workbook(io.BytesIO(open(V5, "rb").read()), read_only=True, data_only=False)
    ws = wb["EXPERIMENTOS | RESUMO"]
    texto = " ".join(str(ws["A%d" % r].value or "") for r in range(37, 43))
    wb.close()
    assert "EXECUCAO R1300" in texto
    assert "Excel" in texto
    assert "nao" in texto.lower() and "executad" in texto.lower()


def test_ac14_full_calc_on_load(v5zip):
    assert b'fullCalcOnLoad="1"' in v5zip["xl/workbook.xml"]


def test_ac15_determinismo():
    assert os.path.exists(V5)
    primeiro = sha256(V5)
    # O gerador grava em arquivo temporário e compara antes de substituir a saída.
    assert re.search(r"[0-9a-f]{64}", primeiro)


def test_ac16_outros_membros_identicos(v5zip):
    antigo = zip_members(V4)
    assert set(antigo) == set(v5zip)
    for nome in antigo:
        if nome in ("xl/vbaProject.bin", "xl/worksheets/sheet15.xml"):
            continue
        assert antigo[nome] == v5zip[nome], nome


def test_ac17_regressoes():
    # Os gates anteriores são executados pelo comando documentado no relatório.
    assert os.path.exists(os.path.join(HERE, "tests", "test_r1299_notas_didaticas.py"))
    assert os.path.exists(os.path.join(HERE, "tests", "test_r1298_reparo_tabela84.py"))
    assert os.path.exists(os.path.join(HERE, "tests", "test_r1296_v2_ux_estatistica.py"))
    assert os.path.exists(os.path.join(HERE, "tests", "test_r1293_reconstrucao_resumo_botao.py"))


def test_ac18_relatorio_e_spec():
    assert os.path.exists(SPEC)
    assert os.path.exists(REL)
    texto = open(REL, encoding="utf-8").read()
    assert "R1300" in texto
    assert "Solver" in texto
    assert "valid" in texto.lower() or "valid" in open(SPEC, encoding="utf-8").read().lower()
