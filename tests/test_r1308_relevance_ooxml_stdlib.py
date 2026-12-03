"""Dependency-free OOXML checks for formula-driven R1308 workbook output."""
import ast
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "producao_cientifica" / "auditoria"
GENERATOR = AUD / "gerar_v16_r1306.py"
WORKBOOK = AUD / "Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx"
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN, "r": REL, "p": PKG}


def _formula_builder():
    tree = ast.parse(GENERATOR.read_text(encoding="utf-8"))
    wanted = {"col_name", "build_relevance_sheet"}
    nodes = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    if {node.name for node in nodes} != wanted:
        raise AssertionError("formula builder functions missing")
    namespace = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(GENERATOR), "exec"), namespace)
    return namespace["build_relevance_sheet"]


def _sheet_map(archive):
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    relroot = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    rels = {item.get("Id"): item.get("Target") for item in relroot.findall("p:Relationship", NS)}
    result = {}
    for sheet in workbook.findall("m:sheets/m:sheet", NS):
        target = rels[sheet.get("{%s}id" % REL)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        result[sheet.get("name")] = target
    return workbook, result


def _shared_strings(archive):
    try:
        root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return ["".join(item.itertext()) for item in root.findall("m:si", NS)]


def _cell_text(cell, shared_strings):
    if cell.get("t") == "inlineStr":
        inline = cell.find("m:is", NS)
        return "" if inline is None else "".join(inline.itertext())
    value = cell.find("m:v", NS)
    if value is None or value.text is None:
        return ""
    if cell.get("t") == "s":
        return shared_strings[int(value.text)]
    return value.text


class FormulaBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.formulas, cls.dimension = _formula_builder()()

    def test_builder_has_every_paired_dimension_and_formula_only_statistics(self):
        self.assertEqual(self.dimension, "A1:AB4228")
        self.assertEqual(len(self.formulas), 42420)
        self.assertEqual(self.rows[4][:3], ["OpenFace", 1, "openface_0001"])
        self.assertEqual(self.rows[131][:3], ["OpenFace", 128, "openface_0128"])
        self.assertEqual(self.rows[132][:3], ["VGG19_pareado", 1, "vgg19_0001"])
        self.assertEqual(self.rows[4227][:3], ["VGG19_pareado", 4096, "vgg19_4096"])
        self.assertIn("SUMPRODUCT", self.formulas["I5"][0])
        self.assertIn("SQRT", self.formulas["I5"][0])
        self.assertIn('"SIM"', self.formulas["I133"][0])
        self.assertIn("'V16 VGG19'!C$2:C$2527", self.formulas["I133"][0])
        self.assertTrue(self.formulas["P3"][0].startswith("IFERROR(INDEX("))
        self.assertIn("$L$5:$L$132", self.formulas["P3"][0])
        self.assertIn("$L$133:$L$4228", self.formulas["U3"][0])
        self.assertIn("$M$5:$M$4228", self.formulas["Z3"][0])
        self.assertTrue(all(cache is None for _, cache in self.formulas.values()))


class WorkbookFormulaTests(unittest.TestCase):
    def test_workbook_contains_formula_sheet_with_recalc_flags_and_no_error_caches(self):
        self.assertTrue(WORKBOOK.is_file())
        with zipfile.ZipFile(WORKBOOK) as archive:
            self.assertIsNone(archive.testzip())
            workbook, sheets = _sheet_map(archive)
            self.assertEqual(len(sheets), 32)
            self.assertIn("V16 Relevancia", sheets)
            calc = workbook.find("m:calcPr", NS)
            self.assertIsNotNone(calc)
            self.assertEqual(calc.get("calcMode"), "auto")
            self.assertEqual(calc.get("fullCalcOnLoad"), "1")
            self.assertEqual(calc.get("forceFullCalc"), "1")

            part = sheets["V16 Relevancia"]
            shared_strings = _shared_strings(archive)
            root = ET.fromstring(archive.read(part))
            self.assertEqual(root.find("m:dimension", NS).get("ref"), "A1:AB4228")
            rows = root.findall("m:sheetData/m:row", NS)
            self.assertEqual(len(rows), 4228)
            formula_count = 0
            formulas = {}
            for cell in root.findall(".//m:c", NS):
                formula = cell.find("m:f", NS)
                value = cell.find("m:v", NS)
                if cell.get("t") == "e" or (value is not None and value.text and value.text.startswith("#")):
                    self.fail("cached formula error at %s: %s" %
                              (cell.get("r"), None if value is None else value.text))
                if formula is None:
                    continue
                formula_count += 1
                formulas[cell.get("r")] = formula.text or ""
            self.assertEqual(formula_count, 42420)
            for ref, fragment in {
                "F5": "AVERAGEIF", "I5": "SUMPRODUCT", "K5": "SUMPRODUCT",
                "L5": 'COUNTIF($J$5:$J$132,">"&J5)',
                "M5": 'COUNTIF($J$5:$J$4228,">"&J5)', "I133": '"SIM"',
                "P3": "MATCH(O3,$L$5:$L$132,0)",
                "U3": "MATCH(T3,$L$133:$L$4228,0)",
                "Z3": "MATCH(Y3,$M$5:$M$4228,0)",
            }.items():
                self.assertIn(fragment, formulas[ref], ref)

            header = {cell.get("r"): _cell_text(cell, shared_strings)
                      for cell in root.findall("m:sheetData/m:row[@r='4']/m:c", NS)}
            self.assertEqual(header["A4"], "Modalidade")
            self.assertEqual(header["M4"], "Rank_global")
            top_text = " ".join(_cell_text(cell, shared_strings)
                                for cell in root.findall("m:sheetData/m:row[@r='1']/m:c", NS))
            self.assertIn("Top 20 OpenFace", top_text)
            self.assertIn("Top 20 VGG19 pareado", top_text)
            self.assertIn("Top 20 global", top_text)

    def test_workbook_preserves_raw_vgg_and_alignment_sheets(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheet_map(archive)
            alignment = ET.fromstring(archive.read(sheets["V16 Alinhamento"]))
            status_counts = {}
            shared_strings = _shared_strings(archive)
            for row in alignment.findall("m:sheetData/m:row", NS)[1:]:
                cells = {cell.get("r"): cell for cell in row.findall("m:c", NS)}
                cell = cells.get("F" + row.get("r"))
                if cell is None:
                    continue
                label = _cell_text(cell, shared_strings)
                if label:
                    status_counts[label] = status_counts.get(label, 0) + 1
            self.assertEqual(status_counts, {"PAREADO": 1960, "VGG19_SEM_PAR": 566})

    def test_central_guide_and_audit_tab_point_to_the_formula_sheet(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheet_map(archive)
            shared_strings = _shared_strings(archive)
            central = ET.fromstring(archive.read(sheets["00 Central RNA"]))
            self.assertEqual(central.find("m:dimension", NS).get("ref"), "A1:J70")
            central_text = " ".join(
                _cell_text(cell, shared_strings)
                for row in central.findall("m:sheetData/m:row", NS)
                for cell in row.findall("m:c", NS)
            )
            self.assertIn("V16 Relevancia", central_text)
            self.assertIn("não é importância condicional", central_text)

            guide = ET.fromstring(archive.read(sheets["00 Guia autodidata"]))
            self.assertEqual(guide.find("m:dimension", NS).get("ref"), "A1:H108")
            guide_text = " ".join(
                _cell_text(cell, shared_strings)
                for row in guide.findall("m:sheetData/m:row", NS)
                for cell in row.findall("m:c", NS)
            )
            self.assertIn("correlação ponto-bisserial", guide_text.lower())
            self.assertIn("permutation importance", guide_text.lower())

            method = ET.fromstring(archive.read(sheets["V16 Metodo e auditoria"]))
            self.assertEqual(method.find("m:dimension", NS).get("ref"), "A1:B29")
            method_text = " ".join(
                _cell_text(cell, shared_strings)
                for row in method.findall("m:sheetData/m:row", NS)
                for cell in row.findall("m:c", NS)
            )
            self.assertIn("por fórmulas Excel", method_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
