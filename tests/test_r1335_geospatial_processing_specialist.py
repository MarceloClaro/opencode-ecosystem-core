"""R1335: capacidade persistente de processamento geoespacial no Core."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from agents.lifecycle import AgentLifecycleService, _metadata

ROOT = Path(__file__).resolve().parents[1]
AGENT_ID = "geospatial-processing-specialist"
UNIQUE_CAPABILITY = "profile_geospatial_processing_specialist"
SOURCE_SHA256 = "605b0a413942f2dfc09b81a088bd30b23795ec1abb8d6a50f5755c40d842f58c"


def capability():
    from marceloclaro import geospatial_processing as module
    return module


def valid_manifest():
    return {
        "artifact": "outputs/london_theft_hotspots.geojson",
        "source": {
            "uri": "https://data.police.uk/",
            "sha256": "a" * 64,
            "license": "Dados abertos do Police.uk sob os termos publicados na fonte",
            "attribution": "Ujaval Gandhi · Spatial Thoughts · CC BY 4.0",
            "accessed": "2026-11-27",
        },
        "crs": {"epsg": 4326, "unit": "degree"},
        "extent": {"minx": -0.34, "miny": 51.48, "maxx": -0.07, "maxy": 51.53},
        "geometry": ["Point", "Polygon"],
        "operations": [
            {"name": "filter", "parameters": {"category": "theft"}},
            {"name": "kde", "parameters": {"bandwidth": 250, "grid_size": 100}},
            {"name": "export", "parameters": {"format": "GeoJSON"}},
        ],
        "validation": {
            "method": "inspeção de atributos e contagem de feições",
            "human_review": True,
            "artifacts": ["outputs/theft_hotspot_kde_v2.png"],
        },
    }


def test_build_geospatial_plan_is_deterministic_and_covers_families():
    gp = capability()
    cases = {
        "Analisar hotspots de furto com KDE e exportar GeoJSON": "vector",
        "Validar COG de uma imagem GeoTIFF e reprojetar para UTM": "raster",
        "Detectar edifícios com GeoAI no Colab e revisar footprints": "geoai",
        "Avaliar aptidão com análise multicritério e sensibilidade de pesos": "multicriteria",
        "Descobrir dados NASA Earthdata por CMR": "discovery",
    }
    for task, expected in cases.items():
        plan = gp.build_geospatial_plan(task)
        assert plan["family"] == expected, task
        assert plan["spec_id"] == "SPEC-935-R1335"
        assert plan["source_sha256"] == SOURCE_SHA256
        assert [stage["order"] for stage in plan["stages"]] == list(range(1, len(plan["stages"]) + 1))
        assert "Aprovar plano antes da execução" in plan["human_gates"]
        assert "Inspecionar o artefato final" in plan["human_gates"]
        assert plan == gp.build_geospatial_plan(task)
        assert json.dumps(plan, sort_keys=True) == json.dumps(gp.build_geospatial_plan(task), sort_keys=True)

    raster = gp.build_geospatial_plan("Validar COG de uma imagem GeoTIFF e reprojetar para UTM")
    assert any("COG" in stage["action"] for stage in raster["stages"])
    geoai = gp.build_geospatial_plan("Detectar edifícios com GeoAI no Colab e revisar footprints")
    assert any("revisão humana" in stage["action"].lower() for stage in geoai["stages"])
    serialized = json.dumps(raster, ensure_ascii=False).lower()
    for forbidden in ("pip install", "conda install", "apt-get", "externamente validado"):
        assert forbidden not in serialized


def test_validate_manifest_accepts_complete_vector_manifest():
    gp = capability()
    result = gp.validate_geospatial_manifest(valid_manifest())
    assert result["ok"] is True
    assert result["problems"] == []
    for check in ("artifact", "source_sha256", "license_attribution", "crs_unit", "bbox", "operations", "human_review"):
        assert check in result["checks"]


def test_validate_manifest_fails_closed_on_crs_bbox_and_overclaim():
    gp = capability()
    base = valid_manifest()

    no_epsg = copy.deepcopy(base)
    no_epsg["crs"].pop("epsg")
    assert any("epsg" in item.lower() for item in gp.validate_geospatial_manifest(no_epsg)["problems"])

    bad_bbox = copy.deepcopy(base)
    bad_bbox["extent"]["minx"], bad_bbox["extent"]["maxx"] = (
        bad_bbox["extent"]["maxx"], bad_bbox["extent"]["minx"]
    )
    assert any("bbox" in item.lower() for item in gp.validate_geospatial_manifest(bad_bbox)["problems"])

    no_credit = copy.deepcopy(base)
    no_credit["source"]["attribution"] = "sem crédito"
    assert any("atribuição" in item.lower() for item in gp.validate_geospatial_manifest(no_credit)["problems"])

    unknown_op = copy.deepcopy(base)
    unknown_op["operations"][0]["name"] = "magic"
    assert any("operação" in item.lower() for item in gp.validate_geospatial_manifest(unknown_op)["problems"])

    no_bandwidth = copy.deepcopy(base)
    no_bandwidth["operations"][1]["parameters"].pop("bandwidth")
    assert any("kde" in item.lower() for item in gp.validate_geospatial_manifest(no_bandwidth)["problems"])

    overclaim = copy.deepcopy(base)
    overclaim["validation"]["method"] = "externamente validado por especialista"
    assert any("overclaim" in item.lower() for item in gp.validate_geospatial_manifest(overclaim)["problems"])


def test_validate_manifest_checks_raster_cog_and_multicriteria_weights():
    gp = capability()
    raster = valid_manifest()
    raster["artifact"] = "outputs/tile.tif"
    raster["crs"] = {"epsg": 32633, "unit": "m"}
    raster["extent"] = {"minx": 100000, "miny": 4000000, "maxx": 120000, "maxy": 4000200}
    raster["geometry"] = ["Raster"]
    raster["operations"] = [
        {"name": "cog", "parameters": {"tiled": True, "overviews": "AUTO"}},
        {"name": "export", "parameters": {"format": "COG"}},
    ]
    assert gp.validate_geospatial_manifest(raster)["ok"] is True

    bad_unit = copy.deepcopy(raster)
    bad_unit["crs"] = {"epsg": 4326, "unit": "m"}
    assert any("unidade" in item.lower() or "epsg" in item.lower()
               for item in gp.validate_geospatial_manifest(bad_unit)["problems"])

    bad_cog = copy.deepcopy(raster)
    bad_cog["operations"][0]["parameters"].pop("overviews")
    assert any("cog" in item.lower() for item in gp.validate_geospatial_manifest(bad_cog)["problems"])

    multi = valid_manifest()
    multi["operations"] = [
        {"name": "multicriteria", "parameters": {"weights": {"risco": 0.6, "acesso": 0.4}, "sensitivity": True}},
        {"name": "export", "parameters": {"format": "GeoPackage"}},
    ]
    assert gp.validate_geospatial_manifest(multi)["ok"] is True
    multi["operations"][0]["parameters"]["weights"]["risco"] = 0.5
    assert any("peso" in item.lower() for item in gp.validate_geospatial_manifest(multi)["problems"])


def test_answer_contract_is_fail_closed_and_cites_source():
    gp = capability()
    manifest = valid_manifest()
    answer = gp.answer_geospatial_request("Analisar hotspots de furto com KDE", manifest=manifest)
    assert set(answer) == {"status", "findings", "evidence", "limitations"}
    assert answer["status"] in {"ok", "partial"}
    assert answer["evidence"]["source_sha256"] == SOURCE_SHA256
    expected_hash = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode("utf-8")).hexdigest()
    assert answer["evidence"]["manifest_sha256"] == expected_hash
    joined = " ".join(answer["findings"] + answer["limitations"])
    for token in ("Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0"):
        assert token in joined
    assert "externamente validado" not in json.dumps(answer, ensure_ascii=False).lower()

    blocked = gp.answer_geospatial_request("Analisar hotspots de furto com KDE")
    assert blocked["status"] == "blocked"
    assert blocked["evidence"] == []

    insufficient = gp.answer_geospatial_request(
        "Detectar edifícios", manifest=manifest, context={"gpu_available": False, "labels_reviewed": False}
    )
    assert insufficient["status"] == "blocked"


def test_managed_profile_is_persistent_and_read_only():
    report = AgentLifecycleService(ROOT).validate(AGENT_ID)
    assert report["definition_validated"] is True
    assert report["mode"] == "managed-v1"
    assert report["executed"] is False
    assert report["source_file"] == f"agents/catalog/{AGENT_ID}.md"

    meta = report["profile"]
    assert meta["parent"] == "marceloclaro"
    assert meta["spec_file"] == "specs/SPEC-935-R1335-geospatial-processing-specialist.md"
    assert meta["test_file"] == "tests/test_r1335_geospatial_processing_specialist.py"
    assert meta["category"] == "audit"
    assert meta["allow_edit"] is False
    assert UNIQUE_CAPABILITY in meta["tags"]
    assert "geospatial_crs_gate" in meta["tags"]
    assert meta["permission"]["edit"] == "deny"
    assert meta["permission"]["webfetch"] == "deny"
    assert meta["permission"]["task"] == "deny"
    assert meta["permission"]["bash"]["*"] == "deny"
    assert meta["tools"]["write"] is False
    assert meta["output_contract"]["required_fields"] == ["status", "findings", "evidence", "limitations"]
    assert meta["output_contract"]["external_validation"] is False

    _, prompt = _metadata((ROOT / "agents/catalog" / f"{AGENT_ID}.md").read_bytes())
    text = prompt.casefold()
    for token in ("geoespacial", "epsg", "cc by 4.0", "não execute", "limitações"):
        assert token in text, token


def test_registry_and_opencode_config_expose_specialist():
    from mci.blackboard import blackboard
    from marceloclaro.orchestrator import MarceloClaroOrchestrator

    card = blackboard.registry.get(AGENT_ID)
    if card is None:
        primary = MarceloClaroOrchestrator(auto_load_agents=False)
        result = primary.agent_profile_action({"operation": "register", "agent_id": AGENT_ID})
        assert result["status"] == "registered", result
        card = blackboard.registry.get(AGENT_ID)
    assert card is not None
    assert UNIQUE_CAPABILITY in card.capabilities

    config = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
    agent = config["agent"][AGENT_ID]
    assert agent["mode"] == "subagent"
    assert agent["prompt"] == f"{{file:./agents/catalog/{AGENT_ID}.md}}"
    assert agent["permission"]["edit"] == "deny"
    assert agent["permission"]["bash"]["*"] == "deny"
    assert "biblioteca" in config["command"]
    assert "41_agente_gis_geoprocessamento_cartografia" in config["agent"]


def test_provenance_links_r1334_without_executing_third_party_code():
    gp = capability()
    text = "\n".join([
        (ROOT / "specs/SPEC-935-R1335-geospatial-processing-specialist.md").read_text(encoding="utf-8"),
        (ROOT / "projects/agentic-geospatial-adaptation/docs/adaptacao-opencode.md").read_text(encoding="utf-8"),
    ])
    for token in ("SPEC-935-R1334", SOURCE_SHA256, "Ujaval Gandhi"):
        assert token in text
    assert gp.SPEC_ID == "SPEC-935-R1335"
    assert gp.R1334_SPEC_ID == "SPEC-935-R1334"
    assert gp.SOURCE_SHA256 == SOURCE_SHA256
    assert set(gp.ATTRIBUTION) == {"Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0"}
    assert gp.build_geospatial_plan("Analisar hotspots").family == "vector"
