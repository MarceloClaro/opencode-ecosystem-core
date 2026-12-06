"""Relatório ABNT Core x M1: artefatos, referências, números e limites (SPEC-935-R1440)."""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "docs/comparacao-core-m1"
TEX = DIR / "main.tex"
BIB = DIR / "references.bib"
PDF = DIR / "main.pdf"
DOCX = DIR / "comparacao-core-m1.docx"
MANIFEST = DIR / "MANIFEST.json"
ADOCOES = ROOT / "docs/ADOCOES_M1_R1439.md"
SPEC_R1439 = ROOT / "specs/SPEC-935-R1439-adocoes-m1.md"
SPEC_R1440 = ROOT / "specs/SPEC-935-R1440-comparacao-core-m1-abnt.md"
FATOS = ROOT / "docs/fatos.json"
README = ROOT / "README.md"

# Conferidos em 2026-12-05 nos registros DataCite (Zenodo) e Crossref; o teste não usa a rede.
DOIS = {"10.5281/zenodo.23891979", "10.5281/zenodo.24785071", "10.1063/5.0297357"}


def sha256(path: Path, texto: bool = False) -> str:
    dados = path.read_bytes()
    if texto:
        dados = dados.replace(b"\r\n", b"\n")
    return hashlib.sha256(dados).hexdigest()


def achatar(texto: str) -> str:
    texto = unicodedata.normalize("NFKC", texto).replace("\u00ad", "")  # NFKC desfaz ligaduras como "fi"
    return re.sub(r"\s+", " ", texto.replace("\u00a0", " ")).strip()


def achatar_pdf(texto: str) -> str:
    """A quebra hifenizada do TeX sai da extração como "pala- vra"; junta de volta."""
    return re.sub(r"(?<=[a-zà-ú])- (?=[a-zà-ú])", "", achatar(texto))


@pytest.fixture(scope="module")
def tex() -> str:
    return TEX.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def pdf_texto() -> str:
    pypdf = pytest.importorskip("pypdf")
    leitor = pypdf.PdfReader(str(PDF))
    return "\n".join((pagina.extract_text() or "") for pagina in leitor.pages)


@pytest.fixture(scope="module")
def docx_doc():
    docx = pytest.importorskip("docx")
    return docx.Document(str(DOCX))


def texto_do_docx(doc) -> str:
    corpo = [p.text for p in doc.paragraphs]
    quadros = [" | ".join(c.text for c in linha.cells) for t in doc.tables for linha in t.rows]
    return "\n".join(corpo + quadros)


# --- R1440-1: artefatos, hashes e estrutura ABNT ---

def test_artefatos_existem_e_o_manifesto_confere_os_hashes():
    for arquivo in (TEX, BIB, PDF, DOCX, MANIFEST):
        assert arquivo.is_file(), f"falta {arquivo.relative_to(ROOT)}"
    manifesto = json.loads(MANIFEST.read_text(encoding="utf-8"))
    arquivos = manifesto["arquivos"]
    assert manifesto["spec"] == "SPEC-935-R1440"
    assert "autoavaliação local" in manifesto["natureza"]
    assert arquivos["main.tex"]["sha256"] == sha256(TEX, texto=True), (
        "main.tex mudou depois da última construção: rode docs/comparacao-core-m1/build.py")
    assert arquivos["references.bib"]["sha256"] == sha256(BIB, texto=True), (
        "references.bib mudou depois da última construção: rode docs/comparacao-core-m1/build.py")
    assert arquivos["main.pdf"]["sha256"] == sha256(PDF)
    assert arquivos[DOCX.name]["sha256"] == sha256(DOCX)


def test_pdf_tem_a_estrutura_abnt_e_o_sumario(pdf_texto):
    pypdf = pytest.importorskip("pypdf")
    paginas = len(pypdf.PdfReader(str(PDF)).pages)
    manifesto = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert paginas == manifesto["arquivos"]["main.pdf"]["paginas"] >= 10
    texto = achatar_pdf(pdf_texto)
    for secao in ("RESUMO", "ABSTRACT", "SUMÁRIO", "REFERÊNCIAS"):
        assert secao in texto, f"o PDF não traz {secao}"
    corpo = texto[texto.index("SUMÁRIO"):]
    posicao = corpo.index("1 INTRODUÇÃO")
    for titulo in ("2 MÉTODO", "3 RESULTADOS", "4 DISCUSSÃO", "5 CONCLUSÃO", "REFERÊNCIAS"):
        achado = corpo.rfind(titulo)
        assert achado > posicao, f"capítulo fora de ordem ou ausente: {titulo}"
        posicao = achado
    assert "Quadro 1" in texto and "Quadro 2" in texto
    assert not re.search(r"Tabela\s*\d", texto), "os quadros são qualitativos: rótulo deve ser Quadro"
    assert texto.count("Fonte:") == 2, "cada quadro deve citar a fonte"


# --- R1440-2: referências reais ---

def test_referencias_reais_sem_doi_inventado(pdf_texto, tex):
    bib = BIB.read_text(encoding="utf-8")
    achados = {re.sub(r"[.,;)}>\"]+$", "", d) for d in re.findall(r"10\.\d{4,9}/[^\s\"]+", bib)}
    assert achados == DOIS, "o .bib só pode trazer os DOIs conferidos nos registros"
    adocoes = ADOCOES.read_text(encoding="utf-8")
    assert {"10.5281/zenodo.23891979", "10.5281/zenodo.24785071"} <= set(re.findall(r"10\.5281/zenodo\.\d+", adocoes))
    plano = re.sub(r"\s+", "", pdf_texto)
    for doi in DOIS:
        assert doi in plano, f"o PDF não traz o DOI {doi}"
    entradas = re.findall(r"@(\w+)\{([^,]+),(.*?)\n\}", bib, re.DOTALL)
    assert len(entradas) == 4
    for _, chave, corpo in entradas:
        for campo in ("author", "title", "year", "url", "urlaccessdate"):
            assert re.search(rf"^\s*{campo}\s*=", corpo, re.MULTILINE), f"{chave} sem {campo}"
        assert re.search(r"urlaccessdate\s*=\s*\{\d{1,2} \w{3}\. \d{4}\}", corpo), f"{chave}: data de acesso fora da NBR 6023"
    anos = re.findall(r"year\s*=\s*\{(2026[a-z])\}", bib)
    assert sorted(anos) == ["2026a", "2026b", "2026c"], "obras do mesmo autor e ano precisam de sufixo"
    for chave in re.findall(r"\\cite(?:online)?\{([^}]*)\}", tex):
        for k in chave.split(","):
            assert f"{{{k.strip()}," in bib, f"citação sem entrada no .bib: {k}"


# --- R1440-3: números fiéis ao código e ao registro ---

def test_numeros_do_relatorio_conferem_com_o_codigo_e_o_registro(tex):
    from scripts import gate_mutation as gm

    # R1443: o relatório declara explicitamente que estes números descrevem a R1439.
    # Conferir fontes imutáveis da versão anterior à R1443, não trocar o dado histórico pelo atual.
    baseline = "f9a310763c52a159d4f5e1ec140d5b734d998e6f"

    def source(name):
        return subprocess.run(["git", "show", f"{baseline}:{name}"], cwd=ROOT,
                              check=True, capture_output=True, text=True).stdout

    assignments = ast.parse(source("scripts/gate_mutation.py")).body
    registry = {node.targets[0].id: ast.literal_eval(node.value) for node in assignments
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in ("GATES", "REDUNDANT")}
    regras = redundantes = 0
    for modulo, funcoes in registry["GATES"].values():
        fonte = source(str(Path(*modulo.split(".")).with_suffix(".py")))
        regras += len(gm.arm(ast.parse(fonte), funcoes))
        redundantes += len({r for r in registry["REDUNDANT"] if r.split(":", 1)[0] in funcoes})
    assert (regras, redundantes, len(registry["GATES"])) == (226, 11, 7)
    plano = achatar(tex)
    assert f"{regras} regras em {len(registry['GATES'])} portões" in plano
    assert f"{regras - redundantes} protegidas, {redundantes} redundantes justificadas" in plano

    fatos = json.loads(FATOS.read_text(encoding="utf-8"))
    assert f"{len(fatos)} fatos" in plano
    marcadores = README.read_text(encoding="utf-8").count("<!-- fato:")
    assert marcadores >= 38, "o relatório afirma 38 marcações no README"
    assert "38 marcações no README" in plano

    registro = achatar(re.sub(r"[*`]", "", ADOCOES.read_text(encoding="utf-8")))
    casos = re.search(r"tests/test_r1439_gate_rules\.py \((\d+)\) e tests/test_r1439_adocoes\.py \((\d+)\)", registro)
    assert casos and int(casos[1]) + int(casos[2]) == 181 and "181 testes" in plano
    ciclos = re.search(
        r"Dos (\d+) ciclos do registro, (\d+) têm data e (\d+) são anteriores ao banco; só (\d+) são mensuráveis\. "
        r"Desses, (\d+) têm uma única sessão de origem \((\d+) ficam null\), com mediana de (\d+) intervenções por "
        r"ciclo e média de ([\d,]+)", registro)
    assert ciclos, "o registro R1439 mudou de redação: revise a extração"
    for numero in ciclos.groups():
        assert numero in plano, f"número do registro ausente no relatório: {numero}"
    linhas = [int(n) for n in re.findall(r"^\| (\d+) \|", ADOCOES.read_text(encoding="utf-8"), re.MULTILINE)]
    assert linhas == list(range(1, 13)) and "12 achados" in plano
    destinos = re.findall(r"^\| \d+ \|.*\| (.*) \|$", ADOCOES.read_text(encoding="utf-8"), re.MULTILINE)
    assert sum("corrigido" in d for d in destinos) == 10 and sum("limite aceito" in d for d in destinos) == 2
    assert "10 foram corrigidos e 2 permanecem" in plano
    for numero in ("584", "776", "337", "54", "576", "768", "333", "50", "25 das 36"):
        assert numero in registro and numero in plano, f"valor corrigido ausente: {numero}"
    assert "22 avaliados, 17 aprovados e 5 avisos" in registro
    assert "22 avaliadas, 17 aprovadas e 5 avisos" in plano


# --- R1440-4: nenhuma promoção de evidência; limites declarados ---

def test_declara_autoavaliacao_e_nao_afirma_validacao_externa(tex, pdf_texto):
    texto = achatar_pdf(pdf_texto).lower()
    fonte = achatar(tex).lower()
    for frase in ("autoavaliação local", "não constitui validação externa", "revisão por pares",
                  "aceite editorial", "classificação qualis"):
        assert frase in texto, f"o PDF deve declarar: {frase}"
        assert frase in fonte, f"o main.tex deve declarar: {frase}"
    proibidos = (r"Qualis\s*A\d", r"validad[oa]s?\s+externamente", r"aprovad[oa]s?\s+por\s+pares",
                 r"superhuman", r"nota\s*10\b", r"aceit[oa]s?\s+(?:em|por)\s+(?:peri|revista)")
    for padrao in proibidos:
        assert not re.search(padrao, tex, re.IGNORECASE), f"alegação indevida: {padrao}"


def test_limites_obrigatorios_estao_declarados(tex):
    plano = achatar(tex)
    for limite in ("mesma conta do repositório", "árvore sintática", "835 são anteriores ao banco",
                   "bloqueada por cobrança", "Nenhum contrato cego real", "A consulta ao M1 foi dirigida",
                   "não foram lidos integralmente", "Nenhum DOI foi emitido", "Práticas do M1 que o Core não adotou",
                   "nenhuma equivalência é afirmada", "Apache-2.0", "autoavaliação local"):
        assert limite in plano, f"limite não declarado: {limite}"


# --- R1440-5: o DOCX nasce do mesmo main.tex ---

def test_docx_tem_margens_abnt_quadros_e_nenhum_resto_de_latex(docx_doc):
    import zipfile

    for secao in docx_doc.sections:
        assert (round(secao.left_margin.cm, 1), round(secao.top_margin.cm, 1)) == (3.0, 3.0)
        assert (round(secao.right_margin.cm, 1), round(secao.bottom_margin.cm, 1)) == (2.0, 2.0)
        assert (round(secao.page_width.cm, 1), round(secao.page_height.cm, 1)) == (21.0, 29.7)
    assert [(len(t.rows), len(t.columns)) for t in docx_doc.tables] == [(6, 4), (13, 3)]
    texto = texto_do_docx(docx_doc)
    assert not re.search(r"\\[A-Za-z#_'`]+", texto), "sobrou comando LaTeX no DOCX"
    assert "{" not in texto and "}" not in texto
    xml = zipfile.ZipFile(DOCX)
    corpo = xml.read("word/document.xml").decode("utf-8")
    assert 'TOC \\o "1-3"' in corpo and corpo.count("<w:pgNumType") == 1
    assert any("PAGE" in xml.read(n).decode("utf-8") for n in xml.namelist() if n.startswith("word/header"))
    assert re.search(r"Quadro[ \u00a0]1", texto) and re.search(r"Capítulo[ \u00a0]4", texto)


def test_docx_traz_as_mesmas_referencias_e_secoes(docx_doc, tex):
    texto = texto_do_docx(docx_doc)
    plano = re.sub(r"\s+", "", texto)
    for doi in DOIS:
        assert doi in plano
    esperados = [titulo for _, titulo in re.findall(r"\\(chapter|section|subsection)\{([^{}]*)\}", tex)]
    no_docx = [re.sub(r"^[\d.]+\s+", "", p.text) for p in docx_doc.paragraphs if p.style.name.startswith("Heading")]
    assert [t.lower() for t in esperados] == [t.lower() for t in no_docx[:-1]], "títulos do DOCX divergem do LaTeX"
    assert no_docx[-1] == "REFERÊNCIAS"
    referencias = [p for p in docx_doc.paragraphs[-4:]]
    assert len(referencias) == 4 and all("Acesso em:" in p.text for p in referencias)
    assert "CORREA, Jorge Yuri dos\u00a0Santos." in referencias[0].text, "nomes completos (NBR 6023)"


# --- R1440-6: a justificativa errada sobre o código do M1 foi corrigida ---

def test_justificativa_do_codigo_do_m1_foi_corrigida_e_nao_reaparece(tex):
    antigas = ("Nenhum código do M1 foi usado, porque ele não é público",
               "Nenhum código do M1 foi usado: ele não é público",
               "Nenhum código do M1 foi usado (não é público)",
               "Nenhum código do M1 foi usado, porque ele\nnão é público")
    for arquivo in (ADOCOES, SPEC_R1439, SPEC_R1440, TEX):
        conteudo = arquivo.read_text(encoding="utf-8")
        for frase in antigas:
            assert frase not in conteudo, f"{arquivo.name} repete a justificativa errada"
    for arquivo in (ADOCOES, SPEC_R1439):
        conteudo = arquivo.read_text(encoding="utf-8")
        assert "Apache-2.0" in conteudo and "copiado nem executado" in conteudo
    assert "github.com/JorgeYuriDj/pesquisa-automatizada-m1" in BIB.read_text(encoding="utf-8")
    assert "Esta rodada não copiou nem executou código do M1" in achatar(tex)


def test_spec_aponta_so_para_testes_que_existem():
    yaml = pytest.importorskip("yaml")
    cabecalho = SPEC_R1440.read_text(encoding="utf-8").split("---")[1]
    contrato = yaml.safe_load(cabecalho)["evidence_contract"]
    assert contrato["mode"] == "criterion-runtime-v1"
    funcoes = {n.name for n in ast.parse(Path(__file__).read_text(encoding="utf-8")).body
               if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
    alvos = [alvo for lista in contrato["criteria"].values() for alvo in lista]
    assert alvos, "o contrato precisa listar critérios"
    for alvo in alvos:
        arquivo, nome = alvo.split("::")
        assert arquivo == "tests/test_r1440_documento_comparacao.py" and nome in funcoes, f"alvo inexistente: {alvo}"
    assert set(contrato["criteria"]) == {f"R1440-{n}" for n in range(1, 7)}
