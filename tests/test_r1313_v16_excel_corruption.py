"""Regressões de integridade OOXML para o alerta de corrupção no Excel."""
import collections
import os
import posixpath
import re
import unittest
import zipfile
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]
AUD = ROOT / "producao_cientifica" / "auditoria"
WORKBOOK = Path(os.environ.get(
    "R1313_WORKBOOK_PATH",
    AUD / "Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx",
))
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
NS = {"m": MAIN, "r": REL, "p": PKG, "mc": MC}
KNOWN_COMPATIBILITY_URIS = {
    "x15": "http://schemas.microsoft.com/office/spreadsheetml/2010/11/main",
    "x14ac": "http://schemas.microsoft.com/office/spreadsheetml/2009/9/ac",
    "xr": "http://schemas.microsoft.com/office/spreadsheetml/2014/revision",
    "xr2": "http://schemas.microsoft.com/office/spreadsheetml/2015/revision2",
    "xr3": "http://schemas.microsoft.com/office/spreadsheetml/2016/revision3",
    "xr6": "http://schemas.microsoft.com/office/spreadsheetml/2016/revision6",
    "xr10": "http://schemas.microsoft.com/office/spreadsheetml/2016/revision10",
    "x16r2": "http://schemas.microsoft.com/office/spreadsheetml/2015/02/main",
}


def _resolve_target(source_part, target):
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(source_part), target))


def _sheet_parts(archive):
    workbook = etree.fromstring(archive.read("xl/workbook.xml"))
    relationships = etree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    targets = {
        rel.get("Id"): rel.get("Target")
        for rel in relationships.findall("p:Relationship", NS)
    }
    result = {}
    for sheet in workbook.findall("m:sheets/m:sheet", NS):
        rel_id = sheet.get("{%s}id" % REL)
        result[sheet.get("name")] = _resolve_target("xl/workbook.xml", targets[rel_id])
    return result


def _shared_strings(archive):
    root = etree.fromstring(archive.read("xl/sharedStrings.xml"))
    return ["".join(item.itertext()) for item in root.findall("m:si", NS)]


def _cell_text(cell, shared):
    value = cell.find("m:v", NS)
    if value is None or value.text is None:
        return ""
    if cell.get("t") == "s":
        return shared[int(value.text)]
    return value.text


class WorkbookPackageTests(unittest.TestCase):
    def test_zip_relationships_and_all_xml_parts_are_well_formed(self):
        assert WORKBOOK.is_file(), WORKBOOK
        with zipfile.ZipFile(WORKBOOK) as archive:
            names = archive.namelist()
            assert len(names) == len(set(names)), "duplicate OPC package member"
            assert archive.testzip() is None, "ZIP CRC error"
            xml_parts = [name for name in names if name.endswith((".xml", ".rels"))]
            for part in xml_parts:
                etree.fromstring(archive.read(part))

            workbook = etree.fromstring(archive.read("xl/workbook.xml"))
            rels = etree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
            relation_map = {rel.get("Id"): rel for rel in rels.findall("p:Relationship", NS)}
            sheet_names = []
            for sheet in workbook.findall("m:sheets/m:sheet", NS):
                sheet_names.append(sheet.get("name"))
                rel = relation_map[sheet.get("{%s}id" % REL)]
                assert rel.get("TargetMode") != "External"
                target = _resolve_target("xl/workbook.xml", rel.get("Target"))
                assert target in names, (sheet.get("name"), target)
            assert len(sheet_names) == 32

    def test_markup_compatibility_prefixes_are_declared(self):
        problems = []
        with zipfile.ZipFile(WORKBOOK) as archive:
            for part in archive.namelist():
                if not part.endswith((".xml", ".rels")):
                    continue
                root = etree.fromstring(archive.read(part))
                for element in root.iter():
                    ignorable = element.get("{%s}Ignorable" % MC)
                    if ignorable:
                        for prefix in ignorable.split():
                            actual_uri = element.nsmap.get(prefix)
                            expected_uri = KNOWN_COMPATIBILITY_URIS.get(prefix)
                            if actual_uri is None:
                                problems.append((part, "mc:Ignorable", prefix, "undeclared"))
                            elif expected_uri is not None and actual_uri != expected_uri:
                                problems.append((part, "mc:Ignorable", prefix, actual_uri, expected_uri))
                    if element.tag == "{%s}Choice" % MC:
                        required = element.get("Requires", "")
                        for prefix in required.split():
                            actual_uri = element.nsmap.get(prefix)
                            expected_uri = KNOWN_COMPATIBILITY_URIS.get(prefix)
                            if actual_uri is None:
                                problems.append((part, "mc:Choice/@Requires", prefix, "undeclared"))
                            elif expected_uri is not None and actual_uri != expected_uri:
                                problems.append((part, "mc:Choice/@Requires", prefix, actual_uri, expected_uri))
        assert not problems, "undeclared markup-compatibility prefixes: %r" % problems

    def test_repair_preserves_package_inventory_and_rank_formulas(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            sheets = _sheet_parts(archive)
            workbook = etree.fromstring(archive.read("xl/workbook.xml"))
            calc = workbook.find("m:calcPr", NS)
            assert calc is not None
            assert calc.get("calcMode") == "auto"
            assert calc.get("fullCalcOnLoad") == "1"
            assert calc.get("forceFullCalc") == "1"

            sheet = etree.fromstring(archive.read(sheets["V16 Relevancia"]))
            rank_cells = []
            error_cells = []
            for cell in sheet.findall(".//m:c", NS):
                ref = cell.get("r", "")
                match = re.fullmatch(r"([LM])([0-9]+)", ref)
                if match and 5 <= int(match.group(2)) <= 4228:
                    rank_cells.append(cell)
                    formula = cell.find("m:f", NS)
                    assert formula is not None, ref
                    assert "RANK.EQ" not in (formula.text or "")
                    assert "_xludf" not in (formula.text or "")
                    if cell.get("t") == "e":
                        error_cells.append((ref, "t=e"))
                    value = cell.find("m:v", NS)
                    if value is not None and value.text and value.text.startswith("#"):
                        error_cells.append((ref, value.text))
            assert len(rank_cells) == 8448
            assert len(error_cells) == 0, error_cells[:10]
            formula_count = sum(1 for c in sheet.findall(".//m:c", NS) if c.find("m:f", NS) is not None)
            assert formula_count == 42420

    def test_comparison_cohort_and_relevance_formulas_remain_unchanged(self):
        with zipfile.ZipFile(WORKBOOK) as archive:
            sheets = _sheet_parts(archive)
            shared = _shared_strings(archive)
            alignment = etree.fromstring(archive.read(sheets["V16 Alinhamento"]))
            counts = collections.Counter()
            for row in alignment.findall("m:sheetData/m:row", NS)[1:]:
                status = row.find("m:c[@r='F%s']" % row.get("r"), NS)
                if status is not None:
                    label = _cell_text(status, shared)
                    if label:
                        counts[label] += 1
            assert counts == {"PAREADO": 1960, "VGG19_SEM_PAR": 566}

            relevance = etree.fromstring(archive.read(sheets["V16 Relevancia"]))
            formula = relevance.find(".//m:c[@r='I133']/m:f", NS)
            assert formula is not None and '"SIM"' in formula.text
            assert "'V16 Alinhamento'!$E$2:$E$2527" in formula.text
            assert "COUNTIF" in relevance.find(".//m:c[@r='M5']/m:f", NS).text


if __name__ == "__main__":
    unittest.main(verbosity=2)
