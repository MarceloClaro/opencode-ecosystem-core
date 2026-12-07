"""SPEC-935-R1437 — contratos do vídeo de apresentação do OpenCode Ecosystem Core.

Os testes C1–C6 são herméticos sobre o roteiro e o ledger. C7/C8 dependem da mídia
e são marcados como não executados quando ela ainda não existe (RED legítimo).
Nada aqui prova qualidade estética, sincronia perfeita ou valor pedagógico.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "pilots" / "r1437-core-apresentacao"
ROTEIRO = PILOT / "roteiro.json"
CLAIMS = PILOT / "claims.json"
OUT = PILOT / "out"
VIDEO = OUT / "core-apresentacao.mp4"
SRT = OUT / "core-apresentacao.srt"
MANIFESTO = OUT / "manifesto.json"

LAYOUTS = {
    "hook", "autor", "cards", "stats", "quote", "flow", "layers", "hub",
    "router", "duas_colunas", "gate", "pipeline", "tabela", "atividade",
    "barras", "terminal", "referencias",
}
BANNED = [
    "superhuman", "super-humano", "superioridade comprovada", "comprovadamente superior",
    "melhor que o langgraph", "melhor que o crewai", "melhor que o autogen",
    "melhor que o metagpt", "validado externamente", "validação externa confirmada",
    "qualis a1 garantido", "aceite garantido", "aprendizagem garantida",
    "100% correto", "100% de acerto", "sem erros", "livre de erros", "infalível",
]
# Proibição semântica, não lexical: a forma negada é exatamente o limite desejado.
NEGACAO = re.compile(r"(?:não|nunca|jamais|sem|nem)\s+(?:\w+\s+){0,2}substitui o (?:professor|docente)")


@pytest.fixture(scope="module")
def roteiro():
    return json.loads(ROTEIRO.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ledger():
    return json.loads(CLAIMS.read_text(encoding="utf-8"))


def _texto(cena):
    return " ".join(cena["narracao"])


def test_c1_cenas_completas(roteiro):
    assert len(roteiro["cenas"]) >= 20
    ids = set()
    for cena in roteiro["cenas"]:
        for campo in ("id", "kicker", "layout", "titulo", "funcao", "narracao"):
            assert cena.get(campo), (cena.get("id"), campo)
        assert cena["layout"] in LAYOUTS, cena["layout"]
        assert isinstance(cena["dados"], dict) and cena["dados"]
        assert cena["id"] not in ids
        ids.add(cena["id"])
        assert 1 <= len(cena["narracao"]) <= 6
        for linha in cena["narracao"]:
            assert isinstance(linha, str) and len(linha.strip()) >= 12
            assert len(linha) <= 620, (cena["id"], len(linha))


def test_c2_roadmap_coerente(roteiro):
    cenas = {c["id"]: c for c in roteiro["cenas"]}
    abertura = _texto(cenas["S01"]) + " " + _texto(cenas["S03"])
    sintese = _texto(cenas["S25"])
    for termo in ("orquestr", "diferenc", "pesquisador", "mediador"):
        assert termo in abertura.lower(), termo
    for termo in ("evidência antes da narrativa", "falhar fechado", "pesquisador", "mediador"):
        assert termo in sintese.lower(), termo
    # os três cartões da síntese repetem os três pontos do roteiro
    titulos = [c["titulo"].lower() for c in cenas["S25"]["dados"]["cartoes"]]
    assert any("evidência antes da narrativa" in t for t in titulos)
    assert any("falhar fechado" in t for t in titulos)
    assert any("pesquisador" in t and "mediador" in t for t in titulos)


def test_c3_claims_com_fonte(roteiro, ledger):
    texto = " ".join(_texto(c) for c in roteiro["cenas"]).lower()
    ids = set()
    for claim in ledger["claims"]:
        for campo in ("id", "tipo", "afirmacao", "fonte", "data"):
            assert claim.get(campo), (claim.get("id"), campo)
        assert claim["id"] not in ids
        ids.add(claim["id"])
    # afirmações numéricas centrais precisam estar no ledger
    esperados = {
        "inv_agentes": "trezentos e quarenta e um agentes",
        "inv_mcp": "vinte e sete servidores",
        "inv_comandos": "quarenta comandos",
        "inv_checks": "vinte e duas verificações",
        "trust": "setenta por cento",
        "gate_fail_closed": "cinco critérios",
        "bcg": "razão de chances",
        "pedagio_pt": "quinze a vinte e nove por cento",
        "rubrica": "rubrica vale cem pontos",
        "router_hashing": "sessenta e quatro dimensões",
    }
    for cid, trecho in esperados.items():
        assert cid in ids, cid
        assert trecho in texto, trecho
    # nenhuma afirmação de desempenho comparativo é apresentada como medida
    assert "nao_medido" in ledger and ledger["nao_medido"]


def test_c4_sem_overclaim(roteiro):
    for cena in roteiro["cenas"]:
        texto = (json.dumps(cena, ensure_ascii=False)).lower()
        for frase in BANNED:
            assert frase not in texto, (cena["id"], frase)
    # "substituir o professor" só é aceitável quando negado; sem negação, é overclaim
    for cena in roteiro["cenas"]:
        texto = json.dumps(cena, ensure_ascii=False).lower()
        for m in re.finditer(r"substitui o (?:professor|docente)", texto):
            trecho = texto[max(0, m.start() - 40):m.end()]
            assert NEGACAO.search(trecho), (cena["id"], trecho)
    # a comparação precisa se declarar não-benchmark
    comp = next(c for c in roteiro["cenas"] if c["layout"] == "tabela")
    assert "não há benchmark" in _texto(comp).lower()
    assert "não medida" in comp["dados"]["nota"].lower() or "não medida" in _texto(comp).lower() \
        or "não é" in comp["dados"]["nota"].lower()


def test_c5_cobertura(roteiro):
    layouts = [c["layout"] for c in roteiro["cenas"]]
    for layout in ("autor", "flow", "hub", "router", "duas_colunas", "gate", "cards", "tabela"):
        assert layout in layouts, layout
    texto = " ".join(json.dumps(c, ensure_ascii=False) for c in roteiro["cenas"]).lower()
    # autor e origem
    for termo in ("marcelo claro laranjeira", "ciência da educação", "crateús"):
        assert termo in texto, termo
    # orquestração
    for termo in ("perceber", "especificar", "delegar", "executar", "verificar", "refletir",
                  "blackboard", "metabus", "feature hashing", "softmax", "trust"):
        assert termo in texto, termo
    # sistemas similares (pelo menos quatro) e o arquivamento do autogen
    for termo in ("langgraph", "crewai", "metagpt", "microsoft agent framework", "autogen"):
        assert termo in texto, termo
    assert "arquivado" in texto
    # professor pesquisador e mediador, com base curricular
    for termo in ("freire", "b n c c", "unesco", "pesquisador", "mediador", "l g p d"):
        assert termo in texto, termo
    # limitações explícitas
    for termo in ("não é validação externa", "não substitui o professor", "não prova aprendizagem"):
        assert termo in texto, termo


def _duracao_audio(segundos: float) -> float:
    return segundos


def test_c6_legendas_e_duracao():
    if not SRT.exists():
        pytest.skip("RED: legenda ainda não gerada")
    conteudo = SRT.read_text(encoding="utf-8")
    blocos = [b for b in re.split(r"\n\s*\n", conteudo.strip()) if b.strip()]
    assert len(blocos) >= 60
    anterior_fim = 0.0
    for bloco in blocos:
        linhas = bloco.splitlines()
        assert len(linhas) >= 3
        tempo = re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", linhas[1])
        assert tempo, linhas[1]
        h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(v) for v in tempo.groups())
        ini = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000
        fim = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        assert fim > ini >= anterior_fim - 1e-6
        anterior_fim = fim
        texto = "\n".join(linhas[2:])
        assert len(linhas[2:]) <= 2, texto
        dur = fim - ini
        cps = len(re.sub(r"<[^>]+>", "", texto)) / dur
        assert cps <= 17.5, (texto, cps)
        assert 0.7 <= dur <= 8.0, (texto, dur)


def test_c7_video_final():
    if not VIDEO.exists():
        pytest.skip("RED: vídeo ainda não renderizado")
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(VIDEO)],
        capture_output=True, text=True, check=True).stdout)
    streams = probe["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    audio = next(s for s in streams if s["codec_type"] == "audio")
    assert (video["width"], video["height"]) == (1920, 1080)
    assert video["codec_name"] == "h264"
    num, den = video["r_frame_rate"].split("/")
    assert math.isclose(int(num) / int(den), 30.0)
    assert audio["codec_name"] == "aac"
    assert any(s["codec_type"] == "subtitle" for s in streams), "faixa de legenda ausente"
    assert probe["format"].get("tags", {}).get("title")
    dur = float(probe["format"]["duration"])
    timeline = json.loads((OUT / "timeline.json").read_text(encoding="utf-8"))
    assert abs(dur - timeline["duracao_total"]) <= 0.35, (dur, timeline["duracao_total"])
    qa = json.loads((OUT / "qa.json").read_text(encoding="utf-8"))
    assert qa["checks"]["loudness"]["ok"] is True, qa["checks"]["loudness"]
    assert qa["checks"]["black"]["ok"] is True, qa["checks"]["black"]
    assert qa["status"] == "pass", qa["status"]


def test_c8_manifesto_e_nao_publicacao():
    if not MANIFESTO.exists():
        pytest.skip("RED: manifesto ainda não gerado")
    manifesto = json.loads(MANIFESTO.read_text(encoding="utf-8"))
    assert manifesto["publicado"] is False
    assert manifesto["revisao_humana"] == "pendente"
    assert manifesto["voz"] == "sintetica_piper_pt_BR-faber-medium"
    for rel in ("roteiro.json", "claims.json", "render.py", "build.py"):
        assert rel in manifesto["hashes"], rel
        alvo = PILOT / rel
        assert alvo.is_file(), rel
        import hashlib
        assert hashlib.sha256(alvo.read_bytes()).hexdigest() == manifesto["hashes"][rel]
    assert VIDEO.name in manifesto["saida"]["arquivo"]
