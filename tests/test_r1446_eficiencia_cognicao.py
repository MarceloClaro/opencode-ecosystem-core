"""R1446: carga de specs em lote, frontmatter via libyaml e recuperação ranqueada.

Todo estado é gravado no diretório temporário do teste; nenhuma inferência externa.
"""

from __future__ import annotations

import glob
import importlib
import os
import re
import sqlite3

import pytest
import yaml

metabus_module = importlib.import_module("mci.metabus")
spec_engine = importlib.import_module("sdd.spec_engine")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def isolated_bus(monkeypatch, tmp_path):
    state_dir = tmp_path / ".mci_state"
    state_dir.mkdir()
    monkeypatch.setattr(metabus_module, "MEMORY_FILE", str(state_dir / "shared_memory.json"))
    monkeypatch.setattr(metabus_module, "EVENTS_FILE", str(state_dir / "metabus_events.jsonl"))
    monkeypatch.setattr(metabus_module, "DATABASE_FILE", str(state_dir / "metabus.sqlite3"),
                        raising=False)
    memory = metabus_module.MetacognitiveMemory()
    bus = metabus_module.metabus
    monkeypatch.setattr(bus, "memory", memory)
    monkeypatch.setattr(bus, "subscribers", {})
    return bus, state_dir / "metabus.sqlite3"


def _event_rows(database_path):
    with sqlite3.connect(database_path) as connection:
        return [row[0] for row in connection.execute("SELECT topic FROM events ORDER BY seq")]


# ---------------------------------------------------------------- R1446-1

def test_publish_many_grava_em_uma_transacao_e_despacha_em_ordem(isolated_bus, monkeypatch):
    bus, database_path = isolated_bus
    store = bus.memory._ensure_store()
    transactions = []
    original = store._transaction

    def counting_transaction():
        transactions.append(1)
        return original()

    monkeypatch.setattr(store, "_transaction", counting_transaction)
    seen = []
    bus.subscribe("lote.a", lambda event: seen.append(event["payload"]["n"]))
    bus.subscribe("*", lambda event: seen.append(("*", event["topic"])))

    dispatched = bus.publish_many(
        [("lote.a", {"n": 1}), ("lote.b", {"n": 2}), ("lote.a", {"n": 3})],
        source_agent="teste",
    )

    assert len(transactions) == 1
    assert _event_rows(database_path) == ["lote.a", "lote.b", "lote.a"]
    assert seen == [1, ("*", "lote.a"), ("*", "lote.b"), 3, ("*", "lote.a")]
    assert dispatched == 5


def test_publish_many_falha_fechado_sem_despachar(isolated_bus, monkeypatch):
    bus, database_path = isolated_bus
    store = bus.memory._ensure_store()
    seen = []
    bus.subscribe("lote.a", seen.append)

    def broken(events):
        raise RuntimeError("disco cheio")

    monkeypatch.setattr(store, "append_events", broken)
    with pytest.raises(RuntimeError):
        bus.publish_many([("lote.a", {"n": 1}), ("lote.a", {"n": 2})])
    assert seen == []
    assert _event_rows(database_path) == []


def _write_spec(directory, number):
    (directory / f"SPEC-TEST-{number}.md").write_text(
        f"---\nspec_id: SPEC-TEST-{number}\ntitle: Spec {number}\ncomponent: c{number}\n"
        f"status: specified\n---\n\n# Spec {number}\n\n- `T{number}-1` — critério\n",
        encoding="utf-8",
    )


def test_carga_de_specs_publica_os_mesmos_eventos_em_lote(isolated_bus, monkeypatch, tmp_path):
    bus, database_path = isolated_bus
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir()
    for number in (1, 2, 3):
        _write_spec(specs_dir, number)
    store = bus.memory._ensure_store()
    single_appends = []
    original_append = store.append_event
    monkeypatch.setattr(store, "append_event",
                        lambda event: (single_appends.append(event), original_append(event)))
    received = []
    bus.subscribe("sdd.spec.loaded", received.append)

    # ``SpecRegistry.__new__`` devolve o singleton global; ``object.__new__``
    # cria uma instância separada, sem tocar no registro do processo.
    registry = object.__new__(spec_engine.SpecRegistry)
    registry.specs = {}
    registry._formal_sources = {}
    registry.ambiguous_spec_sources = {}
    loaded = spec_engine.SpecRegistry.load_formal_specs(registry, str(specs_dir))

    assert loaded == 3
    assert single_appends == []
    assert [event["payload"]["spec_id"] for event in received] == [
        "SPEC-TEST-1", "SPEC-TEST-2", "SPEC-TEST-3"]
    assert {event["source"] for event in received} == {"spec_registry"}
    assert set(received[0]["payload"]) == {
        "spec_id", "title", "status", "criteria_count", "subsystem",
        "evidence_contract_mode", "evidence_contract_valid"}
    assert received[0]["payload"]["subsystem"] == "sdd"
    assert _event_rows(database_path) == ["sdd.spec.loaded"] * 3


# ---------------------------------------------------------------- R1446-2

def _reference_frontmatter(content):
    match = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
    if not match:
        return {}
    text = match.group(1)
    try:
        meta = yaml.load(text, Loader=yaml.SafeLoader) or {}
    except yaml.YAMLError:
        meta = {}
        for line in text.splitlines():
            if ":" in line:
                key, _, value = line.partition(":")
                meta[key.strip()] = value.strip()
    return dict(meta) if isinstance(meta, dict) else {}


def test_frontmatter_com_libyaml_equivale_ao_parser_python_em_todas_as_specs():
    paths = sorted(glob.glob(os.path.join(REPO_ROOT, "specs", "SPEC-*.md")))
    assert len(paths) > 100
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            content = handle.read()
        assert spec_engine._parse_spec_frontmatter(content) == _reference_frontmatter(content), path
    if getattr(yaml, "__with_libyaml__", False):
        assert spec_engine._FRONTMATTER_LOADER is yaml.CSafeLoader
    else:
        assert spec_engine._FRONTMATTER_LOADER is yaml.SafeLoader


# ---------------------------------------------------------------- R1446-3

def test_busca_ignora_acentos_em_portugues(isolated_bus):
    bus, _ = isolated_bus
    ident = bus.memory.record_observation(
        "auditor", "Validação da correlação", {"nota": "Hipótese refutada"})

    for query in ("validacao", "VALIDAÇÃO", "correlacao", "hipotese refutada"):
        assert [entry["id"] for entry in bus.memory.search_memory(query)] == [ident], query
        assert [entry["id"] for entry in bus.memory.rank_memory(query)] == [ident], query


def test_rank_memory_ordena_por_relevancia_e_nao_so_por_recencia(isolated_bus):
    bus, _ = isolated_bus
    memory = bus.memory
    strong = memory.record_observation(
        "auditor", "checksum divergente no pacote científico",
        {"causa": "checksum divergente", "estratégia": "recalcular checksum do pacote"})
    memory.record_observation("auditor", "rotina neutra", {"status": "ok"})
    weak = memory.record_observation("auditor", "pacote enviado", {"status": "ok"})

    ranked = memory.rank_memory("checksum divergente pacote", limit=5)

    assert [entry["id"] for entry in ranked] == [strong, weak]
    assert ranked[0]["relevance"] > ranked[1]["relevance"] > 0
    assert all(entry["kind"] == "episodic" for entry in ranked)
    # A busca legada continua ordenada por recência.
    assert memory.search_memory("checksum divergente pacote")[0]["id"] == strong


def test_rank_memory_inclui_licoes_semanticas_e_respeita_limite(isolated_bus):
    bus, _ = isolated_bus
    memory = bus.memory
    memory.upsert_semantic_topic("revisão por pares",
                                 lesson="Exigir pré-registro antes da análise estatística.")
    for index in range(6):
        memory.record_observation("a", f"análise estatística {index}", {"i": index})

    ranked = memory.rank_memory("pre-registro analise estatistica", limit=3)

    assert len(ranked) == 3
    assert ranked[0]["kind"] == "semantic"
    assert ranked[0]["topic"] == "revisão por pares"
    assert memory.rank_memory("pre-registro", limit=0) == []
    assert memory.rank_memory("   ") == []
    with pytest.raises(ValueError):
        memory.rank_memory("x", limit=1001)


def test_rank_memory_nao_promove_confianca(isolated_bus):
    bus, _ = isolated_bus
    memory = bus.memory
    memory.add_reflection("agente", "tarefa de síntese", "lição sobre síntese", 0.7)
    before = dict(memory.confidence_ledger)
    episodes_before = len(memory.episodic)

    memory.rank_memory("síntese", limit=5)

    assert memory.confidence_ledger == before
    assert len(memory.episodic) == episodes_before


# ---------------------------------------------------------------- R1446-4

def test_perceive_preserva_chaves_e_acrescenta_memorias_relevantes(isolated_bus):
    bus, _ = isolated_bus
    from marceloclaro.orchestrator import MarceloClaroOrchestrator

    bus.memory.record_observation("auditor", "revisão de métodos quantitativos",
                                  {"lição": "verificar poder estatístico"})
    for index in range(4):
        bus.memory.record_observation("auditor", f"assunto alheio {index}", {"i": index})

    orchestrator = MarceloClaroOrchestrator.__new__(MarceloClaroOrchestrator)
    result = orchestrator.perceive("metodos quantitativos", limit=2)

    assert {"recent_context", "lessons", "confidence_ledger", "relevant_memories"} <= set(result)
    assert len(result["recent_context"]) == 2
    assert all("revisão de métodos" not in entry["context"] for entry in result["recent_context"])
    assert [entry["context"] for entry in result["relevant_memories"]] == [
        "revisão de métodos quantitativos"]
