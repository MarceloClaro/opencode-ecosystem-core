"""Acceptance for bounded aggregate calculations and a new manuscript revision."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "producao_cientifica/auditoria/artigo_v16"
OUT = BASE / "artigo_revisado_r1324"
COUNTS = {"OpenFace": (713, 311, 320, 616), "VGG19": (786, 238, 256, 680), "Híbrida": (789, 235, 245, 691)}


def calculator():
    path = OUT / "calcular_agregados.py"
    assert path.is_file(), f"calculadora ausente: {path}"
    spec = importlib.util.spec_from_file_location("r1324_calculator_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("**", "")).casefold()


def test_calculations_reconcile_five_metrics_and_preserve_auc() -> None:
    mod = calculator()
    source = (BASE / "M4_resultados.md").read_text()
    rows = re.findall(r"^\| ([^|]+) \| (0,\d{6}) \| (0,\d{6}) \| (0,\d{6}) \|$", source, re.M)
    assert len(rows) == 6
    names = ["accuracy", "precision", "recall", "specificity", "f1"]
    for col, counts in enumerate(COUNTS.values(), 1):
        result = mod.metrics_from_counts(*counts)
        for (row, key) in zip(rows[:5], names):
            target = float(row[col].replace(",", "."))
            assert abs(result[key] - target) <= 0.5e-6, (key, counts)
        assert "roc_auc" not in result


def test_additional_metrics_reference_and_parameter_counts() -> None:
    mod = calculator()
    for counts in COUNTS.values():
        tn, fp, fn, tp = counts
        result = mod.metrics_from_counts(*counts)
        ba = (tp / (tp + fn) + tn / (tn + fp)) / 2
        mcc = (tp * tn - fp * fn) / math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
        macro = (2 * tp / (2 * tp + fp + fn) + 2 * tn / (2 * tn + fp + fn)) / 2
        assert math.isclose(result["balanced_accuracy"], ba, abs_tol=1e-14)
        assert math.isclose(result["mcc"], mcc, abs_tol=1e-14)
        assert math.isclose(result["macro_f1"], macro, abs_tol=1e-14)
    assert mod.majority_reference(936, 1024)["accuracy"] == 1024 / 1960
    assert mod.majority_reference(936, 1024)["mcc"] is None
    assert mod.nominal_mlp_parameters(64, 32) == 2113
    assert mod.nominal_mlp_parameters(128, 32) == 4161


def test_invalid_counts_are_rejected_and_undefined_metrics_stay_undefined() -> None:
    mod = calculator()
    for counts in ((-1, 0, 0, 1), (1.5, 0, 0, 1), (True, 0, 0, 1), ("1", 0, 0, 1), (0, 0, 0, 0)):
        try:
            mod.metrics_from_counts(*counts)
        except (TypeError, ValueError):
            pass
        else:
            raise AssertionError(f"células inválidas aceitas: {counts}")
    result = mod.metrics_from_counts(1024, 0, 936, 0)
    assert result["precision"] is None and result["mcc"] is None
    assert result["recall"] == 0.0


def test_revised_article_incorporates_user_reports_without_anonymization_claim() -> None:
    text = normalized((OUT / "ARTIGO_REVISADO.md").read_text())
    for token in ("responsável pelo estudo", "openface e vgg19", "extratores", "finalidade de anonimização", "reidentificação", "não foi avaliada", "versões", "pesos", "camada", "descarte", "não pronto para submissão"):
        assert token in text, token
    assert "[a confirmar]" in text
    assert "mai et al. (2019)" in text or "mai et al., 2019" in text


def test_original_results_counts_and_unpaired_records_remain() -> None:
    text = (OUT / "ARTIGO_REVISADO.md").read_text()
    source = (BASE / "M4_resultados.md").read_text()
    rows = re.findall(r"^\| [^|]+ \| 0,\d{6} \| 0,\d{6} \| 0,\d{6} \|$", source, re.M)
    for row in rows:
        assert row in text
    for arm, counts in COUNTS.items():
        assert "| " + arm + " | " + " | ".join(map(str, counts)) + " |" in text
    for token in ("1.960 pares", "566 registros VGG19 sem par", "fora da comparação", "não é vazamento confirmado", "não foram recalculadas em Python"):
        assert token.casefold() in normalized(text), token


def test_calculation_receipt_has_provenance_and_no_inferential_fabrication() -> None:
    result = json.loads((OUT / "CALCULOS_AGREGADOS.json").read_text())
    assert result["spec_id"] == "SPEC-935-R1324"
    assert result["source"]["sha256"] == hashlib.sha256((BASE / "M4_resultados.md").read_bytes()).hexdigest()
    assert result["source"]["unit"] == "image_record"
    assert result["scope"] == "aggregate_descriptive_arithmetic_only"
    assert result["inference"]["confidence_intervals"] is None
    assert result["inference"]["p_values"] is None
    assert result["inference"]["participant_independence_known"] is False
    assert len(result["arms"]) == 3
    for arm in COUNTS:
        assert result["arms"][arm]["n"] == 1960
        assert result["arms"][arm]["reconciliation"]["five_metrics_within_rounding"] is True
        assert result["arms"][arm]["roc_auc"]["source_kind"] == "transcribed_not_recomputed"
    assert result["excluded_from_common_comparison"] == 566


def test_revision_exports_are_readable_and_include_six_tables() -> None:
    pdf = PdfReader(OUT / "artigo_revisado_v16.pdf")
    pdf_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    doc = Document(OUT / "artigo_revisado_v16.docx")
    doc_text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    assert len(pdf.pages) >= 8 and len(doc.tables) == 6
    captions = [p for p in doc.paragraphs if re.match(r"Tabela [1-6] —", p.text)]
    assert len(captions) == 6 and all(p.paragraph_format.keep_with_next for p in captions)
    for token in ("finalidade de anonimização", "OpenFace", "VGG19", "MCC", "Macro-F1", "não pronto para submissão", "0,755102", "566"):
        assert normalized(token) in normalized(pdf_text), token
        assert normalized(token) in normalized(doc_text), token


def test_scanner_receipt_and_report_match_revised_text() -> None:
    receipt = json.loads((OUT / "SCANNERS_RESULTADO.json").read_text())
    text_hash = hashlib.sha256((OUT / "ARTIGO_REVISADO.md").read_bytes()).hexdigest()
    assert receipt["spec_id"] == "SPEC-935-R1324"
    assert receipt["input"]["sha256"] == text_hash
    measurement = receipt["diagnostic"]["measurement"]
    assert measurement["corpus_mode"] == "retained"
    assert measurement["measured_corpus_sha256"] == measurement["input_sha256"] == text_hash
    for component in ("noological", "teleological", "evolutionary", "potentiality", "social_impact"):
        assert component in receipt["diagnostic"]
        assert "error" not in receipt["diagnostic"][component]
    report = normalized((OUT / "RELATORIO_SCANNERS.md").read_text())
    for token in ("heurístic", "ecossistema", "social", "não observado", "não pronto para submissão"):
        assert token in report, token


def test_manifest_preserves_previous_versions_and_hashes() -> None:
    manifest = json.loads((OUT / "MANIFESTO.json").read_text())
    assert manifest["spec_id"] == "SPEC-935-R1324"
    assert manifest["status"] == "draft_not_submission_ready"
    assert len(manifest["protected_files"]) == 26
    for relative, value in manifest["protected_files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == value, relative
    for name, value in manifest["files"].items():
        assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == value["sha256"], name


def test_revision_bibliography_and_audit_are_traceable() -> None:
    text = (OUT / "ARTIGO_REVISADO.md").read_text()
    body, refs = text.split("## Referências", 1)
    supplement = (OUT / "SUPLEMENTO_REVISAO.md").read_text()
    assert "MAI, Guangcan" in refs and "2019" in refs
    assert "10.1109/TPAMI.2018.2827389".casefold() in refs.casefold()
    assert "1703.00832" in supplement
    assert "Mai" in body and "Mai" in supplement
    assert (OUT / "QA_REVISAO.md").is_file()
    assert (OUT / "NOTA_CALCULOS.md").is_file()
