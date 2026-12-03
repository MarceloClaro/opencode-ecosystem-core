"""Gate SDD/TDD das notas didáticas e da correção de Wilson (R1299).

Uso: .venv/bin/python -m pytest tests/test_r1299_notas_didaticas.py -q
"""
import hashlib
import math
import os
import re
import subprocess
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
AUD = os.path.join(ROOT, "producao_cientifica", "auditoria")
V4 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm")
V3 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v3.xlsm")
V2 = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v2.xlsm")
BASE = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm")
ORIG = os.path.join(ROOT, "producao_cientifica", "Redes Neurais - TEA Dataset VBA.xlsm")
GERADOR = os.path.join(AUD, "gerar_v4_r1299.py")
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1299-notas-didaticas-formulas-todas-abas.md")
REL = os.path.join(AUD, "RELATORIO_R1299.md")
GUIA = "GUIA DIDATICO | FORMULAS"
PARTE_GUIA = "xl/worksheets/sheet30.xml"
SHEETS_RNA = ["sheet16.xml", "sheet17.xml", "sheet18.xml", "sheet19.xml", "sheet20.xml"]
ABAS_RNA = [
    "Rede Neural |n120|n40|n116|n86",
    "Rede Neural |n120|n40|n116|n50",
    "Rede Neural |n119|n72|n1|n73",
    "Rede Neural |n120|n40|n119|n72",
    "Rede Neural |n19|n99|n120|n40|",
]
H = {
    "v3": "4cf8fb17bb4359c7c54efdd837c3b1ff1f039dee3952bb7f1835aaea1434d0be",
    "v2": "a7babead5ceb68e48d35dca0dc664ae18cab6e37cac0f83de11987da529cc2ef",
    "base": "0842155107e11c7205709bba9eb68778299537ab6c1c60786bccc45002fadb86",
    "orig": "1c4c94ab6fc286feddd743b38eafb5b1220f616a7a8a5375e011f5d5bf953dcd",
}
ERRADO = "SQRT(($T$146*(1-$T$146)+1.96^2/(4*$T$145^2))/$T$145)"
CERTO = "SQRT($T$146*(1-$T$146)/$T$145+1.96^2/(4*$T$145^2))"


def sha256(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def txt(z, n):
    return z.read(n).decode("utf-8", "replace")


@pytest.fixture(scope="module")
def zv4():
    assert os.path.exists(V4), "execute gerar_v4_r1299.py primeiro (RED)"
    with zipfile.ZipFile(V4) as z:
        yield z


@pytest.fixture(scope="module")
def zv3():
    with zipfile.ZipFile(V3) as z:
        yield z


def test_r01_entradas_preservadas():
    for chave, caminho in [("v3", V3), ("v2", V2), ("base", BASE), ("orig", ORIG)]:
        assert os.path.exists(caminho), caminho
        assert sha256(caminho) == H[chave], chave


def test_r02_v4_nova_integra(zv4):
    assert sha256(V4) not in H.values()
    assert zv4.testzip() is None
    assert len(zv4.namelist()) == 292
    assert PARTE_GUIA in zv4.namelist()


def test_r03_trinta_abas(zv4):
    import openpyxl
    wb = openpyxl.load_workbook(V4, read_only=True, data_only=True, keep_links=False)
    try:
        assert len(wb.sheetnames) == 30, wb.sheetnames
        assert wb.sheetnames[-1] == GUIA, wb.sheetnames[-1]
        for aba in ABAS_RNA:
            assert aba in wb.sheetnames, aba
    finally:
        wb.close()


def test_r04_todas_as_abas_documentais_no_indice(zv4):
    import openpyxl
    wb = openpyxl.load_workbook(V3, read_only=True, data_only=True, keep_links=False)
    try:
        antigas = [n for n in wb.sheetnames]
    finally:
        wb.close()
    corpo = txt(zv4, PARTE_GUIA)
    for aba in antigas:
        assert aba.replace("&", "&amp;") in corpo or aba in corpo, aba


def test_r05_passos_das_cinco_arquiteturas(zv4):
    corpo = txt(zv4, PARTE_GUIA)
    for aba in ABAS_RNA:
        assert aba in corpo, aba
    for funcao in ["PROCV", "VLOOKUP", "MAX", "SOMARPRODUTO", "SUMPRODUCT", "EXP",
                   "SOMAXMY2", "SUMXMY2", "ÍNDICE", "INDEX", "CORRESP", "MATCH",
                   "CONTAR.VAL", "COUNTA", "CONT.SES", "COUNTIFS", "SEERRO",
                   "IFERROR", "RAIZ", "SQRT", "SOMA", "SUM"]:
        assert funcao in corpo, funcao
    assert corpo.count("PASSO") >= 100, corpo.count("PASSO")


def test_r06_guia_sem_formulas(zv4):
    corpo = txt(zv4, PARTE_GUIA)
    assert "<f>" not in corpo and "<f " not in corpo
    assert "t=\"inlineStr\"" in corpo


def test_r07_wilson_corrigido(zv4, zv3):
    for parte in SHEETS_RNA:
        ant = txt(zv3, "xl/worksheets/" + parte)
        novo = txt(zv4, "xl/worksheets/" + parte)
        assert ant.count(ERRADO) == 2, parte
        assert ERRADO not in novo, parte
        assert novo.count(CERTO) == 2, parte
        for ref in ("T155", "T156"):
            cel_novo = re.search(r'<c r="%s"[^>]*>.*?</c>' % ref, novo, re.S).group()
            cel_ant = re.search(r'<c r="%s"[^>]*>.*?</c>' % ref, ant, re.S).group()
            v_novo = re.search(r"<v>([^<]*)</v>", cel_novo).group(1)
            v_ant = re.search(r"<v>([^<]*)</v>", cel_ant).group(1)
            assert v_novo == v_ant, (parte, ref, v_ant, v_novo)


def test_r08_wilson_conferencia_numerica(zv4):
    # RNA 5: p = 0.9, n = 30, z = 1.96 -> [0.7437855868, 0.9654007400]
    p, n, z = 0.9, 30, 1.96
    den = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / den
    meia = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    assert abs((centro - meia) - 0.74378558684733387) < 1e-12
    assert abs((centro + meia) - 0.96540074004028387) < 1e-12
    # forma antiga produzia os limites divergentes registrados no legado
    err = z * math.sqrt((p * (1 - p) + z * z / (4 * n * n)) / n) / den
    assert abs((centro - err) - 0.758863) < 1e-5


def test_r09_partes_inalteradas(zv3, zv4):
    permitidas = set(SHEETS_RNA) | {
        "workbook.xml", "workbook.xml.rels", "app.xml",
    }
    for nome in zv3.namelist():
        if nome.startswith("xl/worksheets/") and nome.endswith(".xml"):
            curto = nome.split("/")[-1]
            if curto in permitidas:
                continue
        if nome in ("xl/workbook.xml", "xl/_rels/workbook.xml.rels", "docProps/app.xml", "[Content_Types].xml"):
            continue
        assert zv4.read(nome) == zv3.read(nome), nome


def test_r10_registro_da_nova_aba(zv4):
    wb = txt(zv4, "xl/workbook.xml")
    assert GUIA in wb
    rels = txt(zv4, "xl/_rels/workbook.xml.rels")
    assert 'Target="worksheets/sheet30.xml"' in rels
    ct = txt(zv4, "[Content_Types].xml")
    assert 'PartName="/xl/worksheets/sheet30.xml"' in ct
    app = txt(zv4, "docProps/app.xml")
    assert "<vt:i4>30</vt:i4>" in app
    assert GUIA in app
    assert '<vt:vector size="41"' in app


def test_r11_auditoria_estrutural(zv4):
    nomes = set(zv4.namelist())
    abas = set(re.findall(r'<sheet name="([^"]+)"', txt(zv4, "xl/workbook.xml")))
    assert len(abas) == 30
    quebrados = []
    for n in nomes:
        if not n.endswith(".rels"):
            continue
        base = os.path.dirname(os.path.dirname(n))
        for m in re.finditer(r'<Relationship\b[^>]*Target="([^"]+)"[^>]*?(?:TargetMode="([^"]+)")?\s*/>', txt(zv4, n)):
            tgt, mode = m.group(1), m.group(2)
            if mode == "External" or tgt.startswith("#"):
                continue
            cand = os.path.normpath(os.path.join(base, tgt.lstrip("/"))) if not tgt.startswith("/") else tgt.lstrip("/")
            if cand not in nomes:
                quebrados.append((n, tgt))
    assert quebrados == []
    for n in nomes:
        if n.startswith("xl/") and n.endswith(".xml"):
            usos = set(re.findall(r'r:(?:id|embed|link)="(rId\d+)"', txt(zv4, n)))
            rel = os.path.join(os.path.dirname(n), "_rels", os.path.basename(n) + ".rels")
            decl = set(re.findall(r'Id="(rId\d+)"', txt(zv4, rel))) if rel in nomes else set()
            assert usos - decl == set(), n
    tabelas = {n for n in nomes if n.startswith("xl/tables/") and n.endswith(".xml")}
    assert len(tabelas) == 84
    for xml in nomes:
        if xml.endswith((".xml", ".rels")):
            assert "Tabela1922" not in txt(zv4, xml), xml


def test_r12_determinismo(zv4):
    anterior = sha256(V4)
    r = subprocess.run([sys.executable, GERADOR], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    impresso = re.search(r"SHA-256: ([0-9a-f]{64})", r.stdout)
    assert impresso and impresso.group(1) == anterior
    assert sha256(V4) == anterior


def test_r13_documentacao(zv4):
    spec = open(SPEC, encoding="utf-8").read()
    for token in ["R1299", "Wilson", "GUIA DIDATICO", "T155", "T156", "PROCV"]:
        assert token in spec, token
    if os.path.exists(REL):
        rel = open(REL, encoding="utf-8").read()
        for token in ["R1299", "Wilson", "30 abas", "reabertura"]:
            assert token in rel, token
    assert "fullCalcOnLoad" in txt(zv4, "xl/workbook.xml")


def linhas_guia():
    import openpyxl
    wb = openpyxl.load_workbook(V4, read_only=True, data_only=True, keep_links=False)
    try:
        ws = wb[GUIA]
        return [[ws.cell(row=r, column=c).value for c in range(1, 8)]
                for r in range(1, ws.max_row + 1)]
    finally:
        wb.close()


def test_r14_contexto_resolvido(zv4):
    linhas = linhas_guia()
    texto = "\n".join(str(v) for row in linhas for v in row if v is not None)
    assert "G20 = 'TEA'" in texto
    assert "G20 = '67'" not in texto
    mse = [str(row[4]) for row in linhas if row[4] and "erro quadrático médio (MSE)" in str(row[4])]
    assert len(mse) == 5, len(mse)
    for explicacao in mse:
        assert "(vazio)" not in explicacao
        assert "R16" in explicacao


def test_r15_wilson_coluna_d(zv4):
    alvo = [row for row in linhas_guia() if row[2] in ("T155", "T156")]
    assert len(alvo) == 10, len(alvo)
    correta = "RAIZ($T$146*(1-$T$146)/$T$145+1,96^2/(4*$T$145^2))"
    antiga = "($T$146*(1-$T$146)+1,96^2/(4*$T$145^2))/$T$145"
    for row in alvo:
        Formula = str(row[3])
        assert correta in Formula, (row[0], Formula[:200])
        assert antiga not in Formula, (row[0], Formula[:200])
        assert "FORMA CORRIGIDA" in Formula


def test_r16_metricas_diferenciadas(zv4):
    esperado = {
        "T151": "Sensibilidade",
        "T152": "Especificidade",
        "T153": "VPP",
        "T154": "VPN",
    }
    linhas = linhas_guia()
    for ref, nome in esperado.items():
        rows = [row for row in linhas if row[2] == ref and "IFERROR" in str(row[3])]
        assert len(rows) == 5, (ref, len(rows))
        for row in rows:
            assert nome in str(row[4]), (ref, nome, str(row[4])[:180])


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
