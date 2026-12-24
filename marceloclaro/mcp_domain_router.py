# -*- coding: utf-8 -*-
"""
MCP & Agent Domain Router — Orquestrador MarceloClaro
=====================================================
Integra o orquestrador central `marceloclaro` aos domínios especializados de
agentes e servidores MCP do OpenCode CLI:
  - Pesquisa Quântica (quantum)
  - Edição de Vídeos & Audiovisual (video)
  - Geoprocessamento & Geociências (geoprocessing)
  - NotebookLM & Google Colab (notebooklm_colab)
  - Pesquisa Científica, MASWOS & Bio/LaTeX (science_maswos)
  - Educação Brasileira, BNCC & SPAECE (education_br)
  - Engenharia de Software, REA & Deploy (engineering_rea)
  - Núcleo Metacognitivo Base (core)

Permite:
  1. Detectar automaticamente 1 ou mais domínios a partir da descrição da tarefa.
  2. Recomendar agentes roteáveis, capacidades Blackboard A2A e MCPs exatos.
  3. Ativar/desativar perfis de MCP em `opencode.json` (com backup `.bak`) para
     evitar saturação de contexto mantendo servidores saudáveis e `burp` isolado.
"""

from __future__ import annotations

import argparse
import json
import shutil
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


# Servidores com falha conhecida ou que só devem ser ligados sob demanda explícita
DEFAULT_KEEP_DISABLED: Set[str] = {"burp", "github-core"}


DOMAIN_PROFILES: Dict[str, Dict[str, Any]] = {
    "core": {
        "label": "Núcleo Metacognitivo & Orquestração",
        "always_include_mcps": True,
        "keywords": [
            "orquestrar", "orquestrador", "marceloclaro", "blackboard",
            "metabus", "sdd", "tdd", "spec", "planejar", "delegar",
        ],
        "mcps": [
            "metacognitive-interconnect",
            "antigravity-bridge",
            "filesystem",
            "fetch",
            "opencode_console",
            "sequential-thinking",
        ],
        "agents": [
            "marceloclaro",
            "master-orchestrator",
            "stage-orchestrator",
            "auditor",
            "reviewer",
        ],
        "capabilities": ["orchestration", "coordination", "audit", "verification"],
        "handoff_protocol": (
            "Consultar MetaBus (metacognitive-interconnect) antes de delegar, "
            "formalizar SPEC antes de implementar e registrar reflexão ao concluir."
        ),
    },
    "quantum": {
        "label": "Pesquisa Quântica, Circuitos & Modelagem Molecular",
        "keywords": [
            "quantica", "quantico", "quantum", "qiskit", "pennylane", "cirq",
            "qubit", "qubits", "hamiltonian", "hamiltoniano", "vqe", "qaoa",
            "circuito quantico", "simulador quantico", "molecular energy",
            "ansatz", "entanglement", "emaranhamento", "polymath", "bloch",
        ],
        "mcps": [
            "polymath-labs-mcp",
            "scientific-data",
            "arxiv-mcp",
            "colab-mcp",
            "oa-resolver",
            "latexmk-mcp",
            "sequential-thinking",
        ],
        "agents": [
            "27_agente_computacao_quantica_aplicada",
            "quantum-nexus-phd",
            "24_agente_quimioinformatica_modelagem_molecular",
            "21_agente_matematica_aplicada_modelagem_formal",
            "28_agente_benchmarking_ablacao_robustez",
            "42_agente_desenvolvedor_cientista_computacao",
        ],
        "capabilities": [
            "quantum", "qiskit", "simulation", "formal_modeling",
            "molecular_modeling", "benchmarking",
        ],
        "handoff_protocol": (
            "Congelar especificação de Hamiltoniano/observáveis e baselines clássicos "
            "antes de executar em simulador ou Colab; validar seeds, shots e incerteza."
        ),
    },
    "video": {
        "label": "Edição de Vídeos, Audiovisual, Dublagem & Remotion",
        "keywords": [
            "video", "videos", "edicao de video", "editar video", "dublagem",
            "dubbing", "remotion", "ffmpeg", "hdr", "tiangong", "dramaturgo",
            "roteiro", "legenda", "ass", "cena", "shot", "render", "audiovisual",
            "animacao", "mira", "reels", "shorts", "corte de video", "montagem",
        ],
        "mcps": [
            "editor-local",
            "dubbing-local",
            "remotion-audit",
            "tiangong-hdr",
            "storage-operator",
            "desktop-operator",
            "colab-mcp",
        ],
        "agents": [
            "mira-new",
            "mira-planner",
            "mira-get-videos",
            "mira-animator",
            "mira-validator",
            "image-specialist",
            "26_agente_visao_computacional_multimodal",
        ],
        "capabilities": [
            "video_editing", "dubbing", "audiovisual", "remotion",
            "hdr_mastering", "visualization", "multimodal",
        ],
        "handoff_protocol": (
            "Executar edição/dublagem via editor-local e dubbing-local, auditar "
            "composições com remotion-audit/tiangong-hdr e despachar I2V pesado para colab-mcp."
        ),
    },
    "geoprocessing": {
        "label": "Geoprocessamento, Cartografia, Geociências & IBGE",
        "keywords": [
            "geoprocessamento", "gis", "sig", "qgis", "cartografia", "mapa",
            "mapas", "geoespacial", "geociencia", "geociencias", "geoscience",
            "satelite", "sensoriamento remoto", "ndvi", "lidar", "shapefile",
            "geojson", "geotiff", "raster", "sirgas", "epsg", "ibge", "censo",
            "bacia hidrografica", "geomaker", "coordenadas",
        ],
        "mcps": [
            "gis-analysis",
            "geoscience-data",
            "ibge-br",
            "duckdb-analytics",
            "scientific-data",
            "storage-operator",
        ],
        "agents": [
            "41_agente_gis_geoprocessamento_cartografia",
            "43_agente_satelite_bioinformatica_omics",
            "35_agente_coleta_datasets_reais",
            "08_agente_visualizacao_evidencia_grafica",
            "18_agente_engenharia_dados_datasets_proveniencia",
        ],
        "capabilities": [
            "gis", "geoprocessing", "cartography", "remote_sensing",
            "geoscience", "spatial_analysis", "data_analysis",
        ],
        "handoff_protocol": (
            "Declarar CRS/EPSG (ex.: SIRGAS 2000 / WGS84), fonte oficial (IBGE/satélite), "
            "resolução espacial e metadados de proveniência antes de gerar mapas ou métricas."
        ),
    },
    "notebooklm_colab": {
        "label": "NotebookLM, Google Colab, Gemini CLI & Curadoria de Fontes",
        "keywords": [
            "notebooklm", "notebook lm", "colab", "google colab", "jupyter",
            "ipynb", "gpu", "tpu", "gemini-mcp", "gemini cli", "markitdown",
            "litert", "podcast", "audio overview", "caderno de fontes",
            "drive", "storage",
        ],
        "mcps": [
            "colab-mcp",
            "gemini-mcp",
            "markitdown",
            "litert-lm",
            "storage-operator",
            "fetch",
            "oa-resolver",
        ],
        "agents": [
            "gemini-notebooklm-bridge",
            "gemini-cli",
            "litert-lm-agent",
            "cloud-data-infra-generalist",
            "17_agente_framework_reprodutivel_ambientes",
            "researcher",
        ],
        "capabilities": [
            "notebooklm", "colab", "jupyter", "document_conversion",
            "gpu_compute", "knowledge_synthesis",
        ],
        "handoff_protocol": (
            "Converter PDFs/DOCX/web via markitdown antes de ingerir no NotebookLM "
            "(gemini-notebooklm-bridge); executar experimentos GPU/Python reproduzíveis via colab-mcp."
        ),
    },
    "science_maswos": {
        "label": "Pesquisa Científica, MASWOS Qualis A1, LaTeX & Bio/Dados",
        "keywords": [
            "artigo", "maswos", "qualis", "revisao sistematica", "prisma",
            "meta-analise", "grade", "latex", "bibtex", "abnt", "doi",
            "scielo", "doaj", "semantic scholar", "arxiv", "pubmed", "biomcp",
            "bioinformatica", "clinico", "manuscrito", "tese", "dissertacao",
        ],
        "mcps": [
            "artigo-academico-mcp",
            "arxiv-mcp",
            "oa-resolver",
            "biomcp",
            "latexmk-mcp",
            "scientific-data",
            "duckdb-analytics",
            "markitdown",
        ],
        "agents": [
            "00_editor_chefe_phd",
            "02_agente_busca_curadoria",
            "03_agente_evidencias_citacoes",
            "07_agente_estatistica_analise",
            "12_agente_auditoria_bibliografica_abnt",
            "13_agente_qa_qualis_a1",
            "36_agente_exportacao_latex_pdf",
            "23_agente_bioinformatica_omicas",
            "academic_writer",
            "researcher",
        ],
        "capabilities": [
            "academic_writing", "qualis_a1", "research", "literature_review",
            "statistics", "citations", "latex", "bioinformatics",
        ],
        "handoff_protocol": (
            "Aplicar Open Science Retrieval First (OpenAlex, Crossref, Europe PMC, arXiv, "
            "SciELO, DOAJ, Semantic Scholar), verificar DOIs/recibos e compilar via latexmk-mcp."
        ),
    },
    "education_br": {
        "label": "Educação Brasileira, BNCC, CAEd/SPAECE & Legislação",
        "keywords": [
            "bncc", "spaece", "caed", "saeb", "ideb", "escola", "gestao escolar",
            "educacao", "legislacao educacional", "ldb", "pne", "matricula",
            "crateus", "ceara", "sefor", "crede", "pedagogico", "curriculo",
        ],
        "mcps": [
            "bncc",
            "caed-spaece-data",
            "educacao-legislacao",
            "ibge-br",
            "duckdb-analytics",
            "markitdown",
        ],
        "agents": [
            "researcher",
            "07_agente_estatistica_analise",
            "auxjuris_legal_research",
            "technical-writer",
        ],
        "capabilities": [
            "education", "bncc", "educational_assessment", "legal", "data_analysis",
        ],
        "handoff_protocol": (
            "Ancorar análises pedagógicas e indicadores em bncc, caed-spaece-data, "
            "educacao-legislacao e ibge-br com citação explícita de ano e norma."
        ),
    },
    "engineering_rea": {
        "label": "Engenharia de Software, REA, Scanners & Web Deploy",
        "keywords": [
            "engenharia reversa", "rea", "binario", "elf", "asar", "electron",
            "codigo", "refactor", "bug", "pytest", "deploy", "vercel", "web",
            "pypi", "scanner", "seguranca", "serena", "colibri", "arquitetura",
        ],
        "mcps": [
            "rea",
            "serena-core",
            "scanners-mcp",
            "pypi-search",
            "web-deploy-mcp",
            "colibri-mcp",
            "ecosystem-network",
            "desktop-operator",
        ],
        "agents": [
            "coder",
            "architect",
            "code-reviewer",
            "test-engineer",
            "security-auditor",
            "reversa",
            "reversa-architect",
            "pypi-searcher",
            "web-developer",
        ],
        "capabilities": [
            "python", "code_review", "architecture", "reverse_engineering",
            "security", "diagnostics", "web_deploy",
        ],
        "handoff_protocol": (
            "Aplicar ciclo SDD/TDD estrito; em inspeção REA garantir execução estática "
            "sem rodar o binário alvo e validar recibo SHA-256 antes/depois."
        ),
    },
}


def detect_domains(task_text: str) -> List[str]:
    """Detecta todos os domínios relevantes para uma tarefa (ordenados por afinidade)."""
    norm_text = _norm(task_text)
    scores: List[tuple[int, str]] = []
    for domain_id, profile in DOMAIN_PROFILES.items():
        if domain_id == "core":
            continue
        hits = sum(1 for kw in profile["keywords"] if _norm(kw) in norm_text)
        if hits > 0:
            scores.append((hits, domain_id))
    scores.sort(key=lambda item: (-item[0], item[1]))
    matched = [domain_id for _, domain_id in scores]
    return matched or ["core"]


def build_routing_plan(
    task_text: str,
    active_mcps: Optional[Iterable[str]] = None,
    include_core: bool = True,
) -> Dict[str, Any]:
    """Gera plano estruturado de integração (domínios, agentes, MCPs e capacidades)."""
    detected = detect_domains(task_text)
    profile_ids: List[str] = []
    if include_core:
        profile_ids.append("core")
    for d in detected:
        if d not in profile_ids:
            profile_ids.append(d)

    mcps: List[str] = []
    agents: List[str] = []
    capabilities: List[str] = []
    protocols: Dict[str, str] = {}

    for pid in profile_ids:
        prof = DOMAIN_PROFILES[pid]
        for m in prof["mcps"]:
            if m not in mcps:
                mcps.append(m)
        for a in prof["agents"]:
            if a not in agents:
                agents.append(a)
        for c in prof["capabilities"]:
            if c not in capabilities:
                capabilities.append(c)
        protocols[pid] = prof["handoff_protocol"]

    active_set = set(active_mcps) if active_mcps is not None else None
    missing_mcps = [m for m in mcps if active_set is not None and m not in active_set]

    return {
        "task": task_text,
        "detected_domains": detected,
        "profiles_applied": profile_ids,
        "recommended_agents": agents,
        "recommended_mcps": mcps,
        "required_capabilities": capabilities,
        "missing_or_disabled_mcps": missing_mcps,
        "handoff_protocols": protocols,
        "cli_activate_hint": (
            f"python3 marceloclaro/mcp_domain_router.py apply-profile "
            f"--profiles {' '.join(profile_ids)}"
        ),
    }


def apply_mcp_profile(
    opencode_json_path: Path,
    profiles: List[str],
    keep_disabled: Optional[Set[str]] = None,
    create_backup: bool = True,
) -> Dict[str, Any]:
    """Ativa os MCPs dos perfis escolhidos no opencode.json sem apagar definições."""
    path = Path(opencode_json_path).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    blocked = set(DEFAULT_KEEP_DISABLED if keep_disabled is None else keep_disabled)
    valid_profiles: List[str] = []
    desired_mcps: Set[str] = set()
    for p in profiles:
        if p == "all_healthy":
            for prof in DOMAIN_PROFILES.values():
                desired_mcps.update(prof["mcps"])
            valid_profiles.append("all_healthy")
            continue
        if p not in DOMAIN_PROFILES:
            raise ValueError(f"Perfil desconhecido: {p}. Disponíveis: {sorted(DOMAIN_PROFILES)}")
        valid_profiles.append(p)
        desired_mcps.update(DOMAIN_PROFILES[p]["mcps"])

    data = json.loads(path.read_text(encoding="utf-8"))
    mcp_key = "mcp" if isinstance(data.get("mcp"), dict) else ("mcpServers" if isinstance(data.get("mcpServers"), dict) else None)
    if not mcp_key:
        return {
            "file": str(path),
            "skipped": True,
            "reason": "Seção 'mcp'/'mcpServers' ausente neste arquivo (mantido intacto).",
        }
    mcp_section = data[mcp_key]

    if create_backup:
        backup_path = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup_path)

    enabled_list: List[str] = []
    disabled_list: List[str] = []
    not_installed: List[str] = sorted(desired_mcps - set(mcp_section.keys()))

    for name, cfg in mcp_section.items():
        if not isinstance(cfg, dict):
            continue
        if name in blocked:
            cfg["enabled"] = False
            disabled_list.append(name)
        elif name in desired_mcps:
            cfg["enabled"] = True
            enabled_list.append(name)
        else:
            cfg["enabled"] = False
            disabled_list.append(name)

    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "file": str(path),
        "mcp_key": mcp_key,
        "profiles": valid_profiles,
        "enabled_count": len(enabled_list),
        "enabled": sorted(enabled_list),
        "disabled_count": len(disabled_list),
        "not_installed_in_config": not_installed,
    }


def _load_active_mcps(config_paths: Optional[Iterable[Path]]) -> Optional[Set[str]]:
    if not config_paths:
        return None
    active: Set[str] = set()
    found_any = False
    for config_path in config_paths:
        if not config_path or not config_path.exists():
            continue
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
            section = data.get("mcp") if isinstance(data.get("mcp"), dict) else data.get("mcpServers")
            if isinstance(section, dict):
                found_any = True
                for k, v in section.items():
                    if isinstance(v, dict) and v.get("enabled", True):
                        active.add(k)
        except Exception:
            continue
    return active if found_any else None


def main() -> int:
    ap = argparse.ArgumentParser(prog="mcp_domain_router", description="Roteador de Domínios, Agentes e MCPs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    default_configs = [Path.cwd() / "opencode.json", Path.home() / ".config/opencode/opencode.json"]

    sub.add_parser("list-domains", help="Lista todos os domínios integrados e seus MCPs/agentes")

    p_route = sub.add_parser("route", help="Gera plano de agentes e MCPs para uma tarefa")
    p_route.add_argument("task", help="Descrição da tarefa do usuário")
    p_route.add_argument("--config", type=Path, nargs="+", default=default_configs)

    p_apply = sub.add_parser("apply-profile", help="Ativa perfis de MCP em um ou mais opencode.json")
    p_apply.add_argument(
        "--profiles",
        nargs="+",
        required=True,
        choices=sorted(list(DOMAIN_PROFILES.keys()) + ["all_healthy"]),
    )
    p_apply.add_argument(
        "--config",
        type=Path,
        nargs="+",
        default=default_configs,
    )

    args = ap.parse_args()
    if args.cmd == "list-domains":
        summary = {
            k: {
                "label": v["label"],
                "mcps": v["mcps"],
                "agents": v["agents"],
            }
            for k, v in DOMAIN_PROFILES.items()
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "route":
        active = _load_active_mcps(args.config)
        print(json.dumps(build_routing_plan(args.task, active_mcps=active), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "apply-profile":
        results = [apply_mcp_profile(cfg, args.profiles) for cfg in args.config if cfg.exists()]
        print(json.dumps({"updated": results}, ensure_ascii=False, indent=2))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
