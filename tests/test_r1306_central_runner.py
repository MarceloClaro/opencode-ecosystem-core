"""TDD do runner local acionado pelos mesmos controles da central v16."""
import csv
import os
import sys
import zipfile

import openpyxl
import pytest
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "producao_cientifica", "auditoria")
if AUD not in sys.path:
    sys.path.insert(0, AUD)

from executar_central_v16_r1306 import (
    central_oof_index,
    classify_stored_oof,
    dispatch,
    read_central_controls,
    pipeline,
)


def _write_controls(path, command="CLASSIFICAR", model="VGG19", record=2, profile="PADRAO", default_seed=1305, custom_seed=999):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "00 Central RNA"
    ws["B4"] = command
    ws["B5"] = profile
    ws["B6"] = record
    ws["B20"] = default_seed
    ws["C20"] = custom_seed
    ws["B55"] = model
    wb.save(path)
    wb.close()


def _write_predictions(path):
    rows = [
        ["record_id", "class", "fold", "OpenFace_score", "OpenFace_pred", "VGG19_score", "VGG19_pred", "Hibrida_score", "Hibrida_pred"],
        ["opaque-a", "TEA", 1, 0.7, "TEA", 0.8, "TEA", 0.9, "TEA"],
        ["opaque-b", "NAO_TEA", 3, 0.2, "NAO_TEA", 0.4, "NAO_TEA", 0.3, "NAO_TEA"],
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def test_reads_single_central_command_model_and_record(tmp_path):
    workbook = tmp_path / "controls.xlsx"
    _write_controls(workbook, "CLASSIFICAR", "VGG19", 2)
    controls = read_central_controls(str(workbook))
    assert {key: controls[key] for key in ("command", "model", "record", "profile", "default_seed", "custom_seed", "seed")} == {
        "command": "CLASSIFICAR", "model": "VGG19", "record": 2,
        "profile": "PADRAO", "default_seed": 1305,
        "custom_seed": 999, "seed": 1305,
    }
    assert controls["legacy_inputs"]["B20"] == 1305
    assert controls["legacy_inputs"]["C20"] == 999


def test_maps_partitioned_central_record_to_oof_source_order():
    assert central_oof_index(1, 1305) == 1306
    assert central_oof_index(2, 1305) == 343
    assert central_oof_index(1, 0) == 1


def test_custom_profile_uses_custom_seed_and_reset_uses_default_seed(tmp_path):
    workbook = tmp_path / "controls.xlsx"
    _write_controls(workbook, "CLASSIFICAR", "VGG19", 2, "PERSONALIZADO", 1305, 42)
    assert read_central_controls(str(workbook))["seed"] == 42
    _write_controls(workbook, "RESET", "VGG19", 2, "PERSONALIZADO", 1305, 42)
    controls = read_central_controls(str(workbook))
    assert controls["seed"] == 1305
    assert dispatch(controls, str(workbook), "not-used")["effective_oof_record"] == 1306


def test_classify_returns_oof_result_without_raw_identifier(tmp_path):
    predictions = tmp_path / "oof.csv"
    _write_predictions(predictions)
    result = classify_stored_oof(str(predictions), "VGG19", 1, seed=0)
    assert result["model"] == "VGG19"
    assert result["record"] == 1
    assert result["oof_record"] == 1
    assert result["fold"] == 1
    assert result["predicted_class"] == "TEA"
    assert result["probability_positive_TEA"] == pytest.approx(0.8)
    assert "record_id" not in result
    assert result["scope"] == "stored_out_of_fold_prediction"


def test_reset_is_effective_default_without_erasing_artifacts(tmp_path):
    workbook = tmp_path / "controls.xlsx"
    _write_controls(workbook, "RESET", "OpenFace", 45)
    controls = read_central_controls(str(workbook))
    result = dispatch(controls, str(workbook), str(tmp_path / "missing.csv"))
    assert result["effective_model"] == "Hibrida"
    assert result["effective_record"] == 1
    assert result["effective_oof_record"] == 1306
    assert result["artifact_modified"] is False
    assert result["weights_erased"] is False


def test_training_dispatch_calls_local_pipeline_with_shared_controls(tmp_path):
    workbook = tmp_path / "Laboratorio_RNA_TEA_v16_test.xlsx"
    _write_controls(workbook, "TREINAR", "OpenFace", 8)
    controls = read_central_controls(str(workbook))
    calls = []

    def fake_trainer(**kwargs):
        calls.append(kwargs)
        return {"artifact_sha256": "test-hash", "n_paired": 1960}

    result = dispatch(
        controls,
        str(workbook),
        str(tmp_path / "unused.csv"),
        trainer=fake_trainer,
    )
    assert calls and calls[0]["output"] == str(workbook)
    assert calls[0]["central_controls"] == controls
    assert result["action"] == "TREINAR"
    assert result["result"]["n_paired"] == 1960


def test_v16_rebuild_preserves_shared_and_legacy_manual_inputs():
    metrics = {name: {"accuracy": 0.5, "f1": 0.5, "roc_auc": 0.5} for name in pipeline.MODEL_NAMES}
    controls = {
        "command": "TREINAR",
        "model": "VGG19",
        "record": 8,
        "profile": "PERSONALIZADO",
        "default_seed": 1305,
        "custom_seed": 42,
        "legacy_inputs": {"B7": 5, "B12": 0.125, "C12": 0.25, "B20": 1305, "C20": 42},
    }
    with zipfile.ZipFile(pipeline.V13) as source:
        updated = pipeline._central_sheet(source.read("xl/worksheets/sheet22.xml"), metrics, controls)
    root = etree.fromstring(updated)
    ns = {"m": pipeline.NS_MAIN}
    def value(ref):
        cell = root.find('.//m:c[@r="%s"]' % ref, ns)
        inline = cell.find("m:is/m:t", ns)
        numeric = cell.find("m:v", ns)
        return inline.text if inline is not None else float(numeric.text)
    assert value("B4") == "TREINAR"
    assert value("B5") == "PERSONALIZADO"
    assert value("B6") == 8
    assert value("B7") == 5
    assert value("B12") == pytest.approx(0.125)
    assert value("C12") == pytest.approx(0.25)
    assert value("B20") == 1305
    assert value("C20") == 42
    assert value("B55") == "VGG19"
