"""Gate SDD/TDD da SPEC-935-R1306 — comparação OpenFace/VGG19/híbrida."""
import hashlib
import csv
import json
import os
import re
import zipfile
from collections import Counter
from decimal import Decimal, InvalidOperation

import openpyxl
import pytest
from lxml import etree
from openpyxl.formula.translate import Translator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "producao_cientifica", "auditoria")
V13 = os.path.join(AUD, "Laboratorio_RNA_TEA_v13_Central_Automatico.xlsx")
V15 = os.path.join(AUD, "Laboratorio_RNA_TEA_v15_Embeddings_Completos.xlsx")
V8 = os.path.join(AUD, "Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm")
V16 = os.path.join(AUD, "Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx")
MANIFEST = os.path.join(AUD, "R1306_manifest.json")
REPORT = os.path.join(AUD, "RELATORIO_R1306.md")
PREDICTIONS = os.path.join(AUD, "R1306_predicoes_oof.csv")
DOWNLOADS = "/mnt/c/Users/marce/Downloads/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx"
SPEC = os.path.join(ROOT, "specs", "SPEC-935-R1306-v16-comparacao-openface-vgg19-hibrida.md")
NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "p": "http://schemas.openxmlformats.org/package/2006/relationships",
}
HASHES = {
    V13: "00931b5ea3676ef2b0514df587b6357a440432f3a4812004733fee4e13182b80",
    V15: "3950804408baf3109dc24bdfea22583c191f62f157a457d52e2dd88985ac500c",
    V8: "cbdcd4d1c712e024882eb64e2ff64c122167b597e8342e53a65f5d067cc94836",
}
LEGACY_SHEETS = 22
EXPECTED_FORMULAS = 8856
CENTRAL_EXTRA_FORMULAS = {"B56", "B57", "B58", "B59", "B60", "B61", "B62", "B63", "B64", "B65"}
NEW_SHEETS = {
    "V16 OpenFace", "V16 VGG19", "V16 Alinhamento", "V16 Predicoes OOF",
    "V16 Metricas", "V16 ROC OpenFace", "V16 ROC VGG19", "V16 ROC Hibrida",
    "V16 Metodo e auditoria", "V16 Relevancia",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


@pytest.fixture(scope="module")
def source_zips():
    with zipfile.ZipFile(V13) as z13, zipfile.ZipFile(V15) as z15:
        yield z13, z15


@pytest.fixture(scope="module")
def v16zip():
    assert os.path.exists(V16), "v16 ainda não foi gerada (RED esperado)"
    z = zipfile.ZipFile(V16)
    assert z.testzip() is None
    yield z
    z.close()


def _sheet_map(zf):
    workbook = etree.fromstring(zf.read("xl/workbook.xml"))
    relroot = etree.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rels = {e.get("Id"): e.get("Target") for e in relroot.findall("p:Relationship", NS)}
    result = []
    for sheet in workbook.findall(".//m:sheet", NS):
        target = rels[sheet.get("{%s}id" % NS["r"])].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        result.append((sheet.get("name"), target))
    return result


def _formula_map(zf, part):
    root = etree.fromstring(zf.read(part))
    result = {}
    shared_masters = {}
    shared_followers = []
    for cell in root.findall(".//m:c", NS):
        f = cell.find("m:f", NS)
        if f is not None:
            ref = cell.get("r")
            if f.get("t") == "shared":
                shared_index = f.get("si")
                if f.text:
                    shared_masters[shared_index] = (ref, f.text)
                    result[ref] = f.text
                else:
                    shared_followers.append((ref, shared_index))
            else:
                result[ref] = f.text or ""
    for ref, shared_index in shared_followers:
        assert shared_index in shared_masters, (ref, shared_index)
        origin, formula = shared_masters[shared_index]
        result[ref] = Translator("=" + formula, origin=origin).translate_formula(ref)[1:]
    return result


def _normalize_formula_numbers(formula):
    number = re.compile(r"(?<![A-Za-z0-9_.])(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?(?![A-Za-z0-9_.])")

    def normalize(match):
        try:
            value = Decimal(match.group(0)).normalize()
        except InvalidOperation:
            return match.group(0)
        return str(value)

    return number.sub(normalize, formula)


def _formula_count(zf, part):
    return len(_formula_map(zf, part))


def _table_refs(zf):
    refs = []
    for name in zf.namelist():
        if name.startswith("xl/tables/") and name.endswith(".xml"):
            root = etree.fromstring(zf.read(name))
            refs.append((name, root.get("ref")))
    return refs


def _worksheet_summary(zf, part):
    dimension = None
    row_count = 0
    first_row_cell_count = 0
    min_data_cells = None
    max_data_cells = None
    with zf.open(part) as stream:
        for event, elem in etree.iterparse(stream, events=("start", "end")):
            if event == "start" and elem.tag == "{%s}dimension" % NS["m"]:
                dimension = elem.get("ref")
            if event == "end" and elem.tag == "{%s}row" % NS["m"]:
                row_count += 1
                if row_count == 1:
                    first_row_cell_count = len(elem.findall("m:c", NS))
                else:
                    count = len(elem.findall("m:c", NS))
                    min_data_cells = count if min_data_cells is None else min(min_data_cells, count)
                    max_data_cells = count if max_data_cells is None else max(max_data_cells, count)
                elem.clear()
                while elem.getprevious() is not None:
                    del elem.getparent()[0]
    return dimension, row_count, first_row_cell_count, min_data_cells, max_data_cells


def test_ac01_fontes_v13_v15_v8_preservadas():
    for path, expected in HASHES.items():
        assert sha256(path) == expected


def test_ac02_v16_zip_xlsx_sem_vba(v16zip):
    assert V16.endswith(".xlsx")
    assert "xl/vbaProject.bin" not in v16zip.namelist()
    sheets = [name for name, _ in _sheet_map(v16zip)]
    assert len(sheets) == 32
    assert sheets[-10:] == list(SHEET_ORDER)


def test_ac03_formulas_legadas_identicas_e_titulo_v16(source_zips, v16zip):
    z13, _ = source_zips
    old = _sheet_map(z13)
    new = _sheet_map(v16zip)
    assert len(old) == LEGACY_SHEETS
    assert [n for n, _ in new[:LEGACY_SHEETS]] == [n for n, _ in old]
    total = 0
    for (name, part13), (_, part16) in zip(old, new[:LEGACY_SHEETS]):
        f13 = _formula_map(z13, part13)
        f16 = _formula_map(v16zip, part16)
        if name == "00 Central RNA":
            assert {addr: _normalize_formula_numbers(f16.get(addr, "")) for addr in f13} == {
                addr: _normalize_formula_numbers(formula) for addr, formula in f13.items()
            }, name
            assert set(f16) - set(f13) == CENTRAL_EXTRA_FORMULAS
        else:
            assert {addr: _normalize_formula_numbers(formula) for addr, formula in f16.items()} == {
                addr: _normalize_formula_numbers(formula) for addr, formula in f13.items()
            }, name
        total += len(f13)
    assert total == EXPECTED_FORMULAS
    workbook = openpyxl.load_workbook(V16, read_only=True, data_only=False)
    try:
        central_text = " ".join(str(c.value or "") for row in workbook["00 Central RNA"].iter_rows(max_row=12) for c in row)
        assert "v16" in central_text.lower()
        assert "v16" in str(workbook["01 Painel RNA"]["A1"].value).lower()
    finally:
        workbook.close()


def test_ac04_ac05_clean_dataset_dimensions_and_columns(v16zip):
    names = dict(_sheet_map(v16zip))
    assert "V16 OpenFace" in names and "V16 VGG19" in names
    for sheet, expected_rows, expected_cols, expected_last_col in (
        ("V16 OpenFace", 1961, 130, None),
        ("V16 VGG19", 2527, 4098, None),
    ):
        part = names[sheet]
        dim, row_count, first_row_cell_count, min_data_cells, max_data_cells = _worksheet_summary(v16zip, part)
        assert "XFD" not in dim and "1048576" not in dim
        assert row_count == expected_rows, (sheet, row_count)
        assert first_row_cell_count == expected_cols
        assert min_data_cells == expected_cols
        assert max_data_cells == expected_cols
    # New tables must be finite. The legacy v13 workbook has no tables.
    for part, ref in _table_refs(v16zip):
        if "R1306" in part or "v16" in part.lower():
            assert "XFD" not in ref and "1048576" not in ref, (part, ref)


def test_ac06_alignment_and_oof_coverage(v16zip):
    wb = openpyxl.load_workbook(V16, read_only=True, data_only=True)
    try:
        aligned = wb["V16 Alinhamento"]
        assert aligned.max_row == 2527
        status_counts = Counter(row[5] for row in aligned.iter_rows(min_row=2, values_only=True))
        assert status_counts == {"PAREADO": 1960, "VGG19_SEM_PAR": 566}
        pred = wb["V16 Predicoes OOF"]
        assert pred.max_row == 1961
        folds = Counter()
        seen = set()
        for row in pred.iter_rows(min_row=2, values_only=True):
            record_id, label, fold, *scores = row[:9]
            assert record_id and label in {"TEA", "NAO_TEA"}
            assert fold in {1, 2, 3, 4, 5}
            assert len(scores) == 6
            assert all(isinstance(x, (float, int)) and 0 <= x <= 1 for x in (scores[0], scores[2], scores[4]))
            assert scores[1] == ("TEA" if scores[0] >= 0.5 else "NAO_TEA")
            assert scores[3] == ("TEA" if scores[2] >= 0.5 else "NAO_TEA")
            assert scores[5] == ("TEA" if scores[4] >= 0.5 else "NAO_TEA")
            assert record_id not in seen
            seen.add(record_id)
            folds[fold] += 1
        assert len(seen) == 1960
        assert set(folds) == {1, 2, 3, 4, 5}
        assert sum(folds.values()) == 1960
    finally:
        wb.close()


def test_ac07_no_full_grid_table_or_worksheet(v16zip):
    for part, ref in _table_refs(v16zip):
        assert "XFD" not in ref and "1048576" not in ref, (part, ref)
    for name, part in _sheet_map(v16zip):
        if name in NEW_SHEETS:
            dim, _, _, _, _ = _worksheet_summary(v16zip, part)
            assert "XFD" not in dim and "1048576" not in dim


def test_r1308_relevance_is_formula_only_masked_and_recalculated_in_excel(v16zip):
    sheet_map = dict(_sheet_map(v16zip))
    assert "V16 Relevancia" in sheet_map
    part = sheet_map["V16 Relevancia"]
    formulas = _formula_map(v16zip, part)
    assert len(formulas) == 42420
    assert "AVERAGEIF" in formulas["F5"]
    assert "SUMPRODUCT" in formulas["I5"]
    assert 'COUNTIF($J$5:$J$4228,">"&J5)' in formulas["M5"]
    assert "RANK.EQ" not in formulas["M5"] and "_xludf" not in formulas["M5"]
    assert "'V16 Alinhamento'!$E$2:$E$2527" in formulas["I133"]
    assert '"SIM"' in formulas["I133"]
    assert "'V16 VGG19'!C$2:C$2527" in formulas["I133"]
    assert "MATCH(O3,$L$5:$L$132,0)" in formulas["P3"]
    assert "MATCH(T3,$L$133:$L$4228,0)" in formulas["U3"]
    assert "MATCH(Y3,$M$5:$M$4228,0)" in formulas["Z3"]
    root = etree.fromstring(v16zip.read(part))
    for cell in root.findall(".//m:c", NS):
        value = cell.find("m:v", NS)
        assert cell.get("t") != "e", cell.get("r")
        assert value is None or not (value.text and value.text.startswith("#")), cell.get("r")
        if re.fullmatch(r"[LM](?:[5-9]|[1-9][0-9]{1,3})", cell.get("r", "")):
            assert cell.find("m:f", NS) is not None, cell.get("r")
    workbook = etree.fromstring(v16zip.read("xl/workbook.xml"))
    calc = workbook.find("m:calcPr", NS)
    assert calc is not None
    assert calc.get("calcMode") == "auto"
    assert calc.get("fullCalcOnLoad") == "1"
    assert calc.get("forceFullCalc") == "1"


def test_ac08_ac09_config_and_methodology_manifest(v16zip):
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    assert manifest["round_id"] == "R1306"
    assert manifest["n_paired"] == 1960
    assert manifest["n_vgg_unpaired"] == 566
    assert manifest["openface_numeric_matches_to_v13"] == 250880
    assert manifest["folds"] == 5 and manifest["seed"] == 1306
    assert manifest["pca_components_per_branch"] == 64
    assert manifest["classifier"]["hidden_layer_sizes"] == [32]
    assert manifest["oof_predictions"] == 1960
    assert manifest["models"] == ["OpenFace", "VGG19", "Hibrida"]
    relevance = manifest["formula_embedding_relevance"]
    assert relevance["dimensions"] == 4224
    assert relevance["dimensions_by_modality"] == {"OpenFace": 128, "VGG19_paired": 4096}
    assert relevance["paired_sample_n"] == 1960
    assert relevance["unpaired_vgg19_preserved_but_excluded_n"] == 566
    assert relevance["formula_count"] == 42420
    assert "6,388 #NAME? rank caches" in relevance["formula_result_caches"]
    assert relevance["formula_compatibility_correction_round_id"] == "R1312"
    assert relevance["interpretation"] == "univariate association only; not conditional MLP feature importance"


def test_ac10_metrics_formulas_have_consistent_cached_results(v16zip):
    names = dict(_sheet_map(v16zip))
    assert "V16 Metricas" in names
    root = etree.fromstring(v16zip.read(names["V16 Metricas"]))
    formulas = [c for c in root.findall(".//m:c", NS) if c.find("m:f", NS) is not None]
    assert formulas
    with open(MANIFEST, encoding="utf-8") as f:
        expected = json.load(f)["metrics"]
    for cell in formulas:
        value = cell.find("m:v", NS)
        assert value is not None and value.text not in (None, ""), cell.get("r")
        coordinate = cell.get("r")
        if re.fullmatch(r"[BCD][4-9]", coordinate):
            model, metric = _metric_from_coordinate(coordinate)
            target = expected[model][metric]
        else:
            model, key = _confusion_from_coordinate(coordinate)
            target = expected[model]["confusion"][key]
        assert float(value.text) == pytest.approx(target, abs=1e-10), coordinate
    for model, sheet_name in (
        ("OpenFace", "V16 ROC OpenFace"),
        ("VGG19", "V16 ROC VGG19"),
        ("Hibrida", "V16 ROC Hibrida"),
    ):
        roc_root = etree.fromstring(v16zip.read(names[sheet_name]))
        auc_values = []
        for cell in roc_root.findall(".//m:c", NS):
            if re.fullmatch(r"F(?:[2-9]|[1-9][0-9]+)", cell.get("r")):
                value = cell.find("m:v", NS)
                if value is not None and value.text:
                    auc_values.append(float(value.text))
        assert sum(auc_values) == pytest.approx(expected[model]["roc_auc"], abs=1e-10)


def test_ac11_ac12_report_provenance_and_limits():
    report = open(REPORT, encoding="utf-8").read()
    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    assert "R1306" in report and "R1306" in manifest["round_id"]
    assert "neurônio" in report.lower() and "rede neural" in report.lower()
    assert "participante" in report.lower()
    assert "diagnóstico" in report.lower()
    assert "Solver" in report and "Excel" in report
    assert manifest["subject_group_id_available"] is False
    assert manifest["external_data_transfer"] is False
    with open(PREDICTIONS, encoding="utf-8", newline="") as stream:
        predictions = list(csv.DictReader(stream))
    assert len(predictions) == 1960
    for model in ("OpenFace", "VGG19", "Hibrida"):
        score_key = model + "_score"
        pred_key = model + "_pred"
        score = float(predictions[0][score_key])
        assert 0 <= score <= 1
        assert predictions[0][pred_key] == ("TEA" if score >= 0.5 else "NAO_TEA")


def test_ac13_download_copy_and_source_versions_preserved():
    assert os.path.exists(DOWNLOADS), "cópia em Downloads ainda não foi criada (RED)"
    assert sha256(DOWNLOADS) == sha256(V16)
    for path, expected in HASHES.items():
        assert sha256(path) == expected


def test_ac14_spec_records_scope_and_limits():
    text = open(SPEC, encoding="utf-8").read()
    assert "R1306" in text
    assert "250.880" in text
    assert "566" in text
    assert "A1:XFD1048576" in text
    assert "não sustenta generalização" in text


def test_ac15_ac16_central_unica_rota_comando_modelo_registro_e_metricas(v16zip):
    workbook = openpyxl.load_workbook(V16, read_only=False, data_only=False)
    data = openpyxl.load_workbook(V16, read_only=True, data_only=True)
    try:
        central = workbook["00 Central RNA"]
        assert central["B4"].value == "TREINAR"
        assert central["B6"].value == 1
        assert central["B55"].value == "Hibrida"
        validations = {
            str(validation.sqref): str(validation.formula1)
            for validation in central.data_validations.dataValidation
        }
        assert '"TREINAR,CLASSIFICAR,RESET"' in validations["B4"]
        assert '"OpenFace,VGG19,Hibrida"' in validations["B55"]
        formulas = _formula_map(v16zip, dict(_sheet_map(v16zip))["00 Central RNA"])
        with zipfile.ZipFile(V13) as source:
            legacy_part = dict(_sheet_map(source))["00 Central RNA"]
            legacy_formulas = _formula_map(source, legacy_part)
        assert set(formulas) - set(legacy_formulas) == CENTRAL_EXTRA_FORMULAS
        assert formulas["B56"] == "B4"
        assert '"RESET"' in formulas["B57"] and '"Hibrida"' in formulas["B57"]
        assert '"RESET"' in formulas["B58"] and "1960" in formulas["B58"]
        assert '"CLASSIFICAR"' in formulas["B60"]
        for ref in ("B60", "B61"):
            assert "V16 Predicoes OOF" in formulas[ref], ref
        assert "1-B61" in formulas["B62"]
        assert "MOD" in formulas["B60"] and "997" in formulas["B60"]
        assert "D20" in formulas["B60"].replace("$", "") and "MOD" in formulas["B61"]
        for ref in ("B63", "B64", "B65"):
            assert "V16 Metricas" in formulas[ref], ref
        assert "VGG19" in formulas["B63"] and "!C4" in formulas["B63"]
        assert "!D4" in formulas["B63"] and "!C8" in formulas["B64"]
        assert "!C9" in formulas["B65"]
        central_text = " ".join(str(cell.value or "") for row in central.iter_rows(min_row=54, max_row=68) for cell in row)
        assert "executar_central_v16_r1306.py" in central_text
        assert "não inicia" in central_text.lower() or "não executa" in central_text.lower()
        assert "OOF" in central_text
        values = data["00 Central RNA"]
        manifest = json.load(open(MANIFEST, encoding="utf-8"))
        assert values["B57"].value == "Hibrida"
        assert values["B58"].value == 1
        assert values["B63"].value == pytest.approx(manifest["metrics"]["Hibrida"]["accuracy"])
        assert values["B64"].value == pytest.approx(manifest["metrics"]["Hibrida"]["f1"])
        assert values["B65"].value == pytest.approx(manifest["metrics"]["Hibrida"]["roc_auc"])
        assert manifest["central_integration"]["command_cell"] == "00 Central RNA!B4"
        assert manifest["central_integration"]["oof_index_mapping"] == "MOD((B6-1)*997+D20,1960)+1"
        assert manifest["central_integration"]["excel_launches_python"] is False
        assert manifest["central_integration"]["reset_effective_defaults"] == {"model": "Hibrida", "record": 1}
    finally:
        workbook.close()
        data.close()


def test_ac17_ac18_guia_autodidata_explica_comparacao_reset_e_limites(v16zip):
    workbook = openpyxl.load_workbook(V16, read_only=True, data_only=True)
    try:
        guide = workbook["00 Guia autodidata"]
        text = " ".join(str(cell.value or "") for row in guide.iter_rows(min_row=83) for cell in row)
        required = (
            "VGG19", "OpenFace", "Híbrida", "OOF", "RESET", "PCA",
            "fold", "F1", "ROC-AUC", "participante", "diagnóstico",
            "executar_central_v16_r1306.py", "Exercício", "V16 Relevancia",
            "ponto-bisserial", "univariada",
        )
        for term in required:
            assert term.lower() in text.lower(), term
        assert "B4" in text and "B55" in text and "B6" in text
    finally:
        workbook.close()


def _metric_from_coordinate(coordinate):
    # B:C:D correspondem a OpenFace, VGG19 e Hibrida; linhas 4:9 são métricas.
    match = re.fullmatch(r"([BCD])(\d+)", coordinate)
    assert match, coordinate
    models = {"B": "OpenFace", "C": "VGG19", "D": "Hibrida"}
    metrics = {
        "4": "accuracy", "5": "precision", "6": "recall",
        "7": "specificity", "8": "f1", "9": "roc_auc",
    }
    assert match.group(2) in metrics
    return models[match.group(1)], metrics[match.group(2)]


def _confusion_from_coordinate(coordinate):
    mapping = {
        "B14": ("OpenFace", "tn"), "C14": ("OpenFace", "fp"),
        "B15": ("OpenFace", "fn"), "C15": ("OpenFace", "tp"),
        "F14": ("VGG19", "tn"), "G14": ("VGG19", "fp"),
        "F15": ("VGG19", "fn"), "G15": ("VGG19", "tp"),
        "J14": ("Hibrida", "tn"), "K14": ("Hibrida", "fp"),
        "J15": ("Hibrida", "fn"), "K15": ("Hibrida", "tp"),
    }
    assert coordinate in mapping, coordinate
    return mapping[coordinate]


SHEET_ORDER = (
    "V16 OpenFace", "V16 VGG19", "V16 Alinhamento", "V16 Predicoes OOF",
    "V16 Metricas", "V16 ROC OpenFace", "V16 ROC VGG19",
    "V16 ROC Hibrida", "V16 Metodo e auditoria", "V16 Relevancia",
)
