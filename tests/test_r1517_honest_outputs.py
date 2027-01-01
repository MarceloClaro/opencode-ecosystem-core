# -*- coding: utf-8 -*-
"""SPEC-935-R1517 — Saídas honestas: Datajud fail-closed e composer sem alegações fabricadas."""

import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from agentic_science_v2.paper_composer import (
    CrossConsistencyVerifier,
    compose_paper,
)
from legal import DatajudClient, DatajudUnavailableError, LegalDatajudIntegration

FONTE_REAL = {
    "numeroProcesso": "00008323520184013202",
    "classe": {"codigo": 436, "nome": "Procedimento do Juizado Especial Cível"},
    "tribunal": "TJSP",
    "grau": "JE",
    "assuntos": [{"codigo": 1, "nome": "Assunto"}],
    "movimentos": [],
}


@pytest.fixture
def servidor():
    """Servidor local que responde no formato documentado pelo CNJ e grava o pedido."""
    estado = {"pedidos": [], "status": 200}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            corpo = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            estado["pedidos"].append({
                "caminho": self.path,
                "auth": self.headers.get("Authorization"),
                "corpo": json.loads(corpo),
            })
            self.send_response(estado["status"])
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({
                "hits": {"total": {"value": 1}, "hits": [
                    {"_id": "TJSP_436_JE_1", "_source": FONTE_REAL},
                ]},
            }).encode("utf-8"))

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    estado["url"] = f"http://127.0.0.1:{httpd.server_port}"
    yield estado
    httpd.shutdown()
    httpd.server_close()


# ── Datajud ─────────────────────────────────────────────────────────

def test_base_url_is_official_cnj_host():
    assert DatajudClient.BASE_URL == "https://api-publica.datajud.cnj.jus.br"


def test_missing_key_raises_instead_of_returning_mock(monkeypatch):
    monkeypatch.delenv("DATAJUD_API_KEY", raising=False)
    client = DatajudClient()
    with pytest.raises(DatajudUnavailableError):
        client.search("tjsp")
    with pytest.raises(DatajudUnavailableError):
        client.search_all("dano", ["tjsp", "tjrj"])


def test_connection_failure_raises_instead_of_returning_mock(monkeypatch):
    def sem_rede(*args, **kwargs):
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr("urllib.request.urlopen", sem_rede)
    client = DatajudClient(api_key="chave-de-teste")
    with pytest.raises(DatajudUnavailableError):
        client.search("tjsp")
    with pytest.raises(DatajudUnavailableError):
        client.search_all("dano", ["tjsp", "tjrj"])


def test_online_request_follows_documented_protocol(servidor):
    client = DatajudClient(api_key="chave-de-teste", base_url=servidor["url"])
    processos = client.search("tjsp", "0000832-35.2018.4.01.3202")

    pedido = servidor["pedidos"][0]
    assert pedido["caminho"] == "/api_publica_tjsp/_search"
    assert pedido["auth"] == "APIKey chave-de-teste"
    assert pedido["corpo"]["query"] == {
        "match": {"numeroProcesso": "00008323520184013202"}
    }
    assert [p.id for p in processos] == ["TJSP_436_JE_1"]
    assert processos[0].tribunal == "tjsp"
    assert processos[0].simulado is False
    assert "SIMULADO" not in processos[0].ementa_texto


def test_df_uses_tjdft_endpoint_and_formatted_number_is_found(servidor):
    client = DatajudClient(api_key="chave-de-teste", base_url=servidor["url"])
    processo = client.get_process("0000832-35.2018.4.01.3202", "tjdf")
    assert servidor["pedidos"][0]["caminho"] == "/api_publica_tjdft/_search"
    assert processo is not None
    assert processo.tribunal == "tjdf"


def test_partial_failure_is_recorded(monkeypatch):
    client = DatajudClient(api_key="chave-de-teste")

    def request(tribunal, query):
        if tribunal == "tjrj":
            raise DatajudUnavailableError("fora do ar")
        return []

    monkeypatch.setattr(client, "_request", request)
    resultados = client.search_all("dano", ["tjsp", "tjrj"])
    assert resultados == {"tjsp": [], "tjrj": []}
    assert set(client.last_errors) == {"tjrj"}


def test_offline_records_are_labelled_everywhere():
    integration = LegalDatajudIntegration(offline=True)
    processo = integration.load_processes("tjsp")[0]
    assert processo.simulado is True
    assert processo.to_dict()["simulado"] is True
    assert processo.ementa_texto.startswith("[DADO SIMULADO]")
    assert integration.analyze_process(processo)["simulado"] is True

    from legal import LegalKnowledgeBase
    kb = LegalKnowledgeBase()
    kb.load_from_datajud([processo])
    doc = next(d for d in kb._documents.values() if d.id.startswith("datajud_"))
    assert doc.source == "datajud-simulado"
    assert "[DADO SIMULADO]" in doc.title


# ── Paper Composer ──────────────────────────────────────────────────

ALEGACOES_FABRICADAS = [
    "demonstrate significant improvements",
    "comprehensive experimental validation",
    "5-fold cross-validation",
    "p < 0.05",
    "paired t-test",
    "implemented and validated",
    "comprehensive ablation",
    "state-of-the-art baselines",
    "validates the methodological soundness",
    "results validate the effectiveness",
    "demonstrate the effectiveness",
    "code and data are available",
]

DESCOBERTAS = [{"hypothesis": "Hypothesis A improves B", "fitness": 0.92}]


@pytest.mark.parametrize("entradas", [
    {},
    {
        "discoveries": DESCOBERTAS,
        "evidence_graph": {"entities": [{"id": "e1", "type": "paper", "title": "P"}]},
        "review": {"overall_score": 75},
        "revisions": [{"claim_id": "M1", "status": "applied"}],
    },
])
def test_composer_never_asserts_unperformed_work(entradas):
    texto = compose_paper(title="Topic", **entradas)["manuscript"].lower()
    assert [a for a in ALEGACOES_FABRICADAS if a in texto] == []


def test_composer_output_is_marked_as_draft():
    saida = compose_paper(title="Topic", discoveries=DESCOBERTAS)
    assert saida["status"] == "completed"
    assert saida["evidence_kind"] == "template_draft"
    assert saida["evidence_eligible"] is False
    assert saida["human_completion_required"] is True
    assert "DRAFT" in saida["manuscript"].split("## Abstract")[0]
    assert saida["pending_items"]
    assert all(item["text"] in saida["manuscript"] for item in saida["pending_items"])


def test_high_fitness_alone_does_not_verify_a_claim():
    grafo = {"entities": [{"id": "e1", "type": "paper", "title": "P"}], "relations": []}
    saida = CrossConsistencyVerifier().verify_claims_evidence(DESCOBERTAS, grafo)
    assert saida["verified_claims"] == []
    assert saida["unverified_claims"] == ["Hypothesis A improves B"]


@pytest.mark.parametrize("como_dict", [False, True])
def test_claim_linked_to_support_in_graph_is_verified(como_dict):
    entidades = [
        {"id": "e1", "type": "paper", "title": "P"},
        {"id": "e2", "type": "claim", "text": "hypothesis a improves B"},
    ]
    grafo = {
        "entities": {e["id"]: e for e in entidades} if como_dict else entidades,
        "relations": [{"source": "e2", "target": "e1", "type": "supported-by"}],
    }
    saida = CrossConsistencyVerifier().verify_claims_evidence(DESCOBERTAS, grafo)
    assert saida["verified_claims"] == ["Hypothesis A improves B"]
