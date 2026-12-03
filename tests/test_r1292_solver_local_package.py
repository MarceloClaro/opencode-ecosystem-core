"""Gate SDD/TDD do pacote R1292 (Solver local auditavel).

Uso: .venv/bin/python -m pytest tests/test_r1292_solver_local_package.py -q
  ou: .venv/bin/python tests/test_r1292_solver_local_package.py

Os logs sinteticos desta fixture NAO sao dados cientificos: servem apenas para
verificar o parser, o hash canonico e o ranking do verificador.
"""
import hashlib
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACOTE = os.path.join(ROOT, "producao_cientifica", "auditoria", "solver_local")
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1292-pacote-execucao-solver-local-rna-tea.md")
BAS = os.path.join(PACOTE, "SOLVER_AUDITORIA.bas")
INSTR = os.path.join(PACOTE, "INSTRUCOES_SOLVER_LOCAL.md")
VERIFICADOR = os.path.join(PACOTE, "verificar_log_solver.py")
WORKBOOK = os.path.join(ROOT, "producao_cientifica", "auditoria",
                        "Redes_Neurais_TEA_Dataset_VBA_corrigido.xlsm")
HASH_AUDITADO = "5dbc6e85cf0312007db88f21b1930403d95013f66844b333e1d35e1239b985cb"

sys.path.insert(0, PACOTE)
import verificar_log_solver as vlog  # noqa: E402

ABAS = vlog.ABAS_ESPERADAS


def _bas():
    with open(BAS, encoding="utf-8") as fh:
        return fh.read()


def _instr():
    with open(INSTR, encoding="utf-8") as fh:
        return fh.read()


def _spec():
    with open(SPEC, encoding="utf-8") as fh:
        return fh.read()


def _linha_sintetica(aba, acc, semente=0):
    # 15 TEA + 15 NAO_TEA; erros = (1-acc)*30 distribuidos entre FN e FP.
    erros = int(round((1.0 - acc) * 30))
    fn = min(1, erros)
    fp = erros - fn
    tp, tn = 15 - fn, 15 - fp
    pesos = [format((semente + i) * 0.001, ".17g") for i in range(35)]
    return [
        "2026-11-22T12:00:00", "16.0", "12345", "Windows", "instalado;versao=1.0",
        "copia.xlsm", "C:\\tmp\\copia.xlsm", aba, "Solver status=0 seed=1", "1",
        "0.5", "0.1", "30", str(tp), str(tn), str(fp), str(fn), format((tp + tn) / 30, ".17g"),
        "30", str(tp), str(tn), str(fp), str(fn), format((tp + tn) / 30, ".17g"),
        format(tp / (tp + fn), ".17g"), format(tn / (tn + fp), ".17g"),
        ",".join(pesos), ",".join(pesos), "fixture sintetica",
    ]


def _escrever_log(tmp_path, accs=None):
    accs = accs or [0.5, 0.6, 0.7, 0.8, 0.9]
    linhas = [vlog.CABECALHO]
    for i, aba in enumerate(ABAS):
        linhas.append(_linha_sintetica(aba, accs[i], semente=i))
    caminho = tmp_path / "solver_log_sintetico.tsv"
    with open(caminho, "w", encoding="utf-8", newline="") as fh:
        import csv
        csv.writer(fh, delimiter="\t").writerows(linhas)
    return str(caminho)


def test_l01_spec_declara_limitacao():
    txt = _spec()
    assert "WSL2/Linux" in txt and "SOLVER1" in txt
    assert "Nenhum resultado numérico" in txt


def test_l02_chama_solver1_sem_redefinir():
    txt = _bas()
    assert 'Application.Run "\'" & wb.Name & "\'!SOLVER1"' in txt
    # Nao pode haver uma DEFINICAO de SOLVER1; ocorrencia em texto de deteccao e permitida.
    assert re.search(r"^Sub\s+SOLVER1\s*\(", txt, re.M | re.I) is None


def test_l03_paridade_com_modulo3():
    # Os parametros pertencem ao Módulo3 do workbook; a macro apenas o invoca.
    from oletools.olevba import VBA_Parser
    vp = VBA_Parser(WORKBOOK)
    codigo = {stream: text for _, stream, _, text in vp.extract_macros()}
    m3 = codigo.get("VBA/Módulo3", "")
    for trecho in ['SetCell:="$R$16"', "MaxMinVal:=2", "Engine:=1",
                   "RandomSeed:=1", "SolverSolve(UserFinish:=True)"]:
        assert trecho in m3, trecho
    # O .bas documenta explicitamente quais parametros serao usados.
    assert "SetCell=$R$16" in _bas()


def test_l04_cinco_abas_e_35_pesos():
    txt = _bas()
    for aba in ABAS:
        assert aba in txt
    for bloco in ["$W$19:$AA$19", "$W$22:$AA$22", "$W$25:$AA$25", "$W$28:$AA$28",
                  "$AE$19:$AI$19", "$AE$22:$AI$22", "$AE$25:$AI$25"]:
        assert bloco in txt
    assert "1 To 35" in txt


def test_l05_metadados_de_execucao():
    txt = _bas()
    for campo in ["Application.Version", "Application.Build", "Application.OperatingSystem",
                  "VersaoSolver()", "solver_status_raw", "timestamp_iso"]:
        assert campo in txt


def test_l06_cabecalho_estavel_e_sanitizacao():
    txt = _bas()
    for campo in ["timestamp_iso", "pesos_antes_35", "pesos_depois_35", "solver_status_raw"]:
        assert campo in txt
    assert "Function Sanitiza" in txt
    assert "vbTab" in txt


def test_l07_instrucoes_exigem_copia_e_devolucao_do_log():
    txt = _instr()
    assert "cópia" in txt and "AUDITAR_SOLVER_TODAS_ABAS" in txt
    assert "Devolva apenas o `.tsv`" in txt


def test_l08_instrucoes_alertam_limite():
    txt = _instr()
    assert "não é validade diagnóstica" in txt.lower() or "Nao e validade diagnostica" in txt
    assert "in-sample" in txt


def test_l09_log_sintetico_valido_e_deterministico(tmp_path):
    caminho = _escrever_log(tmp_path)
    a = vlog.analysis(caminho)
    b = vlog.analysis(caminho)
    assert a["valido"] and b["valido"]
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert a["erros"] == []


def test_l10_log_invalido_e_rejeitado(tmp_path):
    caminho = _escrever_log(tmp_path)
    with open(caminho, encoding="utf-8") as fh:
        linhas = fh.read().splitlines()
    celulas = linhas[1].split("\t")
    celulas[vlog.CABECALHO.index("n_depois")] = "29"
    linhas[1] = "\t".join(celulas)
    with open(caminho, "w", encoding="utf-8") as fh:
        fh.write("\n".join(linhas) + "\n")
    resultado = vlog.analysis(caminho)
    assert not resultado["valido"]
    assert any("n_depois" in e for e in resultado["erros"])


def test_l11_hash_dos_pesos_e_ranking(tmp_path):
    resultado = vlog.analysis(_escrever_log(tmp_path, [0.5, 0.6, 0.7, 0.8, 0.9333]))
    assert resultado["maior_acuracia_observada"]["sheet"] == ABAS[4]
    posicoes = [r["posicao"] for r in resultado["ranking_por_acuracia_observada"]]
    assert posicoes == [1, 2, 3, 4, 5]
    for aba in resultado["abas"]:
        assert len(aba["sha256_pesos_depois"]) == 64
        assert len(aba["sha256_pesos_antes"]) == 64
    assert any("in-sample" in l for l in resultado["limites"])


def test_l12_workbook_auditado_inalterado():
    with open(WORKBOOK, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == HASH_AUDITADO


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
