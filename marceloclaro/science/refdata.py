"""Parsers estritos das referências públicas persistidas para validação."""
from __future__ import annotations

import csv
import io
import json
import math
from typing import Any

import numpy as np


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Campo JSON duplicado: {key}")
        result[key] = value
    return result


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise TypeError(f"{name} deve ser numérico")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} deve ser numérico") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} deve ser finito")
    return result


def _horizons_table(text: Any) -> tuple[list[str], list[list[str]]]:
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    if not isinstance(text, str):
        raise TypeError("Resposta Horizons deve ser texto ou bytes UTF-8")
    lines = text.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == "$$SOE")
        end = next(index for index in range(start + 1, len(lines)) if lines[index].strip() == "$$EOE")
    except StopIteration as exc:
        raise ValueError("Resposta Horizons sem marcadores $$SOE/$$EOE") from exc
    header_line = next(
        (lines[index] for index in range(start - 1, -1, -1) if "JDTDB" in lines[index]),
        None,
    )
    if header_line is None:
        raise ValueError("Resposta Horizons sem cabeçalho JDTDB")
    header = [column.strip() for column in header_line.split(",") if column.strip()]
    rows = []
    for line in lines[start + 1:end]:
        if not line.strip():
            continue
        fields = [field.strip() for field in line.split(",")]
        if len(fields) < len(header):
            raise ValueError("Linha Horizons com menos colunas que o cabeçalho")
        rows.append(fields)
    if not rows:
        raise ValueError("Resposta Horizons sem linhas de dados")
    return header, rows


def parse_horizons_vectors(text: Any) -> list[dict[str, float]]:
    header, rows = _horizons_table(text)
    required = {"JDTDB", "X", "Y", "Z", "VX", "VY", "VZ"}
    if not required <= set(header):
        raise ValueError(f"Colunas Horizons VECTORS ausentes: {sorted(required - set(header))}")
    indices = {name: header.index(name) for name in required}
    output = []
    for row in rows:
        values = {name: _number(row[index], name) for name, index in indices.items()}
        output.append({
            "jd": values["JDTDB"],
            "x": values["X"], "y": values["Y"], "z": values["Z"],
            "vx": values["VX"], "vy": values["VY"], "vz": values["VZ"],
        })
    return output


def parse_horizons_elements(text: Any) -> list[dict[str, float]]:
    header, rows = _horizons_table(text)
    required = {"JDTDB", "EC", "QR", "IN", "OM", "W", "Tp", "N", "MA", "TA", "A", "AD", "PR"}
    if not required <= set(header):
        raise ValueError(f"Colunas Horizons ELEMENTS ausentes: {sorted(required - set(header))}")
    output = []
    for row in rows:
        value = {name: _number(row[header.index(name)], name) for name in required}
        output.append({
            "jd": value["JDTDB"],
            "e": value["EC"],
            "q_au": value["QR"],
            "inc_deg": value["IN"],
            "node_deg": value["OM"],
            "argp_deg": value["W"],
            "tp_jd": value["Tp"],
            "mean_motion_deg_day": value["N"],
            "ma_deg": value["MA"],
            "ta_deg": value["TA"],
            "a_au": value["A"],
            "ad_au": value["AD"],
            "period_days": value["PR"],
        })
    return output


def parse_sbdb_fullprec(text: Any) -> dict[str, Any]:
    """Lê resposta SBDB full-prec, exigindo elementos e época finitos."""
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    if not isinstance(text, str):
        raise TypeError("Resposta SBDB deve ser texto ou bytes UTF-8")
    record = json.loads(text, object_pairs_hook=_strict_object)
    if not isinstance(record, dict) or not isinstance(record.get("orbit"), dict):
        raise TypeError("Resposta SBDB sem seção orbit")
    orbit = record["orbit"]
    elements_raw = orbit.get("elements")
    if not isinstance(elements_raw, list) or not elements_raw:
        raise ValueError("Resposta SBDB sem elementos orbitais")
    elements: dict[str, float] = {}
    for item in elements_raw:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            name = item["name"]
            if name in elements:
                raise ValueError(f"Elemento SBDB duplicado: {name}")
            elements[name] = _number(item.get("value"), name)
    required = {"a", "e", "q", "ad", "per", "n", "i", "om", "w", "ma"}
    if not required <= set(elements):
        raise ValueError(f"Elementos SBDB ausentes: {sorted(required - set(elements))}")
    epoch = _number(orbit.get("epoch"), "epoch")
    orbit_id = orbit.get("orbit_id")
    if not isinstance(orbit_id, str) or not orbit_id.strip():
        raise ValueError("orbit_id SBDB ausente")
    return {
        "epoch_jd": epoch,
        "orbit_id": orbit_id,
        "equinox": orbit.get("equinox"),
        "object": record.get("object", {}),
        "elements": elements,
    }


def parse_gaia_csv(text: Any) -> dict[str, np.ndarray]:
    """Converte colunas Gaia; campos vazios tornam-se NaN e depois são filtrados."""
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    if not isinstance(text, str):
        raise TypeError("Catálogo Gaia deve ser texto ou bytes UTF-8")
    reader = csv.DictReader(io.StringIO(text))
    required = {"source_id", "ra", "dec", "pmra", "pmdec", "phot_g_mean_mag", "ref_epoch"}
    if reader.fieldnames is None or not required <= set(reader.fieldnames):
        raise ValueError("CSV Gaia sem as colunas requeridas")
    columns: dict[str, list[Any]] = {name: [] for name in required}
    for row in reader:
        for name in required:
            columns[name].append(row.get(name, ""))
    if not columns["source_id"]:
        raise ValueError("CSV Gaia sem fontes")

    def numeric(name: str) -> np.ndarray:
        return np.asarray([
            math.nan if value is None or not str(value).strip() else _number(value, name)
            for value in columns[name]
        ])

    return {
        "source_id": np.asarray([str(value) for value in columns["source_id"]]),
        "ra": numeric("ra"),
        "dec": numeric("dec"),
        "pmra": numeric("pmra"),
        "pmdec": numeric("pmdec"),
        "g": numeric("phot_g_mean_mag"),
        "ref_epoch": numeric("ref_epoch"),
    }
