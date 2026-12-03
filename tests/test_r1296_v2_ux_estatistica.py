"""Gate SDD/TDD da v2 auditável do workbook RNA/TEA (R1296).

Uso: .venv/bin/python -m pytest tests/test_r1296_v2_ux_estatistica.py -q

Nenhum número aqui é alegação de desempenho validado: toda estatística é
exploratória, calculada sobre CACHE ORIGINAL e in-sample.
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
SAIDA = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO_v2.xlsm")
BASE = os.path.join(AUD, "Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm")
ORIGINAL = os.path.join(ROOT, "producao_cientifica", "Redes Neurais - TEA Dataset VBA.xlsm")
PRE = os.path.join(AUD, "backup", "Redes_Neurais_TEA_Dataset_VBA_corrigido.pre_r1291.xlsm")
POS = os.path.join(AUD, "backup", "Redes_Neurais_TEA_Dataset_VBA_corrigido.pos_solver_c416edaf.xlsm")
GERADOR = os.path.join(AUD, "gerar_v2_r1296.py")
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1296-melhoria-ux-estatistica-hyperlinks-rna-tea.md")
GATE1293 = os.path.join(HERE, "test_r1293_reconstrucao_resumo_botao.py")

H = {
    "original": "1c4c94ab6fc286feddd743b38eafb5b1220f616a7a8a5375e011f5d5bf953dcd",
    "pre": "3320701be3003f2a797430984a4768f837b8622d1a6534452205c9ae027bb475",
    "pos": "c416edaf67862370fdda33f493982ae44cf191b8038624663d76964c690e9639",
    "base": "0842155107e11c7205709bba9eb68778299537ab6c1c60786bccc45002fadb86",
}

ABAS_NOVAS = ["GUIA RAPIDO | UX", "DADOS | CACHE 150", "ESTATISTICA | DIAGNOSTICO"]
FRAG_ANTIGA = "Rede Neural |n79|n119|n33|n89|"
FRAG_CAIXA = "1. Introdução"
ALVO_REMAP = "EXPERIMENTOS | RESUMO"
ALVO_CAIXA = "1. INTRODUÇÃO"


def sha256(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def ztext(z, n):
    return z.read(n).decode("utf-8", "replace")


@pytest.fixture(scope="module")
def zv():
    assert os.path.exists(SAIDA), "execute gerar_v2_r1296.py primeiro (RED)"
    with zipfile.ZipFile(SAIDA) as z:
        yield z


def test_v01_entradas_preservadas():
    for caminho, chave in [(ORIGINAL, "original"), (PRE, "pre"), (POS, "pos"), (BASE, "base")]:
        assert sha256(caminho) == H[chave], chave


def test_v02_saida_nova_e_zip_integro(zv):
    assert os.path.exists(SAIDA)
    assert sha256(SAIDA) not in H.values()
    assert zv.testzip() is None


def test_v03_hyperlinks_remapeados(zv):
    rels = [n for n in zv.namelist() if re.match(r"xl/drawings/_rels/drawing\d+\.xml\.rels$", n)]
    alvos = []
    for n in rels:
        for tag in re.findall(r"<Relationship\b[^>]*/>", ztext(zv, n)):
            m = re.search(r'Target="#\'([^\']+)\'!([A-Z]+\d+)"', tag)
            if m:
                alvos.append((m.group(1), m.group(2)))
    assert sum(1 for a, _ in alvos if a == FRAG_ANTIGA) == 0
    assert sum(1 for a, _ in alvos if a == FRAG_CAIXA) == 0
    with zipfile.ZipFile(BASE) as zb:
        base_alvos = []
        for n in zb.namelist():
            if re.match(r"xl/drawings/_rels/drawing\d+\.xml\.rels$", n):
                for tag in re.findall(r"<Relationship\b[^>]*/>", ztext(zb, n)):
                    m = re.search(r'Target="#\'([^\']+)\'!([A-Z]+\d+)"', tag)
                    if m:
                        base_alvos.append(m.group(1))
    # ja existiam atalhos validos para RESUMO; o incremento e exatamente 15.
    assert sum(1 for a in alvos if a[0] == ALVO_REMAP) - \
        sum(1 for a in base_alvos if a == ALVO_REMAP) == 15
    assert sum(1 for a in alvos if a[0] == ALVO_CAIXA) - \
        sum(1 for a in base_alvos if a == ALVO_CAIXA) == 2
    wb = ztext(zv, "xl/workbook.xml")
    nomes = set(re.findall(r'<sheet name="([^"]+)"', wb))
    for aba, _ in alvos:
        assert aba in nomes, "hyperlink para aba inexistente: %r" % aba


def test_v05_29_planilhas_e_botao_unico(zv):
    wb = ztext(zv, "xl/workbook.xml")
    nomes = re.findall(r'<sheet name="([^"]+)"', wb)
    assert len(nomes) == 29, nomes
    for aba in ABAS_NOVAS:
        assert aba in nomes, aba
    d = ztext(zv, "xl/drawings/drawing15.xml")
    assert d.count('macro="EXECUTAR_TUDO"') == 1
    assert hashlib.sha256(zv.read("xl/vbaProject.bin")).digest() == \
        hashlib.sha256(zipfile.ZipFile(BASE).read("xl/vbaProject.bin")).digest()


def test_v06_dados_150_observacoes(zv):
    import openpyxl
    wb = openpyxl.load_workbook(SAIDA, read_only=True, data_only=True)
    try:
        ws = wb["DADOS | CACHE 150"]
        assert ws.max_row >= 151
        cab = [ws.cell(row=1, column=c).value for c in range(1, 9)]
        assert cab[:5] == ["Rede", "Indice", "Rotulo_D", "Predicao_R", "Acerto"]
        contagem = {}
        acertos = 0
        for r in range(2, 152):
            rede = ws.cell(row=r, column=1).value
            acerto = ws.cell(row=r, column=5).value
            assert rede is not None and acerto in (0, 1)
            contagem[rede] = contagem.get(rede, 0) + 1
            acertos += acerto
            assert isinstance(ws.cell(row=r, column=6).value, (int, float))
        assert len(contagem) == 5 and set(contagem.values()) == {30}
        assert 0 < acertos < 150
    finally:
        wb.close()


def test_v07_estatistica_calculada(zv):
    import math
    import openpyxl
    wb = openpyxl.load_workbook(SAIDA, read_only=True, data_only=True)
    try:
        ws = wb["ESTATISTICA | DIAGNOSTICO"]
        rotulos = [ws.cell(row=r, column=1).value for r in range(1, ws.max_row + 1)]
        for token in ["METRICAS POR ARQUITETURA", "ANOVA F", "Levene W", "Kruskal H",
                      "Qui-quadrado X2", "CORRELACOES", "ONDA 3 - IC TEXTUAL",
                      "METODO E LIMITES"]:
            assert any(token in str(x) for x in rotulos if x is not None), token
        # valores numericos finitos nas linhas de teste global
        for r in range(1, ws.max_row + 1):
            if str(ws.cell(row=r, column=1).value or "") in {
                    "ANOVA F", "Levene W", "Kruskal H", "Qui-quadrado X2", "eta2"}:
                for c in range(2, 6):
                    v = ws.cell(row=r, column=c).value
                    if isinstance(v, (int, float)):
                        assert math.isfinite(v), (r, c, v)
        # ICs por arquitetura: 5 linhas com limites ordenados
        inicio = next(i + 1 for i, x in enumerate(rotulos) if x == "Rede") + 1
        for r in range(inicio, inicio + 5):
            acc = ws.cell(row=r, column=7).value
            lo = ws.cell(row=r, column=8).value
            hi = ws.cell(row=r, column=9).value
            assert 0 < lo <= acc <= hi < 1, (r, acc, lo, hi)
    finally:
        wb.close()


def test_v08_onda3_registrada(zv):
    import openpyxl
    wb = openpyxl.load_workbook(SAIDA, read_only=True, data_only=True)
    try:
        ws = wb["AUDITORIA_M7"]
        antes = str(ws["A25"].value)
        assert "ONDA 3 (R1296)" in antes
        assert "0,758863; 0,950323" in antes, "historico da formula antiga apagado"
        texto = "\n".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
        assert "autorizada" in texto.lower()
        assert "divergencia" in texto.lower()
    finally:
        wb.close()


def test_v09_ux_didatica(zv):
    import openpyxl
    wb = openpyxl.load_workbook(SAIDA, read_only=True, data_only=True)
    try:
        ws = wb["GUIA RAPIDO | UX"]
        texto = "\n".join(str(c.value) for row in ws.iter_rows() for c in row if c.value).lower()
        for token in ["passo 1", "passo 2", "passo 3", "como ler", "onde esta",
                      "nao e resultado validado", "experimentos", "solver"]:
            assert token in texto, token
        assert "60 imagens" not in texto
        assert "1960" not in texto
    finally:
        wb.close()


def test_v10_sem_imagens_e_sem_overclaim(zv):
    with zipfile.ZipFile(BASE) as zb:
        midias_base = {n for n in zb.namelist() if n.startswith("xl/media/")}
    midias_v2 = {n for n in zv.namelist() if n.startswith("xl/media/")}
    assert midias_v2 == midias_base
    for n in zv.namelist():
        if n.endswith((".xml", ".rels")):
            t = ztext(zv, n).lower()
            for frase in ["acuracia validada", "desempenho comprovado",
                          "validade diagnostica comprovada", "qualis a1"]:
                assert frase not in t, (n, frase)


def test_v11_determinismo():
    anterior = sha256(SAIDA)
    r = subprocess.run([sys.executable, GERADOR], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    imppresso = re.search(r"SHA-256: ([0-9a-f]{64})", r.stdout)
    assert imppresso, r.stdout
    assert imppresso.group(1) == anterior
    assert sha256(SAIDA) == anterior


def test_v12_gate_r1293_preservado():
    r = subprocess.run([sys.executable, GATE1293], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "13 passed" in r.stdout, r.stdout


def test_v13_spec_coberta():
    with open(SPEC, encoding="utf-8") as fh:
        txt = fh.read()
    for token in ["R1296", "ANOVA", "Onda 3", "17", "imagens"]:
        assert token in txt, token


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
