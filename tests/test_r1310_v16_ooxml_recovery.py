"""Regression tests for Excel's reported OOXML recovery in the v16 workbook."""
import unittest
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = Path(os.environ.get(
    "R1310_WORKBOOK_PATH",
    ROOT / "producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx",
))
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN, "r": REL, "p": PKG}


def _sheets(archive):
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


def _column_number(cell_ref):
    number = 0
    for letter in cell_ref.rstrip("0123456789"):
        number = number * 26 + ord(letter) - 64
    return number


class ExcelRecoveryRegressionTests(unittest.TestCase):
    def test_central_row_58_cell_references_are_unique_and_column_sorted(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheets(archive)
            central = ET.fromstring(archive.read(sheets["00 Central RNA"]))
            for row in central.findall("m:sheetData/m:row", NS):
                refs = [cell.get("r") for cell in row.findall("m:c", NS)]
                with self.subTest(row=row.get("r")):
                    self.assertEqual(len(refs), len(set(refs)), refs)
                    self.assertEqual(refs, sorted(refs, key=_column_number), refs)
            row58 = central.find("m:sheetData/m:row[@r='58']", NS)
            self.assertEqual([cell.get("r") for cell in row58.findall("m:c", NS)], ["A58", "B58", "C58"])

    def test_frozen_panes_are_consistent_with_their_top_left_cells(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            _, sheets = _sheets(archive)
            expected = {
                "V16 OpenFace": {"xSplit": "2", "ySplit": "1", "activePane": "bottomRight"},
                "V16 VGG19": {"xSplit": "2", "ySplit": "1", "activePane": "bottomRight"},
                "V16 Predicoes OOF": {"ySplit": "1", "activePane": "bottomLeft"},
                "V16 ROC OpenFace": {"ySplit": "1", "activePane": "bottomLeft"},
                "V16 ROC VGG19": {"ySplit": "1", "activePane": "bottomLeft"},
                "V16 ROC Hibrida": {"ySplit": "1", "activePane": "bottomLeft"},
            }
            for name, required in expected.items():
                with self.subTest(sheet=name):
                    root = ET.fromstring(archive.read(sheets[name]))
                    pane = root.find("m:sheetViews/m:sheetView/m:pane", NS)
                    self.assertIsNotNone(pane)
                    for attr, value in required.items():
                        self.assertEqual(pane.get(attr), value, (name, attr, pane.attrib))
                    self.assertEqual(pane.get("state"), "frozen")
                    top_left = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", pane.get("topLeftCell", ""))
                    self.assertIsNotNone(top_left, (name, pane.attrib))
                    split_x = int(pane.get("xSplit", "0"))
                    split_y = int(pane.get("ySplit", "0"))
                    self.assertGreaterEqual(_column_number(top_left.group(1)), split_x + 1)
                    self.assertGreaterEqual(int(top_left.group(2)), split_y + 1)

                    selections = root.findall("m:sheetViews/m:sheetView/m:selection", NS)
                    active = [item for item in selections if item.get("pane") == pane.get("activePane")]
                    self.assertTrue(active, (name, pane.attrib, [item.attrib for item in selections]))
                    for selection in active:
                        selected_cell = selection.get("activeCell") or selection.get("sqref", "").split(":")[0]
                        selected = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", selected_cell)
                        self.assertIsNotNone(selected, (name, selection.attrib))
                        column = _column_number(selected.group(1))
                        row = int(selected.group(2))
                        if pane.get("activePane") in {"bottomLeft", "bottomRight"}:
                            self.assertGreater(row, split_y)
                        if pane.get("activePane") in {"topRight", "bottomRight"}:
                            self.assertGreater(column, split_x)


if __name__ == "__main__":
    unittest.main(verbosity=2)
