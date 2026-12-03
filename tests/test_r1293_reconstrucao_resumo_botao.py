"""Gate SDD/TDD da reconstrução de EXPERIMENTOS | RESUMO e botão único (R1293).

Uso: .venv/bin/python -m pytest tests/test_r1293_reconstrucao_resumo_botao.py -q
  ou: .venv/bin/python tests/test_r1293_reconstrucao_resumo_botao.py

Nenhum número de desempenho é validado aqui: as métricas na aba refeita são
CACHE ORIGINAL diagnosticado, explicitamente rotulado como não validado.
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
BK = os.path.join(AUD, "backup")
PACOTE = os.path.join(AUD, "solver_local")
SAIDA = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm")
PRE = os.path.join(BK, "Redes_Neurais_TEA_Dataset_VBA_corrigido.pre_r1291.xlsm")
POS = os.path.join(BK, "Redes_Neurais_TEA_Dataset_VBA_corrigido.pos_solver_c416edaf.xlsm")
ORIGINAL = os.path.join(ROOT, "producao_cientifica", "Redes Neurais - TEA Dataset VBA.xlsm")
GERADOR = os.path.join(AUD, "reconstruir_resumo_botao.py")
MODULO = os.path.join(PACOTE, "MODULO_BOTAO_UNICO.bas")
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1293-reconstruir-resumo-botao-unico-rna-tea.md")

H = {
    "original": "1c4c94ab6fc286feddd743b38eafb5b1220f616a7a8a5375e011f5d5bf953dcd",
    "pre": "3320701be3003f2a797430984a4768f837b8622d1a6534452205c9ae027bb475",
    "pos": "c416edaf67862370fdda33f493982ae44cf191b8038624663d76964c690e9639",
}

ABAS = [
    "Rede Neural |n120|n40|n116|n86",
    "Rede Neural |n120|n40|n116|n50",
    "Rede Neural |n119|n72|n1|n73",
    "Rede Neural |n120|n40|n119|n72",
    "Rede Neural |n19|n99|n120|n40|",
]


def sha256(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def ztext(z, n):
    return z.read(n).decode("utf-8")


@pytest.fixture(scope="module")
def zs():
    assert os.path.exists(SAIDA), "execute reconstruir_resumo_botao.py primeiro"
    with zipfile.ZipFile(SAIDA) as z:
        yield z


@pytest.fixture(scope="module")
def zpre():
    with zipfile.ZipFile(PRE) as z:
        yield z


def test_r01_entradas_preservadas():
    assert sha256(ORIGINAL) == H["original"]
    assert sha256(PRE) == H["pre"]
    assert sha256(POS) == H["pos"]


def test_r02_saida_nova_e_distinta():
    assert os.path.exists(SAIDA)
    h = sha256(SAIDA)
    assert h not in H.values()
    assert re.fullmatch(r"[0-9a-f]{64}", h)


def test_r03_zip_integro(zs, zpre):
    assert zs.testzip() is None
    removidas = {"xl/tables/table%d.xml" % i for i in range(1, 21)}
    esperadas = (set(zpre.namelist()) - removidas) | {"xl/worksheets/sheet26.xml"}
    assert set(zs.namelist()) == esperadas


def test_r04_26_planilhas(zs):
    wb = ztext(zs, "xl/workbook.xml")
    nomes = re.findall(r'<sheet name="([^"]+)"', wb)
    assert len(nomes) == 26, nomes
    for aba in ["AUDITORIA_M7", "EXPERIMENTOS | RESUMO"] + ABAS:
        assert aba in nomes, aba
    assert "xl/worksheets/sheet26.xml" in zs.namelist()


def test_r05_ondas_1_2_reaplicadas(zs):
    # K20 corrigido nas 5 abas de rede; AG35/AH35 sem escala /100.
    wb = ztext(zs, "xl/workbook.xml")
    rels = ztext(zs, "xl/_rels/workbook.xml.rels")
    relmap = dict(re.findall(r'<Relationship Id="([^"]+)"[^>]*Target="([^"]+)"', rels))
    folhas = dict((n, relmap[rid].replace("worksheets/", "xl/worksheets/"))
                  for n, rid in re.findall(r'<sheet name="([^"]+)"[^>]*r:id="([^"]+)"', wb))
    for aba in ABAS:
        s = ztext(zs, folhas[aba])
        k20 = re.search(r'<c r="K20"[^>]*>.*?</c>', s, re.S).group()
        assert "MAX(-0.1*" in k20, aba
        ag = re.search(r'<c r="AG35"[^>]*>.*?</c>', s, re.S).group()
        assert ">R16<" in ag, aba
    ss = ztext(zs, "xl/sharedStrings.xml")
    assert "1 - EQM (nao acuracia)" in ss
    assert "Números de Imagens Embbeding teste =   </t></r><r><rPr><b/><sz val=\"10\"/><color rgb=\"FFFFFF00\"/><rFont val=\"Calibri\"/><family val=\"2\"/><scheme val=\"minor\"/></rPr><t xml:space=\"preserve\"> 30" in ss
    assert "xl/calcChain.xml" not in zs.namelist()
    assert 'fullCalcOnLoad="1"' in wb


def test_r06_resumo_refeito_sem_numeros_problematicos(zs):
    s = ztext(zs, "xl/worksheets/sheet15.xml")
    assert "EXPERIMENTOS | RESUMO (reconstruido - R1293)" in s
    assert "60 imagens" not in s.lower()
    assert "1960 imagens" not in s.lower()
    assert "1960" not in s
    assert "CACHE ORIGINAL" in s
    assert "validacao externa" in s.lower()
    # Nove células de dados: 5 redes + 1 cabeçalho + notas.
    for i in range(7, 12):
        assert 'r="A%d"' % i in s
    d = ztext(zs, "xl/drawings/drawing15.xml")
    assert "COM 30 IMAGENS" in d
    assert "COM 60 IMAGENS" not in d


def test_r07_botao_unico_com_macro(zs):
    d = ztext(zs, "xl/drawings/drawing15.xml")
    assert 'macro="EXECUTAR_TUDO"' in d
    assert "Botao Executar Tudo" in d
    assert "EXECUTAR TODOS OS SOLVERS" in d
    assert d.count('macro="EXECUTAR_TUDO"') == 1
    rels = ztext(zs, "xl/worksheets/_rels/sheet15.xml.rels")
    assert "drawing15.xml" in rels


def test_r08_modulo_botao_ordem_fixa():
    with open(MODULO, encoding="utf-8") as fh:
        bas = fh.read()
    assert "Public Sub EXECUTAR_TUDO()" in bas
    assert 'Application.Run "\'" & ThisWorkbook.Name & "\'!SOLVER1"' in bas
    posicoes = [bas.index(a) for a in ABAS]
    assert posicoes == sorted(posicoes), "ordem das abas divergente"
    assert 'Worksheets("EXPERIMENTOS | RESUMO").Activate' in bas
    assert re.search(r"^Sub\s+SOLVER1\s*\(", bas, re.M | re.I) is None
    assert "nao e validade diagnostica" in bas.lower()


def test_r09_recursos_preservados(zs, zpre):
    def contar(z, prefixo):
        return len([n for n in z.namelist() if n.startswith(prefixo)])
    for prefixo, minimo in [("xl/charts/", 36), ("xl/drawings/", 55),
                            ("xl/media/", 22)]:
        assert contar(zs, prefixo) == contar(zpre, prefixo) >= minimo, prefixo
    vba_novo = zs.read("xl/vbaProject.bin")
    vba_pre = zpre.read("xl/vbaProject.bin")
    assert hashlib.sha256(vba_novo).hexdigest() == hashlib.sha256(vba_pre).hexdigest()


def test_r09b_sem_tabelas_orfas(zs, zpre):
    # Excel repara o pacote e remove registros quando ha tabelas sem relationship.
    # A aba refeita nao usa mais table1..table20: elas devem sair do pacote.
    def orfas(z):
        referenciadas = set()
        for n in z.namelist():
            if re.match(r"xl/worksheets/_rels/sheet\d+\.xml\.rels$", n):
                txt = z.read(n).decode("utf-8", "replace")
                referenciadas |= set(re.findall(r"Target=\"\.\./tables/(table\d+\.xml)\"", txt))
        todas = set(os.path.basename(n) for n in z.namelist()
                    if re.match(r"xl/tables/table\d+\.xml$", n))
        return todas - referenciadas, todas

    orfas_pre, todas_pre = orfas(zpre)
    orfas_novas, todas_novas = orfas(zs)
    assert orfas_pre == set(), "base inesperada com orfas"
    assert orfas_novas == set(), "tabelas orfas: %s" % sorted(orfa_novas)
    assert todas_novas == todas_pre - {"table%d.xml" % i for i in range(1, 21)}
    ct = ztext(zs, "[Content_Types].xml")
    for i in range(1, 21):
        assert '/xl/tables/table%d.xml' % i not in ct


def test_r10_openpyxl_le_aba_refeita(zs):
    import openpyxl
    wb = openpyxl.load_workbook(SAIDA, read_only=True, data_only=True)
    try:
        assert len(wb.sheetnames) == 26
        ws = wb["EXPERIMENTOS | RESUMO"]
        assert ws["A1"].value.startswith("EXPERIMENTOS | RESUMO")
        assert ws["A7"].value == "RNA 1"
        assert ws["A11"].value == "RNA 5"
        assert 0.0 < float(ws["H7"].value) <= 1.0
        wb["AUDITORIA_M7"]
    finally:
        wb.close()


def test_r11_determinismo():
    # O gerador grava sempre no mesmo destino. Guardamos o hash atual, executamos
    # novamente e exigimos que o hash impresso e o hash do arquivo coincidam.
    hash_anterior = sha256(SAIDA)
    r = subprocess.run([sys.executable, GERADOR], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    hash_impresso = re.search(r"SHA-256: ([0-9a-f]{64})", r.stdout).group(1)
    assert hash_impresso == hash_anterior
    assert sha256(SAIDA) == hash_anterior


def test_r12_spec_e_gate_cobertos():
    with open(SPEC, encoding="utf-8") as fh:
        txt = fh.read()
    for token in ["R1293", "EXECUTAR_TUDO", "EXPERIMENTOS | RESUMO", "c416edaf"]:
        assert token in txt
    assert "confiança" not in txt.lower() or "promoção" in txt.lower()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
