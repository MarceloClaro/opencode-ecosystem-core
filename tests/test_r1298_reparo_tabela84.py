"""Gate SDD/TDD da correção da tabela84 que causou reparo no Excel (R1298).

Uso: .venv/bin/python -m pytest tests/test_r1298_reparo_tabela84.py -q
"""
import hashlib
import os
import re
import subprocess
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUD = os.path.join(ROOT, "producao_cientifica", "auditoria")
V3 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v3.xlsm")
V2 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v2.xlsm")
BASE = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm")
LOG = os.path.join(AUD, "backup", "error017560_01.xml")
GERADOR = os.path.join(AUD, "gerar_v3_r1298.py")
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1298-correcao-tabela84-reparo-excel.md")
GATE1296 = os.path.join(HERE, "test_r1296_v2_ux_estatistica.py")

H = {
    "v2": "a7babead5ceb68e48d35dca0dc664ae18cab6e37cac0f83de11987da529cc2ef",
    "base": "0842155107e11c7205709bba9eb68778299537ab6c1c60786bccc45002fadb86",
    "original": "1c4c94ab6fc286feddd743b38eafb5b1220f616a7a8a5375e011f5d5bf953dcd",
}
VALORES = {
    "C179": "0.1376827955246",
    "D179": "-6.4323216676711994E-2",
    "E179": "-3.1986467540263998E-2",
    "F179": "-5.4886557161808E-2",
}


def sha256(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def zt(z, n):
    return z.read(n).decode("utf-8", "replace")


@pytest.fixture(scope="module")
def zv3():
    assert os.path.exists(V3), "execute gerar_v3_r1298.py primeiro (RED)"
    with zipfile.ZipFile(V3) as z:
        yield z


def test_r01_entradas_preservadas():
    assert sha256(V2) == H["v2"]
    assert sha256(BASE) == H["base"]
    assert os.path.exists(LOG)
    assert "error017560_01.xml" in open(LOG, encoding="utf-8").read()


def test_r02_v3_nova_e_integra(zv3):
    assert sha256(V3) not in H.values()
    assert zv3.testzip() is None
    assert len(zv3.namelist()) == 291


def test_r03_sem_referencia_a_tabela_inexistente(zv3):
    for n in zv3.namelist():
        if n.endswith((".xml", ".rels")):
            assert "Tabela1922" not in zt(zv3, n), n


def test_r04_tabela84_preservada_sem_formula_calculada(zv3):
    t84 = zt(zv3, "xl/tables/table84.xml")
    assert 'name="Tabela19"' in t84
    assert 'ref="C178:G179"' in t84
    assert "<calculatedColumnFormula>" not in t84
    assert t84.count("<tableColumn ") == 5


def test_r05_celulas_congeladas(zv3):
    s = zt(zv3, "xl/worksheets/sheet20.xml")
    for ref, valor in VALORES.items():
        cel = re.search(r'<c r="%s"[^>]*>.*?</c>' % ref, s, re.S).group()
        assert "<f>" not in cel, (ref, cel)
        assert "<v>%s</v>" % valor in cel, (ref, cel)


def test_r06_outras_tabelas_intactas(zv3):
    with zipfile.ZipFile(V2) as zv2:
        tabelas = [n for n in zv2.namelist() if re.match(r"xl/tables/table\d+\.xml$", n)]
        assert len(tabelas) == 84
        for n in tabelas:
            if n == "xl/tables/table84.xml":
                continue
            assert zv3.read(n) == zv2.read(n), n


def test_r07_v2_permanece_como_evidencia():
    with zipfile.ZipFile(V2) as zv2:
        assert "Tabela1922" in zt(zv2, "xl/tables/table84.xml")
        assert zt(zv2, "xl/tables/table84.xml").count("<calculatedColumnFormula>") == 4


def test_r08_estatistica_ux_hyperlinks_preservados(zv3):
    import openpyxl
    wb = openpyxl.load_workbook(V3, read_only=True, data_only=True)
    try:
        assert len(wb.sheetnames) == 29
        for aba in ["GUIA RAPIDO | UX", "DADOS | CACHE 150", "ESTATISTICA | DIAGNOSTICO"]:
            assert aba in wb.sheetnames
        assert wb["DADOS | CACHE 150"].max_row >= 151
        assert "ANOVA F" in str(wb["ESTATISTICA | DIAGNOSTICO"]["A14"].value)
        assert "ONDA 3 (R1296)" in str(wb["AUDITORIA_M7"]["A25"].value)
    finally:
        wb.close()
    with zipfile.ZipFile(V2) as zv2:
        assert zv3.read("xl/drawings/drawing15.xml") == zv2.read("xl/drawings/drawing15.xml")
        for n in zv2.namelist():
            if re.match(r"xl/drawings/_rels/drawing\d+\.xml\.rels$", n):
                assert zv3.read(n) == zv2.read(n), n


def test_r09_vba_e_recursos(zv3):
    with zipfile.ZipFile(V2) as zv2:
        assert zv3.read("xl/vbaProject.bin") == zv2.read("xl/vbaProject.bin")
    assert zv3.read("xl/workbook.xml") == zipfile.ZipFile(V2).read("xl/workbook.xml")


def test_r10_auditoria_estrutural(zv3):
    nomes = set(zv3.namelist())
    abas = set(re.findall(r'<sheet name="([^"]+)"', zt(zv3, "xl/workbook.xml")))
    quebrados = 0
    internos_invalidos = []
    for n in nomes:
        if not n.endswith(".rels"):
            continue
        base = os.path.dirname(os.path.dirname(n))
        for m in re.finditer(r'<Relationship\b[^>]*Target="([^"]+)"[^>]*?(?:TargetMode="([^"]+)")?\s*/>', zt(zv3, n)):
            tgt, mode = m.group(1), m.group(2)
            if mode == "External":
                continue
            if tgt.startswith("#"):
                mm = re.match(r"#(?:'([^']+)'|([^'!]+))![A-Z]+\d+$", tgt)
                alvo = (mm.group(1) or mm.group(2)) if mm else None
                if alvo not in abas:
                    internos_invalidos.append((n, tgt))
                continue
            cand = os.path.normpath(os.path.join(base, tgt.lstrip("/"))) if not tgt.startswith("/") else tgt.lstrip("/")
            if cand not in nomes:
                quebrados += 1
    assert quebrados == 0
    assert internos_invalidos == []
    declarados = set()
    for n in nomes:
        if n.endswith(".rels"):
            declarados |= set(re.findall(r'Id="(rId\d+)"', zt(zv3, n)))
    for n in nomes:
        if n.startswith("xl/") and n.endswith(".xml"):
            usos = set(re.findall(r'r:(?:id|embed|link)="(rId\d+)"', zt(zv3, n)))
            rel = os.path.join(os.path.dirname(n), "_rels", os.path.basename(n) + ".rels")
            usos_decl = set(re.findall(r'Id="(rId\d+)"', zt(zv3, rel))) if rel in nomes else set()
            assert usos - usos_decl == set(), n
    referenciadas = set()
    for n in nomes:
        if not n.endswith(".rels"):
            continue
        base = os.path.dirname(os.path.dirname(n))
        for tgt in re.findall(r'Target="([^"]+)"', zt(zv3, n)):
            if tgt.startswith("#"):
                continue
            referenciadas.add(os.path.normpath(os.path.join(base, tgt.lstrip("/"))) if not tgt.startswith("/") else tgt.lstrip("/"))
    tabelas = {n for n in nomes if n.startswith("xl/tables/") and n.endswith(".xml")}
    assert tabelas - referenciadas == set()


def test_r11_determinismo():
    anterior = sha256(V3)
    r = subprocess.run([sys.executable, GERADOR], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    impresso = re.search(r"SHA-256: ([0-9a-f]{64})", r.stdout)
    assert impresso and impresso.group(1) == anterior
    assert sha256(V3) == anterior


def test_r12_gate_r1296_preservado():
    r = subprocess.run([sys.executable, GATE1296], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "12 passed" in r.stdout, r.stdout


def test_r13_spec_coberta():
    txt = open(SPEC, encoding="utf-8").read()
    for token in ["R1298", "table84", "Tabela1922", "error017560_01", "Excel"]:
        assert token in txt, token


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
