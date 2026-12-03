"""Audita cada célula explícita das abas v16 e as fórmulas de ranking."""
import ast
import os
import re
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "producao_cientifica" / "auditoria"
GENERATOR = AUD / "gerar_v16_r1306.py"
WORKBOOK = Path(os.environ.get(
    "R1312_WORKBOOK_PATH",
    AUD / "Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx",
))
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN, "r": REL, "p": PKG}
CELL_REF = re.compile(r"^([A-Z]{1,3})([1-9][0-9]*)$")
ALLOWED_TYPES = {None, "n", "b", "e", "s", "str", "inlineStr", "d"}


def _column_number(letters):
    value = 0
    for letter in letters:
        value = value * 26 + ord(letter) - ord("A") + 1
    return value


def _balanced_formula(text):
    depth = 0
    quoted = False
    index = 0
    while index < len(text):
        char = text[index]
        if char == '"':
            if quoted and index + 1 < len(text) and text[index + 1] == '"':
                index += 2
                continue
            quoted = not quoted
        elif not quoted:
            if char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth < 0:
                    return False
        index += 1
    return not quoted and depth == 0


def _formula_builder():
    tree = ast.parse(GENERATOR.read_text(encoding="utf-8"))
    wanted = {"col_name", "build_relevance_sheet"}
    nodes = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in wanted
    ]
    if {node.name for node in nodes} != wanted:
        raise AssertionError("relevance formula builder functions missing")
    namespace = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(GENERATOR), "exec"), namespace)
    return namespace["build_relevance_sheet"]


def _sheet_map(archive):
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    rels = {
        item.get("Id"): item.get("Target")
        for item in relationships.findall("p:Relationship", NS)
    }
    sheets = {}
    for sheet in workbook.findall("m:sheets/m:sheet", NS):
        target = rels[sheet.get("{%s}id" % REL)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        sheets[sheet.get("name")] = target
    return workbook, sheets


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


class FormulaCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.formulas, cls.dimension = _formula_builder()()

    def test_rank_formula_builder_uses_countif_without_rank_eq(self):
        self.assertEqual(len(self.formulas), 42420)
        self.assertEqual(self.formulas["L5"][0],
                         'IF(J5="","",COUNTIF($J$5:$J$132,">"&J5)+COUNTIF($J$5:J5,J5))')
        self.assertEqual(self.formulas["L133"][0],
                         'IF(J133="","",COUNTIF($J$133:$J$4228,">"&J133)+COUNTIF($J$133:J133,J133))')
        self.assertEqual(self.formulas["M4228"][0],
                         'IF(J4228="","",COUNTIF($J$5:$J$4228,">"&J4228)+COUNTIF($J$5:J4228,J4228))')
        self.assertTrue(all("RANK.EQ" not in formula and "_xludf" not in formula
                            for ref, (formula, _) in self.formulas.items()
                            if ref.startswith(("L", "M"))))
        self.assertTrue(all(cache is None for _, cache in self.formulas.values()))


class WorkbookAllCellsAuditTests(unittest.TestCase):
    def test_all_explicit_cells_in_all_worksheets_pass_structural_audit(self):
        self.assertTrue(WORKBOOK.is_file(), WORKBOOK)
        with zipfile.ZipFile(WORKBOOK) as archive:
            self.assertIsNone(archive.testzip())
            entries = archive.namelist()
            self.assertEqual(len(entries), len(set(entries)), "duplicate ZIP member names")
            workbook, sheets = _sheet_map(archive)
            self.assertEqual(len(sheets), 32)
            self.assertTrue(set(sheets.values()).issubset(set(entries)))

            styles = ET.fromstring(archive.read("xl/styles.xml"))
            xfs = styles.find("m:cellXfs", NS)
            style_count = int(xfs.get("count", "0"))
            shared_strings = _shared_strings(archive)

            audit_errors = []
            explicit_cells = 0
            formula_count = 0
            relevance_formula_count = 0
            relevance_formula_text = {}
            for sheet_name, part in sheets.items():
                previous_row = 0
                with archive.open(part) as stream:
                    for event, element in ET.iterparse(stream, events=("end",)):
                        if element.tag != "{%s}row" % MAIN:
                            continue
                        row_ref = element.get("r")
                        try:
                            row_number = int(row_ref)
                        except (TypeError, ValueError):
                            audit_errors.append((sheet_name, "invalid row reference", row_ref))
                            row_number = None
                        if row_number is not None:
                            if row_number <= previous_row:
                                audit_errors.append((sheet_name, "rows out of order", row_ref))
                            previous_row = row_number
                        previous_column = 0
                        seen = set()
                        for cell in element.findall("m:c", NS):
                            explicit_cells += 1
                            ref = cell.get("r")
                            match = CELL_REF.fullmatch(ref or "")
                            if match is None:
                                audit_errors.append((sheet_name, "invalid cell reference", ref))
                                continue
                            column_letters, cell_row = match.groups()
                            column = _column_number(column_letters)
                            if ref in seen:
                                audit_errors.append((sheet_name, "duplicate cell reference", ref))
                            if column <= previous_column:
                                audit_errors.append((sheet_name, "cells out of column order", ref))
                            if row_number is not None and int(cell_row) != row_number:
                                audit_errors.append((sheet_name, "cell/row mismatch", ref))
                            seen.add(ref)
                            previous_column = column

                            style = cell.get("s")
                            if style is not None:
                                try:
                                    valid_style = 0 <= int(style) < style_count
                                except ValueError:
                                    valid_style = False
                                if not valid_style:
                                    audit_errors.append((sheet_name, "invalid style index", ref))
                            cell_type = cell.get("t")
                            if cell_type not in ALLOWED_TYPES:
                                audit_errors.append((sheet_name, "invalid cell type", ref, cell_type))
                            value = cell.find("m:v", NS)
                            if cell_type == "s":
                                try:
                                    shared_index = int(value.text)
                                    if not (0 <= shared_index < len(shared_strings)):
                                        raise ValueError
                                except (AttributeError, TypeError, ValueError):
                                    audit_errors.append((sheet_name, "invalid shared-string index", ref))
                            if cell_type == "e" or (
                                value is not None and value.text and value.text.startswith("#")
                            ):
                                audit_errors.append((sheet_name, "cached cell error", ref,
                                                     None if value is None else value.text))

                            formula = cell.find("m:f", NS)
                            if formula is not None:
                                formula_count += 1
                                text = formula.text or ""
                                if text and (text.startswith("=") or not _balanced_formula(text)):
                                    audit_errors.append((sheet_name, "invalid formula text", ref))
                                if len(text) > 8192:
                                    audit_errors.append((sheet_name, "formula exceeds Excel limit", ref))
                                if sheet_name == "V16 Relevancia":
                                    relevance_formula_count += 1
                                    relevance_formula_text[ref] = text
                                    if ref.startswith(("L", "M")) and (
                                        "RANK.EQ" in text or "_xludf" in text
                                    ):
                                        audit_errors.append((sheet_name, "unsupported rank function", ref))
                        element.clear()

            self.assertEqual(explicit_cells, 10750853)
            self.assertEqual(formula_count, 86611)
            self.assertEqual(relevance_formula_count, 42420)
            self.assertFalse(audit_errors[:20],
                             "first structural errors: %r; total=%d" %
                             (audit_errors[:20], len(audit_errors)))
            self.assertEqual(len(relevance_formula_text), 42420)
            self.assertIn("COUNTIF", relevance_formula_text["L5"])
            self.assertIn("COUNTIF", relevance_formula_text["M4228"])

            calc = workbook.find("m:calcPr", NS)
            self.assertIsNotNone(calc)
            self.assertEqual(calc.get("calcMode"), "auto")
            self.assertEqual(calc.get("fullCalcOnLoad"), "1")
            self.assertEqual(calc.get("forceFullCalc"), "1")

    def test_paired_cohort_and_unpaired_vgg_are_preserved(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheet_map(archive)
            shared_strings = _shared_strings(archive)
            alignment = ET.fromstring(archive.read(sheets["V16 Alinhamento"]))
            status_counts = {}
            for row in alignment.findall("m:sheetData/m:row", NS)[1:]:
                cells = {cell.get("r"): cell for cell in row.findall("m:c", NS)}
                status = cells.get("F" + row.get("r"))
                if status is None:
                    continue
                value = _cell_text(status, shared_strings)
                if value:
                    status_counts[value] = status_counts.get(value, 0) + 1
            self.assertEqual(status_counts, {"PAREADO": 1960, "VGG19_SEM_PAR": 566})

        rows, formulas, _ = _formula_builder()()
        self.assertIn('"SIM"', formulas["I133"][0])
        self.assertIn("'V16 Alinhamento'!$E$2:$E$2527", formulas["I133"][0])
        self.assertEqual(sum(1 for row in rows[132:4228] if row[0] == "VGG19_pareado"), 4096)

    def test_rankings_remain_formula_cells_and_have_no_error_caches(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheet_map(archive)
            root = ET.fromstring(archive.read(sheets["V16 Relevancia"]))
            rank_cells = [
                cell for cell in root.findall(".//m:c", NS)
                if (match := re.fullmatch(r"[LM]([0-9]+)", cell.get("r", "")))
                and 5 <= int(match.group(1)) <= 4228
            ]
            self.assertEqual(len(rank_cells), 8448)
            for cell in rank_cells:
                formula = cell.find("m:f", NS)
                self.assertIsNotNone(formula, cell.get("r"))
                self.assertNotEqual(cell.get("t"), "e", cell.get("r"))
                value = cell.find("m:v", NS)
                self.assertFalse(value is not None and value.text and value.text.startswith("#"), cell.get("r"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
