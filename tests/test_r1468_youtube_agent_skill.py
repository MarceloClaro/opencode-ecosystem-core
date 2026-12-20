from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from integrations.youtube_agent_skill_r1468 import (
    COMMIT,
    SKILLS,
    build_manifest,
    installed_files,
)

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / ".opencode/skills"
SNAPSHOT = ROOT / "external/youtube-agent-skill"
MANIFEST = ROOT / "federation/youtube-agent-skill-r1468.json"

OPENCODE_JSON_SHA = "1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8"
ACTIVATED_JSON_SHA = "f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4"

TOOL_FILES = (
    "yt-chapters/chapters.py",
    "yt-edit/deadair.py",
    "yt-package/title.py",
    "yt-retention/retention.py",
    "yt-script/hookscore.py",
    "yt-viral/swipe.py",
)
FORBIDDEN_IMPORTS = {"requests", "urllib", "http", "socket", "subprocess", "shutil", "ctypes"}
FORBIDDEN_CALLS = {"eval", "exec", "system", "popen", "remove", "unlink", "rmdir", "removedirs",
                  "rmtree", "write_text", "write_bytes"}

SAMPLE_SRT = """1
00:00:00,000 --> 00:00:04,000
Bem-vindos ao canal hoje vamos falar de cozinha.

2
00:00:04,000 --> 00:00:07,000
A primeira coisa que voce precisa saber e sobre o fogo.

3
00:00:11,000 --> 00:00:14,000
Use sal grosso na carne antes de assar.

4
00:00:14,000 --> 00:00:16,000
um, so yeah

5
00:00:16,000 --> 00:00:19,000
A primeira coisa que voce precisa saber e temperar.

6
00:00:19,000 --> 00:00:23,000
Depois deixe a massa descansar por trinta minutos.

7
00:00:23,000 --> 00:00:27,000
O forno precisa estar muito quente nessa hora.

8
00:00:29,000 --> 00:00:33,000
Agora mudando de assunto astronomia observacao.

9
00:00:33,000 --> 00:00:37,000
O telescopio precisa de céu limpo sem lua.

10
00:00:37,000 --> 00:00:41,000
Jupiter aparece com quatro luas visiveis.

11
00:00:41,000 --> 00:00:45,000
Saturno mostra os aneis num telescopio pequeno.

12
00:00:47,000 --> 00:00:51,000
Por fim programacao python automatizacao planilhas.

13
00:00:51,000 --> 00:00:55,000
Use pandas para ler os dados do arquivo.

14
00:00:55,000 --> 00:00:59,000
Depois exporte o resultado num csv limpo.
"""

RETAKE_SRT = """1
00:00:00,000 --> 00:00:03,000
The first thing you need to know is this.

2
00:00:03,000 --> 00:00:04,000
um

3
00:00:04,000 --> 00:00:07,000
The first thing you need to know is that.

4
00:00:12,000 --> 00:00:15,000
And now a completely different subject.
"""


def run_tool(skill: str, script: str, *args: str) -> str:
    cmd = [sys.executable, "-B", str(SKILLS_ROOT / skill / script), *args]
    result = subprocess.run(cmd, cwd=SKILLS_ROOT / skill, capture_output=True, text=True,
                            timeout=120, check=False)
    assert result.returncode == 0, result.stderr
    return result.stdout


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_onze_skills_instaladas_com_frontmatter() -> None:
    assert len(SKILLS) == 11
    for name in SKILLS:
        skill_md = SKILLS_ROOT / name / "SKILL.md"
        assert skill_md.is_file(), name
        frontmatter = skill_md.read_text(encoding="utf-8").split("---", 2)[1]
        match = re.search(r"^name:\s*(\S+)", frontmatter, re.MULTILINE)
        assert match and match.group(1) == name, name


def test_conteudo_identico_ao_snapshot_pinado() -> None:
    head = subprocess.run(["git", "-C", str(SNAPSHOT), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert head == COMMIT
    for name in SKILLS:
        upstream = SNAPSHOT / "skills" / name
        installed = SKILLS_ROOT / name
        relative_up = sorted(p.relative_to(upstream) for p in upstream.rglob("*")
                             if p.is_file() and "__pycache__" not in p.parts)
        relative_in = sorted(p.relative_to(installed) for p in installed.rglob("*")
                             if p.is_file() and "__pycache__" not in p.parts)
        assert relative_in == relative_up, name
        for rel in relative_up:
            assert sha256(installed / rel) == sha256(upstream / rel), f"{name}/{rel}"


def test_manifesto_registra_licenca_pin_e_hashes() -> None:
    manifest = build_manifest()
    assert manifest["source"]["commit"] == COMMIT
    assert manifest["source"]["spdx"] == "MIT"
    assert manifest["source"]["repo"] == "MarceloClaro/youtube-agent-skill"
    assert manifest["source"]["upstream"] == "Jakeschincariol/youtube-agent-skill"
    assert set(manifest["skills"]) == set(SKILLS)
    assert manifest["home_files_written"] == []
    assert manifest["mcp_installed"] == []
    assert manifest["agents_registered"] == []
    for entry in manifest["files"]:
        path = ROOT / entry["path"]
        assert path.is_file(), entry["path"]
        assert sha256(path) == entry["sha256"]
        assert path.stat().st_size == entry["bytes"]
    assert manifest["totals"]["files"] == len(manifest["files"])
    assert manifest["totals"]["bytes"] == sum(f["bytes"] for f in manifest["files"])
    assert json.loads(MANIFEST.read_text(encoding="utf-8")) == manifest


def test_ferramentas_sem_rede_subprocesso_ou_escrita() -> None:
    for rel in TOOL_FILES:
        tree = ast.parse((SKILLS_ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in FORBIDDEN_IMPORTS, f"{rel}: {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in FORBIDDEN_IMPORTS, f"{rel}: {node.module}"
            elif isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else (
                    func.attr if isinstance(func, ast.Attribute) else "")
                assert name not in FORBIDDEN_CALLS, f"{rel}: chamada {name}"
                if name == "open" and len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                    mode = str(node.args[1].value)
                    assert not any(flag in mode for flag in "wax+"), f"{rel}: open modo {mode}"


def test_hookscore_deterministico() -> None:
    hook = ("97% of the people who start a channel quit before video 30. "
            "Here is what the other 3% do differently.")
    first = run_tool("yt-script", "hookscore.py", "--json", "--hook", hook)
    second = run_tool("yt-script", "hookscore.py", "--json", "--hook", hook)
    assert first == second
    data = json.loads(first)
    assert len(data) == 1
    entry = data[0]
    assert set(entry["properties"]) == {"SPECIFICITY", "ADDRESS", "STAKES", "CURIOSITY", "BREVITY"}
    assert 0 <= entry["verdict"] <= 100
    assert entry["formula"] == "The Statistic"


def test_title_linter_marca_duplicacao_thumb() -> None:
    data = json.loads(run_tool("yt-package", "title.py", "--json",
                              "--title", "How I edit faster", "--thumb", "EDIT FASTER"))
    issues = [kind for kind, _ in data[0]["issues"]]
    assert "duplicate" in issues
    assert "no-number" in issues
    assert data[0]["chars"] == 17


def test_deadair_gera_edl(tmp_path: Path) -> None:
    srt = tmp_path / "retake.srt"
    srt.write_text(RETAKE_SRT, encoding="utf-8")
    data = json.loads(run_tool("yt-edit", "deadair.py", str(srt), "--json"))
    kinds = {cut["kind"] for cut in data["cuts"]}
    assert {"DEAD", "FILLER", "REPEAT"} <= kinds
    assert data["out"] < data["duration"]


def test_chapters_respeita_regras_youtube(tmp_path: Path) -> None:
    srt = tmp_path / "sample.srt"
    srt.write_text(SAMPLE_SRT, encoding="utf-8")
    data = json.loads(run_tool("yt-chapters", "chapters.py", str(srt), "--json"))
    assert data["valid"] is True
    chapters = data["chapters"]
    assert chapters[0]["start"] == 0
    assert len(chapters) >= 3
    assert all(c["seconds"] >= 10 for c in chapters)
    assert chapters[0]["label"] == "0:00"


def test_retention_encontra_cliff(tmp_path: Path) -> None:
    csv_path = tmp_path / "retention.csv"
    csv_path.write_text(
        "Posição,Retenção\n0,100\n10,88\n20,80\n30,55\n40,52\n50,50\n60,49\n70,48\n80,47\n90,46\n",
        encoding="utf-8",
    )
    data = json.loads(run_tool("yt-retention", "retention.py", str(csv_path), "--json"))
    assert data["points"] == 10
    assert data["hook_leak"] == 12.0
    assert data["cliffs"][0]["lost"] == 25.0
    assert data["cliffs"][0]["from"] == 20.0


def test_swipe_ranqueia_multiplo_do_canal(tmp_path: Path) -> None:
    collected = tmp_path / "collected.json"
    collected.write_text(json.dumps([
        {"channel": "Canal A", "title": "97% desistem antes do video 30", "views": 100},
        {"channel": "Canal A", "title": "Como eu edito rapido", "views": 110},
        {"channel": "Canal A", "title": "O erro que custa caro", "views": 90},
        {"channel": "Canal A", "title": "Ninguem te contou isso sobre o algoritmo", "views": 400},
        {"channel": "Canal B", "title": "Um video qualquer", "views": 50},
        {"channel": "Canal B", "title": "Outro video", "views": 60},
        {"channel": "Canal B", "title": "Terceiro video", "views": 70},
    ]), encoding="utf-8")
    data = json.loads(run_tool("yt-viral", "swipe.py", str(collected), "--min", "1.5", "--json"))
    assert len(data["outliers"]) == 1
    outlier = data["outliers"][0]
    assert outlier["channel"] == "Canal A"
    assert outlier["multiple"] == 3.81
    assert outlier["median"] == 105
    assert ["Canal B", 3] in data["skipped_thin_channels"]


def test_configuracao_e_home_inalterados() -> None:
    assert sha256(ROOT / "opencode.json") == OPENCODE_JSON_SHA
    assert sha256(ROOT / "federation/activated.json") == ACTIVATED_JSON_SHA
    manifest = build_manifest()
    assert manifest["opencode_json_sha256"] == OPENCODE_JSON_SHA
    assert manifest["activated_json_sha256"] == ACTIVATED_JSON_SHA
    assert manifest["home_files_written"] == []
    assert installed_files()
