"""RED/GREEN tests for formula-only raw-embedding relevance in the v16 workbook."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "producao_cientifica", "auditoria")
if AUD not in sys.path:
    sys.path.insert(0, AUD)

from gerar_v16_r1306 import build_relevance_sheet


def test_relevance_sheet_covers_all_raw_dimensions_and_is_finite():
    rows, formulas, dimension = build_relevance_sheet()
    assert dimension == "A1:AB4228"
    assert rows[3][:13] == [
        "Modalidade", "Índice", "Embedding", "n_TEA", "n_NAO_TEA",
        "Média_TEA", "Média_NAO_TEA", "Delta_média", "r_pb", "abs_r_pb",
        "Cohen_d", "Rank_modalidade", "Rank_global",
    ]
    assert rows[4][0:3] == ["OpenFace", 1, "openface_0001"]
    assert rows[131][0:3] == ["OpenFace", 128, "openface_0128"]
    assert rows[132][0:3] == ["VGG19_pareado", 1, "vgg19_0001"]
    assert rows[4227][0:3] == ["VGG19_pareado", 4096, "vgg19_4096"]
    assert len([r for r in rows[4:4228] if r[0] in {"OpenFace", "VGG19_pareado"}]) == 4224


def test_all_statistics_and_rankings_are_excel_formulas_with_no_cached_scores():
    _, formulas, _ = build_relevance_sheet()
    for ref in ("D5", "E5", "F5", "G5", "H5", "I5", "J5", "K5", "L5", "M5"):
        # OOXML stores formula text without the leading '=' used in Excel's UI.
        assert not formulas[ref][0].startswith("=")
        assert formulas[ref][1] is None
    assert "AVERAGEIF" in formulas["F5"][0]
    # r_pb is computed by the algebraically equivalent Pearson formula for y∈{0,1}.
    assert "SUMPRODUCT" in formulas["I5"][0]
    assert "SQRT" in formulas["I5"][0]
    assert "CORREL" not in formulas["I5"][0]
    assert "SUMPRODUCT" in formulas["K5"][0]
    assert 'COUNTIF($J$5:$J$132,">"&J5)' in formulas["L5"][0]
    assert 'COUNTIF($J$5:$J$4228,">"&J5)' in formulas["M5"][0]
    assert "RANK.EQ" not in formulas["L5"][0] + formulas["M5"][0]
    vgg_r = formulas["I133"][0]
    assert "SUMPRODUCT" in vgg_r
    assert "V16 Alinhamento" in vgg_r and '"SIM"' in vgg_r
    assert "V16 VGG19" in vgg_r
    assert "FILTER" not in vgg_r
    assert len(formulas) == 42420


def test_top_twenty_lists_are_formula_linked_not_hard_coded():
    rows, formulas, _ = build_relevance_sheet()
    assert rows[0][14] == "Top 20 OpenFace"
    assert rows[0][19] == "Top 20 VGG19 pareado"
    assert rows[0][24] == "Top 20 global"
    assert formulas["P3"][0].startswith("IFERROR(INDEX(")
    assert "$L$5:$L$132" in formulas["P3"][0]
    assert "$L$133:$L$4228" in formulas["U3"][0]
    assert "$M$5:$M$4228" in formulas["Z3"][0]


def test_relevance_rows_do_not_include_record_ids_or_raw_embeddings():
    rows, _, _ = build_relevance_sheet()
    text = " ".join(str(value) for row in rows[:4] for value in row if value is not None)
    assert "record_id" not in text.lower()
    assert "raw_value" not in text.lower()
    assert "univariada" in text.lower()
    assert "não é importância" in text.lower()
