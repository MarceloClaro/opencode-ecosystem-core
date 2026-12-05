# Relatório ABNT: Core × M1 (SPEC-935-R1440)

Relatório técnico que compara o OpenCode Ecosystem Core com cinco práticas do sistema M1 e declara
os limites de cada adoção. **É autoavaliação local: não é validação externa, revisão por pares nem
aceite editorial.**

| Arquivo | O que é |
|---|---|
| `main.tex` | Fonte única, em abnTeX2. |
| `references.bib` | Referências, com os DOIs conferidos nos registros. |
| `main.pdf` | O relatório compilado. |
| `comparacao-core-m1.docx` | O mesmo conteúdo em DOCX, gerado do `main.tex`. |
| `MANIFEST.json` | SHA-256 de cada arquivo, versões das ferramentas e fontes conferidas. |
| `build.py` | Compila o PDF, gera o DOCX e escreve o manifesto. |

## Reconstruir

```bash
.venv/bin/python docs/comparacao-core-m1/build.py            # exige latexmk com abntex2
.venv/bin/python docs/comparacao-core-m1/build.py --sem-pdf  # reaproveita o PDF já compilado
```

O construtor falha em vez de descartar conteúdo: comando LaTeX que ele não trata, citação sem
entrada no `.aux` ou referência cruzada sem rótulo interrompem a execução.

## Verificar

```bash
.venv/bin/python -m pytest tests/test_r1440_documento_comparacao.py
```

O teste recusa um `main.tex` ou `references.bib` editado sem reconstrução, confere os números com o
código e com `docs/ADOCOES_M1_R1439.md`, e recusa DOI que não esteja entre os conferidos.

## Limites

- Os metadados (dois preprints no DataCite, o artigo no Crossref, o repositório do M1 na API do
  GitHub) foram conferidos à mão em 05/12/2026. O construtor e os testes não acessam a rede.
- A consulta ao M1 foi dirigida: o texto integral dos preprints não foi lido.
- Nenhuma pessoa inspecionou o PDF nem abriu o DOCX no Word. O sumário do DOCX é um campo que o Word
  atualiza.
- `*.pdf` está no `.gitignore` como artefato de build; este PDF é entregue de propósito, com o hash
  no manifesto.
