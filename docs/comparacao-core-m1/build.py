"""SPEC-935-R1440: constrói PDF, DOCX e manifesto do relatório Core x M1 a partir de uma só fonte.

Uso, na raiz do repositório:

    .venv/bin/python docs/comparacao-core-m1/build.py            # compila o PDF, gera o DOCX e o manifesto
    .venv/bin/python docs/comparacao-core-m1/build.py --sem-pdf  # reaproveita main.pdf, main.aux e main.bbl

O DOCX sai do mesmo main.tex do PDF: texto e tabelas vêm do LaTeX; citações e referências vêm de
main.aux e main.bbl, que o latexmk gera. Nada é escrito à mão no DOCX. O manifesto guarda o SHA-256
de cada arquivo entregue, e o teste do relatório recusa um main.tex editado sem reconstrução.

O construtor falha em vez de descartar conteúdo: comando LaTeX que ele não trata, citação sem entrada
no .aux ou referência cruzada sem rótulo interrompem a execução.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))

from research.manuscript import texparse

SPEC = "SPEC-935-R1440"
TEX = HERE / "main.tex"
BIB = HERE / "references.bib"
AUX = HERE / "main.aux"
BBL = HERE / "main.bbl"
PDF = HERE / "main.pdf"
DOCX = HERE / "comparacao-core-m1.docx"
MANIFEST = HERE / "MANIFEST.json"

FONTE = "Times New Roman"
LARGURA_UTIL_CM = 16.0  # A4 com margens ABNT de 3 cm (esquerda) e 2 cm (direita)

# Conferidas à mão em 2026-12-05; o construtor não consulta a rede.
FONTES_CONFERIDAS = [
    {"chave": "correa2026a", "doi": "10.5281/zenodo.23891979", "registro": "DataCite",
     "tipo": "preprint", "licenca": "CC-BY-4.0"},
    {"chave": "correa2026b", "doi": "10.5281/zenodo.24785071", "registro": "DataCite",
     "tipo": "preprint", "licenca": "CC-BY-4.0"},
    {"chave": "wurzel2025", "doi": "10.1063/5.0297357", "registro": "Crossref", "tipo": "artigo"},
    {"chave": "correa2026c", "url": "https://github.com/JorgeYuriDj/pesquisa-automatizada-m1",
     "registro": "API do GitHub", "tipo": "repositório",
     "licenca": "Apache-2.0 (código); CC-BY-4.0 (textos)"},
]

# Linhas do corpo que são só diagramação ou estrutura já tratada em outro ponto.
IGNORAR = re.compile(
    r"^\\(selectlanguage|pretextual|imprimircapa|imprimirfolhaderosto|pdfbookmark|cleardoublepage"
    r"|clearpage|bibliography|label|vspace)\b")
# Linhas que começam com barra invertida mas são texto corrido.
TEXTO = re.compile(r"^\\(textbf|textit|emph|cite|citeonline|texttt|path|url|ref|noindent)\b")


# --------------------------------------------------------------------------- utilidades

def sha256(path: Path, texto: bool = False) -> str:
    dados = path.read_bytes()
    if texto:  # fim de linha não pode mudar o hash do que o autor escreveu
        dados = dados.replace(b"\r\n", b"\n")
    return hashlib.sha256(dados).hexdigest()


def compilar_pdf() -> None:
    proc = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", TEX.name],
        cwd=HERE, capture_output=True, text=True, timeout=300, check=False)
    if proc.returncode != 0:
        cauda = "\n".join((proc.stdout + proc.stderr).splitlines()[-30:])
        raise SystemExit(f"latexmk falhou (código {proc.returncode}):\n{cauda}")


def primeira_linha(comando: list[str]) -> str:
    try:
        saida = subprocess.run(comando, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return "ausente"
    linhas = [ln.strip() for ln in (saida.stdout + saida.stderr).splitlines() if ln.strip()]
    return next((ln for ln in linhas if "ersion" in ln or "pdfTeX" in ln), linhas[0] if linhas else "ausente")


# --------------------------------------------------------------------------- LaTeX -> estrutura

class Citacoes:
    """Autor e ano das citações, lidos do main.aux (formas explícita e implícita do abntex2cite)."""

    def __init__(self, aux: str) -> None:
        self.explicito = dict(re.findall(r"\\bibciteEXPL\{([^}]+)\}\{([^}]*)\}", aux))
        self.implicito = dict(re.findall(r"\\bibciteIMPL\{([^}]+)\}\{([^}]*)\}", aux))
        self.ano = dict(re.findall(r"\\bibciteYEAR\{([^}]+)\}\{([^}]*)\}", aux))

    def _chaves(self, bruto: str) -> list[str]:
        chaves = [k.strip() for k in bruto.split(",") if k.strip()]
        faltam = [k for k in chaves if k not in self.ano]
        if faltam:
            raise SystemExit(f"citação sem entrada em main.aux: {faltam}; recompile o PDF")
        return chaves

    def entre_parenteses(self, bruto: str) -> str:
        grupos: list[tuple[str, list[str]]] = []
        for chave in self._chaves(bruto):
            autor, ano = self.implicito[chave], self.ano[chave]
            if grupos and grupos[-1][0] == autor:
                grupos[-1][1].append(ano)
            else:
                grupos.append((autor, [ano]))
        return "(" + "; ".join(f"{autor}, {', '.join(anos)}" for autor, anos in grupos) + ")"

    def textual(self, bruto: str) -> str:
        return "; ".join(f"{self.explicito[k]} ({self.ano[k]})" for k in self._chaves(bruto))

    def expandir(self, texto: str) -> str:
        texto = re.sub(r"\\citeonline\{([^}]*)\}", lambda m: self.textual(m.group(1)), texto)
        return re.sub(r"\\cite\{([^}]*)\}", lambda m: self.entre_parenteses(m.group(1)), texto)


def mapear_rotulos(linhas: list[str]) -> dict[str, str]:
    """Número de cada \\label: capítulo, seção ou quadro, na ordem do documento."""
    cap = sec = sub = quadro = 0
    atual, em_quadro, rotulos = "", False, {}
    for linha in linhas:
        s = linha.strip()
        if s.startswith(r"\begin{table}"):
            em_quadro, quadro = True, quadro + 1
        elif s.startswith(r"\end{table}"):
            em_quadro = False
        elif s.startswith(r"\chapter{"):
            cap, sec, sub = cap + 1, 0, 0
            atual = str(cap)
        elif s.startswith(r"\section{"):
            sec, sub = sec + 1, 0
            atual = f"{cap}.{sec}"
        elif s.startswith(r"\subsection{"):
            sub += 1
            atual = f"{cap}.{sec}.{sub}"
        for m in re.finditer(r"\\label\{([^}]+)\}", s):
            rotulos[m.group(1)] = str(quadro) if em_quadro else atual
    return rotulos


def limpar(texto: str, citas: Citacoes, rotulos: dict[str, str]) -> str:
    """Troca macros por texto; \\emph vira \\textit para preservar o itálico em runs()."""
    def referencia(m: re.Match) -> str:
        if m.group(1) not in rotulos:
            raise SystemExit(f"\\ref sem rótulo: {m.group(1)}")
        return rotulos[m.group(1)]

    t = citas.expandir(texto)
    t = re.sub(r"\\ref\{([^}]+)\}", referencia, t)
    t = re.sub(r"\\label\{[^}]*\}", "", t)
    t = t.replace("\\emph{", "\\textit{")
    t = re.sub(r"\\(?:texttt|path|url)\{([^{}]*)\}", r"\1", t)
    t = re.sub(r"\\noindent|\\vspace\{[^{}]*\}", "", t)
    t = t.replace("{\\'\\i}", "í").replace("\\'\\i", "í")
    return t.replace("``", "“").replace("''", "”")


def _final(trecho: str) -> str:
    for antigo, novo in ((r"\_", "_"), (r"\#", "#"), (r"\$", "$"), (r"\{", "{"), (r"\}", "}")):
        trecho = trecho.replace(antigo, novo)
    return trecho.replace("~", "\u00a0").replace("{", "").replace("}", "")


def runs(texto: str) -> list[tuple[str, bool, bool]]:
    return [(_final(t), neg, ita) for t, neg, ita in texparse.runs(texto) if _final(t)]


def metadado(tex: str, comando: str) -> str:
    m = re.search(r"\\" + comando + r"\{((?:[^{}]|\{[^{}]*\})*)\}", tex)
    if not m:
        raise SystemExit(f"main.tex sem \\{comando}")
    return _final(texparse.inline(texparse.deescape(m.group(1))))


def ler_resumo(linhas: list[str], i: int) -> tuple[int, tuple]:
    m = re.match(r"\\begin\{resumo\}(?:\[(.*?)\])?\s*$", linhas[i].strip())
    titulo = (m.group(1) if m and m.group(1) else "Resumo")
    paragrafos, chaves, buf = [], "", []
    i += 1
    while not linhas[i].strip().startswith(r"\end{resumo}"):
        s = linhas[i].strip()
        i += 1
        if not s or s.startswith((r"\vspace", r"\begin{otherlanguage", r"\end{otherlanguage")):
            if buf:
                paragrafos.append(" ".join(buf))
                buf = []
        elif s.startswith((r"\noindent\textbf{Palavras-chave}", r"\noindent\textbf{Keywords}")):
            if buf:
                paragrafos.append(" ".join(buf))
                buf = []
            chaves = s
        else:
            buf.append(s)
    if buf:
        paragrafos.append(" ".join(buf))
    return i + 1, ("resumo", titulo, paragrafos, chaves)


def ler_quadro(linhas: list[str], i: int, numero: int) -> tuple[int, tuple]:
    corpo = []
    i += 1
    while not linhas[i].strip().startswith(r"\end{table}"):
        corpo.append(linhas[i])
        i += 1
    txt = "\n".join(corpo)
    legenda = re.search(r"\\caption\{([^{}]*)\}", txt)
    spec = re.search(r"\\begin\{tabular\}\{((?:[^{}]|\{[^{}]*\})*)\}", txt)
    fonte = re.search(r"\\fonte\{(.*)\}\s*$", txt.strip(), re.DOTALL)
    if not (legenda and spec):
        raise SystemExit(f"quadro {numero} sem \\caption ou \\begin{{tabular}}")
    cabecalho, dados = texparse.parse_tabular(txt)
    return i + 1, ("quadro", numero, legenda.group(1), spec.group(1), cabecalho, dados,
                   fonte.group(1) if fonte else "")


def ler_estrutura(tex: str) -> tuple[list[tuple], dict[str, str]]:
    corpo = tex.split(r"\begin{document}", 1)[1].split(r"\end{document}", 1)[0]
    linhas = corpo.splitlines()
    rotulos = mapear_rotulos(linhas)
    blocos: list[tuple] = []
    cap = sec = sub = quadro = 0
    buf: list[str] = []

    def descarregar() -> None:
        if buf:
            blocos.append(("para", " ".join(buf)))
            buf.clear()

    i = 0
    while i < len(linhas):
        s = linhas[i].strip()
        if not s or s.startswith("%"):
            descarregar()
        elif s.startswith(r"\begin{resumo}"):
            descarregar()
            i, bloco = ler_resumo(linhas, i)
            blocos.append(bloco)
            continue
        elif s.startswith(r"\begin{table}"):
            descarregar()
            quadro += 1
            i, bloco = ler_quadro(linhas, i, quadro)
            blocos.append(bloco)
            continue
        elif s in (r"\tableofcontents*", r"\textual", r"\postextual"):
            descarregar()
            blocos.append(({r"\tableofcontents*": "sumario", r"\textual": "textual",
                            r"\postextual": "referencias"}[s],))
        elif IGNORAR.match(s):
            descarregar()
        elif m := re.match(r"\\chapter\{([^{}]*)\}\s*$", s):
            descarregar()
            cap, sec, sub = cap + 1, 0, 0
            blocos.append(("cap", str(cap), m.group(1)))
        elif m := re.match(r"\\section\{([^{}]*)\}\s*$", s):
            descarregar()
            sec, sub = sec + 1, 0
            blocos.append(("sec", f"{cap}.{sec}", m.group(1)))
        elif m := re.match(r"\\subsection\{([^{}]*)\}\s*$", s):
            descarregar()
            sub += 1
            blocos.append(("sub", f"{cap}.{sec}.{sub}", m.group(1)))
        elif s.startswith("\\") and not TEXTO.match(s):
            raise SystemExit(f"main.tex linha {i + 1}: comando que o construtor do DOCX não trata: {s[:70]}")
        else:
            buf.append(s)
        i += 1
    descarregar()
    return blocos, rotulos


# --------------------------------------------------------------------------- DOCX

def construir_docx() -> dict:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH as ALINHA
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    tex = TEX.read_text(encoding="utf-8")
    citas = Citacoes(AUX.read_text(encoding="utf-8", errors="ignore"))
    blocos, rotulos = ler_estrutura(tex)
    titulo, autor = metadado(tex, "titulo"), metadado(tex, "autor")
    instituicao, local, ano = metadado(tex, "instituicao"), metadado(tex, "local"), metadado(tex, "data")
    preambulo = limpar(metadado(tex, "preambulo"), citas, rotulos)

    def fixar_fonte(rpr) -> None:
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for tema in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(tema), None)
        for atributo in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(atributo), FONTE)

    doc = Document()
    pagina = doc.sections[0]
    pagina.page_width, pagina.page_height = Cm(21), Cm(29.7)
    pagina.top_margin, pagina.left_margin = Cm(3), Cm(3)
    pagina.bottom_margin, pagina.right_margin = Cm(2), Cm(2)

    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = FONTE, Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(0)
    fixar_fonte(normal.element.get_or_add_rPr())
    for nome, antes in (("Heading 1", 18), ("Heading 2", 12), ("Heading 3", 12)):
        estilo = doc.styles[nome]
        estilo.font.name, estilo.font.size = FONTE, Pt(12)
        estilo.font.bold, estilo.font.italic = True, False
        estilo.font.color.rgb = RGBColor(0, 0, 0)
        estilo.paragraph_format.space_before, estilo.paragraph_format.space_after = Pt(antes), Pt(6)
        estilo.paragraph_format.keep_with_next = True
        estilo.paragraph_format.line_spacing = 1.5
        fixar_fonte(estilo.element.get_or_add_rPr())

    def run(p, trecho, tam=12, neg=False, ita=False):
        r = p.add_run(trecho)
        r.font.name, r.font.size, r.bold, r.italic = FONTE, Pt(tam), neg, ita
        r.font.color.rgb = RGBColor(0, 0, 0)
        fixar_fonte(r._element.get_or_add_rPr())
        return r

    def texto_em(p, texto, tam=12, neg_base=False):
        for trecho, neg, ita in runs(limpar(texto, citas, rotulos)):
            run(p, trecho, tam, neg or neg_base, ita)

    def par(texto="", alinhamento=ALINHA.JUSTIFY, tam=12, neg=False, linha=1.5, antes=0, depois=0,
            recuo=None, esquerda=None, estilo=None, quebra=False, limpo=False):
        p = doc.add_paragraph(style=estilo)
        f = p.paragraph_format
        p.alignment, f.line_spacing = alinhamento, linha
        f.space_before, f.space_after = Pt(antes), Pt(depois)
        if recuo is not None:
            f.first_line_indent = Cm(recuo)
        if esquerda is not None:
            f.left_indent = Cm(esquerda)
        f.page_break_before = quebra
        if texto:
            if limpo:
                run(p, texto, tam, neg)
            else:
                texto_em(p, texto, tam, neg)
        return p

    def campo(p, tipo):
        r = p.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), tipo)
        r._r.append(fc)

    def instrucao(p, codigo):
        r = p.add_run()
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = codigo
        r._r.append(it)

    # ----- capa (primeira seção: sem número, não contada, como no PDF)
    par(instituicao, ALINHA.CENTER, neg=True, linha=1.0)
    par(autor, ALINHA.CENTER, linha=1.0, antes=170)
    par(titulo, ALINHA.CENTER, tam=14, neg=True, linha=1.15, antes=120)
    par(local, ALINHA.CENTER, linha=1.0, antes=170)
    par(ano, ALINHA.CENTER, linha=1.0)

    # ----- folha de rosto (segunda seção: a numeração recomeça em 1, mas só aparece no texto)
    frente = doc.add_section(WD_SECTION.NEW_PAGE)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "1")
    frente._sectPr.append(pg)
    par(autor, ALINHA.CENTER, linha=1.0)
    par(titulo, ALINHA.CENTER, tam=14, neg=True, linha=1.15, antes=140)
    par(preambulo, ALINHA.JUSTIFY, tam=10, linha=1.0, antes=60, esquerda=8, limpo=True)
    par(local, ALINHA.CENTER, linha=1.0, antes=150)
    par(ano, ALINHA.CENTER, linha=1.0)

    entradas_sumario = [(1 if b[0] == "cap" else 2 if b[0] == "sec" else 3,
                         f"{b[1]} {texparse.inline(b[2]).upper() if b[0] == 'cap' else texparse.inline(b[2])}")
                        for b in blocos if b[0] in ("cap", "sec", "sub")]
    entradas_sumario.append((1, "REFERÊNCIAS"))

    n_quadros = 0
    refs_n = 0
    for bloco in blocos:
        tipo = bloco[0]
        if tipo == "resumo":
            _, nome, paragrafos, chaves = bloco
            par(nome.upper(), ALINHA.CENTER, neg=True, linha=1.0, depois=12, quebra=True, limpo=True)
            for texto in paragrafos:
                par(texto, ALINHA.JUSTIFY, linha=1.0)
            if chaves:
                par(chaves, ALINHA.JUSTIFY, linha=1.0, antes=12)
        elif tipo == "sumario":
            par("SUMÁRIO", ALINHA.CENTER, neg=True, linha=1.0, depois=12, quebra=True, limpo=True)
            for k, (nivel, texto) in enumerate(entradas_sumario):
                p = par(linha=1.5, esquerda=0.75 * (nivel - 1), alinhamento=ALINHA.LEFT)
                if k == 0:
                    campo(p, "begin")
                    instrucao(p, 'TOC \\o "1-3" \\h \\z \\u')
                    campo(p, "separate")
                run(p, texto)
                if k == len(entradas_sumario) - 1:
                    campo(p, "end")
        elif tipo == "textual":
            corpo = doc.add_section(WD_SECTION.NEW_PAGE)
            for filho in list(corpo._sectPr):
                if filho.tag == qn("w:pgNumType"):
                    corpo._sectPr.remove(filho)  # a numeração continua a da seção anterior
            corpo.header.is_linked_to_previous = False
            cab = corpo.header.paragraphs[0]
            cab.alignment = ALINHA.RIGHT
            campo(cab, "begin")
            instrucao(cab, "PAGE")
            campo(cab, "separate")
            run(cab, "1", 10)
            campo(cab, "end")
        elif tipo == "cap":
            par(f"{bloco[1]} {texparse.inline(bloco[2]).upper()}", ALINHA.LEFT, neg=True,
                estilo="Heading 1", quebra=True, limpo=True)
        elif tipo in ("sec", "sub"):
            par(f"{bloco[1]} {texparse.inline(bloco[2])}", ALINHA.LEFT, neg=True,
                estilo="Heading 2" if tipo == "sec" else "Heading 3", limpo=True)
        elif tipo == "para":
            par(bloco[1], recuo=1.25)
        elif tipo == "quadro":
            _, numero, legenda, spec, cabecalho, dados, fonte = bloco
            n_quadros += 1
            cp = par(f"Quadro {numero} – {texparse.inline(legenda)}", ALINHA.LEFT, tam=10,
                     linha=1.0, antes=6, depois=4)
            cp.paragraph_format.keep_with_next = True
            larguras = [float(g) if g else 0.8 for g in re.findall(r"L\{([\d.]+)cm\}|c", spec)]
            colunas = len(cabecalho)
            if len(larguras) != colunas:
                raise SystemExit(f"quadro {numero}: {len(larguras)} larguras para {colunas} colunas")
            escala = min(1.0, LARGURA_UTIL_CM / sum(larguras))
            tabela = doc.add_table(rows=1 + len(dados), cols=colunas)
            tabela.style, tabela.alignment, tabela.autofit = "Table Grid", WD_TABLE_ALIGNMENT.CENTER, False
            cab_linha = tabela.rows[0]._tr.get_or_add_trPr()
            repete = OxmlElement("w:tblHeader")
            repete.set(qn("w:val"), "true")
            cab_linha.append(repete)
            for r, celulas in enumerate([cabecalho] + dados):
                for c in range(colunas):
                    cel = tabela.rows[r].cells[c]
                    cel.width = Cm(larguras[c] * escala)
                    p = cel.paragraphs[0]
                    p.paragraph_format.line_spacing = 1.0
                    texto_em(p, celulas[c] if c < len(celulas) else "", 10, neg_base=(r == 0))
            if fonte:
                par("Fonte: " + fonte, ALINHA.LEFT, tam=10, linha=1.0, antes=4, depois=12)
        elif tipo == "referencias":
            par("REFERÊNCIAS", ALINHA.LEFT, neg=True, estilo="Heading 1", quebra=True, limpo=True)
            texto_bbl = BBL.read_text(encoding="utf-8", errors="ignore").split(r"\end{thebibliography}")[0]
            bbl = texparse.parse_bbl(texto_bbl)
            if not bbl:
                raise SystemExit("main.bbl sem referências; recompile o PDF")
            for ref in bbl:
                par(ref, ALINHA.LEFT, linha=1.0, depois=12)
            refs_n = len(bbl)

    props = doc.core_properties
    props.title, props.author = titulo, autor
    props.subject = "Comparação entre o OpenCode Ecosystem Core e as práticas do sistema M1"
    props.keywords = "orquestração de agentes; reprodutibilidade; cegamento; teste de mutação; ABNT"
    props.comments = f"{SPEC}: gerado de main.tex por build.py; autoavaliação local, sem validação externa"
    props.language = "pt-BR"
    doc.save(str(DOCX))
    return {"paragrafos": len(doc.paragraphs), "quadros": n_quadros, "referencias": refs_n,
            "secoes": len(doc.sections)}


# --------------------------------------------------------------------------- manifesto

def escrever_manifesto(docx: dict) -> dict:
    import docx as python_docx
    import pypdf
    from pypdf import PdfReader

    paginas = len(PdfReader(str(PDF)).pages)
    manifesto = {
        "spec": SPEC,
        "gerado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fonte_unica": "docs/comparacao-core-m1/main.tex",
        "natureza": "autoavaliação local; não é validação externa, revisão por pares nem aceite editorial",
        "arquivos": {
            "main.tex": {"sha256": sha256(TEX, texto=True), "normalizacao": "fim de linha LF"},
            "references.bib": {"sha256": sha256(BIB, texto=True), "normalizacao": "fim de linha LF"},
            "main.pdf": {"sha256": sha256(PDF), "bytes": PDF.stat().st_size, "paginas": paginas},
            DOCX.name: {"sha256": sha256(DOCX), "bytes": DOCX.stat().st_size, **docx},
        },
        "ferramentas": {
            "latexmk": primeira_linha(["latexmk", "--version"]),
            "pdflatex": primeira_linha(["pdflatex", "--version"]),
            "python-docx": python_docx.__version__,
            "pypdf": pypdf.__version__,
        },
        "fontes_conferidas": {
            "em": "2026-12-05",
            "como": "manual, por consulta aos registros; o construtor não acessa a rede",
            "itens": FONTES_CONFERIDAS,
        },
        "limites": [
            "autoavaliação local feita pelo responsável pelo Core",
            "consulta ao M1 dirigida: texto integral dos preprints não lido nesta rodada",
            "DOCX deriva do mesmo main.tex; o sumário do DOCX é um campo que o Word atualiza",
            "nenhuma renderização visual do PDF ou do DOCX por revisor humano foi registrada",
        ],
    }
    MANIFEST.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifesto


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sem-pdf", action="store_true", help="reaproveita main.pdf, main.aux e main.bbl")
    args = ap.parse_args(argv)
    if not args.sem_pdf:
        compilar_pdf()
    for arquivo in (PDF, AUX, BBL):
        if not arquivo.is_file():
            raise SystemExit(f"falta {arquivo.name}; rode sem --sem-pdf")
    if PDF.stat().st_mtime < TEX.stat().st_mtime:
        raise SystemExit("main.pdf é mais antigo que main.tex; rode sem --sem-pdf")
    docx = construir_docx()
    manifesto = escrever_manifesto(docx)
    print(json.dumps({"docx": docx, "paginas_pdf": manifesto["arquivos"]["main.pdf"]["paginas"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
