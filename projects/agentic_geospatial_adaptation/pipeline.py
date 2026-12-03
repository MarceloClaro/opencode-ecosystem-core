"""Conversão, auditoria e validação documental determinísticas do curso.

SPEC-935-R1334. Somente biblioteca padrão; nenhuma função abre rede.
"""

from __future__ import annotations

import argparse
import hashlib
import html as html_lib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}
SKIP_TAGS = {"script", "style", "head", "nav", "iframe", "svg"}
TRACKER_HOSTS = ("googletagmanager", "google-analytics", "utteranc.es")
REQUIRED_SECTIONS = (
    "## Mapa de equivalências",
    "## Specs e testes",
    "## Limites",
    "## Estado de verificação",
)
REQUIRED_ATTRIBUTION = ("Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0")


def _classes(attrs: dict[str, str | None]) -> set[str]:
    return set((attrs.get("class") or "").split())


def _language(attrs: dict[str, str | None]) -> str:
    parts = (attrs.get("class") or "").split()
    if "sourceCode" in parts:
        for part in parts:
            if part not in {"sourceCode", "numberSource"}:
                return part
    return ""


class _MarkdownParser(HTMLParser):
    """Converte o subconjunto HTML do curso em Markdown estável."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.buf = ""
        self.block: str | None = None
        self.heading_level = 0
        self.skip_depth = 0
        self.quote_depth = 0
        self.link_stack: list[str] = []
        self.list_stack: list[str] = []
        self.list_counters: list[int] = []
        self.pre_raw = ""
        self.pre_lang = ""
        self.table_rows: list[list[str]] = []
        self.row: list[str] = []
        self.cell = ""
        self.in_cell = False

    # ---------- saída ----------

    def _flush(self) -> None:
        text = " ".join(self.buf.split())
        self.buf = ""
        if not text:
            return
        if self.block and self.block.startswith("h"):
            self.out.append(f"{'#' * self.heading_level} {text}")
        elif self.quote_depth:
            self.out.append(f"> {text}")
        elif self.block == "li":
            indent = "  " * max(0, len(self.list_stack) - 1)
            kind = self.list_stack[-1] if self.list_stack else "ul"
            marker = f"{self.list_counters[-1]}." if kind == "ol" else "-"
            self.out.append(f"{indent}{marker} {text}")
        else:
            self.out.append(text)

    def _flush_pre(self) -> None:
        lines = [line.strip() for line in self.pre_raw.splitlines()]
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        if lines:
            fence = "```" + self.pre_lang
            self.out.append("\n".join([fence, *lines, "```"]))
        self.pre_raw = ""
        self.pre_lang = ""

    def _flush_table(self) -> None:
        rows = [[cell.strip() for cell in row] for row in self.table_rows if row]
        if rows:
            width = max(len(row) for row in rows)
            rows = [row + [""] * (width - len(row)) for row in rows]
            table_lines = [
                "| " + " | ".join(rows[0]) + " |",
                "| " + " | ".join(["---"] * width) + " |",
            ]
            table_lines.extend("| " + " | ".join(row) + " |" for row in rows[1:])
            self.out.append("\n".join(table_lines))
        self.table_rows = []
        self.row = []

    # ---------- eventos ----------

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs_list)
        skip_now = (
            tag in SKIP_TAGS
            or (tag == "div" and ("TOC" in _classes(attrs) or attrs.get("id") in {"TOC", "comments"}))
            or "navbar" in _classes(attrs)
        )
        if self.skip_depth or skip_now:
            if tag not in VOID_TAGS:
                self.skip_depth += 1
            return

        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._flush()
            self.heading_level = int(tag[1])
            self.block = "h"
        elif tag == "p":
            self._flush()
            self.block = "p"
        elif tag == "blockquote":
            self._flush()
            self.quote_depth += 1
            self.block = "p"
        elif tag in {"ul", "ol"}:
            self._flush()
            self.list_stack.append(tag)
            self.list_counters.append(0)
        elif tag == "li":
            self._flush()
            if self.list_counters:
                self.list_counters[-1] += 1
            self.block = "li"
        elif tag == "pre":
            self._flush()
            self.block = "pre"
            self.pre_raw = ""
            self.pre_lang = _language(attrs)
        elif tag == "code" and self.block == "pre":
            if not self.pre_lang:
                self.pre_lang = _language(attrs)
        elif tag == "code":
            self.buf += "`"
        elif tag in {"strong", "b"}:
            self.buf += "**"
        elif tag in {"em", "i"}:
            self.buf += "*"
        elif tag == "a":
            self.buf += "["
            self.link_stack.append(attrs.get("href") or "")
        elif tag == "img":
            self.buf += f"![{attrs.get('alt') or ''}]({attrs.get('src') or ''})"
        elif tag == "br":
            self.buf += " "
        elif tag == "table":
            self._flush()
            self.block = "table"
            self.table_rows = []
            self.row = []
        elif tag == "tr":
            self.row = []
        elif tag in {"th", "td"}:
            self.cell = ""
            self.in_cell = True

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        if self.skip_depth:
            self.skip_depth -= 1
            return

        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._flush()
            self.block = None
        elif tag == "p":
            self._flush()
            self.block = None
        elif tag == "blockquote":
            self._flush()
            self.quote_depth = max(0, self.quote_depth - 1)
            self.block = None
        elif tag == "li":
            self._flush()
            self.block = None
        elif tag in {"ul", "ol"}:
            self._flush()
            if self.list_stack:
                self.list_stack.pop()
            if self.list_counters:
                self.list_counters.pop()
        elif tag == "pre":
            self._flush_pre()
            self.block = None
        elif tag == "code" and self.block != "pre":
            self.buf += "`"
        elif tag in {"strong", "b"}:
            self.buf += "**"
        elif tag in {"em", "i"}:
            self.buf += "*"
        elif tag == "a":
            href = self.link_stack.pop() if self.link_stack else ""
            self.buf += f"]({href})"
        elif tag in {"th", "td"}:
            self.row.append(self.cell)
            self.in_cell = False
        elif tag == "tr":
            self.table_rows.append(self.row)
            self.row = []
        elif tag == "table":
            self._flush_table()
            self.block = None

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        if self.block == "pre":
            self.pre_raw += data
        elif self.in_cell:
            self.cell += data
        else:
            self.buf += data

    def result(self) -> str:
        self._flush()
        self._flush_pre()
        self._flush_table()
        lines = self.out
        cleaned: list[str] = []
        for line in lines:
            if not cleaned and not line.strip():
                continue
            cleaned.append(line.rstrip())
        while cleaned and not cleaned[-1].strip():
            cleaned.pop()
        return "\n\n".join(cleaned) + "\n"


def html_to_markdown(html: str) -> str:
    """Converte HTML para Markdown determinístico e sem conteúdo de rastreamento."""
    parser = _MarkdownParser()
    parser.feed(html)
    parser.close()
    return parser.result()


class _UrlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        for key, value in attrs_list:
            if key in {"href", "src"} and value:
                self.urls.append(value)


def _is_absolute(url: str) -> bool:
    return urlparse(url).scheme in {"http", "https"}


def audit_sources(html: str) -> dict:
    """Extrai fatos auditáveis da fonte; função pura e sem rede."""
    parser = _UrlParser()
    parser.feed(html)
    parser.close()

    all_urls = parser.urls
    absolute = sorted({url for url in all_urls if _is_absolute(url)})
    hosts: set[str] = set()
    for url in absolute:
        host = urlparse(url).hostname or ""
        if host:
            hosts.add(host)
            labels = host.split(".")
            if len(labels) >= 2:
                hosts.add(".".join(labels[-2:]))

    dois: set[str] = set()
    for url in absolute:
        parsed = urlparse(url)
        if "doi.org" in (parsed.hostname or ""):
            doi = parsed.path.lstrip("/")
            if doi:
                dois.add(doi)

    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", html))
    attribution = sorted({
        " ".join(text[max(0, match.start() - 60): match.end() + 80].split())
        for match in re.finditer(r"Ujaval Gandhi", text)
    })
    license_value = (
        "CC BY 4.0 (Creative Commons Attribution 4.0 International)"
        if "Creative Commons Attribution 4.0 International" in text
        else ""
    )

    trackers = sorted({
        url for url in absolute
        if any(host in (urlparse(url).hostname or "") for host in TRACKER_HOSTS)
    })

    return {
        "source_sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
        "urls": absolute,
        "domains": sorted(hosts),
        "counts": {
            "urls": len(all_urls),
            "unique_urls": len(absolute),
            "insecure_http": sum(1 for url in all_urls if url.startswith("http://")),
            "doi_links": len(dois),
            "trackers": len(trackers),
        },
        "doi_links": sorted(dois),
        "trackers": trackers,
        "license": license_value,
        "attribution": attribution,
    }


def validate_documents(docs: dict[str, str]) -> list[str]:
    """Falha fechado: atribuição, seções obrigatórias e ausência de overclaim."""
    problems: list[str] = []
    if not isinstance(docs, dict) or not docs:
        return ["documentação obrigatória ausente"]

    for key in ("adaptacao", "auditoria"):
        text = docs.get(key, "")
        if not text or not text.strip():
            problems.append(f"documento obrigatório ausente: {key}")
            continue
        if key == "adaptacao":
            for section in REQUIRED_SECTIONS:
                if section not in text:
                    problems.append(f"seção obrigatória ausente em adaptacao: {section}")
        else:
            for token in REQUIRED_ATTRIBUTION:
                if token not in text:
                    problems.append(f"atribuição obrigatória ausente: {token}")
        if "externamente validado" in text.lower():
            problems.append(f"overclaim detectado em {key}: 'externamente validado'")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", required=True, help="arquivo HTML canonical")
    parser.add_argument("--out-dir", required=True, help="diretório de saída")
    args = parser.parse_args(argv)

    source = Path(args.html)
    html = source.read_text(encoding="utf-8")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    markdown = html_to_markdown(html)
    audit = audit_sources(html)
    (out_dir / "course.md").write_text(markdown, encoding="utf-8")
    (out_dir / "source_audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"R1334: {len(markdown)} bytes de Markdown; "
        f"sha256={audit['source_sha256'][:12]}; "
        f"urls={audit['counts']['urls']}; DOIs={audit['counts']['doi_links']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
