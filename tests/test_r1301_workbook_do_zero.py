"""Gate SDD/TDD da SPEC-935-R1301 (workbook do zero, dump completo e VBA novo)."""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile

import olefile
import openpyxl
import pytest
from oletools.olevba import VBA_Parser, decompress_stream

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "producao_cientifica", "auditoria")
V5 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm")
V4 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm")
V6 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_NOVO_v6.xlsm")
DUMP = os.path.join(AUD, "dump_celulas_rna_v6.json")
VBA_BIN = os.path.join(AUD, "vba_novo_r1301.bin")
GEN = os.path.join(AUD, "gerar_v6_r1301.py")
SPEC = os.path.join(
    HERE, "specs", "SPEC-935-R1301-workbook-do-zero-dados-brutos.md"
)
REL = os.path.join(AUD, "RELATORIO_R1301.md")

HASH_V4 = "cd3fea12a0dfb6ac2e801f66502b302c0f3d374faebbdc416d181709e0a06147"
HASH_V5 = "840ed689caaa2cc52cba7f85a53de51f15c47e0c071976ca8ea66b9bef475b9e"

ABAS = [
    "Rede Neural |n120|n40|n116|n86",
    "Rede Neural |n120|n40|n116|n50",
    "Rede Neural |n119|n72|n1|n73",
    "Rede Neural |n120|n40|n119|n72",
    "Rede Neural |n19|n99|n120|n40|",
]
RESUMO = "EXPERIMENTOS | RESUMO"
AUDITORIA = "AUDITORIA | R1301"
TOTAL_CELULAS = 14077
TOTAL_FORMULAS = 8520
TOTAL_CACHE_NUMERICO = 12345
CONTAGENS = [2815, 2815, 2815, 2815, 2816]
CACHE_D7_I11 = [
    [8, 11, 30, 8, 11, 0.6333333333333333, "[0.4551;0.7813]"],
    [9, 13, 30, 9, 13, 0.7333333333333333, "[0.5555;0.8582]"],
    [8, 11, 30, 8, 11, 0.6333333333333333, "[0.4551;0.7813]"],
    [12, 12, 30, 12, 12, 0.8, "[0.6269;0.9050]"],
    [14, 13, 30, 14, 13, 0.9, "[0.7438;0.9654]"],
]


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def zip_members(path):
    with zipfile.ZipFile(path) as zf:
        assert zf.testzip() is None
        return {name: zf.read(name) for name in zf.namelist()}


def canonical_bytes(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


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
        out["/".join(path_in_ole)] = ole.openstream(path_in_ole).read()
    ole.close()
    os.unlink(tmp)
    return out


def codigos_vba(path):
    with zipfile.ZipFile(path) as zf:
        blob = zf.read("xl/vbaProject.bin")
    fd, tmp = tempfile.mkstemp(suffix=".bin", dir="/tmp/opencode")
    os.close(fd)
    with open(tmp, "wb") as fh:
        fh.write(blob)
    vp = VBA_Parser(tmp)
    codigos = {}
    for _, _, codigo_path, code in vp.extract_all_macros():
        codigos[codigo_path] = code
    os.unlink(tmp)
    return codigos


def coords(ws):
    return {
        cell.coordinate
        for row in ws.iter_rows()
        for cell in row
        if cell.value is not None
    }


@pytest.fixture(scope="module")
def dump():
    assert os.path.exists(DUMP), "dump ainda nao foi gerado (RED)"
    with open(DUMP, encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def v6zip():
    assert os.path.exists(V6), "v6 ainda nao foi gerada (RED)"
    return zip_members(V6)


def test_ac01_entradas_preservadas():
    assert sha256(V4) == HASH_V4
    assert sha256(V5) == HASH_V5
    if os.path.exists(V6):
        assert sha256(V6) != HASH_V5


def test_ac02_workbook_novo_e_abas(v6zip):
    assert os.path.exists(V6), "v6 ainda nao foi gerada (RED)"
    wb = openpyxl.load_workbook(V6, read_only=True, data_only=False)
    expected = ABAS + [RESUMO, AUDITORIA]
    assert wb.sheetnames == expected
    wb.close()
    assert "xl/vbaProject.bin" in v6zip


def test_ac03_dump_completo(dump):
    assert dump["spec_id"] == "SPEC-935-R1301"
    assert dump["source_sha256"] == HASH_V5
    assert list(dump["sheets"]) == ABAS
    assert dump["totals"]["cells"] == TOTAL_CELULAS
    assert dump["totals"]["formulas"] == TOTAL_FORMULAS
    assert dump["totals"]["numeric_cached"] == TOTAL_CACHE_NUMERICO
    for aba, esperado in zip(ABAS, CONTAGENS):
        info = dump["sheets"][aba]
        assert info["cell_count"] == esperado
        assert info["formula_count"] == 1704
        assert info["numeric_cache_count"] == 2469
        calc = hashlib.sha256(canonical_bytes(info["cells"])).hexdigest()
        assert dump["checksums"][aba] == calc


def test_ac04_celulas_reconstruidas(dump):
    wf = openpyxl.load_workbook(V6, read_only=True, data_only=False)
    wv = openpyxl.load_workbook(V6, read_only=True, data_only=True)
    for aba in ABAS:
        esperadas = {c["coord"]: c for c in dump["sheets"][aba]["cells"]}
        sf, sv = wf[aba], wv[aba]
        assert coords(sf) == set(esperadas)
        for coord, item in esperadas.items():
            if item["formula"] is not None:
                assert sf[coord].value == item["formula"], (aba, coord)
            else:
                assert sf[coord].value == item["value"], (aba, coord)
            assert sv[coord].value == item["cache"], (aba, coord, "cache")
    wf.close()
    wv.close()


def test_ac05_streams_vba_novos_e_minimos():
    antigo = vba_streams(V5)
    novo = vba_streams(V6)
    assert set(novo) == {
        "PROJECT",
        "PROJECTwm",
        "VBA/dir",
        "VBA/_VBA_PROJECT",
        "VBA/Módulo1",
        "VBA/Módulo2",
    }
    assert all(not nome.startswith("VBA/__SRP") for nome in novo)
    assert len(antigo) > len(novo)
    assert sha256(V6) != HASH_V5
    with zipfile.ZipFile(V6) as zf:
        with zipfile.ZipFile(V5) as zf5:
            assert zf.read("xl/vbaProject.bin") != zf5.read("xl/vbaProject.bin")


def test_ac06_sem_reaproveitamento_do_projeto_antigo():
    streams = vba_streams(V6)
    projeto = streams["PROJECT"].decode("cp1252", "replace")
    assert "ID=\"{88C6B3F3-97E5-44BF-8ACB-88676DE0FB9E}\"" not in projeto
    assert "Document=" not in projeto
    assert "Module=Módulo1" in projeto
    assert "Module=Módulo2" in projeto
    assert "Module=Módulo3" not in projeto
    assert "Module=Módulo4" not in projeto
    assert "Planilha" not in projeto
    assert "telaCheia" not in projeto


def test_ac07_modulos_recuperaveis_por_oletools():
    codigos = codigos_vba(V6)
    assert len(codigos) == 2
    assert all("Attribute VB_Name" in code for code in codigos.values())
    todos = "\n".join(codigos.values())
    assert "Sub EXECUTAR_TUDO()" in todos.replace(
        "Public Sub EXECUTAR_TUDO()", "Sub EXECUTAR_TUDO()"
    )
    assert "Sub SOLVER1()" in todos
    for nome in ("telaCheia", "MODULO_BOTAO_UNICO", "Módulo3", "Módulo4"):
        assert nome not in todos
    with zipfile.ZipFile(V6) as zf:
        blob = zf.read("xl/vbaProject.bin")
    fd, tmp = tempfile.mkstemp(suffix=".bin", dir="/tmp/opencode")
    os.close(fd)
    with open(tmp, "wb") as fh:
        fh.write(blob)
    ole = olefile.OleFileIO(tmp)
    for nome in ("VBA/Módulo1", "VBA/Módulo2"):
        fonte = decompress_stream(bytearray(ole.openstream(nome).read()))
        assert b"Attribute VB_Name" in fonte
    ole.close()
    os.unlink(tmp)


def test_ac08_botao_sem_redefinir_solver():
    codigos = codigos_vba(V6)
    exec_code = next(v for v in codigos.values() if "EXECUTAR_TUDO" in v)
    solver_code = next(v for v in codigos.values() if "Sub SOLVER1()" in v)
    posicoes = [exec_code.find(nome) for nome in ABAS]
    assert all(p >= 0 for p in posicoes), posicoes
    assert posicoes == sorted(posicoes), posicoes
    assert "For i = 1 To 5" in exec_code
    assert "Application.Run" in exec_code
    assert "'!SOLVER1" in exec_code
    assert "Sub SOLVER1" not in exec_code
    assert "SolverOk" not in exec_code
    assert "SolverSolve" not in exec_code
    assert "SolverReset" in solver_code
    assert "SolverOk" in solver_code
    assert "SolverSolve" in solver_code
    assert "SetCell:=\"$R$16\"" in solver_code
    assert solver_code.count("Sub SOLVER1") == 1


def test_ac09_vba_relacionamento_botao_e_calculo(v6zip):
    content_types = v6zip["[Content_Types].xml"].decode("utf-8")
    rels = v6zip["xl/_rels/workbook.xml.rels"].decode("utf-8")
    workbook = v6zip["xl/workbook.xml"].decode("utf-8")
    assert "application/vnd.ms-office.vbaProject" in content_types
    assert "vbaProject.bin" in rels
    assert "fullCalcOnLoad=\"1\"" in workbook
    drawings = [
        nome
        for nome in v6zip
        if re.match(r"xl/drawings/drawing\d+\.xml$", nome)
    ]
    assert drawings, "nenhum desenho de botao encontrado"
    xml = "".join(v6zip[nome].decode("utf-8") for nome in drawings)
    assert xml.count('macro="EXECUTAR_TUDO"') == 1


def test_ac10_resumo_por_formulas_e_cache(dump, v6zip):
    wf = openpyxl.load_workbook(V6, read_only=True, data_only=False)
    wv = openpyxl.load_workbook(V6, read_only=True, data_only=True)
    sf, sv = wf[RESUMO], wv[RESUMO]
    xml = v6zip["xl/worksheets/sheet6.xml"].decode("utf-8")
    assert "COUNTIFS" in xml
    for r in range(7, 12):
        for col in "DEFG":
            m = re.search(
                r'<c r="%s%d"[^>]*>(.*?)</c>' % (col, r), xml, re.S
            )
            assert m and "<f>" in m.group(1) and "COUNTIFS" in m.group(1)
        for aba in ABAS:
            assert "'" + aba + "'!$G$145:$G$174" in xml
            assert "'" + aba + "'!$R$145:$R$174" in xml
        m = re.search(r'<c r="H%d"[^>]*>(.*?)</c>' % r, xml, re.S)
        assert m and "<f>" in m.group(1)
        assert all(tok in m.group(1) for tok in ("D%d" % r, "E%d" % r, "C%d" % r))
        m = re.search(r'<c r="I%d"[^>]*>(.*?)</c>' % r, xml, re.S)
        assert m and "<f>" in m.group(1)
        assert all(tok in m.group(1) for tok in ("SQRT", "TEXT", "SUBSTITUTE"))
        for col, esperado in zip("DEFGHI", CACHE_D7_I11[r - 7]):
            valor = sv[f"{col}{r}"].value
            if isinstance(esperado, float):
                assert float(valor) == pytest.approx(esperado, abs=1e-12)
            else:
                assert valor == esperado
    assert "EXECUCAO R1301" in " ".join(
        str(sf[f"A{r}"].value or "") for r in range(37, 43)
    )
    wf.close()
    wv.close()


def test_ac11_sem_imagens(v6zip):
    assert not [nome for nome in v6zip if nome.startswith("xl/media/")]


def test_ac12_determinismo(tmp_path):
    saidas = []
    for suffix in ("a", "b"):
        out = tmp_path / ("v6_%s.xlsm" % suffix)
        dump_out = tmp_path / ("dump_%s.json" % suffix)
        vba_out = tmp_path / ("vba_%s.bin" % suffix)
        subprocess.run(
            [
                sys.executable,
                GEN,
                "--source",
                V5,
                "--saida",
                str(out),
                "--dump",
                str(dump_out),
                "--vba",
                str(vba_out),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        saidas.append(sha256(str(out)))
        assert sha256(str(dump_out)) == sha256(DUMP)
        assert sha256(str(vba_out)) == sha256(VBA_BIN)
    assert saidas[0] == saidas[1]


def test_ac13_artefatos_e_limites():
    assert os.path.exists(SPEC)
    assert os.path.exists(REL)
    assert os.path.exists(GEN)
    spec = open(SPEC, encoding="utf-8").read()
    relatorio = open(REL, encoding="utf-8").read()
    ciclos = open(os.path.join(HERE, "evolution", "cycles.json"), encoding="utf-8").read()
    assert "R1301" in spec and "R1301" in relatorio and "R1301" in ciclos
    assert "nao executado" in relatorio.lower()
    assert "Solver" in relatorio
    assert "Qualis" in relatorio
    assert "nao" in relatorio.lower() and "valid" in relatorio.lower()


def test_ac14_regressoes_presentes():
    for nome in (
        "test_r1300_botao_refresh.py",
        "test_r1299_notas_didaticas.py",
        "test_r1298_reparo_tabela84.py",
        "test_r1296_v2_ux_estatistica.py",
        "test_r1293_reconstrucao_resumo_botao.py",
    ):
        assert os.path.exists(os.path.join(HERE, "tests", nome)), nome
