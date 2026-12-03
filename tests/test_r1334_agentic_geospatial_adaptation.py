"""R1334: conversão, auditoria e adaptação documental do curso de geospatial."""
import hashlib
import importlib.util
import json
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "projects"
MODULE = "agentic_geospatial_adaptation.pipeline"
SOURCE = ROOT / "projects" / "agentic-geospatial-adaptation" / "source" / "course.html"

SAMPLE = """<!DOCTYPE html><html><head><title>T</title><style>x{}</style>
<script>evil()</script></head><body>
<div id="TOC"><ul><li><a href="#introduction">Sumario automatico</a></li></ul></div>
<nav class="navbar">Menu ruidoso</nav>
<h1 id="introduction">Introduction</h1>
<p>Hello <strong>world</strong> and <code>x = 1</code>. See
<a href="https://example.org/a?x=1&amp;y=2">link</a>.</p>
<pre class="sourceCode bash"><code class="sourceCode bash"><span class="ex">echo</span> hi</code></pre>
<blockquote><p>Note: careful</p></blockquote>
<ul><li>one</li><li>two</li></ul>
<table><thead><tr><th>A</th><th>B</th></tr></thead>
<tbody><tr><td>1</td><td>2</td></tr></tbody></table>
<img src="images/x.png" alt="X" />
</body></html>"""


def pipeline():
    if str(PKG_DIR) not in sys.path:
        sys.path.insert(0, str(PKG_DIR))
    try:
        found = importlib.util.find_spec(MODULE)
    except ModuleNotFoundError:
        found = None
    assert found is not None, "pipeline R1334 ausente"
    return importlib.import_module(MODULE)


def test_html_to_markdown_strips_noise_and_preserves_structure():
    p = pipeline()
    md = p.html_to_markdown(SAMPLE)
    for noise in ("evil()", "x{}", "Menu ruidoso", "Sumario automatico", "site_libs"):
        assert noise not in md
    assert md.index("# Introduction") < md.index("Hello")
    assert "**world**" in md
    assert "`x = 1`" in md
    assert "[link](https://example.org/a?x=1&y=2)" in md
    assert "```bash" in md and "echo hi" in md
    assert "> Note: careful" in md
    assert "- one" in md and "- two" in md
    assert "| A | B |" in md
    assert "![X](images/x.png)" in md


def test_real_source_markdown_contains_all_six_modules_and_license():
    p = pipeline()
    md = p.html_to_markdown(SOURCE.read_text(encoding="utf-8"))
    for heading in (
        "# Introduction",
        "# 1. Agentic Coding Basics",
        "# 2. Building Complex Workflows",
        "# 3. Building an AI Second Brain",
        "# 4. Agent Skills",
        "# 5. Using MCP Servers",
        "# 6. GeoAI",
        "# Data Credits",
        "# References",
        "# License",
    ):
        assert heading in md, heading
    assert "Creative Commons Attribution 4.0 International" in md
    assert "googletagmanager" not in md
    assert "utteranc.es" not in md
    assert "If you want to report any issues" not in md
    assert md.count("Agentic Coding for Geospatial (Full Course)") == 1


def test_audit_extracts_license_dois_domains_and_trackers():
    p = pipeline()
    audit = p.audit_sources(SOURCE.read_text(encoding="utf-8"))
    assert audit["source_sha256"] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert "CC BY 4.0" in audit["license"]
    assert "spatialthoughts.com" in audit["domains"]
    assert audit["counts"]["urls"] > 50
    assert "10.1057/palgrave.sj.8350066" in audit["doi_links"]
    assert "10.21105/joss.09605" in audit["doi_links"]
    assert audit["counts"]["insecure_http"] >= 1
    assert any("googletagmanager" in t for t in audit["trackers"])
    assert any("Ujaval Gandhi" in a for a in audit["attribution"])


def test_conversion_is_deterministic_and_offline(monkeypatch):
    p = pipeline()
    def blocked(*args, **kwargs):
        raise AssertionError("rede não autorizada em R1334")
    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    html = SOURCE.read_text(encoding="utf-8")
    first = p.html_to_markdown(html)
    second = p.html_to_markdown(html)
    assert first == second
    assert hashlib.sha256(first.encode("utf-8")).hexdigest() == hashlib.sha256(
        second.encode("utf-8")
    ).hexdigest()


def test_validate_documents_requires_attribution_and_forbids_overclaim():
    p = pipeline()
    docs = {
        "adaptacao": (
            "# Adaptação\n\n## Mapa de equivalências\n\n"
            "## Specs e testes\n\n## Limites\n\n## Estado de verificação\n"
        ),
        "auditoria": (
            "# Auditoria\n\nUjaval Gandhi · Spatial Thoughts · CC BY 4.0.\n"
        ),
    }
    assert p.validate_documents(docs) == []
    docs["auditoria"] = "# Auditoria\n\nSem atribuição."
    problems = p.validate_documents(docs)
    assert any("atribuição" in item for item in problems)
    docs["auditoria"] = (
        "# Auditoria\n\nUjaval Gandhi · Spatial Thoughts · CC BY 4.0. "
        "Resultado externamente validado."
    )
    assert any("overclaim" in item for item in p.validate_documents(docs))


def test_validate_documents_rejects_empty_input():
    p = pipeline()
    assert p.validate_documents({}) != []


def test_cli_writes_markdown_and_audit(tmp_path):
    p = pipeline()
    out = tmp_path / "out"
    assert p.main(["--html", str(SOURCE), "--out-dir", str(out)]) == 0
    md = (out / "course.md").read_text(encoding="utf-8")
    audit = json.loads((out / "source_audit.json").read_text(encoding="utf-8"))
    assert "# 6. GeoAI" in md
    assert audit["source_sha256"] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
