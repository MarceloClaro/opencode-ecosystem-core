"""R1335: capacidade determinística de processamento geoespacial do Core.

O módulo não executa GDAL/QGIS/GeoAI, não abre rede e não instala dependências.
Ele planeja tarefas e verifica manifestos com falha fechada, preservando a
atribuição do curso R1334 e explicitando limites e decisões humanas.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any, Mapping
from urllib.parse import urlparse

SPEC_ID = "SPEC-935-R1335"
R1334_SPEC_ID = "SPEC-935-R1334"
SOURCE_SHA256 = "605b0a413942f2dfc09b81a088bd30b23795ec1abb8d6a50f5755c40d842f58c"
ATTRIBUTION = ("Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0")
SOURCE_URL = "https://courses.spatialthoughts.com/agentic-coding-geospatial.html"


class PlanResult(dict):
    """Plano legível por chave ou atributo, preservando igualdade de dicionário."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


FORBIDDEN_PHRASES = (
    "externamente validado",
    "garantido",
    "qualis a1",
    "aceite editorial",
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ALLOWED_OPERATIONS = frozenset({
    "filter", "reproject", "buffer", "overlay", "sjoin", "kde", "route",
    "cog", "mosaic", "ndvi", "train", "infer", "multicriteria", "sensitivity",
    "export",
})
ALLOWED_GEOMETRIES = frozenset({
    "Point", "MultiPoint", "LineString", "MultiLineString", "Polygon",
    "MultiPolygon", "Raster",
})
FAMILY_TERMS = {
    "geoai": ("geoai", "deep learning", "colab", "gpu", "edifício", "edificio",
              "footprint", "detecção", "deteccao"),
    "multicriteria": ("multicritério", "multicriterio", "aptidão", "aptidao",
                      "sensibilidade", "peso", "ahp"),
    "raster": ("cog", "geotiff", "raster", "ndvi", "reproj", "utm", "mosaico",
               "tile", "gdal", "blackmarble"),
    "vector": ("kde", "hotspot", "furto", "crime", "buffer", "overlay", "sjoin",
               "geojson", "rota", "route", "network", "vetor", "polígon",
               "poligon", "point"),
    "discovery": ("earthdata", "nasa", "cmr", "descoberta", "download",
                  "catálogo", "catalogo"),
}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _collect_strings(value: Any, out: list[str]) -> None:
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, Mapping):
        for key, item in value.items():
            out.append(str(key))
            _collect_strings(item, out)
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            _collect_strings(item, out)


def _forbidden_in(value: Any) -> list[str]:
    strings: list[str] = []
    _collect_strings(value, strings)
    lowered = "\n".join(strings).casefold()
    return [phrase for phrase in FORBIDDEN_PHRASES if phrase in lowered]


def _sanitize(value: str) -> str:
    cleaned = value
    replacements = {
        "externamente validado": "sobre-alegação removida",
        "garantido": "não comprovado",
        "qualis a1": "conceito editorial não comprovado",
        "aceite editorial": "aceite não comprovado",
    }
    for phrase, replacement in replacements.items():
        cleaned = re.sub(re.escape(phrase), replacement, cleaned, flags=re.IGNORECASE)
    return cleaned


def classify_task(task: str) -> str:
    """Classifica a tarefa em uma família operacional, sem executá-la."""
    normalized = _text(task).casefold()
    for family, terms in FAMILY_TERMS.items():
        if any(term in normalized for term in terms):
            return family
    return "discovery"


def _family_stage(family: str) -> dict[str, str]:
    actions = {
        "vector": (
            "Executar operação vetorial (filter/buffer/overlay/sjoin) e KDE quando "
            "aplicável; exportar GeoJSON/GeoPackage com CRS declarado"
        ),
        "raster": (
            "Validar COG, reprojetar para UTM quando necessário e registrar "
            "resolução, overviews e compressão"
        ),
        "geoai": (
            "Preparar inferência GeoAI em ambiente controlado; comparar polígonos "
            "com a imagem-fonte e submeter à revisão humana"
        ),
        "multicriteria": (
            "Normalizar critérios, declarar pesos e executar análise de "
            "sensibilidade antes de aceitar limiares"
        ),
        "discovery": (
            "Descrever critérios de descoberta CMR/Earthdata e registrar a consulta "
            "sem inferir direito de uso ou completude do catálogo"
        ),
    }
    return {
        "order": 4,
        "action": actions[family],
        "gate": " decisão_humana_registrada".strip(),
    }


def build_geospatial_plan(task: str, context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Plano determinístico; nunca emite comandos de instalação ou execução."""
    clean_task = _text(task)
    if not clean_task or len(clean_task) > 2000:
        raise ValueError("tarefa geoespacial deve ter entre 1 e 2000 caracteres")
    if context is not None and not isinstance(context, Mapping):
        raise ValueError("contexto deve ser um mapeamento")
    family = classify_task(clean_task)
    context_sha256 = hashlib.sha256(
        json.dumps(context or {}, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return PlanResult({
        "spec_id": SPEC_ID,
        "source_sha256": SOURCE_SHA256,
        "task": clean_task,
        "family": family,
        "context_sha256": context_sha256,
        "stages": [
            {"order": 1, "action": "Delimitar pergunta, critérios de aceitação e decisões humanas",
             "gate": "spec_revisada"},
            {"order": 2, "action": "Inventariar fontes, licença e hash da entrada",
             "gate": "proveniência_registrada"},
            {"order": 3, "action": "Verificar EPSG, unidade, extensão e tipos de geometria",
             "gate": "crs_confirmado"},
            _family_stage(family),
            {"order": 5, "action": "Gerar artefato inspecionável com caminho e SHA-256",
             "gate": "artefato_gravado"},
            {"order": 6, "action": "Registrar achados, evidências e limitações no contrato do especialista",
             "gate": "revisão_humana_final"},
        ],
        "human_gates": [
            "Aprovar plano antes da execução",
            "Confirmar EPSG/unidade e limiares ou pesos",
            "Inspecionar o artefato final",
            "Registrar limite de generalização e recusar endosso",
        ],
        "non_goals": [
            "Instalar dependências ou abrir sockets neste planejador",
            "Declarar precisão cartográfica, qualidade científica ou aprovação externa",
            "Substituir revisão humana de mapas, raster ou polígonos inferidos",
        ],
        "source": {
            "spec_id": R1334_SPEC_ID,
            "url": SOURCE_URL,
            "sha256": SOURCE_SHA256,
            "license": "CC BY 4.0",
            "attribution": list(ATTRIBUTION),
        },
    })


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(float(value)):
        return None
    return float(value)


def _positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def validate_geospatial_manifest(manifest: Any) -> dict[str, Any]:
    """Falha fechado: ausência ou inconsistência vira problema explícito."""
    problems: list[str] = []
    checks: list[str] = []
    if not isinstance(manifest, Mapping):
        return {"ok": False, "problems": ["manifest deve ser um objeto"], "checks": []}

    artifact = _text(manifest.get("artifact"))
    if artifact and "\x00" not in artifact:
        checks.append("artifact")
    else:
        problems.append("artefato obrigatório ausente ou inválido")

    source = manifest.get("source")
    if not isinstance(source, Mapping):
        problems.append("fonte obrigatória ausente")
        source = {}
    uri = _text(source.get("uri"))
    parsed = urlparse(uri)
    if uri and (parsed.scheme in {"http", "https"} or uri.startswith(("./", "/", "outputs/"))):
        checks.append("source_uri")
    else:
        problems.append("URI da fonte ausente ou com esquema não autorizado")
    source_hash = _text(source.get("sha256")).casefold()
    if SHA256_RE.fullmatch(source_hash):
        checks.append("source_sha256")
    else:
        problems.append("SHA-256 da fonte ausente ou inválido")
    license_text = _text(source.get("license"))
    attribution = _text(source.get("attribution")).casefold()
    missing_credit = [token for token in ATTRIBUTION if token.casefold() not in attribution]
    if license_text and not missing_credit:
        checks.append("license_attribution")
    else:
        problems.append(
            "licença/atribuição obrigatória ausente: " + ", ".join(missing_credit or ["licença"])
        )

    crs = manifest.get("crs")
    epsg: int | None = None
    unit = ""
    if not isinstance(crs, Mapping):
        problems.append("CRS obrigatório ausente")
        crs = {}
    epsg_raw = crs.get("epsg")
    if isinstance(epsg_raw, bool) or not str(epsg_raw or "").strip().isdigit():
        problems.append("EPSG obrigatório ausente ou inválido")
    else:
        epsg = int(str(epsg_raw).strip())
    unit = _text(crs.get("unit")).casefold()
    if epsg is not None:
        if epsg == 4326 and unit != "degree":
            problems.append("EPSG 4326 exige unidade degree")
        elif 32601 <= epsg <= 32760 and unit != "m":
            problems.append(f"EPSG {epsg} (UTM) exige unidade m")
        elif unit in {"degree", "m"}:
            checks.append("crs_unit")
        else:
            problems.append("unidade de CRS ausente ou não reconhecida")

    extent = manifest.get("extent")
    if not isinstance(extent, Mapping):
        problems.append("extensão (bbox) obrigatória ausente")
        extent = {}
    coords = {key: _number(extent.get(key)) for key in ("minx", "miny", "maxx", "maxy")}
    if any(value is None for value in coords.values()):
        problems.append("bbox exige minx, miny, maxx e maxy numéricos")
    else:
        minx, miny, maxx, maxy = (coords[key] for key in ("minx", "miny", "maxx", "maxy"))
        if minx >= maxx or miny >= maxy:
            problems.append("bbox inválido: limites mínimos devem ser menores que os máximos")
        elif epsg == 4326 and unit == "degree" and (
            not -180 <= minx <= 180 or not -180 <= maxx <= 180
            or not -90 <= miny <= 90 or not -90 <= maxy <= 90
        ):
            problems.append("bbox fora da faixa geográfica válida para EPSG 4326")
        else:
            checks.append("bbox")

    geometry = manifest.get("geometry")
    if (not isinstance(geometry, list) or not geometry
            or any(item not in ALLOWED_GEOMETRIES for item in geometry)):
        problems.append("geometrias ausentes ou não permitidas")
    else:
        checks.append("geometry")

    operations = manifest.get("operations")
    if not isinstance(operations, list) or not operations:
        problems.append("operações obrigatórias ausentes")
        operations = []
    else:
        checks.append("operations")
    for index, operation in enumerate(operations):
        if not isinstance(operation, Mapping):
            problems.append(f"operação {index} deve ser um objeto")
            continue
        name = _text(operation.get("name"))
        parameters = operation.get("parameters")
        if name not in ALLOWED_OPERATIONS:
            problems.append(f"operação desconhecida: {name or 'vazia'}")
            continue
        if not isinstance(parameters, Mapping):
            problems.append(f"{name} exige parâmetros em objeto")
            continue
        if name == "kde" and not (
            (_number(parameters.get("bandwidth")) or 0) > 0
            and _positive_int(parameters.get("grid_size"))
        ):
            problems.append("kde exige bandwidth positivo e grid_size inteiro positivo")
        if name == "cog" and not (
            parameters.get("tiled") is True and _text(parameters.get("overviews"))
        ):
            problems.append("cog exige tiled=true e overviews declarados")
        if name == "multicriteria":
            weights = parameters.get("weights")
            values = [_number(value) for value in weights.values()] if isinstance(weights, Mapping) else []
            total = sum(value or 0 for value in values)
            if (not values or any(value is None or value <= 0 for value in values)
                    or abs(total - 1.0) > 1e-6 or parameters.get("sensitivity") is not True):
                problems.append("multicriteria exige pesos positivos somando 1 e sensitivity=true")
        if name == "infer" and not (
            _text(parameters.get("model"))
            and (_number(parameters.get("threshold")) or -1) in range(0, 2)
        ):
            problems.append("infer exige model e threshold entre 0 e 1")
        if name == "reproject" and not str(parameters.get("target_epsg") or "").strip().isdigit():
            problems.append("reproject exige target_epsg numérico")

    validation = manifest.get("validation")
    if not isinstance(validation, Mapping):
        problems.append("validação obrigatória ausente")
        validation = {}
    artifacts = validation.get("artifacts")
    if (_text(validation.get("method")) and validation.get("human_review") is True
            and isinstance(artifacts, list) and artifacts):
        checks.append("human_review")
    else:
        problems.append("validação exige method, human_review=true e artifacts não vazio")

    for phrase in _forbidden_in(manifest):
        problems.append(f"overclaim detectado: {phrase}")

    unique_checks = list(dict.fromkeys(checks))
    unique_problems = list(dict.fromkeys(problems))
    return {"ok": not unique_problems, "problems": unique_problems, "checks": unique_checks}


def answer_geospatial_request(
    task: str,
    manifest: Mapping[str, Any] | None = None,
    context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Devolve o contrato do especialista; sem evidência suficiente, bloqueia."""
    plan = build_geospatial_plan(task, context)
    limitations = [
        "Planejador determinístico: nenhuma operação GDAL/QGIS/GeoAI foi executada.",
        "Não afirma precisão cartográfica, adequação normativa ou qualidade científica.",
        "Atribuição obrigatória preservada: Ujaval Gandhi; Spatial Thoughts; CC BY 4.0 (obra derivada).",
        f"Fonte R1334 registrada: {SOURCE_URL} (SHA-256 {SOURCE_SHA256}).",
    ]
    if manifest is None:
        return {
            "status": "blocked",
            "findings": ["Manifest de dados ausente; não é possível emitir achados."],
            "evidence": [],
            "limitations": limitations,
        }

    validation = validate_geospatial_manifest(manifest)
    manifest_sha256 = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode("utf-8")
    ).hexdigest()
    evidence = {
        "kind": "geospatial_plan",
        "spec_id": SPEC_ID,
        "r1334_spec_id": R1334_SPEC_ID,
        "source_sha256": SOURCE_SHA256,
        "manifest_sha256": manifest_sha256,
        "family": plan["family"],
        "context_sha256": plan["context_sha256"],
        "validation": {"ok": validation["ok"], "checks": validation["checks"]},
    }
    findings = [
        f"Família classificada: {plan['family']}.",
        "Validação da manifest: " + ("ok" if validation["ok"] else "partial") + ".",
    ]
    findings.extend(_sanitize(problem) for problem in validation["problems"])

    blocked: list[str] = []
    if context and context.get("gpu_available") is False:
        blocked.append("GPU indisponível para a etapa GeoAI; execute apenas com recurso declarado.")
    if context and context.get("labels_reviewed") is False:
        blocked.append("Rótulos/referências não revisados; inferência permanece bloqueada.")
    findings.extend(blocked)

    status = "blocked" if blocked else ("ok" if validation["ok"] else "partial")
    result = {"status": status, "findings": findings, "evidence": evidence,
              "limitations": limitations}
    if _forbidden_in(result):
        result["status"] = "blocked"
        result["findings"] = [_sanitize(item) for item in findings]
    return result
